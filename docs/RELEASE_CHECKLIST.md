# Competition and portfolio release checklist

The checks use the requirements supplied by the owner. These are internal findings, not a certification by the organizers.

|Requirement|State|Evidence and remaining action|
|---|---|---|
|Created after 21 December 2026 at midnight|PASS|GitHub creation timestamp was 23 December 2026 at 14:27:47 UTC.|
|Genuine incremental history|PASS|Original local and GitHub noreply mirror share trees, subjects and timestamps.|
|Public repository|FAIL|Private by instruction. Requires separate permission and signed-out access check.|
|Public-release preparation|PARTIAL|Check current scans, redistribution terms and signed-out clone after approval.|
|Production URL and independent access|PASS|Fresh Chrome signup and live /ready response.|
|README and architecture|PASS|[README](../README.md) and [architecture](../ARCHITECTURE.md).|
|Example environment|PASS|[Sample](../.env.example) contains local defaults and placeholders.|
|Setup and seeding|PASS|Fresh Windows clone and Linux CI verified. See the [reproduction report](../EVALUATION_REPORT.md). See README for local reproduction and no-key mode.|
|Demo access|PASS|Self-registration, no published shared credentials.|
|Feature status and AI use|PASS|[Audit](../AUDIT.md) and [AI disclosure](../AI_USAGE.md).|
|Diagrams and data model|PASS|Mermaid service, entity, state and sequence diagrams in the architecture guide.|
|Technical trade-offs|PASS|Structured retrieval, database locks, hosting constraints and degraded service documented.|
|Secrets and personal information|PARTIAL|Recognized patterns scanned across reachable Git history and local release files. Review screenshots again before public access. No scanner can certify every secret format.|
|Exact /mcp and POST /api/eval/token|PASS|Signed Streamable HTTP, isolated tokens and SDK contract probe.|
|Eight mandatory operations|PASS|Earlier live SDK and independent [wire run](wire4.json). Current after-hours probe exercises empty-state behavior. Repeat a successful purchase during service.|
|Genuine model and recorded results|PASS|Original [live cohort](../live.json) and [new UI request](assets/production/measure.json). Separate daylight run pending.|
|Physical voice and walkthrough|UNVERIFIED|Test audio on real hardware and complete the [technical lab](TECHNICAL_MASTERY.md).|
|Hosting limitations documented|PASS|[Capacity notes](../ARCHITECTURE.md) and [owner checklist](SUBMISSION.md).|
|Continuous availability through 31 January 2027|UNVERIFIED|Recheck provider quotas, availability and database usage throughout judging.|
|Entry submitted|FAIL|Intentionally withheld. Publication and submission require separate approvals.|

Before publishing, confirm the branch SHA and Actions run, inspect the staged files, then request owner authorization. No code license or dataset redistribution permission is assumed.
