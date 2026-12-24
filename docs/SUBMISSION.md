# Candidate package · owner approval required

[Repository](https://github.com/balapraharsha/twiggy-genie) · [Live app](https://twiggy-genie-one-gilt.vercel.app) · [MCP](https://twiggy-genie-one-gilt.vercel.app/mcp) · [Dashboard](https://twiggy-genie-one-gilt.vercel.app/evaluation) · [API](https://twiggy-genie-one-gilt.vercel.app/docs)

## Three-line description · 332 characters including two line breaks

Twiggy Genie turns English and Hinglish food requests into filtered menus, editable carts and simulated orders.
FastAPI and PostgreSQL enforce profile restrictions and explicit checkout while Groq proposes typed actions over MCP.
Next I would improve ambiguous edits, expand multilingual evaluations and validate delivery estimates.

## Verified afternoon results

**34/40** with Groq GPT-OSS 120B, 5 verified checkouts, 17/17 feasible requests and 6/6 clarifications. Zero observed constraint flags. Full workflow p50 3,000.0 ms and p95 4,140 ms. 35,618 reported tokens. [Evidence](../daytime.json). The scheduled noon run could not access the checkout. This recovery started at 14:03 IST. The earlier 28/40 production, 34/40 local rehearsal and 16/40 closed-hours results remain separate. The original time slots were missed. Publication requires explicit final approval.

## Two-minute judge demo

|Elapsed|Action|
|---|---|
|0–20 seconds|Check /availability. Choose an open city and use Create account with a fictional address, test email, unique password and vegetarian profile with peanuts excluded.|
|20–45 seconds|Ask “Bhai veg dinner dikhao 500 ke andar bina peanuts”. Open the HTTPS trace. Point out price, declared allergens and estimated delivery.|
|45–70 seconds|Choose an actual option. Ask “Make it two”. If too costly, keep one. Reduce the cap below the dish price and show the blocked preview.|
|70–95 seconds|Restore the cap within the saved budget, review the total and explicitly confirm. Show tracking. Cancel promptly if desired.|
|95–120 seconds|Open the dashboard. Explain the preserved live sample, local rehearsal and live Hinglish mismatches. If all restaurants are closed, show the actual refusal and recorded evidence, then repeat during service.|

## Five-minute technical demonstration

1. Minute one. Trace account creation and one bearer-scoped menu request in server.py. Show the separate reviewer token contract without showing the token.
2. Minute two. Trace agent.converse through planner.hint and client.connect. Contrast typed provider proposals with actual MCP trace events. Show why a model cannot approve a purchase.
3. Minute three. Trace core.reason and cart, then show test_threshold and test_concurrent. Explain the atomic order record and stale review rejection.
4. Minute four. Show the three-user lifecycle and host-only approval in groups.py. Explain the lost-acknowledgment test and the difference between polling and SSE.
5. Minute five. Reconcile 28/40 original live, 34/40 afternoon live and 34/40 simulated. Open the first Hinglish mismatch. Explain how the budget protects the user and which implementation work was assisted.

## Feature evidence

|Capability|Status and scope|
|---|---|
|Mandatory project|[Category review](../AUDIT.md) estimates 84/100. No official score. [Full matrix](FINAL_GAP_ANALYSIS.md) includes deductions.|
|Tool traces|PASS on live HTTPS events in [Chrome](browser-results.json). Inspect structured input and bounded returned facts.|
|Hinglish|PARTIAL. [20 live turns](hinglish4.json), 17 scripted matches, 14 valid plans and two fallbacks.|
|Speech|PARTIAL. Browser support and controls checked. Audio capture, transcription quality, synthesis and actual mobile hardware remain pending.|
|Preference memory|PASS on [nine production checks](memory4.json) including disable, re-enable, isolation and current restrictions. Limited to recent uncancelled solo orders.|
|Group checkout|PASS on [33 checks](group-live.json) and [two guests plus host](lifecycle4.json). One host order, no split payments.|
|Tracking|PASS for five phases over about twenty real minutes in Chrome with state reads, a reload and intervening deployments. Late cancellation rejected. That earlier lifecycle used polling. A separate [live chat test](consent-sse.json) verified SSE reconnection and delivery of ACCEPTED and CANCELLED.|
|Local-time ranking|PARTIAL. The 00:30 IST Chennai session returned Lemon Rice, Schezwan Fried Rice and Paneer Biryani from open venues. Actual time matched ranking preferences. No controlled production comparison across hours.|
|Weather|PASS for observed Mumbai retrieval of 23.8 °C and 0 mm with Open-Meteo attribution. Local tests reject invalid, stale and unavailable data. The reading is historical and city-level.|
|Current evaluation|[Report](../EVALUATION_REPORT.md) separates production and rehearsal and records open gates.|

### Manual voice procedure

In a supported browser over HTTPS choose Mic, allow microphone access and say “Find vegetarian dinner under five hundred”. Stop capture and check the transcript before sending. Confirm the response matches the text. Select Read aloud and Stop speech. Deny microphone permission in a new session and verify typing still works. Repeat on a physical phone. Record browser, locale, actual results and any error without sharing sensitive audio.

## Release gates

- [x] Private GitHub repository created 23 Dec 2026 at 14:27:47 UTC, after the specified cutoff. Noreply mirror preserves commit trees, times and subjects.
- [x] Exact evaluator token contract, independent HTTP client, SDK, Inspector Web and eight mandatory operations. [Client guide](MCP_CLIENT_GUIDE.md).
- [x] Incognito-equivalent fresh Chrome contexts, mobile viewport, [editable cart and safety refusal](journey4.json), persisted tracking and group workflow.
- [x] Deployment runtime digest 6a5f79985cb6eff165ccf01f84507383add5346e5425b9d65b475cffa2d8018e matched the tested source. It covers application modules, HTML, the ui asset directory and pyproject.toml. It excludes secrets, catalogue, result files and documentation.
- [ ] Recheck provider capacity and any new failures. Check /ready, /health, /availability and /evaluation again near submission.
- [ ] Verify physical voice behavior before claiming hardware support. Complete the three timed [walkthroughs](TECHNICAL_MASTERY.md).
- [ ] Monitor hosting through January 31. Check account allowances and service alerts. No uptime or credit commitment.

## Public repository checklist

- [ ] On the exact candidate commit rerun scan_history.py, review .env.example, screenshots, logs and JSON for private data, and check dependency alerts. Never publish any real credentials. Stop and rotate affected credentials if detected.
- [ ] Confirm the latest [Actions run](https://github.com/balapraharsha/twiggy-genie/actions) is green and review the disclosure in AI_USAGE.md. Check seed and signup from a clean clone.
- [ ] Obtain explicit owner authorization before making GitHub public. Check repository access and clone from a signed-out session after the approved change.
- [ ] Obtain separate approval before submitting. Confirm the three lines and working URLs by December 26 at 23:59 IST. The supplied submission deadline is December 27 at 23:59 IST. No paid upgrades are authorized.

