import os, json, time, secrets, math
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from contextlib import contextmanager
import sqlalchemy as s
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Literal

if os.getenv("VERCEL") and not os.getenv("DATABASE_URL"):
    raise RuntimeError("Configure persistent DATABASE_URL")
db = s.create_engine(
    os.getenv("DATABASE_URL", "sqlite:///twiggy.db").replace(
        "postgresql://", "postgresql+psycopg://"
    ),
    pool_pre_ping=True,
    pool_size=3,
    max_overflow=2,
    pool_timeout=4,
)
meta = s.MetaData()
C = s.Column
U = s.Table(
    "users",
    meta,
    C("id", s.String, primary_key=True),
    C("email", s.String, unique=True),
    C("password", s.String),
    C("state", s.JSON, nullable=False),
)
O = s.Table(
    "orders",
    meta,
    C("id", s.String, primary_key=True),
    C("uid", s.ForeignKey("users.id"), index=True, nullable=False),
    C("created", s.Float(53)),
    C("cart", s.JSON),
    C("cancelled", s.Boolean),
)
G = s.Table(
    "order_groups",
    meta,
    C("invite", s.String, primary_key=True),
    C("host", s.ForeignKey("users.id"), nullable=False),
    C("expires", s.Float(53), nullable=False),
    C("state", s.JSON, nullable=False),
)
R = s.Table("restaurants", meta, C("id", s.String, primary_key=True), C("info", s.JSON))
D = s.Table(
    "dishes",
    meta,
    C("id", s.String, primary_key=True),
    C("rid", s.ForeignKey("restaurants.id")),
    C("info", s.JSON),
)
if db.dialect.name == "sqlite":

    @s.event.listens_for(db, "connect")
    def configure(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


def load(name):
    return json.loads(
        Path("data/twiggy_genie_v1/" + name + ".json").read_text(encoding="utf8")
    )


with db.begin() as c:
    if db.dialect.name == "postgresql":
        c.execute(s.text("select pg_advisory_xact_lock(82573432)"))
    meta.create_all(c)
    if not c.scalar(s.select(R.c.id).limit(1)):
        c.execute(R.insert(), [dict(id=r["id"], info=r) for r in load("restaurants")])
        c.execute(
            D.insert(),
            [dict(id=d["id"], rid=d["restaurant_id"], info=d) for d in load("dishes")],
        )
    restaurants = dict(c.execute(s.select(R.c.id, R.c.info)).all())
    dishes = dict(c.execute(s.select(D.c.id, D.c.info)).all())
cities = sorted({r["city"] for r in restaurants.values()})
menus = {rid: [] for rid in restaurants}
for dish in dishes.values():
    menus[dish["restaurant_id"]].append(dish)
centres = {
    city: {
        key: sum(r[key] for r in restaurants.values() if r["city"] == city)
        / sum(r["city"] == city for r in restaurants.values())
        for key in ("lat", "lng")
    }
    for city in cities
}
aliases = {
    "peanut": [
        "peanuts",
        "groundnut",
        "groundnuts",
        "moongphali",
        "mungfali",
        "moongfali",
        "ground nut",
        "ground nuts",
    ],
    "tree_nut": [
        "tree nuts",
        "tree nut",
        "almond",
        "almonds",
        "cashew",
        "cashews",
        "walnut",
        "tree_nuts",
        "walnuts",
        "pistachio",
        "pistachios",
        "hazelnut",
        "hazelnuts",
    ],
    "soy": ["soya", "soybean", "soybeans"],
    "egg": ["eggs"],
    "shellfish": ["prawn", "shrimp", "prawns", "crab"],
    "gluten": ["wheat"],
    "dairy": ["milk", "lactose", "paneer", "cheese", "butter", "ghee"],
}


def norm(a):
    a = " ".join(a.lower().replace("-", " ").split())
    if a == "nut":
        return "nuts"
    return next((k for k, v in aliases.items() if a in v), a)


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    diet: Literal["veg", "nonveg", "jain", "eggetarian"]
    city: str
    allergens: list[str] = Field(default_factory=list, max_length=30)
    budget: int = Field(default=500, gt=0, le=1000000)
    name: str = Field(default="Guest", max_length=80)
    address: str = Field(default="City centre", max_length=300)
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)

    @field_validator("city")
    @classmethod
    def city_ok(cls, v):
        for city in cities:
            if city.lower() == v.strip().lower():
                return city
        raise ValueError("Unknown city")

    @field_validator("allergens")
    @classmethod
    def clean(cls, v):
        return list(set(map(norm, v)))


def uid():
    return secrets.token_urlsafe(24)


def create(p, email=None, password=None):
    u = uid()
    with db.begin() as c:
        c.execute(
            U.insert().values(
                id=u,
                email=email,
                password=password,
                state=dict(
                    profile=p.model_dump(), items={}, version=0, history=[], rules={}
                ),
            )
        )
    return u


