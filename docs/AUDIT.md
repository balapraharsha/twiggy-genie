# Historical readiness review · 23 December 2026

For the current portfolio review, see the [release checklist](RELEASE_CHECKLIST.md) and [design evidence](UI_REVIEW.md).

Self-assessment using three review perspectives and the weights in the supplied brief. No independent judges or hidden tasks were involved. Points are conservative estimates for demonstrated parts only.

|Perspective and category|Status|Location and evidence|Risk|Estimate|
|---|---|---|---|---|
|Security · identity and data|PARTIAL|server.py, core.py, test_auth, live fresh profiles|JSON cart, no versioned migrations or shared limiter|8/10|
|Product · commerce|PARTIAL|core.execute, probe.py and production cancellation|Centroid fallback and fixed lifecycle|13/15|
|AI · MCP|PASS|server.py, client.py, live probe and 58 public assertions|Inspector unverified, generic data objects|18/20|
|AI · agent|PARTIAL|agent.py, test_chat_consent, production chat|Groq, live.json and dialogue.json. One verified six-turn conversation. Ambiguity coverage limited|16/20|
|Security · guardrails|PARTIAL|test_app.py, test_phase2.py, public_safety.json, concurrent checkout and thresholds|Natural language negation and unlisted allergens need review|13/15|
|AI · evaluation|PARTIAL|live_eval.py, live.json, docs/first-pass.json, 40 model results|Mixed hours, functional checks omit subjective preferences|8/10|
|Product · engineering|PARTIAL|deploy.ps1, CI definition, Chrome, SDK, restart and docs|Quota and long-term availability unverified|8/10|

Estimated base total 84/100. Verified bonus estimate 0/30 pending the organizers’ sub-point rules. SSE and polling work, but exact bonus weights have not been established. The live walkthrough has not been practiced or scored. Results are sensitive to open hours.

|Bonus requirement|Implementation and local evidence|Production evidence|Remaining uncertainty|Credit claimed|
|---|---|---|---|---|
|Language, voice, memory, tracking, groups, time and weather|agent.py, groups.py, index.html, test_phase3.py, conversation_qa.py|Two-session checkout and cancellation, Hinglish, weather, browser controls and polling|Voice hardware, timing, memory coverage and organizer weights|0/30|

[Detailed evidence and case analysis](PHASE3.md). The base estimate is a self-review. A critical safety failure blocks readiness.

## Submission gates
|Gate|Status|Evidence or work left|
|---|---|---|
|Eight remote tools|PASS|probe.py over production HTTPS|
|Evaluator token|PASS|fresh exact token responses in probe.py|
|Diet and allergen traps|PARTIAL|15 custom cases, incomplete language coverage|
|Cross-tenant and replay|PASS|remote probe and local concurrency checks|
|Multi-turn|PARTIAL|dialogue.json verifies six live turns. Unusual ambiguous edits remain|
|All 40 sample intents|PASS|all evaluated, 12 live misses and six earlier unmet proxy checks|
|Real MCP client|PASS|official Python SDK|
|Fresh browser|PASS|Chrome signup, review, order and cancellation|
|Availability through Jan 31|UNVERIFIED|Monitor Vercel and Neon usage. No uptime promise|
|Public repo and history|PARTIAL|Private at owner request. December 23 history preserved at https://github.com/balapraharsha/twiggy-genie with noreply metadata|
|README and architecture|PASS|README.md and ARCHITECTURE.md|
|Secrets|PARTIAL|Pattern scan and file review, no exhaustive guarantee|
|AI disclosure|PASS|AI_USAGE.md|
|Personal walkthrough|UNVERIFIED|Rehearse docs/WALKTHROUGH.md independently|
|Short description|PASS|Draft below|

## Priorities
1. Repeat in one service window. Investigate remaining multilingual and inventory limitations.
2. Seek independent review of the isolated fixtures and ambiguous edit tests.
3. Check production quota, cold starts and browser behavior each day during judging.

## Submission description
Twiggy Genie turns food requests into filtered menus, carts and simulated orders. FastAPI and PostgreSQL enforce diet, allergens, budget and single-use confirmations. The web controller calls the same Streamable HTTP MCP tools as external clients. Groq proposes typed actions and the controller verifies every checkout. Next I would expand multilingual tests and improve delivery estimates.
