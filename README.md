# Twiggy Genie
**Tell Genie what you crave. It handles the rest.**

[Open the app](https://twiggy-genie-one-gilt.vercel.app/) · [Evaluation dashboard](https://twiggy-genie-one-gilt.vercel.app/evaluation) · [API schemas](https://twiggy-genie-one-gilt.vercel.app/docs) · [Architecture](ARCHITECTURE.md) · [Walkthrough](docs/WALKTHROUGH.md)

Bala Praharsha Mannepalli · India AI Open Round 2 · AI Engineer Build

[Public MCP simulation](challenge.json) · 15/15 custom cases passed against the deployed endpoint. These are developer-defined probes and separate from the organizers’ hidden tasks.

The demo uses the official v1 catalogue and simulated orders. Create an account with a test email, a unique password of 10+ characters, a fictional address and one of the six cities. No shared password or payment required. Try “Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian.” Check the cart and explicitly confirm. Restaurants respect IST opening hours. Between 02:00 and 10:00 none are scheduled open. Production uses Groq openai/gpt-oss-120b to select typed tools and a constrained controller to execute them over HTTPS MCP. If model output is unavailable the local fallback is labeled. The GitHub repository is private by owner request.

![Browser run showing a real catalogue preview](demo.png)

## Current release · 24 December

Read the [audit](AUDIT.md), [evaluation report](EVALUATION_REPORT.md), [judge quick start](docs/SUBMISSION.md), [MCP client guide](docs/MCP_CLIENT_GUIDE.md) and [technical lab](docs/TECHNICAL_MASTERY.md). The working service uses FastAPI, a bounded Groq planner, authenticated MCP and transactional PostgreSQL. Browser controls also call the same commerce logic directly. Exact actions can skip inference. Profile constraints are enforced again at checkout.

|Evidence|Result|
|---|---|
|Released sample requests|28/40 production, 34/40 simulated noon. Separate genuine daylight cohort pending|
|Live Hinglish|17/20 turn checks, including three mismatches due to a test expecting an over-budget quantity|
|Additional conversations|30/30 local, 151 turns|
|Local suites|124 tests passed on each of SQLite and PostgreSQL 14|
|Public assertions|58 commerce, 22 discovery, 33 group checks|
|Known limitations|Service windows, incomplete natural-language coverage, unverified physical voice hardware and finite free capacity|

[Desktop view](docs/desktop.png) · [Mobile view](docs/mobile.png). For local signup, use a fictional address and new credentials. For real MCP clients connect to https://twiggy-genie-one-gilt.vercel.app/mcp with a fresh test token. Use the optional Disable memory command to turn off usual-order recall.

## Phase 2 results
[Live report](live.json) · [CSV](live.csv) · [First pass](docs/first-pass.json) · [Six baseline failures](docs/failure-analysis.json) · [Public checks](public_safety.json)

28 of 40 official cases met programmatic checks with model responses. Six clarification cases used no commerce calls. The remaining 34 used remote MCP. Five simulated orders were placed with explicit follow-up approval, compared with persisted items and cancelled. Three initial fallback requests were repeated separately. The [six-turn dialogue](dialogue.json) passed in Mumbai. The 58 public MCP assertions and 72 local tests are custom checks. None are organizer hidden tests.

The production evaluation spans two versions of the tool schemas and two availability windows. The score is not comparable to a single-clock benchmark. See [methodology and operational risks](docs/PHASE2.md).

## Setup
Python 3.11 or 3.12. Run from the repository root in a virtual environment.

```sh
python -m pip install -r requirements.txt
python seed.py
python -m uvicorn app:app --port 8000
```

Open http://127.0.0.1:8000. The seed script downloads and verifies the official archive. It creates tables and imports the catalogue when empty. SQLite uses twiggy.db locally. PostgreSQL users should export DATABASE_URL before seeding. Use a fresh database. Schema changes currently require manual migration. See [.env.example](.env.example) for process variables. Local development generates a private .key file. Production needs JWT_SECRET, DATABASE_URL and the automatic Vercel production hostname or PUBLIC_HOST. Never commit credentials.

## Evaluator
```sh
curl -X POST https://twiggy-genie-one-gilt.vercel.app/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

Each response has one token field. Use its value as a bearer token in an MCP client. Choose Streamable HTTP at https://twiggy-genie-one-gilt.vercel.app/mcp and set Authorization to Bearer followed by a space and the token. Initialize and call tools/list. [probe.py](probe.py) demonstrates the entire flow with the official Python SDK. Profiles support veg, jain, eggetarian and nonveg. Location comes from the profile. An omitted budget defaults to ₹500.

|Tool|Example input|Successful data|
|---|---|---|
|search_restaurants|{"query":"paneer","max_price":300,"max_eta":30}|matches with restaurant and dish IDs, count|
|get_menu|{"restaurant_id":"R001"}|eligible matches|
|add_to_cart|{"dish_id":"D0001","quantity":1}|updated items and total|
|view_cart|{}|items, total, budget, version|
|update_cart|{"dish_id":"D0001","quantity":0}|updated cart, zero removes, replace_id swaps|
|preview_order|{}|cart, confirmation_id, expires, level|
|confirm_high_value|{"confirmation_id":"preview ID"}|rotated ID after first approval|
|place_order|{"confirmation_id":"latest approved ID"}|order_id, status, cart|
|track_order|{}|latest status or supply order_id|
|cancel_order|{}|latest cancellation or supply order_id|
|orders|{}|up to 50 recent orders|

Examples depend on profile and opening hours. Search supports cuisine, diet, allergens, min_spice, max_spice, min_rating and offset. Each page contains up to 30 ranked dishes. Results have ok, data and error. Protocol errors can also set isError. REST accepts the same bodies at POST /api/tools/{name}. The chat uses an actual SDK session. add_to_cart accepts an optional request_id for the last 64 keyed requests. update_cart accepts expected_version and replace_one for a one-unit substitution. REST is used for direct UI controls. No fees. Budget includes all quantities in whole INR. A level 2 preview above ₹2,000 needs two approvals. After the first use confirm_high_value and show the new snapshot. Only then ask for the second and call place_order. Expiry is five minutes. Mutations invalidate previews. Cancel before preparation at 120 seconds.

## Verification
```sh
python -m pytest -q
python evaluate.py
python local_probe.py
python browser_check.py
python scan_history.py
```

Browser checks need Chrome. Run python public_safety.py for the separate MCP checks and python dialogue_check.py for the six-turn conversation. Run python live_eval.py only with an approved free quota. It writes live.json incrementally. Use resume for missing cases or recover for a single new attempt on previous fallback cases. Inspect provider status and account limits first. Do not run recover when quota is exhausted. The dashboard serves the last deployed artifacts, not live traffic. For PostgreSQL set TEST_DB to a fresh disposable database or run postgres_check.py with Windows PostgreSQL 14. Set BASE_URL to the deployment origin for probe.py, challenge.py or browser_check.py. These create simulated orders. Only run on an authorized instance. Evaluate.py is local and disables model calls.

|Area|Verified scope|
|---|---|
|Identity and commerce|Local tests on SQLite and PostgreSQL, deployed signup and evaluator access|
|MCP|11 SDK tools, deployed checkout and cancellation, replay and isolation checks|
|Controller|Groq planning, ordinal references, atomic one-unit replacements, single-item usual, explicit approvals and SSE events|
|Interface|Chrome smoke test, tracking refresh every ten seconds. Browser voice input and limited Hinglish recognition need wider testing|
|Evaluation|[34/40 first-turn proxy checks](EVALUATION.md), 13 distinct texts, five verified follow-up checkouts. [CSV](results.csv) and [JSON](results.json)|
|Remaining|No real payments, guaranteed uptime or full language coverage|

## Judge quick start

Open a fresh browser session, create a profile and set restrictions. Use a suggested request, inspect the actual tool trace and compare two dishes. Add one, change the quantity and review the new total. Confirm explicitly, follow the status in chat and cancel while permitted. For group checkout use two sessions in the same city. Host creates a link, guest joins and shares a reviewed cart, then host reviews and approves. Microphone and read-aloud controls depend on browser support. Text remains usable.

See [Phase 3 evidence](docs/PHASE3.md) and the [dashboard](https://twiggy-genie-one-gilt.vercel.app/evaluation). The original deployed result is 28/40. Only run daytime.py during actual service hours with authorized free capacity. Keep live.json intact.

## Deploy
Link a Vercel FastAPI project, attach free Neon PostgreSQL, set a generated random JWT_SECRET of at least 32 characters as sensitive and run ./deploy.ps1 from PowerShell after seeding locally. It stages the runtime, two catalogue JSON files and evaluation results. Keep release/ dedicated to deployment. Confirm /health and /ready before running the remote tests. Check free quotas, database storage, idle wake time and logs throughout judging. No paid capacity was purchased. Availability through January 31 is unverified.

LLM_KEY and LLM_MODEL configure the native function-calling planner. LLM_URL defaults to Groq. The provider receives the current request plus compact cart, diet, budget and recommendation context. Test model availability, privacy and cost before enabling it. Missing or failed inference falls back to rules. A new model requires fresh evaluation.

Codex assisted with code, testing and documentation. Read [AI usage](AI_USAGE.md), [security boundaries](SECURITY.md), [traceability](PLAN.md) and the [audit](AUDIT.md).
