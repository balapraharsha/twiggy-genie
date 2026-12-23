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
