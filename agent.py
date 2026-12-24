import asyncio, re, random, httpx
from core import *
from client import connect


class Turn(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    review: str | None = Field(None, max_length=64)


from planner import hint


class Block(Exception):
    pass


terms = {
    w
    for d in dishes.values()
    for w in d["name"].lower().split()
    if len(w) > 2 and w not in ("veg", "large", "regular")
}

_weather = {}


async def weather(city):
    current = _weather.get(city)
    if current and time.time() - current[0] < 900:
        return current[1]
    try:
        async with httpx.AsyncClient(timeout=1.8) as session:
            place = centres[city]
            reply = await session.get(
                "https://api.open-meteo.com/v1/forecast",
                params=dict(
                    latitude=round(place["lat"], 2),
                    longitude=round(place["lng"], 2),
                    current="temperature_2m,precipitation",
                ),
            )
            sample = reply.raise_for_status().json()["current"]
            temperature = float(sample["temperature_2m"])
            rain = float(sample["precipitation"])
            observed = (
                datetime.fromisoformat(sample["time"])
                .replace(tzinfo=ZoneInfo("UTC"))
                .timestamp()
            )
            if not -300 <= time.time() - observed <= 5400 or not (
                -50 < temperature < 65 and 0 <= rain < 500
            ):
                return None
            result = (temperature, rain)
            _weather[city] = (time.time(), result)
            return result
    except (ValueError, KeyError, TypeError, httpx.HTTPError):
        return None


async def converse(app, u, auth, text, queue=None, review=None):
    trace = []
    mixed = bool(
        re.search(
            r"\b(bhai|kuch|dikhao|mangao|nahi|andar|teekha|bina|karo|sasta|chahiye|kam|mat|wala|khaana)\b",
            text.lower(),
        )
    )
    t = text.strip().lower().rstrip(".!?")
    t = re.sub(r"(\d+)\s*ke andar", r"under \1", t)
    t = re.sub(r"(\w+)\s+nahi(?: hona chahiye)?", r"no \1", t)
    t = (
        t.replace("teekha", "spicy")
        .replace("mangao", "order")
        .replace("bina ", "without ")
    )
    t = re.sub(
        r"\b(groundnuts?|peanuts?|tree nuts?|nuts|eggs?|dairy|gluten|milk|shellfish|soy)\s+allergy",
        r"avoid \1",
        t,
    )
    t = (
        t.replace("sasta", "cheaper")
        .replace("kam mirchi", "less spicy")
        .replace("mat karo", "not yet")
        .replace("dikhao", "show")
        .replace("shakahari", "vegetarian")
    )
    t = re.sub(
        r"\b(pehla|pehli|dusra|doosra|teesra|hatao|badlo|halka)\b",
        lambda m: {
            "pehla": "first",
            "pehli": "first",
            "dusra": "second",
            "doosra": "second",
            "teesra": "third",
            "hatao": "remove",
            "badlo": "replace",
            "halka": "less spicy",
        }[m[0]],
        t,
    )
    t = re.sub(r"\b(do|teen|\d+) (?:kar do|kardo|karo)\b", r"make it \1", t)
    t = {
        "order cancel karo": "cancel order",
        "mera order cancel karo": "cancel order",
        "order kahan hai": "track order",
        "mera order kaha hai": "track order",
        "cart show": "view cart",
        "abhi nahi": "not yet",
        "no abhi": "not yet",
        "order pakka karo": "confirm",
        "order confirm karo": "confirm",
    }.get(t, t)
    reject = bool(
        re.search(
            r"none of these|something else|different options|aur dikhao|aur show|no thanks|not these",
            t,
        )
    )
    compare = bool(re.search(r"\b(compare|cheapest|fastest|highest rated)\b", t))
    intent = None
    telemetry = {"status": "direct"}
    approval = "?" not in text and t in {
        "yes",
        "confirm",
        "confirm again",
        "yes, place the order",
        "yes place the order",
        "place the order",
    }
    decline = (
        bool(
            re.search(
                r"\b(?:no,? don['’]?t|do not place|don['’]?t place|not yet|stop|hold off)\b",
                t,
            )
        )
        or t == "no"
    )
    rating = re.search(
        r"\b(?:rated|rating|stars?)\s*(?:of|at least|above|>=)?\s*(\d(?:\.\d+)?)"
        r"|\b(\d(?:\.\d+)?)\s*\+?\s*(?:stars?|rated|rating)",
        t,
    )
    floor = float(rating[1] or rating[2]) if rating else 0
    with locked(u) as (_, st):
        st["turn"] = turn = uid()
        refs = st.get("suggestions", [])
        previous_filters = st.get("search", {})
        hidden = st.get("dismissed", [])
        previous_version = st["version"]
        context = dict(
            cart=[
                dict(name=dishes[k]["name"], quantity=n) for k, n in st["items"].items()
            ],
            options=[dishes[k]["name"] for k in refs],
            diet=policy(st)["diet"],
            budget=policy(st)["budget"],
        )
        pending = st.pop("approval", None)
        if decline:
            st.pop("preview", None)
        if review is not None and (not pending or pending.get("turn") != review):
            pending = None
    if not (
        approval
        or decline
        or reject
        or compare
        or re.fullmatch(
            r"cancel ((?:the|my) )?((?:last|previous) )?order|(?:first|second|third) remove|remove (?:first|second|third)",
            t,
        )
        or t
        in (
            "preview",
            "disable memory",
            "enable memory",
            "view cart",
            "track order",
            "where is my food",
            "order my usual",
        )
    ):
        try:
            intent = await asyncio.wait_for(hint(text, context, telemetry), 6)
        except TimeoutError:
            telemetry["status"] = "timeout"
    with locked(u) as (_, st):
        if st.get("turn") != turn or st["version"] != previous_version:
            return dict(
                kind="error",
                message="The cart or conversation changed. Review again.",
                trace=[],
                cards=[],
            )
        before = dict(st["rules"])
        items = st["items"]
        rules = st["rules"]
        # A delivery deadline or a star rating is not an INR amount.
        monetary = re.sub(
            r"\b\d+(?:\.\d+)?\s*\+?\s*(?:min(?:ute)?s?|stars?|rating)\b", "", t
        )
        caps = {
            int(v.replace(",", ""))
            for v in re.findall(
                r"(?:under|below|within|budget(?: of)?|up to|less than|at most|no more than|₹)\s*₹?\s*(\d+(?:,\d{3})*)",
                monetary,
            )
        }
        price = bool(caps)
        if caps and not decline:
            rules["budget"] = min(caps)
        priority = ["jain", "veg", "eggetarian", "nonveg"]
        if decline or approval or reject:
            intent = None
        for word, diet in [
            ("vegetarian", "veg"),
            ("veg", "veg"),
            ("jain", "jain"),
            ("eggetarian", "eggetarian"),
        ]:
            if re.search(
                r"\b" + word + r"\b", re.sub(r"non[- ]veg(?:etarian)?", "nonveg", t)
            ):
                rules["diet"] = min(diet, rules.get("diet", diet), key=priority.index)
        # Expand coordinated exclusions before normalizing each ingredient.
        exclusions = re.findall(
            r"\b(?:no|without|allergic to|avoid|exclude)\s+([^.;!?]+)", t
        )
        restriction_text = (
            t
            + " "
            + " ".join(
                "avoid " + part.strip()
                for clause in exclusions
                for part in re.split(r",|\b(?:and|or|aur|ya)\b|&|/", clause)
            )
        )
        restriction_text = restriction_text.replace("tree-nut", "tree nut").replace(
            "ground-nut", "groundnut"
        )
        for a, names in {**aliases, "nuts": ["nut"]}.items():
            if any(
                re.search(
                    r"(?:no |without |allergic to |avoid )"
                    + n
                    + r"\b|\b"
                    + n
                    + r"[- ]free",
                    restriction_text,
                )
                for n in [a] + names
            ):
                rules["allergens"] = list(set(rules.get("allergens", []) + [a]))
        minutes = re.search(r"(\d+)\s*min", t)
        if minutes:
            rules["max_eta"] = int(minutes[1])
        if intent:
            for field in ("budget", "max_eta"):
                limit = getattr(intent, field)
                if limit is not None:
                    rules[field] = min(rules.get(field, limit), limit)
            if intent.diet:
                for diet in ("jain", "veg", "eggetarian", "nonveg"):
                    if diet in (rules.get("diet"), intent.diet):
                        rules["diet"] = diet
                        break
            if intent.allergens:
                rules["allergens"] = sorted(
                    set(rules.get("allergens", [])) | set(map(norm, intent.allergens))
                )
        if before != rules:
            changed(st)
        p = policy(st)

    version = st["version"]

    next_filters = None

    def finish(msg, kind="answer", cards=None, preview=None):
        if mixed:
            if kind == "recommend":
                msg = f"₹{p['budget']} ke andar ye options mile. Kaunsa chahiye?"
            if kind == "confirm":
                msg = msg.replace("Confirm this order?", "Order confirm karein?")
            if kind == "paused":
                msg = "Order nahi kiya. Jab ready ho, cart dobara dekho."
            if kind == "blocked":
                msg = "Abhi order nahi ho saka. " + msg
        with locked(u) as (_, s1):
            if s1.get("turn") == turn and cards:
                s1["suggestions"] = [x["id"] for x in cards]
                if next_filters is not None:
                    s1["search"] = next_filters
                s1["dismissed"] = (hidden + refs)[-60:] if reject else []
            elif reject or kind == "blocked" and not items:
                s1["suggestions"] = []
            s1["history"] = (s1["history"] + [dict(user=text, reply=msg)])[-30:]
            if (
                preview
                and s1.get("turn") == turn
                and s1.get("preview", {}).get("confirmation_id")
                == preview["confirmation_id"]
            ):
                s1["approval"] = dict(preview, turn=turn)
        return dict(
            message=msg,
            kind=kind,
            cards=cards or [],
            trace=trace,
            provider=telemetry,
            limits=dict(diet=p["diet"], budget=p["budget"]),
            review=turn if preview else None,
            model=intent.model if intent else None,
            tokens=intent.tokens if intent else None,
            planner="model"
            if intent
            else ("direct" if telemetry["status"] == "direct" else "fallback"),
        )

    async def plan(call):
        nonlocal next_filters
        if len(caps) > 1 and not decline:
            return finish(
                "Which single total budget should I use? Nothing added.", "clarify"
            )
        if t in ("disable memory", "enable memory"):
            with locked(u) as (_, current):
                current["memory_disabled"] = t.startswith("disable")
            return finish(
                "Order memory is " + t.split()[0] + "d. Order records are unchanged."
            )
        if compare:
            if len(refs) < 2:
                return finish("Which two dishes should I compare?", "clarify")
            candidates = []
            for rid in set(dishes[k]["restaurant_id"] for k in refs):
                candidates.extend(
                    d
                    for d in (await call("get_menu", restaurant_id=rid))["matches"]
                    if d["id"] in refs
                )
            if len(candidates) < 2:
                return finish(
                    "Those options are no longer available together. Search again?",
                    "clarify",
                )
            metric = "eta" if "fastest" in t else "rating" if "rated" in t else "price"
            candidates.sort(key=lambda d: d[metric], reverse=metric == "rating")
            return finish(
                " · ".join(
                    f"{d['name']} ₹{d['price']} / {d['eta']} min / rated {d['rating']}/5"
                    for d in candidates
                ),
                "comparison",
                candidates,
            )
        if reject:
            if not refs:
                return finish("Which cuisine would you like instead?", "clarify")
            next_filters = previous_filters
            choices = await call("search_restaurants", **previous_filters)
            more = [d for d in choices["matches"] if d["id"] not in refs + hidden][:3]
            if not more:
                return finish(
                    "No other matches in this set. Try a different cuisine?", "clarify"
                )
            return finish(
                "Here are different options within the same limits.", "recommend", more
            )

        if decline:
            return finish(
                "Nothing placed. Review again whenever you’re ready.", "paused"
            )
        if approval:
            if not pending:
                return finish("Preview your cart first.", "clarify")
            if (pending["total"] > 2000 and pending["level"] == 1) != (
                t == "confirm again"
            ):
                return finish(
                    "Approval stage mismatch. Please preview again.", "clarify"
                )
            if pending["level"] == 2:
                v = await call(
                    "confirm_high_value", confirmation_id=pending["confirmation_id"]
                )
                return finish(
                    f"High value • ₹{v['total']}. Confirm again to place this order.",
                    "confirm again",
                    preview=v,
                )
            v = await call("place_order", confirmation_id=pending["confirmation_id"])
            return finish("Order placed • " + v["order_id"], "placed")
        explicit_cancel = re.fullmatch(
            r"cancel ((?:the|my) )?((?:last|previous) )?order", t
        )
        if explicit_cancel or re.search(r"where is|track|status", t):
            x = await call("cancel_order" if explicit_cancel else "track_order")
            return finish(x["status"].replace("_", " ") + " • ₹" + str(x["total"]))
        h = intent
        if t in (
            "show me the final cart",
            "show final cart",
            "final cart",
            "review cart",
            "preview",
        ):
            action = "preview"
        elif (
            t in ("show me the cart", "show my cart", "view cart", "show cart")
            or h
            and h.tool == "view_cart"
        ):
            snap = await call("view_cart")
            return finish(
                f"Cart total ₹{snap['total']} • "
                + ", ".join(
                    str(d["quantity"]) + " × " + d["name"] for d in snap["items"]
                )
            )
        elif h and h.tool == "track_order":
            return finish((await call("track_order"))["status"])
        else:
            action = "preview" if h and h.tool == "preview_order" else "search"
        nums = {"two": 2, "three": 3, "one": 1, "do": 2, "teen": 3}
        qty = re.search(
            r"\b(?:order|get me|make (?:it|that)|for|add|quantity to)\s+(\d+|two|three|one|do|teen)\b",
            t,
        )
        n = (
            int(nums.get(qty[1], qty[1]))
            if qty
            else (h.quantity if h and h.quantity else 1)
        )
        if not 1 <= n <= 100:
            return finish("Choose a quantity between 1 and 100.", "clarify")
        cards = []
        ordinal = next(
            (
                i
                for i, w in enumerate(("first", "second", "third"), 1)
                if w in t.split()
            ),
            h.ordinal if h else None,
        )
        edit = (
            bool(
                re.search(
                    r"make (it|that)|change the quantity|remove|swap|replace|less spicy|cheaper",
                    t,
                )
            )
            or h
            and h.tool == "update_cart"
        )
        if ordinal and ("remove" in t or "replace" in t) and items:
            if ordinal > len(items):
                return finish("Which cart line do you mean?", "clarify")
            choices = [list(items)[ordinal - 1]]
            if "remove" in t:
                await call(
                    "update_cart",
                    dish_id=choices[0],
                    quantity=0,
                    expected_version=version,
                )
                return finish("Removed " + dishes[choices[0]]["name"])
            return finish("What would you like to replace that line with?", "clarify")
        if ordinal:
            if ordinal > len(refs):
                return finish("Which dish do you mean?", "clarify")
            await call(
                "add_to_cart", dish_id=refs[ordinal - 1], quantity=n, request_id=turn
            )
        elif edit and "jain" not in t:
            choices = [
                k
                for k in items
                if set(t.split()) & set(dishes[k]["name"].lower().split())
            ]
            if "expensive" in t and items:
                highest = max(dishes[k]["price"] for k in items)
                choices = [k for k in items if dishes[k]["price"] == highest]
            elif not choices:
                if not items and len(refs) > 1 and not re.search(r"make (it|that)", t):
                    return finish("Which suggested dish do you mean?", "clarify")
                choices = list(items) or refs[:1]
            if len(choices) != 1:
                return finish("Which dish do you mean?", "clarify")
            k = choices[0]
            if "remove" in t:
                if k not in items:
                    return finish("Which cart item should I remove?", "clarify")
                await call(
                    "update_cart", dish_id=k, quantity=0, expected_version=version
                )
                return finish("Removed " + dishes[k]["name"])
            if re.search("swap|replace|less spicy|cheaper", t):
                one = "replace one" in t
                amount = 1 if one else items.get(k, 1)
                remain = sum(dishes[j]["price"] * v for j, v in items.items()) - (
                    amount * dishes[k]["price"] if k in items else 0
                )
                limit = (p["budget"] - remain) // amount
                if "cheaper" in t:
                    limit = min(limit, dishes[k]["price"] - 1)
                options = await call(
                    "search_restaurants",
                    max_spice=dishes[k]["spice_level"] - 1 if "spicy" in t else 5,
                    max_price=limit,
                )
                cards = [
                    d
                    for d in options["matches"]
                    if d["id"] != k and d["id"] not in items
                ][:3]
                if not cards:
                    return finish(
                        "No suitable replacement fits the remaining budget.", "blocked"
                    )
                if k not in items or "similar" in t:
                    return finish(
                        "Here are alternatives. Choose one before changing the cart.",
                        "recommend",
                        cards,
                    )
                await call(
                    "update_cart",
                    dish_id=cards[0]["id"],
                    quantity=amount,
                    replace_id=k,
                    replace_one=one,
                    expected_version=version,
                )
            elif qty or h and h.quantity:
                await call(
                    "update_cart", dish_id=k, quantity=n, expected_version=version
                )
            else:
                return finish("What quantity would you like?", "clarify")
        elif "usual" in t:
            if st.get("memory_disabled"):
                return finish(
                    "Order memory is disabled. Which dish would you like?", "clarify"
                )
            past = [
                x
                for x in (await call("orders"))["orders"]
                if x["status"] != "CANCELLED"
            ]
            if not past:
                return finish("Which dish would you like to repeat?", "clarify")
            from collections import Counter

            singles = [
                x["items"][0]
                for x in past
                if len(x["items"]) == 1 and not x.get("group")
            ]
            if not singles:
                return finish("Which dish should I repeat?", "clarify")
            favorite = Counter(x["id"] for x in singles).most_common(1)[0][0]
            d = next(x for x in singles if x["id"] == favorite)
            await call("add_to_cart", dish_id=d["id"], quantity=d["quantity"])
        elif action != "preview" and not (
            items and (t.startswith("keep ") or t.startswith("actually"))
        ):
            words = set(re.findall("[a-z]+", t.replace("biryanis", "biryani")))
            query = " ".join(
                dict.fromkeys(
                    w
                    for w in re.findall("[a-z]+", t.replace("biryanis", "biryani"))
                    if w in terms
                )
            )
            restaurant = re.search(r"from ([a-z ]+ \d+)", t)
            if restaurant:
                query = restaurant[1]
            cuisine = next(
                (
                    r["cuisine"]
                    for r in restaurants.values()
                    if r["cuisine"].lower().rstrip("s") in t
                ),
                "",
            )
            climate = "weather" in words or "mausam" in words
            if climate:
                query = ""
            if not climate and not query and not cuisine and h and h.tool != "clarify":
                if any(
                    h.query.lower() in d["name"].lower() for d in dishes.values()
                ) or not (
                    price
                    or words.intersection(
                        {
                            "veg",
                            "jain",
                            "spicy",
                            "vegetarian",
                            "mild",
                            "dinner",
                            "lunch",
                            "breakfast",
                        }
                    )
                ):
                    query = h.query
            if not (
                query
                or climate
                or rating
                or cuisine
                or price
                or words.intersection(
                    {
                        "veg",
                        "jain",
                        "spicy",
                        "vegetarian",
                        "mild",
                        "dinner",
                        "lunch",
                        "breakfast",
                    }
                )
            ):
                return finish("What cuisine or dish sounds good?", "clarify")
            minutes = re.search(r"(\d+)\s*min", t)
            if n < 1 or n > 100:
                return finish("Choose a quantity between 1 and 100.", "clarify")
            next_filters = dict(
                query=query,
                cuisine=cuisine,
                min_restaurant_rating=floor,
                min_spice=4 if "spicy" in words or h and h.spice == "spicy" else 1,
                max_spice=2 if "mild" in words or h and h.spice == "mild" else 5,
                max_price=p["budget"] // n,
                max_eta=int(minutes[1]) if minutes else 9999,
            )
            result = await call("search_restaurants", **next_filters)
            matches = result["matches"]
            if (
                matches
                and not query
                and not cuisine
                and not (h and h.preference != "rating")
            ):
                hour = datetime.now(ZoneInfo("Asia/Kolkata")).hour
                preferred = (
                    ("idli", "dosa", "upma")
                    if 5 <= hour < 11
                    else ("chaat", "puri", "vada", "roll")
                    if 15 <= hour < 18
                    else ("rice", "biryani", "thali", "paratha")
                )
                matches.sort(
                    key=lambda d: not any(w in d["name"].lower() for w in preferred)
                )
            if h and h.preference != "rating":
                matches.sort(
                    key=lambda d: d[
                        {"cheaper": "price", "milder": "spice_level", "faster": "eta"}[
                            h.preference
                        ]
                    ]
                )
            if "find" in words and "spicy" in words:
                matches.sort(key=lambda d: d["price"])
            weather_note = ""
            if climate and matches:
                sample = await weather(p["city"])
                weather_note = "Weather unavailable. Ranked by your preferences. "
                if sample:
                    temp, rain = sample
                    tags = (
                        ("sambar", "khichdi", "dosa", "biryani")
                        if rain > 0 or temp < 22
                        else ("salad", "fruit", "chaat", "sprouts")
                    )
                    matches.sort(
                        key=lambda d: not any(w in d["name"].lower() for w in tags)
                    )
                    weather_note = f"{p['city']} · {temp:g} °C · {rain:g} mm precipitation (Open-Meteo). "
            cards = matches[:3]
            if not cards:
                facts = result.get("coverage", {})
                if restaurant and not facts.get("restaurant"):
                    return finish(
                        f"I couldn't find {restaurant[1].title()} in {p['city']}. Could you check the restaurant name?",
                        "clarify",
                    )
                if n > 1 and min(d["price"] for d in dishes.values()) * n > p["budget"]:
                    return finish(
                        f"{n} portions leave only ₹{p['budget'] // n} per serving, below every listed dish. Would you like fewer portions?",
                        "clarify",
                    )
                if cuisine and not facts.get("cuisine"):
                    note = f"No {cuisine} menus are listed in {p['city']}."
                    if result.get("open_count"):
                        next_filters = {**next_filters, "cuisine": "", "query": ""}
                        alternatives = (
                            await call("search_restaurants", **next_filters)
                        )["matches"][:3]
                        if alternatives:
                            return finish(
                                note
                                + f" These other cuisines fit your restrictions and ₹{p['budget']} limit. Would you like one instead?",
                                "alternative",
                                alternatives,
                            )
                    return finish(
                        note
                        + f" Would you like another cuisine within ₹{p['budget']}?",
                        "clarify",
                    )
                if (
                    n > 1
                    and (
                        facts.get("minimum") or min(d["price"] for d in dishes.values())
                    )
                    * n
                    > p["budget"]
                ):
                    return finish(
                        f"{n} portions leave only ₹{p['budget'] // n} each. Would you like fewer portions within ₹{p['budget']}?",
                        "clarify",
                    )
                if facts.get("minimum") and facts["minimum"] * n > p["budget"]:
                    return finish(
                        f"The lowest compatible price for {n} is ₹{facts['minimum'] * n}. Would you like a different dish within ₹{p['budget']}?",
                        "clarify",
                    )
                if result.get("open_count") == 0:
                    return finish(
                        f"No restaurants are open in {p['city']} right now. Daytime menus start at 10 AM IST. Nothing was added.",
                        "blocked",
                    )
                if "allergic" in words or set(query.split()) & {
                    "prawn",
                    "egg",
                    "shrimp",
                    "crab",
                    "peanut",
                }:
                    return finish(
                        "No eligible match. Your diet and allergy restrictions remain active.",
                        "blocked",
                    )
                next_filters = dict(
                    max_price=p["budget"] // n,
                    max_eta=p["max_eta"],
                    min_restaurant_rating=floor,
                )
                alt = (
                    await call(
                        "search_restaurants",
                        **next_filters,
                    )
                )["matches"][:3]
                if alt:
                    return finish(
                        "No exact match in your city within the current limits. Would you like one of these alternatives? Nothing added.",
                        "alternative",
                        alt,
                    )
                return finish(
                    f"No eligible match for {n} within ₹{p['budget']} in {p['city']}. Try fewer items or a different dish.",
                    "blocked",
                )
            if climate or (
                n == 1
                and not words.intersection({"order", "get", "add", "buy"})
                and not (h and h.tool == "add_to_cart")
            ):
                return finish(
                    weather_note + "These match your profile. Choose a dish to add it.",
                    "recommend",
                    cards,
                )
            await call(
                "add_to_cart", dish_id=cards[0]["id"], quantity=n, request_id=turn
            )
        v = await call("preview_order")
        return finish(
            ", ".join(str(x["quantity"]) + " × " + x["name"] for x in v["items"])
            + f" • ₹{v['total']}. Confirm this order?",
            "confirm",
            cards,
            v,
        )

    try:
        async with asyncio.timeout(20):
            async with connect(auth, app) as m:

                async def call(name, **args):
                    if len(trace) >= 6:
                        raise Block("Tool limit reached")
                    if name == "add_to_cart":
                        args.update(request_id=turn, expected_version=version)
                    start = time.monotonic()
                    out = await asyncio.wait_for(m.call_tool(name, args), 6)
                    data = out.structuredContent or {}
                    trace.append(
                        dict(
                            tool=name,
                            transport="https"
                            if os.getenv("VERCEL_ENV") == "production"
                            else "asgi",
                            inputs={
                                k: v
                                for k, v in args.items()
                                if k not in ("confirmation_id", "request_id")
                            },
                            ms=round((time.monotonic() - start) * 1000),
                            response={
                                k: v
                                for k, v in (data.get("data") or {}).items()
                                if k
                                in (
                                    "total",
                                    "level",
                                    "status",
                                    "version",
                                    "open_count",
                                    "coverage",
                                )
                            },
                            dish_ids=[
                                d["id"]
                                for d in (
                                    (data.get("data") or {}).get("matches")
                                    or (data.get("data") or {}).get("items")
                                    or []
                                )
                            ][:10],
                            result="ok" if data.get("ok") else "blocked",
                        )
                    )
                    if queue:
                        await queue.put(dict(event=trace[-1]))
                    if not data.get("ok"):
                        raise Block(data.get("error") or "Invalid response")
                    return data["data"]

                try:
                    return await plan(call)
                except Block as e:
                    return finish(str(e), "blocked")
    except Exception as exc:
        import logging, traceback

        frame = traceback.extract_tb(exc.__traceback__)[-1]
        logging.warning(
            json.dumps(
                dict(
                    event="controller_error",
                    failure=type(exc).__name__,
                    function=frame.name,
                    line=frame.lineno,
                )
            )
        )
        return finish(
            "Connection interrupted. Check cart and orders before retrying.", "error"
        )
