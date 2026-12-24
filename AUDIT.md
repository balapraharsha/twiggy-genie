# Phase 4 decision · READY WITH LIMITATIONS

This is an engineering review of the working demo on 24 December 2026. Public release and the owner's technical assessment are pending. There is no claim of organizer approval, ranking probability or full submission readiness.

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

The controller grounds menus in retrieved IDs, accepts one typed proposal and limits tool count. The deployed cohort includes five verified follow-up checkouts. The original 28/40 and 17/20 Hinglish checks constrain the estimate. Two model errors and limited subjective ranking evidence remain. No critical defect observed on tested paths. See the separate daytime analysis below.

### B · security and reliability engineer · moderate confidence

The wire client rejected replay and cross-user approval. The live three-person workflow preserved cart ownership and rejected late cancellation. Version checks and lost-acknowledgment coverage support transactional safety. Worker-local limits, incomplete language parsing and an intermittent PostgreSQL test response prevent full marks. No unresolved critical safety violation was observed in these tests. Treat any new one as a release blocker.

### C · competition judge · moderate to low confidence

A fresh mobile session exercised actual inference, changed portions and failed closed on a new allergy. The private repository is inaccessible to unauthenticated judges. Exact bonus weighting, hidden evaluation and hardware behavior are unknown. No critical demo defect was observed during service hours. Closed hours materially limit evaluation and the interview is unassessed.

The estimates cover the project only. Neither walkthrough credit nor a probability of winning is inferred. See [historical Phase 3 review](docs/AUDIT.md), [release checklist](docs/SUBMISSION.md) and [technical assessment](docs/TECHNICAL_MASTERY.md).


## Release evidence · 24 December

The scheduled screenshot job ran late and could only verify part of the flow. The noon job lacked checkout access. The replacement [production checkout](docs/assets/service/checks.json) started at 14:02 IST. The [40-case run](daytime.json) ran from 14:03:21 to 14:09:54 IST on 24 December 2026. Each case used a fresh account, the deployed HTTPS service and real opening hours. The test set repeats 13 request texts across 40 profiles and cases.

**34/40** with Groq GPT-OSS 120B, 5 verified checkouts, 17/17 feasible requests and 6/6 clarifications. Zero observed constraint flags. Full workflow p50 3,000.0 ms and p95 4,140 ms. 35,618 reported tokens. All 40 first turns used the model. Usage included 30,437 input and 5,181 output tokens, 54 recorded tool calls, no retries and no provider fallbacks. Workflow time includes setup, state checks and cleanup. Original first-turn times have a different scope.

All six misses remain in the denominator. Case 5 allowed ₹40 per portion for ten paneer biryanis in Pune. Case 6 named an absent Bengaluru venue. Cases 15 and 29 lacked chicken biryani in Delhi and Pune. Cases 20 and 34 lacked qualifying desserts in Mumbai and Hyderabad. All six returned a clarification or alternative with no cart additions. None exposed a critical agent defect in this run. Subjective relevance and hidden evaluation remain unmeasured.

The Vercel Hobby team usage snapshot during evaluation showed 0.03 of 4 active CPU hours, 5,489 of one million CDN requests and 3,111 of one million function invocations over 30 days. Reported transfer and provisioned memory each used under 1% of their allowances. Groq and Neon served the workload. Remaining account quotas were unavailable. Future uptime is unverified.

Publication remains conditional because the scheduled runs missed their time slots. No release tag or competition submission. The original [28/40](live.json) and [16/40 after-hours clone](docs/assets/clone-results.json) are preserved.