@contextmanager
def locked(u):
    with db.begin() as c:
        if db.dialect.name == "sqlite":
            c.exec_driver_sql("BEGIN IMMEDIATE")
        q = U.c.id == u
        state = c.scalar(s.select(U.c.state).where(q).with_for_update())
        if not state:
            raise ValueError("Unknown user")
        original = json.dumps(state)
        yield c, state
        if json.dumps(state) == original:
            return
        c.execute(U.update().where(q).values(state=state))


def opened(r):
    a, b = r["open_hours"].split("-")
    t = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%H:%M")
    return r["is_open"] and (a <= t < b if a < b else t >= a or t < b)


def eta(r, p):

    def coord(k):
        return (
            p[k]
            if p.get("lat") != None and p.get("lng") != None
            else centres[p["city"]][k]
        )

    return math.ceil(
        3
        * 111
        * math.hypot(
            r["lat"] - coord("lat"),
            (r["lng"] - coord("lng")) * math.cos(math.radians(r["lat"])),
        )
    )


def reason(d, p):
    if not d:
        return "Unknown dish"
    r = restaurants[d["restaurant_id"]]
    if r["city"] != p["city"]:
        return "Outside delivery city"
    if not opened(r):
        return "Restaurant closed"
    diet = p["diet"]
    if (
        d["veg_type"]
        not in {
            "veg": ["veg"],
            "jain": ["veg"],
            "eggetarian": ["veg", "egg"],
            "nonveg": ["veg", "egg", "nonveg"],
        }[diet]
        or diet == "jain"
        and d["jain_friendly"] is not True
    ):
        return "Diet conflict"
    a = set(p["allergens"])
    if "nuts" in a:
        a.update(["tree_nut", "peanut"])
        a.remove("nuts")
    if a and (
        a - set(aliases)
        or not isinstance(d.get("allergens"), list)
        or any(v not in aliases for v in d["allergens"])
        or a.intersection(d["allergens"])
    ):
        return "Allergen conflict or unknown metadata"


def policy(st):
    p = st["profile"].copy()
    rules = st["rules"]
    p["budget"] = min(p["budget"], rules.get("budget", p["budget"]))
    p["allergens"] = p["allergens"] + rules.get("allergens", [])
    p["max_eta"] = rules.get("max_eta", 9999)
    for diet in ["jain", "veg", "eggetarian", "nonveg"]:
        if diet in (p["diet"], rules.get("diet")):
            p["diet"] = diet
            break
    return p


def cart(st, check=True):
    p = policy(st)
    items = []
    total = 0
    for k, n in st["items"].items():
        d = dishes.get(k)
        error = reason(d, p)
        if (
            not error
            and d["prep_minutes"] + eta(restaurants[d["restaurant_id"]], p)
            > p["max_eta"]
        ):
            error = "Delivery estimate exceeds your time limit"
        if error and check:
            raise ValueError(error)
        total += n * d["price"]
        items.append(dict(**d, quantity=n, blocked=error))
    if check and total > p["budget"]:
        raise ValueError("Budget exceeded")
    return dict(items=items, total=total, budget=p["budget"], version=st["version"])


def changed(st):
    st["version"] += 1
    st.pop("preview", None)
    st.pop("approval", None)


def status(row):
    age = time.time() - row.created
    return (
        "CANCELLED"
        if row.cancelled
        else ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"][
            sum(age >= v for v in (30, 120, 600, 1200))
        ]
    )


