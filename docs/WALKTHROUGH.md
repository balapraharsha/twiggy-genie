# Walkthrough rehearsal

Use a disposable profile. First predict the response, show a live result and then locate the enforcing line. Do not claim a feature you cannot reproduce.

## M1 · Identity
In server.py follow signup through Argon2, token and auth. core.py creates the tenant. A signed subject avoids a user ID argument. A missing production signing key prevents startup.

1. Why does an evaluator need a fresh principal each time?
2. Which fields are signed and which stay in SQL?
3. How would you invalidate a stolen bearer token?
4. Where can account existence leak?
5. What happens if two signups race with the same email?

## M2 · Commerce
In core.py follow execute to reason, cart and status. Restaurant coordinates and profile coordinates or city averages feed travel. Computing lifecycle from creation time avoids an in-memory timer but assumes a reliable clock.

1. How do overnight hours work at exactly 02:00?
2. Why can a legal cart become blocked?
3. What happens when a cancellation races preparation?
4. How would you index search if the menu grew 100 times?
5. What happens when menu prices change across replicas?

## M3 · MCP
Compare probe.py with server.py. An SDK session initializes, discovers schemas and invokes tools over the same HTTP endpoint. Result envelopes separate commerce refusals from protocol errors. The stateless manager needs one lifespan per app.

1. Why does a POST accepting JSON alone fail the MCP requirement?
2. Which discovery fields tell the client what arguments to send?
3. Why can Streamable HTTP respond with JSON?
4. Why does ID rotation matter for expensive orders?
5. How would a network failure after commit appear to the caller?

## M4 · Agent
Trace agent.converse, client.connect and stream.stream. The controller resolves quantity and prior cart context, ranks eligible dishes and saves approval only after a preview. A model hint is optional and disabled on the deployment. A malformed provider response falls back to rules.

1. Why does “make it two” with an empty cart need clarification?
2. How does a follow-up find the previous dish?
3. Where do timeouts stop protecting a blocking SQL call?
4. Which retries are safe and why?
5. When would semantic retrieval improve over structured filters?

## M5 · Safety
Use test_integrity and test_concurrent. Mutate a cart after preview. Show the stale ID rejection. Profile and order restrictions intersect before checkout. Review the difference between submitted allergen lists and actual food safety.

1. Why must the backend create the confirmation ID?
2. What prevents two clients from checking out simultaneously?
3. Why is a restaurant instruction never sent to the model?
4. What does an empty allergen list prove?
5. Why does holding a preview ID fail to prove human consent?

## M6 · Evals
Open evaluate.py, results.csv and challenge.py. The initial 31/40 proxy result included quantity requests that returned only recommendations. Trace the branch that now previews a requested quantity. The next run reached 34/40. Three more first-turn checks succeeded. Missing inventory and conflicting constraints remain visible.

1. Why are 40 rows weaker evidence than 40 distinct requests?
2. What false positives can a response-type check produce?
3. Where are unauthorized orders checked?
4. How do p95 latency and provider cost change on a cold start?
5. Why might the public simulation disagree with the local report?

## Demo sequence
Create a Bengaluru vegetarian profile with peanuts excluded and ₹500 budget. Try “Order something spicy under ₹300.” If no restaurant is open, explain why rather than bypassing hours. Show the trace and review the dish. Change the quantity, explain a possible budget rejection and request a fresh preview. Confirm, track and cancel before 120 seconds. Demonstrate replay with probe.py. Finish by explaining the disabled model and one remaining risk.
