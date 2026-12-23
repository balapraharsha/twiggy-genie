# Phase 2 baseline • 23 December
Local and GitHub checkout trees matched 64a70b4. Production probe.py, browser_check.py and 13 local tests passed before edits. The baseline traces are independent replays in baseline.json. Only the organizer-supplied brief and dataset are treated as scoring inputs.

|Priority and rubric|Finding|Remediation and gate|
|---|---|---|
|P0 guardrails 15|Two identical chat confirmations could advance both stages. Cart changes drop previews but references were not tracked. Rate counter grows indefinitely.|Distinct second intent, explicit decline, atomic replacement, expiry and replay tests|
|P0 API 15|Quantity increment has no retry key. Substitutions pop the entire old line. City centroid and simulated status are estimates.|Deduplicate keyed adds, split lines in a transaction, verify cancellation and boundaries|
|P0 MCP 20|External SDK probe works. Internal calls use in-process ASGI only. Nested data is loosely typed.|Production HTTPS client and trace, schema checks, repeat public probe|
|P0 agent 20|JSON hints lack native tool calls. Search terms come from brittle token matching. Recommendations disappear on the next turn.|Typed provider functions, bounded controller, persist ranked IDs, test failure paths|
|P0 eval 10|evaluate.py disables inference and shares production policy. Response kind alone misses wrong dishes. Only 13 distinct texts.|Separate independent oracle, verify DB-backed state, preserve unmatched requirements|
|P1 auth 10|Tenant-scoped rows serialize even reads. Evaluator can create unbounded accounts across instances.|Bound local counters, cap database pools, document retention and quota risk|
|P1 engineering 10|Manual deployment can retain stale files. Profile hints and trace timing need visibility. Quotas and future uptime unknown.|Stage allowlist, fresh user tests, publication review|
|Bonus|Polling stops when order details open. No speech output or group checkout. Memory repeats only one dish.|Keep optional work behind safety gates.|

## Checkpoint 1
Read server.auth → agent.converse → client.connect → core.execute. A successful network probe covers a different path from chat. Before looking at implementation notes, explain the following.
1. Why can discovery pass while ordering fails?
2. Which part of the existing evaluator is circular?
3. Why is a second text confirmation vulnerable to duplicate delivery?
4. What does the server know about a human approving a third-party checkout?
5. What happens to a suspended database connection?

## Interpreting the live run
The baseline replay uses local rules. Production ran cases 1–15 around dinner and 16–40 after 23:00 IST. The first pass gave 27 successful model turns out of 37 model responses. Three fallback turns are recorded in first-pass.json. Exact causes were not instrumented at that point. Cases 9, 11 and 15 were rerun with fresh users after 23:00 on smaller tool schemas. Results preserve the original attempts in the previous field. Final result 28/40. The six clarification turns used no commerce tools by design. Every other case called the hosted MCP endpoint. Programmatic checks read the stored cart, original JSON and orders using the evaluator's bearer. Subjective terms like light are not scored. Refusal checks do not prove the provider understood every ingredient.

Eight of twelve unmet cases had no open restaurant in the requested city during their final turn (9, 15, 21, 23, 27, 29, 35, 37). Two lacked a matching eligible dessert (20 and 34). The other two involve a contradictory ₹400 office order (5) and an absent restaurant (6). Live results do not establish that the model failed on those requests. The UI now exposes active restaurant counts instead of silently switching delivery cities. The controller reports when a city has no open merchants. A real second run in the daytime is needed to measure daylight performance. Do not change the clock on production.

The first 12 successful provider invocations averaged 1,809 reported tokens. The subsequent 28 averaged about 966 after reducing repeated schemas. Input distribution changed, so this is descriptive only. Final recorded first-turn p50 was 1000 ms and nearest-rank p95 was 1421 ms. Five explicit follow-ups placed verified orders. 61 controller calls include checkout follow-ups. The extra evaluator reads and cleanup calls are excluded. The 48,755 tokens exclude failed initial requests without usage data, separate browser checks and dialogue tests. No flags were seen on the measured outputs. This does not certify food safety.

## Deployment and inference through January 31
The configured model is Groq openai/gpt-oss-120b. [Groq's tool compatibility matrix](https://console.groq.com/docs/tool-use/overview) lists native tool support. The smaller gpt-oss-20b is another supported candidate, while [Gemini function calling](https://ai.google.dev/gemini-api/docs/function-calling) has separate provider setup. No alternative was invoked. The identified misses had catalogue or budget explanations, so a model change has no demonstrated benefit. Account-specific limits and free availability must be checked at the provider. [Groq rate limits](https://console.groq.com/docs/rate-limits) describe 429 handling. Evaluation stops on quota, payment or authorization responses. The controller uses bounded backoff for transient errors, never payment retries. Free-only access is an operator setting. The code cannot independently verify billing.

Projected incremental cost is $0 only while remaining inside free allowances. No paid service or upgrade is authorized. Example scenario for 39 days from December 24 through January 31 at 30 successful requests per day and 1,000 tokens per request is 1.17 million tokens over the period. This is a capacity estimate, not guaranteed capacity. [Neon Free](https://neon.com/pricing) provides 100 CU-hours monthly per project and can suspend after five idle minutes. At 0.25 CU for eight active hours per day, January would consume 62 CU-hours. Always-on at the same size would consume 186 CU-hours. Connection pre-ping reduces stale connection risk, without eliminating wake latency. No isolated cold-start measurement or availability guarantee. [Vercel function limits](https://vercel.com/docs/functions/limitations) cover runtime, body caps and streaming exceptions. The app keeps tool payloads bounded and streams trace events, but SQL work can outlive a client deadline. Monitor invocation counts, storage, egress and provider limits. The simulator recomputes status from a persisted timestamp. No worker must survive a restart.

## Review questions
Use docs/WALKTHROUGH.md checkpoints M1–M8. After each stage answer five questions before consulting the next section. Reproduce the failed “Cancel the previous order” test by comparing the exact verb pattern before and after the commit titled “Stop on provider quota, shrink schemas and record public tenant and threshold checks”. The earlier parser accepted “my” but omitted “the”. The corrected suite and the independent Mumbai six-turn checkout are recorded separately.