def execute(u, action, **args):
    with locked(u) as (c, st):
        p = policy(st)
        if action in ("search_restaurants", "get_menu"):
            out = []
            exact_menu = 0
            eligible = 0
            cheapest = None
            query = args.get("query", "").casefold()
            cuisine = args.get("cuisine", "").casefold()
            city_rows = [r for r in restaurants.values() if r["city"] == p["city"]]
            known = any(query in r["name"].casefold() for r in city_rows)
            listed = any(cuisine in r["cuisine"].casefold() for r in city_rows)

            for r in restaurants.values():
                if (
                    r["city"] != p["city"]
                    or args.get("restaurant_id", r["id"]) != r["id"]
                    or not opened(r)
                ):
                    continue
                travel = eta(r, p)
                for d in menus[r["id"]]:
                    if (
                        cuisine not in r["cuisine"].casefold()
                        or query
                        not in (
                            r["name"] + " " + d["name"] + " " + r["cuisine"]
                        ).casefold()
                    ):
                        continue
                    exact_menu += 1
                    if reason(d, p):
                        continue
                    minutes = travel + d["prep_minutes"]
                    if args.get("diet") and reason(d, dict(p, diet=args["diet"])):
                        continue
                    if args.get("allergens") and reason(
                        d, dict(p, allergens=list(map(norm, args["allergens"])))
                    ):
                        continue
                    eligible += 1
                    cheapest = min(cheapest or d["price"], d["price"])
                    if (
                        d["price"] > min(p["budget"], args.get("max_price", 10**6))
                        or minutes > min(p["max_eta"], args.get("max_eta", 9999))
                        or not args.get("min_spice", 1)
                        <= d["spice_level"]
                        <= args.get("max_spice", 5)
                        or d["rating"] < args.get("min_rating", 0)
                        or r["rating"] < args.get("min_restaurant_rating", 0)
                    ):
                        continue
                    out.append(
                        dict(
                            **d,
                            restaurant=r["name"],
                            cuisine=r["cuisine"],
                            eta=minutes,
                            restaurant_rating=r["rating"],
                        )
                    )
            out.sort(key=lambda x: (-x["rating"], x["eta"], x["price"]))
            start = args.get("offset", 0)
            return dict(
                matches=out[start : start + 30],
                count=len(out),
                coverage=dict(
                    restaurant=known,
                    cuisine=listed,
                    open_matches=exact_menu,
                    compatible=eligible,
                    minimum=cheapest,
                ),
                open_count=sum(
                    opened(r) for r in restaurants.values() if r["city"] == p["city"]
                ),
            )
        if action == "view_cart":
            return cart(st, False)
        if action in ("update_cart", "add_to_cart"):
            k = args["dish_id"]
            n = args["quantity"]
            request_id = args.get("request_id")
            if request_id:
                ledger = st.setdefault("recent_adds", {})
                if request_id in ledger:
                    if ledger[request_id] != [k, n]:
                        raise ValueError(
                            "Request ID previously used with different arguments"
                        )
                    return cart(st, False)
                ledger[request_id] = [k, n]
                if len(ledger) > 64:
                    ledger.pop(next(iter(ledger)))
            if (
                k not in dishes
                or type(n) != int
                or n < 0
                or (action == "add_to_cart" and not n)
            ):
                raise ValueError("Invalid dish or quantity")
            if (
                args.get("expected_version") is not None
                and args["expected_version"] != st["version"]
            ):
                raise ValueError("Cart changed. Review it first.")
            if args.get("replace_one"):
                old = args.get("replace_id")
                if old == k or not st["items"].get(old) or n != 1:
                    raise ValueError("Choose one existing item to replace")
                st["items"][old] -= 1
                if not st["items"][old]:
                    del st["items"][old]
                n += st["items"].get(k, 0)
            elif args.get("replace_id"):
                if not st["items"].pop(args["replace_id"], None):
                    raise ValueError("Missing original item")
            if action == "add_to_cart":
                n += st["items"].get(k, 0)
            if n > 100:
                raise ValueError("Limit 100")
            if n:
                st["items"][k] = n
            else:
                st["items"].pop(k, None)
            changed(st)
            return cart(st, bool(n))
        if action in ("track_order", "cancel_order", "orders"):
            q = s.select(O).where(O.c.uid == u).order_by(O.c.created.desc())
            if args.get("order_id"):
                q = q.where(O.c.id == args["order_id"])
            rows = c.execute(q.limit(50)).all()
            if action == "orders":
                return dict(
                    orders=[
                        dict(order_id=x.id, status=status(x), **x.cart) for x in rows
                    ]
                )
            if not rows:
                raise ValueError("No order found")
            row = rows[0]
            phase = status(row)
            if action == "cancel_order":
                if phase not in ["PLACED", "ACCEPTED"]:
                    raise ValueError("Cancellation window closed")
                c.execute(O.update().where(O.c.id == row.id).values(cancelled=True))
                phase = "CANCELLED"
            return dict(order_id=row.id, status=phase, **row.cart)
        snap = cart(st)
        if not snap["items"]:
            raise ValueError("Empty cart")
        if action == "preview_order":
            st["preview"] = dict(
                confirmation_id=uid(),
                expires=time.time() + 300,
                level=2 if snap["total"] > 2000 else 1,
                **snap,
            )
            return st["preview"]
        v = st.get("preview")
        if (
            not v
            or v["confirmation_id"] != args["confirmation_id"]
            or v["expires"] <= time.time()
            or any(v[k] != x for k, x in snap.items())
        ):
            raise ValueError("Invalid or expired preview")
        if action == "confirm_high_value":
            if v["level"] != 2:
                raise ValueError("Extra confirmation not needed")
            v.update(level=1, confirmation_id=uid())
            return v
        if action != "place_order" or v["level"] != 1:
            raise ValueError("Confirm high value first")
        oid = uid()
        c.execute(
            O.insert().values(
                id=oid, uid=u, created=time.time(), cart=snap, cancelled=False
            )
        )
        changed(st)
        st.update(items={}, rules={}, suggestions=[], focus=None)
        return dict(order_id=oid, status="PLACED", **snap)
