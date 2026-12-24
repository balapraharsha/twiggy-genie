import logging, time, os, jwt, argon2, inspect
from collections import Counter
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.exceptions import RequestValidationError
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import create_model
from core import *

key = os.getenv("JWT_SECRET")
if os.getenv("VERCEL") and (not key or len(key) < 32):
    raise RuntimeError("Configure JWT_SECRET")
if not key:
    if not Path(".key").exists():
        Path(".key").write_text(uid() + uid())
    key = Path(".key").read_text()
hasher = argon2.PasswordHasher()
hosts = [
    "localhost:*",
    "127.0.0.1:*",
    os.getenv("VERCEL_URL", "localhost"),
    os.getenv("PUBLIC_HOST", os.getenv("VERCEL_PROJECT_PRODUCTION_URL", "localhost")),
]
sdk = FastMCP(
    "Twiggy",
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=hosts,
        allowed_origins=["https://" + hosts[-1]],
    ),
)
transport = sdk.streamable_http_app()
app = FastAPI(lifespan=transport.router.lifespan_context)
limits = Counter()


def token(u):
    return {
        "token": jwt.encode(
            dict(sub=u, exp=int(time.time()) + 86400), key, algorithm="HS256"
        )
    }


@app.exception_handler(RequestValidationError)
async def invalid(req, e):
    return JSONResponse({"detail": "Invalid fields"}, 422)


@app.exception_handler(s.exc.SQLAlchemyError)
async def unavailable(req, e):
    return JSONResponse(
        {"detail": "Storage unavailable. Check orders before retrying."}, 503
    )


@app.exception_handler(ValueError)
async def problem(req, e):
    return JSONResponse({"detail": str(e)}, 400)


@app.middleware("http")
async def auth(req: Request, next):
    path = req.url.path
    if len(limits) > 512:
        minute = int(time.time() / 60)
        for bucket in tuple(limits):
            if bucket[-1] < minute:
                del limits[bucket]
    if path in ["/api/login", "/api/signup", "/api/eval/token"]:
        bucket = (req.client.host, path, int(time.time() / 60))
        limits[bucket] += 1
        if limits[bucket] > (180 if path == "/api/eval/token" else 40):
            return JSONResponse({"detail": "Slow down"}, 429)
    if path.startswith(("/api/", "/mcp")) and path not in [
        "/api/login",
        "/api/signup",
        "/api/eval/token",
        "/api/cities",
    ]:
        try:
            header = req.headers.get("authorization", "")
            if not header.startswith("Bearer "):
                raise jwt.InvalidTokenError()
            claims = jwt.decode(
                header[7:],
                key,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
            req.state.uid = claims["sub"]
            req.state.expires = claims["exp"]
        except jwt.InvalidTokenError:
            return JSONResponse(
                {"detail": "Sign in again"}, 401, headers={"WWW-Authenticate": "Bearer"}
            )
    if path in ("/api/chat", "/api/stream", "/api/order-events"):
        bucket = (req.state.uid, "chat", int(time.time() / 60))
        limits[bucket] += 1
        if limits[bucket] > 40:
            return JSONResponse({"detail": "Slow down"}, 429)
    if hasattr(req.state, "uid") and path.startswith(
        ("/mcp", "/api/tools/", "/api/group")
    ):
        bucket = (req.state.uid, "commerce", int(time.time() / 60))
        limits[bucket] += 1
        if limits[bucket] > 360:
            return JSONResponse(
                {"detail": "Slow down"}, 429, headers={"Retry-After": "60"}
            )
    rid = uid()
    response = await next(req)
    if (
        response.status_code == 404
        and req.method == "GET"
        and "text/html" in req.headers.get("accept", "")
        and not path.startswith(("/api", "/mcp", "/ui"))
    ):
        response = FileResponse("ui/missing.html", status_code=404)
    response.headers["X-Request-ID"] = rid
    response.headers["Cache-Control"] = "no-store"
    logging.info(
        json.dumps(dict(request=rid, code=response.status_code, method=req.method))
    )
    return response


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/build")
def build():
    from hashlib import sha256

    files = "app.py groups.py planner.py agent.py client.py core.py server.py stream.py index.html dashboard.html pyproject.toml".split()
    files.extend(str(p) for p in sorted(Path("ui").glob("*")) if p.is_file())
    return {
        "commit": os.getenv("RELEASE_COMMIT"),
        "runtime": sha256(
            b"".join(Path(f).read_bytes().replace(b"\r\n", b"\n") for f in files)
        ).hexdigest(),
    }


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/ready")
def ready():
    with db.connect() as c:
        if c.scalar(s.select(s.func.count()).select_from(D)) != 3000:
            raise HTTPException(503)
    return health()


@app.get("/availability")
def availability():
    return {
        city: sum(opened(r) for r in restaurants.values() if r["city"] == city)
        for city in cities
    }


@app.get("/api/cities")
def locations():
    return cities


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=10, max_length=128)


