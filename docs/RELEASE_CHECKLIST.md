# Competition and portfolio release checklist

The checks use the requirements supplied by the owner. These are internal findings, not a certification by the organizers.

|Requirement|State|Evidence and remaining action|
|---|---|---|
|Created after 21 December 2026 at midnight|PASS|GitHub creation timestamp was 23 December 2026 at 14:27:47 UTC.|
|Genuine incremental history|PASS|Original local and GitHub noreply mirror share trees, subjects and timestamps.|
|Public repository|FAIL|Private. Final approval required, including acceptance of the delayed service checks.|
|Public-release preparation|PARTIAL|Check current scans, redistribution terms and signed-out clone after approval.|
|Production URL and independent access|PASS|Fresh Chrome signup and live /ready response.|
|README and architecture|PASS|[README](../README.md) and [architecture](../ARCHITECTURE.md).|
|Example environment|PASS|[Sample](../.env.example) contains local defaults and placeholders.|
|Setup and seeding|PASS|Fresh Windows clone and Linux CI verified. See the [reproduction report](../EVALUATION_REPORT.md). See README for local reproduction and no-key mode.|
|Demo access|PASS|Self-registration, no published shared credentials.|
|Feature status and AI use|PASS|[Audit](../AUDIT.md) and [AI disclosure](../AI_USAGE.md).|
|Diagrams and data model|PASS|Mermaid service, entity, state and sequence diagrams in the architecture guide.|
|Technical trade-offs|PASS|Structured retrieval, database locks, hosting constraints and degraded service documented.|
|Secrets and personal information|PARTIAL|Recognized patterns scanned across reachable Git history and local release files. Reviewed the production screenshots and checked synthetic account domains. No scanner can certify every secret format.|
|Exact /mcp and POST /api/eval/token|PASS|Signed Streamable HTTP, isolated tokens and SDK contract probe.|
|Eight mandatory operations|PASS|Service window SDK checkout and [Inspector Web](inspector.json) passed. [Independent wire check](assets/service/wire.json) and [group browser checks](assets/service/group.json).|
|Genuine model and recorded results|PASS|Original [live cohort](../live.json) and [new UI request](assets/production/measure.json). See [daytime evidence](../daytime.json) for the late recovery run.|
|Consent and tracking|PASS|[One live yes, replay, interrupted SSE and cancellation](consent-sse.json).|
|Regression and dependency checks|PASS|153 local tests and 30 stress conversations. [Runtime CI](https://github.com/balapraharsha/twiggy-genie/actions/runs/51551881691) passed both databases. pip-audit reported no known vulnerabilities.|
|Reply streaming|PARTIAL|Tool events and controller text fragments delivered over SSE. Provider token streaming is unavailable in this flow.|
|Physical voice and walkthrough|UNVERIFIED|Test audio on real hardware and complete the [technical lab](TECHNICAL_MASTERY.md).|
|Hosting limitations documented|PASS|[Capacity notes](../ARCHITECTURE.md) and [owner checklist](SUBMISSION.md).|
|Continuous availability through 31 January 2027|UNVERIFIED|Recheck provider quotas, availability and database usage throughout judging.|
|Entry submitted|FAIL|Intentionally withheld. Publication and submission require separate approvals.|

Before publishing, confirm the branch SHA and Actions run, inspect the staged files, then confirm the outstanding timing conditions with the owner. No code license or dataset redistribution permission is assumed.
