# Twiggy Genie
**Tell Genie what you crave. It handles the rest.**

[Open the app](https://twiggy-genie-one-gilt.vercel.app/) · [Evaluation dashboard](https://twiggy-genie-one-gilt.vercel.app/evaluation) · [API schemas](https://twiggy-genie-one-gilt.vercel.app/docs) · [Architecture](ARCHITECTURE.md) · [Walkthrough](docs/WALKTHROUGH.md)

Bala Praharsha Mannepalli · India AI Open Round 2 · AI Engineer Build

[Public MCP simulation](challenge.json) · 15/15 custom cases passed against the deployed endpoint. These are developer-defined probes and separate from the organizers’ hidden tasks.

The demo uses the official v1 catalogue and simulated orders. Create an account with a test email, a unique password of 10+ characters, a fictional address and one of the six cities. No shared password or payment required. Try “Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian.” Check the cart and explicitly confirm. Restaurants respect IST opening hours. Between 02:00 and 10:00 none are scheduled open. The live controller runs local parsing rules with the optional model disabled.

![Browser run showing a real catalogue preview](demo.png)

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

Examples depend on profile and opening hours. Search supports cuisine, diet, allergens, min_spice, max_spice, min_rating and offset. Each page contains up to 30 ranked dishes. Results have ok, data and error. Protocol errors can also set isError. REST accepts the same bodies at POST /api/tools/{name}. The chat uses an actual SDK session. REST is used for direct UI controls. No fees. Budget includes all quantities in whole INR. A level 2 preview above ₹2,000 needs two approvals. After the first use confirm_high_value and show the new snapshot. Only then ask for the second and call place_order. Expiry is five minutes. Mutations invalidate previews. Cancel before preparation at 120 seconds.

## Verification
```sh
python -m pytest -q
python evaluate.py
python local_probe.py
python browser_check.py
python scan_history.py
```

Browser checks need Chrome. For PostgreSQL set TEST_DB to a fresh disposable database or run postgres_check.py with Windows PostgreSQL 14. Set BASE_URL to the deployment origin for probe.py, challenge.py or browser_check.py. These create simulated orders. Only run on an authorized instance. Evaluate.py is local and disables model calls.

|Area|Verified scope|
|---|---|
|Identity and commerce|Local tests on SQLite and PostgreSQL, deployed signup and evaluator access|
|MCP|11 SDK tools, deployed checkout and cancellation, replay and isolation checks|
|Controller|Rules, quantity edits, single-item usual, approval, SSE tool events. Model remains disabled|
|Interface|Chrome smoke test, tracking refresh every ten seconds. Browser voice input and limited Hinglish recognition need wider testing|
|Evaluation|[34/40 first-turn proxy checks](EVALUATION.md), 13 distinct texts, five verified follow-up checkouts. [CSV](results.csv) and [JSON](results.json)|
|Remaining|No real payments, group ordering, speech output, guaranteed uptime or full language coverage|

## Deploy
Link a Vercel FastAPI project, attach free Neon PostgreSQL, set a generated random JWT_SECRET of at least 32 characters as sensitive and run ./deploy.ps1 from PowerShell after seeding locally. It stages the runtime, two catalogue JSON files and evaluation results. Keep release/ dedicated to deployment. Confirm /health and /ready before running the remote tests. Check free quotas, database storage, idle wake time and logs throughout judging. No paid capacity was purchased. Availability through January 31 is unverified.

Optional LLM_KEY and LLM_MODEL enable an OpenAI-compatible structured hint adapter. LLM_URL defaults to Groq. The provider receives the current request. Test model availability, privacy and cost before enabling it. Missing or failed inference falls back to rules. A new model requires fresh evaluation.

Codex assisted with code, testing and documentation. Read [AI usage](AI_USAGE.md), [security boundaries](SECURITY.md), [traceability](PLAN.md) and the [audit](docs/AUDIT.md).
