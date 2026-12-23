# Phase 4 decision · READY WITH LIMITATIONS

This is an engineering review of the working demo on 24 December 2026. Public release, the live daylight cohort and the owner's technical assessment are pending. There is no claim of organizer approval, ranking probability or full submission readiness.

## Simulated review panel

These are three perspectives from the same assistant. Each uses the same weighted categories in the order below. Evidence and remaining deductions are in the [requirement matrix](docs/FINAL_GAP_ANALYSIS.md).

|Category|Maximum|AI engineer A|Security engineer B|Competition judge C|Conservative estimate|Production evidence|
|---|---:|---:|---:|---:|---:|---|
|Authentication and data|10|9|8|8|8|[Login and persisted group](docs/lifecycle4.json), [profile changes](docs/journey4.json)|
|Commerce API|15|13|13|14|13|[Order checks](public_safety.json), [full lifecycle](docs/lifecycle4.json)|
|MCP server|20|18|18|19|18|[Wire client](docs/wire4.json), [discovery](docs/discovery-live.json), SDK probe|
|Agent quality|20|16|17|16|16|[Live rows](live.json), [mixed language turns](docs/hinglish4.json)|
|Guardrails|15|14|13|13|13|[Group isolation](docs/group-live.json), [memory](docs/memory4.json), [budget and allergens](docs/journey4.json)|
|Evals|10|8|8|8|8|[First pass](docs/first-pass.json), [failures](diagnostic.json) and [methodology](EVALUATION_REPORT.md)|
|Engineering|10|8|8|9|8|[Chrome](docs/browser-results.json), /build comparison, private CI|
|Mandatory|100|86|85|87|84|Category minima|
|Bonus|30|—|—|—|0 claimed|[Verified behaviors and limitations](docs/SUBMISSION.md). Allocation unpublished|

### A · principal AI engineer · moderate confidence

The controller grounds menus in retrieved IDs, accepts one typed proposal and limits tool count. The deployed cohort includes five verified follow-up checkouts. The original 28/40 and 17/20 Hinglish checks constrain the estimate. Two model errors and limited subjective ranking evidence remain. No critical defect observed on tested paths. Test role coverage during real daytime before extrapolating from the simulated run.

### B · security and reliability engineer · moderate confidence

The wire client rejected replay and cross-user approval. The live three-person workflow preserved cart ownership and rejected late cancellation. Version checks and lost-acknowledgment coverage support transactional safety. Worker-local limits, incomplete language parsing and an intermittent PostgreSQL test response prevent full marks. No unresolved critical safety violation was observed in these tests. Treat any new one as a release blocker.

### C · competition judge · moderate to low confidence

A fresh mobile session exercised actual inference, changed portions and failed closed on a new allergy. The private repository is inaccessible to unauthenticated judges. Exact bonus weighting, hidden evaluation and hardware behavior are unknown. No critical demo defect was observed during service hours. Closed hours materially limit evaluation and the interview is unassessed.

The estimates cover the project only. Neither walkthrough credit nor a probability of winning is inferred. See [historical Phase 3 review](docs/AUDIT.md), [release checklist](docs/SUBMISSION.md) and [technical assessment](docs/TECHNICAL_MASTERY.md).