class Signup(Credentials):
    profile: Profile


@app.post("/api/signup")
def signup(data: Signup):
    try:
        return token(
            create(data.profile, data.email.lower(), hasher.hash(data.password))
        )
    except s.exc.IntegrityError:
        raise HTTPException(409, "Email already registered")


@app.post("/api/login")
def login(data: Credentials):
    with db.connect() as c:
        row = c.execute(s.select(U).where(U.c.email == data.email.lower())).first()
    if row:
        try:
            hasher.verify(row.password, data.password)
            return token(row.id)
        except argon2.exceptions.VerifyMismatchError:
            pass
    raise HTTPException(401, "Invalid credentials")


@app.post("/api/eval/token")
def evaluate(data: Profile):
    return token(create(data))


@app.get("/api/me")
def me(req: Request):
    with locked(req.state.uid) as (c, st):
        return dict(
            profile=st["profile"],
            active=policy(st),
            spice=st.get("search", {}).get("min_spice", 1),
            memory=not st.get("memory_disabled"),
            details={
                k: dict(
                    restaurant=restaurants[d["restaurant_id"]]["name"],
                    eta=d["prep_minutes"]
                    + eta(restaurants[d["restaurant_id"]], st["profile"]),
                )
                for k in st["items"]
                if (d := dishes.get(k))
            },
            email=c.scalar(s.select(U.c.email).where(U.c.id == req.state.uid)),
            history=st["history"],
            cart=cart(st, False),
        )


@app.post("/api/new-chat")
def reset_context(req: Request):
    with locked(req.state.uid) as (_, st):
        st.update(turn=uid(), suggestions=[], search={}, dismissed=[])
        st.pop("preview", None)
        st.pop("approval", None)
    return {"reset": True}


@app.put("/api/me")
def save(req: Request, data: Profile):
    with locked(req.state.uid) as (_, st):
        st.update(profile=data.model_dump(), rules={}, suggestions=[], focus=None)
        changed(st)
        return cart(st, False)


from typing import Generic, TypeVar
from typing_extensions import NotRequired, TypedDict


class Dish(TypedDict):
    id: str
    restaurant_id: str
    name: str
    veg_type: Literal["veg", "egg", "nonveg"]
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float


class Match(Dish):
    restaurant: str
    cuisine: str
    eta: int
    restaurant_rating: float


class Coverage(BaseModel):
    restaurant: bool
    cuisine: bool
    open_matches: int
    compatible: int
    minimum: int | None


class MenuData(BaseModel):
    matches: list[Match]
    count: int
    coverage: Coverage
    open_count: int


class Line(Dish):
    quantity: int
    blocked: str | None
    diner: NotRequired[str]


class CartData(BaseModel):
    items: list[Line]
    total: int
    budget: int
    version: int


class PreviewData(CartData):
    confirmation_id: str
    expires: float
    level: Literal[1, 2]


class OrderData(TypedDict):
    order_id: str
    status: Literal[
        "PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"
    ]
    items: list[Line]
    total: int
    budget: int
    version: NotRequired[int]
    group: NotRequired[bool]
    restaurants: NotRequired[list[str]]


class OrderList(BaseModel):
    orders: list[OrderData]


Payload = TypeVar("Payload")


class Result(BaseModel, Generic[Payload]):
    ok: bool
    data: Payload | None = None
    error: str | None = None


def run(u, name, params):
    try:
        data = execute(u, name, **params)
        if name == "orders":
            for row in data["orders"]:
                row["restaurants"] = sorted(
                    {restaurants[d["restaurant_id"]]["name"] for d in row["items"]}
                )
        return responses[name](ok=True, data=data)
    except ValueError as e:
        return responses[name](ok=False, error=str(e))


schemas = {}
responses = {}


def tool(fn):
    name = fn.__name__
    fields = {
        k: (v.annotation, ... if v.default is inspect.Parameter.empty else v.default)
        for k, v in inspect.signature(fn).parameters.items()
        if k != "ctx"
    }
    schemas[name] = create_model(
        name + "Args", __config__=ConfigDict(extra="forbid"), **fields
    )
    responses[name] = inspect.signature(fn).return_annotation
    sdk.tool()(fn)
    return fn


from typing import Annotated

Qty = Annotated[int, Field(ge=1, le=100)]
Diet = Literal["veg", "jain", "nonveg", "eggetarian"]


def invoke(name, params):
    ctx = params.pop("ctx")
    return run(ctx.request_context.request.state.uid, name, params)


