# Technical mastery lab

Use an isolated local account. For each row attempt the question aloud first, then trace the source and run the exercise. No walkthrough has been scored. The guide is a map of the implementation and trade-offs, not a statement about the owner's understanding.

## Session 1 · architecture and intelligence · 20 minutes

Spend four minutes tracing a request, six on retrieval and grounding, five on conversational edits and five on failure recovery. Ask one question and wait. Ask for evidence when the answer is vague.

|Concept and source|Design choice, alternative and failure mode|Question to attempt|Exercise after answering|
|---|---|---|---|
|Request lifecycle · ui/app.js send, server.streaming, stream.stream|A streaming POST permits bearer auth. A single response is simpler but hides progress. A broken stream can leave a completed write.|Which event proves an order exists?|Trace one preview in the browser and reconcile with orders.|
|Agent loop · agent.converse and nested plan|A bounded controller interprets one proposal. An open loop could adapt more, but repeat writes or run indefinitely.|What bounds decisions when the model is confused?|Mark every exit in the edit branch.|
|Tool selection · planner.hint and Decision|A constrained function list reduces unsupported actions. A free-text plan is flexible but difficult to validate.|What if two functions arrive?|Run the malformed response tests.|
|Prompt construction · planner.schema and hint|Compact typed parameters and cart context reduce tokens. Full history carries nuance but exposes more data and instruction-like text.|What information is deliberately absent from the provider request?|Sketch the body with fictional data and measure its length.|
|Structured retrieval · core.execute|City, eligibility and numerical filters use catalogue fields. Embedding similarity could improve recall but cannot prove an exclusion.|Where can similarity safely enter the pipeline?|Compare menu and search IDs under one allergy.|
|Ranking · agent.converse and core.eta|Time and optional weather reorder a bounded candidate list. A full reranker could see more options at higher cost. Estimates can vary by location.|Can a highly rated closed restaurant enter the answer?|Test a clock boundary with test_phase3.|
|Conversation state · core.locked, agent.finish|Durable rules and IDs avoid replaying transcripts. A stateless prompt is cheaper to store but loses edit context. Concurrent tabs can supersede each other.|Which state survives a deployment?|Trace test_superseded_turn and a preview after reload.|
|Atomic substitutions · core.execute update_cart|Single-transaction replacements avoid partial removal. Two independent writes can strand a user with an empty cart.|When can a replacement roll back?|Try a replacement beyond budget and inspect quantities.|
|Voice · index.html speech.onresult and readReply|Browser APIs avoid hosted transcription infrastructure. Server ASR adds control and processing cost. Permissions and locale vary.|How should a misheard approval be handled?|Test denial and text fallback before using the microphone.|
|Preference memory · agent.plan usual branch|Frequency over eligible order history is auditable. A learned recommender could broaden recall but introduces drift and privacy risks.|How could old behavior violate a new diet?|Use memory4.py with simulated accounts and inspect the negative cases.|

## Session 2 · security, MCP and production · 20 minutes

Allow four minutes for transport, four for identity and policy, seven for transactions and consent, and five for failure handling.

