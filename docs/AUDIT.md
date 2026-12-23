# Readiness review · 23 December 2026

Self-assessment using three review perspectives and the weights in the supplied brief. No independent judges or hidden tasks were involved. Points are conservative estimates for demonstrated parts only.

|Perspective and category|Status|Location and evidence|Risk|Estimate|
|---|---|---|---|---|
|Security · identity and data|PARTIAL|server.py, core.py, test_auth, live fresh profiles|JSON cart, no versioned migrations or shared limiter|8/10|
|Product · commerce|PARTIAL|core.execute, probe.py and production cancellation|Centroid fallback and fixed lifecycle|12/15|
|AI · MCP|PASS|server.py, client.py, live probe and 15 challenge cases|Inspector unverified, generic data objects|17/20|
|AI · agent|PARTIAL|agent.py, test_chat_consent, production chat|Rules only on deployment. Live LLM and rich references unverified|8/20|
|Security · guardrails|PARTIAL|test_app.py, challenge.json, public replay and high value checks|Natural language negation and unlisted allergens need review|12/15|
|AI · evaluation|PARTIAL|evaluate.py, results.json, EVALUATION.md|First-turn proxies share policy code. No model run or complete semantic judge|6/10|
|Product · engineering|PARTIAL|deploy.ps1, CI definition, Chrome, SDK, restart and docs|Quota and long-term availability unverified|7/10|

Estimated base total 70/100. No bonus points assumed. The live walkthrough has not been practiced or scored. Results are sensitive to open hours.

## Submission gates
|Gate|Status|Evidence or work left|
|---|---|---|
|Eight remote tools|PASS|probe.py over production HTTPS|
|Evaluator token|PASS|fresh exact token responses in probe.py|
|Diet and allergen traps|PARTIAL|15 custom cases, incomplete language coverage|
|Cross-tenant and replay|PASS|remote probe and local concurrency checks|
|Multi-turn|PARTIAL|quantity and confirmation tested, ambiguous swaps remain|
|All 40 sample intents|PASS|all evaluated, six unmet proxy checks|
|Real MCP client|PASS|official Python SDK|
|Fresh browser|PASS|Chrome signup, review, order and cancellation|
|Availability through Jan 31|UNVERIFIED|Monitor Vercel and Neon usage. No uptime promise|
|Public repo and history|PASS|December 23 history published at https://github.com/balapraharsha/twiggy-genie with noreply metadata|
|README and architecture|PASS|README.md and ARCHITECTURE.md|
|Secrets|PARTIAL|Pattern scan and file review, no exhaustive guarantee|
|AI disclosure|PASS|AI_USAGE.md|
|Personal walkthrough|UNVERIFIED|Rehearse docs/WALKTHROUGH.md independently|
|Short description|PASS|Draft below|

## Priorities
1. Validate model planning and end-to-end accuracy if the developer later enables inference.
2. Add independent evaluation oracles, time-frozen fixtures for the official cases and more ambiguous edit tests.
3. Check production quota, cold starts and browser behavior each day during judging.

## Submission description
Twiggy Genie turns food requests into filtered menus, carts and simulated orders. FastAPI and PostgreSQL enforce diet, allergens, budget and single-use confirmations. The web controller calls the same Streamable HTTP MCP tools as external clients. Live inference is disabled. Next I would validate structured model planning, expand multi-turn tests and improve delivery estimates.