@tool
def search_restaurants(
    ctx: Context,
    query: str = "",
    cuisine: str = "",
    diet: Diet | None = None,
    allergens: list[str] | None = None,
    max_price: int = 1000000,
    max_eta: int = 9999,
    min_spice: int = 1,
    max_spice: int = 5,
    min_rating: float = 0,
    min_restaurant_rating: float = 0,
    offset: Annotated[int, Field(ge=0)] = 0,
) -> Result[MenuData]:
    """Find open restaurants via ranked dishes in profile city. Prices INR, ETA minutes, spice 1–5. min_rating filters dishes, min_restaurant_rating filters venues. Page by 30."""
    return invoke("search_restaurants", locals())


@tool
def get_menu(ctx: Context, restaurant_id: str) -> Result[MenuData]:
    """List eligible dishes by restaurant ID."""
    return invoke("get_menu", locals())


@tool
def add_to_cart(
    ctx: Context,
    dish_id: str,
    quantity: Qty = 1,
    request_id: Annotated[str, Field(min_length=8, max_length=80)] | None = None,
    expected_version: int | None = None,
) -> Result[CartData]:
    """Increment dish quantity. Reuse request_id for retries within the last 64 keyed adds."""
    return invoke("add_to_cart", locals())


@tool
def update_cart(
    ctx: Context,
    dish_id: str,
    quantity: Annotated[int, Field(ge=0, le=100)],
    replace_id: str | None = None,
    replace_one: bool = False,
    expected_version: int | None = None,
) -> Result[CartData]:
    """Set absolute quantity, zero removes. Optional replace_id swaps a whole line or one unit with replace_one=true."""
    return invoke("update_cart", locals())


@tool
def view_cart(ctx: Context) -> Result[CartData]:
    """Read current items and total INR."""
    return invoke("view_cart", locals())


@tool
def preview_order(ctx: Context) -> Result[PreviewData]:
    """Create a five minute preview. Show user and wait for explicit approval."""
    return invoke("preview_order", locals())


@tool
def confirm_high_value(ctx: Context, confirmation_id: str) -> Result[PreviewData]:
    """After first approval of level 2, rotate ID and request second human approval."""
    return invoke("confirm_high_value", locals())


@tool
def place_order(ctx: Context, confirmation_id: str) -> Result[OrderData]:
    """Consume current level 1 confirmation after explicit user approval."""
    return invoke("place_order", locals())


@tool
def track_order(ctx: Context, order_id: str | None = None) -> Result[OrderData]:
    """Track own order, latest by default."""
    return invoke("track_order", locals())


@tool
def cancel_order(ctx: Context, order_id: str | None = None) -> Result[OrderData]:
    """Cancel own placed or accepted order, latest by default."""
    return invoke("cancel_order", locals())


@tool
def orders(ctx: Context) -> Result[OrderList]:
    """List recent orders newest first."""
    return invoke("orders", locals())


@app.post("/api/tools/{name}")
def commerce(req: Request, name: str, args: dict):
    if name not in schemas:
        raise HTTPException(404)
    try:
        params = schemas[name].model_validate(args).model_dump()
    except ValueError:
        raise HTTPException(422, "Invalid tool arguments")
    return run(req.state.uid, name, params)


from agent import Turn, converse


@app.post("/api/chat")
async def chat(req: Request, data: Turn):
    return await converse(
        app, req.state.uid, req.headers["authorization"], data.text, review=data.review
    )


from stream import stream, order_events


@app.get("/api/order-events")
async def order_updates(req: Request):
    return order_events(req.state.uid, req.state.expires)


@app.post("/api/stream")
async def streaming(req: Request, data: Turn):
    return stream(
        app, req.state.uid, req.headers["authorization"], data.text, review=data.review
    )


@app.get("/evaluation")
def report():
    return FileResponse("dashboard.html")


@app.get("/evaluation.json")
def report_data():
    return FileResponse("results.json")


@app.get("/live-results")
def live_results():
    return FileResponse("live.json")


@app.get("/safety-results")
def safety_results():
    return FileResponse("public_safety.json")


from groups import GroupAction, group


@app.post("/api/group")
def shared(req: Request, data: GroupAction):
    return group(req.state.uid, data)


@app.get("/diagnostic-results")
def diagnostic_results():
    return FileResponse("diagnostic.json")


@app.get("/daytime-results")
def daytime_results():
    if Path("daytime.json").is_file():
        return FileResponse("daytime.json")
    return {"summary": None}


from fastapi.staticfiles import StaticFiles

app.mount("/ui", StaticFiles(directory="ui"), name="ui")

app.mount("/", transport)
