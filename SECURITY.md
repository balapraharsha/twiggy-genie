# Security boundaries

Treat both tool callers and food descriptions as untrusted. The public evaluator endpoint provisions a new tenant. JWT subjects are generated on the server. Passwords use Argon2id and bearer tokens expire after 24 hours. Keep production JWT_SECRET random, private and stable. A bearer token grants all account actions. Do not paste one into chat.

Only allowlisted catalogue fields leave retrieval. No restaurant description enters model context or tool execution. User text is rendered using textContent. The configured model gets request text and compact order context, so avoid sensitive details. No real payments or fulfilment. Database access uses SQLAlchemy expressions. The user row lock serializes writes. Order lookups require the same subject.

The latest five-minute preview lives inside the locked account state. Placement compares ID, version, item snapshots, total and active budget and checks open hours, diet and allergens again. A high-value preview must rotate its ID before placement. External hosts must show both decisions to the user. Possession demonstrates a preview, not human consent. Chat consumes a separate approval state on the next turn. No mutation retries.

Unknown profile allergens block recommendations. Groundnut maps to peanut, milk to dairy, wheat to gluten, shrimp to shellfish, soya to soy, cashew to tree_nut. See core.aliases. Empty dataset lists mean no declared allergen. Cross-contact and ingredient completeness cannot be guaranteed. Read dish details before agreeing.

## Residual risk
Browser bearer storage is readable by same-origin scripts. No refresh or session revocation. Process-local limits do not provide distributed abuse protection. Guest data lacks automatic deletion. A timed-out write may commit, so read orders before retrying. Natural-language parsing can miss constraints. Set critical restrictions in the profile. Use synthetic account information for judging. Review dependency scans and tenant isolation before any real commerce use.

## Phase 2
A tool proposal cannot emit a checkout token or supply a dish ID. Chat requires an exact confirmation action. A second identical standard confirmation cannot finish a high-value order. A third-party host still controls its own consent UX. Provider metadata excludes keys, raw responses and system prompts. Public results include only supplied synthetic evaluation data. The production domain is obtained from Vercel's environment. Keep deploy access restricted and verify the production alias whenever changing domains. Free inference capacity can be exhausted by concurrent users. Limits are per instance, so monitor the provider account.

## Group and speech boundaries

Treat the 30-minute invite as a secret. The browser removes its fragment after reading it. Sharing is explicit. Only the host can approve a five-minute review, and a high total needs renewed approval. Avoid sharing links or screenshots of carts publicly. Group limits and host checks supplement individual dietary checks. Catalogue labels cannot certify cross-contact safety.

Browser recognition may send audio to the browser vendor. Prefer typing for sensitive details. Weather requests use a city estimate. Provider cooldown and caches are local to a worker. Distributed rate enforcement and an availability guarantee remain open.

## Current request and evidence boundaries

Production limits are per worker and per minute. Authentication and signup each allow 40 requests per source, evaluator creation allows 180, chat and stream share 40 per signed user, and commerce routes share 360 per signed user. Multiple workers can multiply these bounds. They protect routine traffic without providing global abuse prevention.

The model has no approval function. The server checks the authenticated owner, current cart, version, expiry and confirmation level. Chat suggestions carry bounded trace facts. Logs contain request metadata or failure class and location. No raw model payload, authorization header or confirmation ID belongs in a shared report. Never rely on free text alone to express severe restrictions. Saved profile settings and food labels should be checked separately.

Run python scan_history.py from the project root to scan all reachable Git objects, tracked and ordinary untracked files and root logs for recognized credential patterns. The local development signing file and Vercel configuration remain ignored. The scanner does not certify absence of unknown secrets. Review screenshots and exports manually before external publication.

## Browser controls

The session bearer remains in sessionStorage and must be kept out of screenshots and logs. The invitation fragment is removed after reading it. The interface uses text nodes for untrusted fields, including inline emphasis and code. The memory preference affects recall, while the visual theme and speech locale are browser-local. Starting a new chat clears references and the pending approval but leaves the current cart and restrictions intact. On an interrupted request, reconcile cart and orders before retrying.
