# Phase 4 gap analysis · 24 December 2026 IST

The statuses describe observed paths on the synthetic commerce service. Severity describes the outstanding issue. The point column is a self-review of the published category, with deductions and evidence. No hidden tasks or external judges were available.

|Requirement|Implementation|Test and live evidence|Status|Gap and severity|Estimate and next action|
|---|---|---|---|---|---|
|Authentication and data, 10|server.auth, signup, login, evaluate, core.create, locked|test_auth, test_invalid_identity, fresh token pairs in probe, real Chrome host login|PARTIAL|Medium. No token revocation or migration history, JSON state|8. Keep scoped identities and add migration and revocation tests before schema changes|
|Commerce, 15|core.execute, reason, cart, status, eta|test_integrity, test_lifecycle, wire4, browser cancellation|PARTIAL|Medium. Centroid ETA is estimated, status polling and limited mixed-cart evaluation|13. Compare against geocoded fixtures and monitor lifecycle|
|MCP, 20|server.tool, invoke, Result, client.connect|probe, wire4, public_filters. Two real clients negotiated remote tools|PARTIAL|Medium. Inner data generic, graphical clients pending|18. Add per-tool response typing after checking compatibility|
|Agent, 20|agent.converse, planner.hint, stream.stream|live.json, docs/hinglish4.json and dialogue.json, 30 local chats|PARTIAL|High. Incomplete language coverage, model errors and time-dependent inventory|16. Repeat daylight run and inspect actual follow-up traces|
|Guardrails, 15|core.policy, reason, changed, execute, groups.group|test_phase2, test_phase3, test_phase4, public_safety.json, live group checks|PARTIAL|High. Free text can omit unknown exclusions. Ingredient tags cannot certify cross-contact|13. Request profile confirmation for unfamiliar dietary terms|
|Evaluation, 10|live_eval.evaluate, daytime.classify and report|40 original case records, restored simulations, held-out outcomes|PARTIAL|High. Daylight inference pending. Functional checks omit subjective quality|8. Preserve misses and obtain daylight results without editing baseline|
|Engineering, 10|deploy.ps1, server.ready, build, scan_history, CI|production fingerprint, persistent group flow, SQLite and PostgreSQL suites|PARTIAL|Medium. Worker-local throttles, one transient test failure and no uptime guarantee|8. Monitor quotas, rerun flakiness checks, gate release on CI|
|Bonus, up to 30|index.html, groups.group, agent.weather and converse|See submission package and live records|UNVERIFIED allocation|Unknown weights and physical audio|0 claimed. Demonstrate verified paths and request judging|

## Reproduced findings

The original four tests in test_phase4 failed on diet weakening, coordinated allergen lists, ambiguous quantity edits and two conflicting budget numbers. The controller now keeps the stricter diet, expands coordinated exclusions, asks for the referenced option and retains the lower ceiling while asking for a single cap. The tests then passed. A fresh profile update intentionally resets conversational rules. Make persistent medical restrictions part of the saved profile.

Two valid Hinglish operations generated HTTP 400 from the provider and succeeded through rules. The final controller bypasses inference for those exact supported forms. The direct-command regression makes the provider unavailable and verifies behavior. It does not establish general language fluency. A stale add now carries the cart version. A lost acknowledgment test observes one committed item, no retry and no order.

## Gate register

|Gate|Status|Remaining work|
|---|---|---|
|Exact fresh token and eight remote tools|PASS|Preserve paths and schema compatibility|
|Safety checks on supplied fixtures|PASS|Stop if any critical real mismatch emerges|
|Original 95% task target|FAIL|28/40. Revisit coverage without changing the grader|
|Live daytime benchmark|UNVERIFIED|Scheduled separately for 24 December at noon IST|
|Voice hardware and graphical clients|UNVERIFIED|Owner tests below|
|Continuous hosting through 31 January|UNVERIFIED|Check usage and service health during judging|
|Private repository|PASS|Stay private until explicit approval|
|Public access requirement|FAIL|Visibility approval and signed-out verification needed|
|Walkthrough|UNVERIFIED|Three sessions pending|

See [report](../EVALUATION_REPORT.md), [technical guide](TECHNICAL_MASTERY.md) and [release package](SUBMISSION.md).