|Concept and source|Design choice, alternative and failure mode|Question to attempt|Exercise after answering|
|---|---|---|---|
|MCP protocol · server.tool and invoke|A shared typed registry keeps both interfaces aligned. Separate wrappers can drift. Nested payloads differ by operation. The envelope stays stable.|What is the difference between transport success and commerce success?|Inspect a declined preview in wire4.py.|
|Streamable HTTP · client.connect and server.sdk|Stateless JSON responses work across short-lived workers. Session affinity would simplify persistent streams but constrain scaling.|How is chat SSE different from an MCP request?|Compare the headers and response format in both clients.|
|Tool execution · agent.call and server.run|Typed arguments and a fixed self-call domain constrain execution. Dynamic targets would risk bearer disclosure. A timeout can leave an unknown outcome.|Which identifier must never be shown in a trace?|Inspect the trace allowlist and one rejected add.|
|Authentication · server.auth, token and login|Argon2 and signed bearer identity avoid sending passwords each turn. Server sessions support faster revocation but add shared state.|What does an expired bearer change?|Run test_invalid_identity.|
|Tenant isolation · core.locked and execute|Owner-scoped rows prevent identity selection by arguments. Database row policies could add defense in depth. A missed predicate would expose another cart.|Where is the owner bound for tracking?|Run probe with two identities.|
|Guardrails · core.reason, policy and cart|Server recomputation protects profile limits. Client filtering alone can drift. Ingredient data cannot rule out cross-contact.|How do you handle missing metadata?|Run test_safety and test_list.|
|Prompt injection · planner.hint, agent.plan|Catalogue descriptions stay outside model instructions. Tool output summarization by an unrestricted model would widen exposure. Language extraction can still err.|What can an injected menu item influence?|Run the injected catalogue and fake description fixtures.|
|Confirmation lifecycle · core.changed, execute and agent.approval handling|A stored short-lived preview supports invalidation. A standalone signed receipt needs additional replay state. Stale reviews and mismatched stages must fail.|Why test ₹2,000 and ₹2,001 separately?|Draw both sequences with synthetic IDs.|
|Transactions · core.locked and cart|SQL row locks on PostgreSQL and early SQLite write locking keep snapshots consistent. Optimistic locking reduces contention but needs conflict logic.|What happens after a failed validation inside the transaction?|Run the stale add and budget tests.|
|Idempotency · core.execute recent_adds|A bounded per-owner ledger protects keyed adds. Permanent ledgers cost storage. Lost acknowledgments beyond that window need reconciliation.|Could two retries create two portions?|Read test_retry and test_lost_ack_after_add.|
|Concurrent checkout · core.execute|Preview consumption and order insert share one transaction. An asynchronous worker would need durable deduplication. A second buyer must observe changed state.|What wins in two simultaneous checkouts?|Run test_concurrent on both engines.|
|Group checkout · groups.group|An expiring invite and explicit versioned shares avoid broad cart access. A shared mutable cart is simpler but blurs ownership. Cross-group lock ordering matters.|How does withdrawal affect a review already on screen?|Run test_member_withdraw and test_group_concurrent.|
|Serverless deployment · app.py, deploy.ps1, server.build|Allowlisted Vercel deployment and Neon persistence minimize operations. A long-running service could retain connections. A mismatched alias can serve an older build.|What does the runtime digest exclude?|Compare /build against build() locally.|
|Serverless limits · core.db and server.auth|Small pools and worker counters are inexpensive. A shared limiter would coordinate replicas. Cold starts and pool multiplication remain risks.|How many database connections could ten workers demand?|Calculate an upper bound from pool_size and max_overflow.|

## Session 3 · evaluations, debugging and trade-offs · 20 minutes

Allow six minutes on the twelve misses, five on failures, four on profiling and five on personal contributions.

|Concept and source|Design choice, alternative and failure mode|Question to attempt|Exercise after answering|
|---|---|---|---|
|Timeouts · planner.hint and agent.call|Layered deadlines cap waiting. Unbounded requests may exceed host time. A cancellation cannot reverse a committed write.|Where is timeout ambiguity visible to a user?|Run test_tool_timeout and test_provider_timeout_never_retries_add.|
|Retries · planner.hint|One jittered transient retry trades latency for recovery. Repeating a mutation could duplicate state.|Which failure is permanent for the current request?|Read the HTTP error branches and run test_outage.|
|Graceful degradation · agent.converse, ui/app.js send|Rules retain basic service when model output fails. A hard stop avoids uncertainty but loses usability. Direct commands need distinct attribution.|How would a judge identify a fallback?|Find HTTP 400 examples in hinglish4.json.|
|Quota · planner._cooldown_until and daytime.run|A worker pauses after provider refusal. Central state would synchronize workers but adds a dependency. A different worker could still call the model.|What cannot be inferred from one successful completion?|Trace test_quota_stop and the benchmark stop conditions.|
|Evaluation · live_eval.evaluate and daytime.classify|Separate task, feasibility and safety measures avoid hiding misses. A single aggregate masks fixture gaps. Labels can be wrong.|How would you diagnose case 5 without changing its score?|Read the expectation and compute the implied serving cap.|
|Measurement · daytime.report and profile4.py|Full workflow and tool timings answer different questions. A microbenchmark isolates overhead but cannot establish production improvement.|Why are the two p95 values incomparable?|Recompute the nearest-rank percentile from saved rows.|
|Personal review · AI_USAGE.md and Git history|Specific evidence distinguishes implementation assistance from personal decisions. A rehearsed script can hide gaps.|Which change did you personally inspect, and what would you challenge?|Review one diff, reproduce the old failure and explain the resulting trade-off.|
|Order delivery · stream.order_events and ui/app.js watchOrders|A fresh status map reconciles a disconnected client. Server reads consume resources even between changes.|What happens when the stream drops just after placement?|Inspect the authenticated stream and explain the fallback with docs/consent-sse.json.|

## Assessment log

All three sessions are pending. No answers have been assessed and no personal gaps have been established. Record the question, actual response, missed detail, correction and follow-up exercise after each attempt. Use a scale from 0 to 3 for each response, from no explanation to a precise explanation supported by a code location and counterexample. Never infer personal authorship from the Git author field.

