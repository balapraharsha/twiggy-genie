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
