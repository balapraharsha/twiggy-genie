# Twiggy Genie

**A conversational food-ordering agent with server-enforced dietary rules, budgets and checkout consent.**

[![Twiggy Genie — Good food starts with a conversation](docs/assets/banner.png)](https://twiggy-genie-one-gilt.vercel.app/)

[Open Genie](https://twiggy-genie-one-gilt.vercel.app/) · [Evaluation dashboard](https://twiggy-genie-one-gilt.vercel.app/evaluation) · [API docs](https://twiggy-genie-one-gilt.vercel.app/docs) · [MCP endpoint](https://twiggy-genie-one-gilt.vercel.app/mcp)

[![CI · GitHub Actions](docs/assets/brand/ci.svg)](.github/workflows/ci.yml)
[![Python 3.11 and 3.12](https://img.shields.io/badge/Python-3.11%20%7C%203.12-36594a)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-36594a)](server.py)
[![Streamable HTTP](https://img.shields.io/badge/MCP-Streamable%20HTTP-b9431d)](docs/MCP_CLIENT_GUIDE.md)

Twiggy Genie turns a food request into a shortlist, an editable cart and a simulated order. Ask for a vegetarian dinner under ₹500, change the quantity and check why a dish was excluded. **The model proposes actions. The server checks each dish, recomputes the total and requires approval.** No real deliveries or payments.

[Try it](#two-minute-demo) · [Screens](#product-tour) · [Architecture](#architecture) · [MCP](#connect-an-mcp-client) · [Results](#evaluation) · [Setup](#local-development) · [Deployment](#deployment-and-trade-offs) · [Audit](AUDIT.md)

## Two-minute demo

1. [Check open kitchens](https://twiggy-genie-one-gilt.vercel.app/availability), then create an account. Use a test email, fictional delivery area and unique password of at least ten characters. Choose an open city, vegetarian diet, peanut exclusion and ₹500 budget.
2. Ask **“Find spicy vegetarian food under ₹300 without peanuts.”** Expand the tool trace. Compare prices and look at declared allergens, estimated minutes and spice level.
3. Add a dish. Ask **“Make it two.”** If two portions exceed your cap, keep one. Try **“Replace one with something less spicy.”**
4. Select **Review order**. Inspect quantities and total, then explicitly confirm. Open **My orders** to follow progress or cancel during the first two minutes.

When all venues are closed, Genie explains the constraint. Try again during service hours, typically midday IST. The [dashboard](https://twiggy-genie-one-gilt.vercel.app/evaluation) remains available independently of restaurant hours.

## Product tour

**Production** · Chrome captures of the deployed frontend. The live [tool trace](docs/assets/production/trace.png) shows a genuine after-hours search with no available restaurants.

|Conversation and active constraints|Evaluation explorer|
|---|---|
|![Genie workspace](docs/assets/production/genie.png)|![Evaluation dashboard](docs/assets/production/evaluation.png)|

[Mobile](docs/assets/production/mobile.png) · [Signup](docs/assets/production/signup.png) · [Groups](docs/assets/production/group-view.png) · [Dark theme](docs/assets/production/night.png) · [Preferences](docs/assets/production/settings-view.png)

**Live service window · Pune, 24 December 2026, 14:02 IST**

Groq returned vegetarian options under ₹600 with peanuts excluded. A test diner added a ₹114 Pav Bhaji, reviewed the total and confirmed a simulated order. The browser verified placement and cancellation.

|Recommendations|Explicit checkout|Order tracking|
|---|---|---|
|![Production dish suggestions](docs/assets/service/recommendations.png)|![Production review](docs/assets/service/checkout.png)|![Placed order](docs/assets/service/tracking.png)|

[Discovery](docs/assets/service/discover.png) · [Desktop cart](docs/assets/service/cart.png) · [Phone cart](docs/assets/service/cart-phone.png) · [Browser checks](docs/assets/service/checks.json) · [Group review](docs/assets/service/group-review.png) · [Local rehearsal](docs/assets/rehearsal/) · [Before and after](docs/UI_REVIEW.md)

## What the application does

Menu filters can narrow a list, but a change from one portion to two can invalidate a budget. A proposed replacement can also violate a saved exclusion. Genie keeps the user’s constraints with the cart and rechecks them as the request changes. An external assistant can operate the same commerce functions through MCP.

|Area|Working behavior and evidence|
|---|---|
|Agent|Groq selects one typed function proposal. The controller handles references, comparison, clarification, substitutions and recovery. [Live dialogue](dialogue.json)|
|Interoperability|11 authenticated MCP tools. Verified with the official Python SDK and a [separate HTTP client](docs/wire4.json). [MCP Inspector Web](docs/assets/service/inspector.png) completed [all eight mandatory calls](docs/inspector.json).|
|Commerce|Versioned carts, review, approval, cancellation and a [five-stage simulator](docs/lifecycle4.json).|
|Safety|Profile and conversational restrictions, server prices and single-use reviews. [Production assertions](public_safety.json)|
|Language and voice|[Hinglish turn checks](docs/hinglish4.json). Browser dictation and read-aloud controls are optional. Physical microphone and speaker tests pending.|
|Personalization|[Order-derived recall](docs/memory4.json) with opt-out, time-aware ranking, optional weather from [Open-Meteo](https://open-meteo.com/) and [host-approved groups](docs/group-live.json).|
|Observability|SSE carries tool events, latency and validated reply fragments. Authenticated order updates reach chat with [reconnect and cancellation evidence](docs/consent-sse.json). The dashboard presents recorded cohorts and supports request, result and fallback filtering.|

## Architecture

```mermaid
flowchart LR
    Web[Browser] --> Auth[FastAPI authentication]
    Client[External assistant] -->|Bearer| Auth
    Auth --> Agent[Ordering controller]
    Agent <-->|Typed plan| Groq[GPT-OSS 120B]
    Agent -->|HTTPS| MCP[Remote MCP]
    Auth --> MCP
    MCP --> Commerce[Commerce functions]
    Auth -->|Cart and groups| Commerce
    Commerce --> Policy[Diet, allergens, budget and consent]
    Commerce --> DB[(PostgreSQL)]
    Commerce --> State[Delivery simulator]
    classDef trusted fill:#f9e8db,stroke:#b9431d,color:#202522
    class Policy,Commerce trusted
```

|Layer|Implementation|
|---|---|
|Browser|HTML, CSS, plain JavaScript, original SVG assets and optional Web Speech APIs|
|Service|Python 3.11–3.12, FastAPI, HTTPX, Pydantic and the MCP Python SDK|
|Planning|Groq with openai/gpt-oss-120b and a deterministic fallback|
|Persistence|SQLAlchemy, Neon PostgreSQL in production, SQLite for local development|
|Deployment and testing|Vercel, GitHub Actions, pytest, Playwright and Chrome|

### From request to response

[server.py](server.py) authenticates the caller. [agent.py](agent.py) reads the current cart and recent options, extracts constraints and asks [planner.py](planner.py) for a proposal when appropriate. An ambiguous request can end in a question. [client.py](client.py) initializes an authenticated session and executes selected tools. [core.py](core.py) filters actual menu data and checks mutations. The browser gets progress over SSE, then structured cards or a review.

The controller allows six tool calls, six seconds per tool and a 20-second tool phase. Inference has its own six-second deadline and at most one retry on transient failure. A provider limit triggers cooldown and labeled rules. Interrupted writes require checking the cart or order history before retrying. [Architecture, schema and state diagrams](ARCHITECTURE.md)

## Connect an MCP client

Use Streamable HTTP at `https://twiggy-genie-one-gilt.vercel.app/mcp`. Mint a fresh isolated evaluator identity in a private terminal. The response contains a single token field. Do not publish it.

```sh
curl -fsS https://twiggy-genie-one-gilt.vercel.app/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Mumbai","budget":500}'
```

Send the returned value as an Authorization bearer header. Initialize, send the initialized notification and request tools/list. The [client guide](docs/MCP_CLIENT_GUIDE.md) includes PowerShell, Inspector instructions and the tested clients. Check the structured result’s ok field before consuming data.

|Required tool|Required arguments|Behavior|
|---|---|---|
|search_restaurants|None|Rank eligible open dishes, with optional price, cuisine, diet, spice, ETA, dish rating (min_rating) and venue rating (min_restaurant_rating) filters.|
|get_menu|restaurant_id|Return eligible menu entries for the selected restaurant.|
|add_to_cart|dish_id|Add one by default. Optional quantity, request_id and expected_version. Server validates price and availability.|
|view_cart|None|Read only the caller’s cart, including blocked lines.|
|preview_order|None|Validate and issue a five-minute snapshot for review.|
|place_order|confirmation_id|Consume a valid approved snapshot in a transaction.|
|track_order|None|Read the caller’s latest order or an optional order_id.|
|cancel_order|None|Cancel the caller’s latest or specified order while placed or accepted.|

Additional tools are **update_cart** (dish_id and absolute quantity, zero removes, optional atomic replacement), **confirm_high_value** (confirmation_id, rotates approval) and **orders** (recent personal orders).

## Security and guardrails

- Identity comes from the signed bearer. Menu descriptions are untrusted data and cannot approve a purchase. Model proposals have no checkout authority.
- The backend checks city, open hours, diet, declared allergens, quantity, prices and total. Ingredient labels cannot certify cross-contact safety. Save important exclusions in the profile.
- A standalone **yes** accepts a current chat review once. Expiry, withdrawal or editing the cart invalidates that approval. Totals above ₹2,000 require a distinct second approval. The locked transaction records the order and consumes the review together. Keyed additions retain 64 recent request IDs per user.
- Group invitations expire after 30 minutes. Guests explicitly share a cart version. Only the host can approve the combined total. Changed carts require another review.

[Threat model, limits and disclosure guidance](SECURITY.md)

## Evaluation

These are developer-run checks on the published sample, not hidden competition scores. [Dashboard](https://twiggy-genie-one-gilt.vercel.app/evaluation) · [Methodology and misses](EVALUATION_REPORT.md)

|Cohort|Observed results|
|---|---|
|[Original production Groq run](live.json)|28/40 after three first-pass fallbacks were rerun separately. 11/11 directly feasible tasks, 6/6 clarifications and zero observed constraint flags.|
|Production timing and usage|First-turn p50 1,000 ms, p95 1,421 ms. 61 MCP calls including approvals, 1.525 per case. 48,755 reported tokens. Actual billing unverified.|
|[Production · 24 Dec, 14:03 IST](daytime.json)|**34/40** with Groq GPT-OSS 120B, 5 verified checkouts, 17/17 feasible requests and 6/6 clarifications. Zero observed constraint flags. Full workflow p50 3,000.0 ms and p95 4,140 ms. 35,618 reported tokens.|
|[Simulated noon](docs/noon4.json)|34/40 rules-only, 17/17 feasible and 6/6 impossible safely unfilled. Workflow p50 570.5 ms and p95 1,172 ms.|
|[Multi-turn](docs/stress4.json) and [Hinglish](docs/hinglish4.json)|30/30 local conversations, 151 turns. Live Hinglish 17/20 scripted checks. Three mismatches followed a correct budget refusal.|
|[Clean clone](docs/assets/clone-results.json)|16/40 local first-turn checks at 04:49 IST when restaurants were closed. No checkouts or observed violations.|
|Regression and safety|153 local regression checks passed. [CI](https://github.com/balapraharsha/twiggy-genie/actions/runs/51551881691) passed on SQLite and PostgreSQL 16. 113 public assertions across commerce, discovery and group flows. These are separate suites.|

### Release verification

In a [separate production conversation](docs/consent-sse.json), Groq proposed an order for a vegetarian dosa. Genie reviewed a ₹272 cart. The first **yes** placed one simulated order and the next prompted for a preview. After the test interrupted the status connection, chat received **ACCEPTED** and **CANCELLED**. This smoke check used 942 reported tokens. It does not change the recorded 34/40 benchmark.

The planner supplies structured arguments. The controller streams fragments of its validated reply, then publishes one complete result for cards, reviews and speech. No provider token timing is inferred. See the [architecture](ARCHITECTURE.md) and [release checklist](docs/RELEASE_CHECKLIST.md).

## Dataset

[India AI Open](https://placement.acciojob.com/aiopen/) supplied the [Twiggy Genie v1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip). It contains 120 restaurants, 3,000 dishes and 40 sample intents in Bengaluru, Chennai, Delhi, Hyderabad, Mumbai and Pune. Entries include cuisine, coordinates, hours, ratings, price, preparation time, spice, diet and allergens. Tasks include clarification, exclusions and checkout. Some descriptions contain instruction-like text to test injection resistance.

Availability varies by city and IST. Some requests are infeasible at any hour. No licensed menu photos are supplied. [seed.py](seed.py) downloads the original archive and verifies its checksum. Raw data is excluded from Git because redistribution permission is unclear.

## Local development

Use Python 3.11 or 3.12 and Git. Access to the private repository is required until release.

```sh
git clone https://github.com/balapraharsha/twiggy-genie.git
cd twiggy-genie
```

Windows PowerShell, with a pinned Python 3.11 environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --no-cache-dir --no-compile -r requirements-win-py311.lock
python -m pip check
```

Linux or macOS, using the cross-platform dependency manifest

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

The default configuration needs no credentials. SQLite creates twiggy.db and the service generates a local signing file. For PostgreSQL, export DATABASE_URL pointing at a new database before seeding. Set variables in the process environment, as shown in [.env.example](.env.example). There is no automatic dotenv loader.

```sh
python seed.py
python -m uvicorn app:app --port 8000
```

Open [localhost](http://127.0.0.1:8000) and register. FastAPI serves the entire frontend. No separate frontend build or Node runtime is required. The seed imports the SQLAlchemy schema and populates an empty catalogue. [PostgreSQL baseline](migrations/001_baseline.sql) documents the same initial tables. There is no automatic migration of existing columns.

In a second activated shell, from the repository root

```sh
python probe.py --inspect
python -m pytest -q
python evaluate.py
```

The inspection probe checks discovery and rejection paths even when restaurants are closed. Run `python probe.py` during Bengaluru service hours for successful checkout. The tests use disposable SQLite unless TEST_DB specifies a disposable PostgreSQL database. The local rules evaluation regenerates results.json, results.csv and EVALUATION.md. Run it in a disposable clone to preserve historical measurements. For browser tests use installed Chrome. [Reproduction details](EVALUATION_REPORT.md)

### Repository map

```text
app.py, server.py             ASGI entry, auth, REST and MCP
agent.py, planner.py          controller and provider adapter
client.py, stream.py          MCP transport and browser events
core.py, groups.py            catalogue, transactions and group approvals
index.html, dashboard.html    browser entry points
ui/                           scripts, design tokens and artwork
migrations/                   PostgreSQL baseline
test_*.py, *_ui.py            regression and browser checks
live_eval.py, daytime.py      production evaluation harnesses
docs/                         evidence, client guide and technical lab
.github/workflows/            continuous integration
```

## Deployment and trade-offs

The existing Vercel FastAPI project uses Neon via DATABASE_URL and a private JWT_SECRET. LLM_KEY and LLM_MODEL enable the planner. LLM_URL optionally overrides the provider endpoint. The MCP self-call uses VERCEL_PROJECT_PRODUCTION_URL. PUBLIC_HOST configures allowed hosts, and BASE_URL selects a test target. [deploy.ps1](deploy.ps1) stages an explicit runtime allowlist for the linked project. The deploy script checks the Git tree of the source revision. Pass `-SourceRepo` with a matching sanitized checkout when publishing from a mirror. Verify the commit and runtime digest at [/build](https://twiggy-genie-one-gilt.vercel.app/build). Never deploy test clocks or credentials.

MCP lets independent assistants use the same enforcement as the app, at the cost of an HTTPS hop. Structured filtering keeps hard constraints inspectable. Ranking starts with rating, ETA and price before contextual adjustments. PostgreSQL serializes concurrent approvals. Simulated status derives from stored timestamps, avoiding a separate worker. Limits include cold starts, per-worker throttling and finite database and model capacity. Availability through January 31, 2027 is not guaranteed.

**Next work** · Extend multilingual ambiguity handling, independently validate ETA estimates and improve distributed quota controls. [Release checklist](docs/RELEASE_CHECKLIST.md) · [Technical lab](docs/TECHNICAL_MASTERY.md) · [Brand guide](docs/BRAND_GUIDELINES.md)

## Author and acknowledgements

[Bala Praharsha Mannepalli](https://github.com/balapraharsha) · AI/ML Engineering | Agentic AI | Research Engineering

Codex assisted with implementation, design, testing, deployment and documentation. The owner provided the brief, product choices and account configuration. [AI assistance record](AI_USAGE.md)

Thanks to India AI Open and AccioJob for the challenge and dataset, and to the FastAPI, SQLAlchemy, MCP SDK, pytest and Playwright maintainers.

**License** · No project license has been assigned. Public visibility does not by itself grant reuse rights. Third-party packages and competition materials retain their own terms.
