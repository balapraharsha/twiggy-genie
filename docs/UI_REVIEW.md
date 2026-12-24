# Browser review · 24 December 2026

The initial audit found excessive unused space on the welcome screen, a composer that moved with the transcript, a long mixed-purpose order panel and hard-to-compare evaluation text. The redesign keeps the chat composer in view, separates discovery and group checkout, uses a compact mobile cart, and adds a filterable case explorer. Original illustrations replace the need for misleading menu photos.

|Before|Deployed redesign|
|---|---|
|[Welcome](assets/before/welcome.png)|[Welcome](assets/production/welcome.png)|
|[Desktop](assets/before/genie.png)|[Desktop](assets/production/genie.png)|
|[Mobile](assets/before/mobile.png)|[Mobile](assets/production/mobile.png)|
|[Evaluations](assets/before/evaluation.png)|[Evaluations](assets/production/evaluation.png)|

## Active-service review

On 24 December at 14:02 IST the [deployed browser flow](assets/service/checks.json) passed with a fresh account, a model response, an editable cart, a review dialog and order tracking through cancellation. [Phone cart](assets/service/cart-phone.png) and [desktop cart](assets/service/cart.png) show the same total. Review covered the welcome screen, account creation, light and dark conversations, discovery, orders, groups, preferences, checkout and reporting. The custom bowl mark, line icons, heading type and spacing remain consistent. Form hints are functional. Repeated category illustrations remain a visual limitation.

## Browser evidence

[Recorded metrics](assets/performance.json) use one Lighthouse 13.9.1 mobile navigation per version on the same public landing URL. They describe a lab run, not real-user percentiles.

|Measure|Before|After|
|---|---:|---:|
|Performance|100|99|
|Accessibility|88|100|
|Best practices|96|100|
|Largest contentful paint|967 ms|1,133 ms|
|Total blocking time|90 ms|96 ms|
|Transfer|9,864 bytes|29,965 bytes|

The illustrations and externalized scripts increase transfer. The app uses system fonts and no client-side UI framework. Local checks caught an accessible-name mismatch and contrast transients. The final axe-core scan found zero violations under the selected WCAG A/AA tags on ten states. Screen reader behavior, actual microphones, phone keyboards and non-Chromium browsers need manual validation. Scores do not establish full WCAG conformance.

[Production observations](assets/production/measure.json) include a typed model search and real HTTPS trace. The city had zero restaurants open. [Checkout fixture](assets/rehearsal/checks.json) exercises the same frontend with a local noon clock, temporary database and no provider. It verifies cart state, single-portion replacement, budget rejection, withdrawn consent, review, checkout, tracking, cancellation, memory opt-out and dashboard filters. [Group fixture](assets/rehearsal/group.json) uses two Chrome contexts. The workspace and report fit 360, 390, 430, 768, 1024, 1440 and 1920 CSS pixels. The [earlier production lifecycle](lifecycle4.json) is independent evidence of backend persistence.

## Internal design assessment

|Area|Estimate|Rationale|
|---|---:|---|
|Visual design|18/20|Distinct mark, coherent type and artwork. Category graphics repeat across dishes.|
|Experience|17/20|Visible restrictions, clear totals and approvals. No independent usability study.|
|Responsive behavior|14/15|Seven tested widths. Physical keyboards unverified.|
|Accessibility|8/10|Strong automated results. Manual assistive technology review pending.|
|Functional coverage|13/15|Production checkout passed. Physical voice pending.|
|Performance|9/10|Fast lab load with increased bytes.|
|Consistency|9/10|Shared assets and tokens across the product. Generated API docs retain their native styling.|

Total 88/100, a self-assessment. The 95-point target is not independently established.
