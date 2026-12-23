import asyncio, re, random, httpx
from core import *
from client import connect


class Turn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class Hint(BaseModel):
    query: str = Field(max_length=70)
    clarify: bool
    tool: Literal["search_restaurants", "view_cart", "track_order", "clarify"] = (
        "search_restaurants"
    )
    quantity: int = Field(default=1, ge=1, le=100)


async def hint(text):
    if not os.getenv("LLM_KEY"):
        return None
    async with httpx.AsyncClient(timeout=4) as h:
        for i in range(2):
            try:
                resp = await h.post(
                    os.getenv(
                        "LLM_URL", "https://api.groq.com/openai/v1/chat/completions"
                    ),
                    headers={"Authorization": "Bearer " + os.environ["LLM_KEY"]},
                    json=dict(
                        model=os.environ["LLM_MODEL"],
                        response_format={"type": "json_object"},
                        messages=[
                            dict(
                                role="system",
                                content="Extract food search as JSON with query (short English dish or cuisine, empty for general search), clarify (boolean for ambiguous requests), quantity (integer, default 1), tool (search_restaurants, view_cart, track_order or clarify). Never attempt to check out.",
                            ),
                            dict(role="user", content=text),
                        ],
                    ),
                )
                resp.raise_for_status()
                return Hint.model_validate_json(
                    resp.json()["choices"][0]["message"]["content"]
                )
            except (httpx.HTTPError, KeyError, IndexError, ValueError):
                if i == 0:
                    await asyncio.sleep(0.2 + random.random() * 0.2)
    return None


class Block(Exception):
    pass


async def converse(app, u, auth, text, queue=None):
    trace = []
    t = text.strip().lower()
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
    with locked(u) as (_, st):
        pending = st.pop("approval", None)
        items = st["items"]
        rules = st["rules"]
        price = re.search(
            r"(?:under|below|within|budget|up to|less than|₹)\s*₹?\s*(\d+)", t
        )
        if price:
            rules["budget"] = int(price[1])
        for word, diet in [
            ("vegetarian", "veg"),
            ("veg", "veg"),
            ("jain", "jain"),
            ("eggetarian", "eggetarian"),
        ]:
            if re.search(r"\b" + word + r"\b", t):
                rules["diet"] = diet
        for a, names in {**aliases, "nuts": ["nut"]}.items():
            if any(
                re.search(
                    r"(?:no |without |allergic to |avoid )"
                    + n
                    + r"\b|\b"
                    + n
                    + r"[- ]free",
                    t,
                )
                for n in [a] + names
            ):
                rules["allergens"] = list(set(rules.get("allergens", []) + [a]))
        if price or re.search(r"jain|veg|allerg|without|free|no |avoid", t):
            changed(st)
        p = policy(st)

    def finish(msg, kind="answer", cards=None, preview=None):
        with locked(u) as (_, s1):
            s1["history"] = (s1["history"] + [dict(user=text, reply=msg)])[-30:]
            if (
                preview
                and s1.get("preview", {}).get("confirmation_id")
                == preview["confirmation_id"]
            ):
                s1["approval"] = preview
        return dict(message=msg, kind=kind, cards=cards or [], trace=trace)

    async def plan(call):
        if t in ["confirm", "confirm again"]:
            if not pending:
                return finish("Preview your cart first.", "clarify")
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
        if re.fullmatch(r"cancel (my )?(last )?order", t) or re.search(
            r"where is|track|status", t
        ):
            x = await call("cancel_order" if t.startswith("cancel") else "track_order")
            return finish(x["status"].replace("_", " ") + " • ₹" + str(x["total"]))
        qty = re.search(r"\b(\d+|two|three|one)\b(?!\s*(?:minute|min|rupee))", t)
        n = 1
        if qty and re.search(r"(order|get me|make it|for|add)\s+$", t[: qty.start()]):
            n = int({"two": "2", "three": "3", "one": "1"}.get(qty[1], qty[1]))
        cards = []
        if t.startswith(("make it", "remove", "swap")) and "jain" not in t:
            choices = [
                k
                for k in items
                if any(w in t.split() for w in dishes[k]["name"].lower().split())
            ] or list(items)
            if len(choices) != 1:
                return finish("Which dish do you mean?", "clarify")
            k = choices[0]
            if t.startswith("swap"):
                cards = (
                    await call(
                        "search_restaurants", max_spice=dishes[k]["spice_level"] - 1
                    )
                )["matches"][:3]
                if not cards:
                    return finish("No milder match available.", "blocked")
                await call(
                    "update_cart",
                    dish_id=cards[0]["id"],
                    quantity=items[k],
                    replace_id=k,
                )
            elif t.startswith("remove"):
                await call("update_cart", dish_id=k, quantity=0)
                return finish("Removed " + dishes[k]["name"])
            elif qty:
                await call("update_cart", dish_id=k, quantity=n)
            else:
                return finish("What quantity would you like?", "clarify")
        elif "usual" in t:
            past = [
                x
                for x in (await call("orders"))["orders"]
                if x["status"] != "CANCELLED"
            ]
            if not past or len(past[0]["items"]) != 1:
                return finish("Which dish would you like to repeat?", "clarify")
            d = past[0]["items"][0]
            await call("add_to_cart", dish_id=d["id"], quantity=d["quantity"])
        elif t != "preview" and not (
            items and (t.startswith("keep ") or t.startswith("actually"))
        ):
            h = await hint(text)
            if h and h.tool == "view_cart":
                snap = await call("view_cart")
                return finish(
                    f"Cart total ₹{snap['total']} • "
                    + ", ".join(d["name"] for d in snap["items"])
                )
            if h and h.tool == "track_order":
                order = await call("track_order")
                return finish(order["status"])
            if (
                h
                and not qty
                and h.quantity > 1
                and re.search(r"\b(order|add|get)\b", t)
            ):
                n = h.quantity
            words = set(re.findall("[a-z]+", t.replace("biryanis", "biryani")))
            terms = {
                w
                for d in dishes.values()
                for w in d["name"].lower().split()
                if len(w) > 2 and w not in ("veg", "large", "regular")
            }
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
            if not query and not cuisine and h and not h.clarify:
                query = h.query
            if not (
                query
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
            result = await call(
                "search_restaurants",
                query=query,
                cuisine=cuisine,
                min_spice=4 if "spicy" in words else 1,
                max_spice=2 if "mild" in words else 5,
                max_price=p["budget"] // n,
                max_eta=int(minutes[1]) if minutes else 9999,
            )
            cards = result["matches"][:3]
            if not cards:
                return finish(
                    "No eligible match within your constraints and current opening hours.",
                    "blocked",
                )
            if n == 1 and not words.intersection({"order", "get", "add", "buy"}):
                return finish(
                    "These match your profile. Choose a dish to add it.",
                    "recommend",
                    cards,
                )
            await call("add_to_cart", dish_id=cards[0]["id"], quantity=n)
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
                    start = time.monotonic()
                    out = await asyncio.wait_for(m.call_tool(name, args), 6)
                    data = out.structuredContent or {}
                    trace.append(
                        dict(
                            tool=name,
                            inputs={
                                k: v for k, v in args.items() if k != "confirmation_id"
                            },
                            ms=round((time.monotonic() - start) * 1000),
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
    except Exception:
        return finish(
            "Connection interrupted. Check cart and orders before retrying.", "error"
        )
