# Architecture

## Service boundaries

```mermaid
flowchart LR
 Browser["Browser · Genie, Discover and Groups"] -->|chat and SSE| FastAPI
 FastAPI --> Agent
 Agent <-->|typed plan| Model[Groq]
 Agent -->|SDK over HTTPS| MCP
 External -->|Bearer Streamable HTTP| MCP
 MCP --> Commerce
 FastAPI -->|cart controls| Commerce
 Commerce --> Policy
 Commerce --> PostgreSQL[(Neon PostgreSQL)]
 Commerce --> Status[Order simulator]
 classDef guard fill:#F9E8DB,stroke:#B9431D,color:#202522
 class Policy,Commerce guard
```

One FastAPI service keeps browser, REST and MCP on the same origin and avoids extra cloud round trips. HTML and browser APIs replace a Node build. The bounded Python controller is small enough to inspect without LangGraph. Production ClientSession sends JSON-RPC over HTTPS to the Vercel production domain. Local tests use HTTPX ASGITransport. External clients reach the same endpoint over HTTPS. The stateless SDK uses JSON responses. Chat progress uses a separate event stream.

## Relational model

See [schema baseline](migrations/001_baseline.sql) and the SQLAlchemy tables in core.py. Guest memberships live in group state. They are versioned opt-ins rather than separate public profiles.

```mermaid
erDiagram
 USERS ||--o{ ORDER_GROUPS : hosts
 ORDER_GROUPS {
 string invite PK
 string host FK
 float expires
 json state
 }
 USERS ||--o{ ORDERS : owns
 RESTAURANTS ||--o{ DISHES : offers
 USERS {
 string id PK
 string email UK
 string password
 json state
 }
 ORDERS {
 string id PK
 string uid FK
 float created
 json cart
 boolean cancelled
 }
 RESTAURANTS {
 string id PK
 json info
 }
 DISHES {
 string id PK
 string rid FK
 json info
 }
```

Account state contains profile, one versioned cart, current rules, preview, chat approval and last 30 turns. A single transaction locks that row. SQLite reserves a write transaction locally. PostgreSQL locks per user. JSON reduces joins but makes partial updates and analytics harder. The catalogue is loaded at process start. Use migrations and indexed search tables before changing schemas or scaling catalogues.

## Agent state machine

```mermaid
stateDiagram-v2
 [*] --> Parse
 Parse --> Clarify
 Parse --> Search
 Search --> Recommend
 Search --> Edit
 Edit --> Preview
 Preview --> AwaitConsent
 AwaitConsent --> Edit
 AwaitConsent --> Reconfirm
 Reconfirm --> Place
 AwaitConsent --> Place
 Place --> Track
```

After signup or login the browser sends a signed bearer token. Only its subject chooses the account. The model proposes a typed tool call. Only catalogue or saved result IDs can drive cart edits. Deterministic filters precede rating, ETA and price sorting. Six tool calls per turn, six seconds per call and a 20-second tool phase bound the controller. Blocking SQL can delay cancellation. Provider failures allow one retry with jitter then local parsing.

## Confirmation protocol

```mermaid
sequenceDiagram
 participant H as Host
 participant T as Tools
 participant DB
 H->>T: preview_order
 T->>DB: validate and store snapshot
 T-->>H: single use ID and total
 H->>H: obtain approval
 opt total above 2000 INR
 H->>T: confirm_high_value
 T-->>H: rotated ID
 H->>H: obtain second approval
 end
 H->>T: place_order
 T->>DB: lock, validate, insert, clear preview in transaction
 T-->>H: order ID
```

## Order lifecycle

```mermaid
stateDiagram-v2
 PLACED --> ACCEPTED : 30 s
 ACCEPTED --> PREPARING : 120 s
 PREPARING --> OUT_FOR_DELIVERY : 600 s
 OUT_FOR_DELIVERY --> DELIVERED : 1200 s
 PLACED --> CANCELLED
 ACCEPTED --> CANCELLED
```

Offsets are cumulative from the stored creation time. Status is recomputed on read, so there is no scheduler to lose on restart. This accelerated simulation runs independently of estimated travel. Travel minutes equal the rounded-up approximate local distance in kilometres times three, plus preparation. Use supplied profile coordinates or the mean restaurant coordinates in the selected city. Street addresses are not geocoded. IST hours include the opening minute and exclude closing. Both overnight hours and the static availability flag apply.

## Execution and recovery
Chat saves a per-turn nonce and reads structured suggestions, rules and the current version before provider inference. A second transaction checks the nonce and version. Provider calls do not hold the database lock. A proposal cannot approve or cancel. A high-value second turn must say “confirm again”. A decline consumes the chat approval. Explicit UI edits can invalidate a pending plan. Chat additions carry an expected cart version. A plan can become outdated, so a version mismatch rejects the write.

The model gets up to six seconds before the 20-second tool phase. The provider adapter allows at most two attempts on transient network or server failure and immediately degrades on quota or invalid output. Tool calls have six-second deadlines, at most six per turn. No writes are retried by the controller. An optional add request ID stores the last 64 keyed requests per tenant. Reuse with different arguments fails. Updating a quantity supports expected_version. A one-unit substitution decrements and inserts in one transaction. PostgreSQL pools have three regular and two overflow connections per process and pre-ping before reuse.

## Shared checkout and context

An authenticated /api/group coordinator in groups.py uses the G table and the same persistent user state as MCP. It locks the group then participant records in stable order. SQLite serializes writes. Approval checks the current preview, shared cart versions, participant constraints and host aggregate limits before consuming carts and recording one host order in the transaction. A guest can withdraw before commitment.

agent.py derives a usual from uncancelled single-dish history. Time and optional city-level weather affect ranking after filtering. Weather uses restaurant coordinates averaged by city with a 15-minute cache and a 1.8-second timeout. The UI polls status every ten seconds, independent of SSE tool events. Browser speech capabilities are optional. Controlled-clock tests run outside the release package.

## State and measurement

A request enters server.auth, receives a signed subject and reaches the chat or SSE route. agent.converse records the turn and snapshots the cart version before inference. Superseded results are rejected before planning. Exact approval, withdrawal and selected deterministic controls skip the provider. The planner accepts one structured function proposal, then the controller executes at most six MCP calls. A preview is stored only for the current turn. Stale additions carry expected_version and a stable request_id for the keyed add ledger. No automatic repetition of a timed-out cart write is permitted.

After successful placement, chat rules reset for the next order. Saved profile restrictions continue. The usual command uses only personal history and honors memory_disabled. Disabling memory retains legal order state in this simulator and suppresses recall. The controller never needs a raw order transcript in its prompt. Final reads and telemetry omit confirmation secrets.

The /build route hashes the ordered source file list with normalized line endings so a local deployment can be checked without exposing credentials or Git identity. Results and dataset changes need separate checks. CI gates both databases and the local stress suite. The deploy script stages an explicit allowlist separately from CI. Daylight data remains separate from the original cohort.

### Operational snapshot

The linked Vercel project reported FastAPI. The Hobby billing usage report ending 23 December at 18:53 UTC showed 1,653 of 1,000,000 function invocations, 4,037 of 1,000,000 CDN requests and 0.0182 of 4 included active CPU hours in the rolling window. These are account-level readings at one time. For planning, 30 turns daily for 39 days times 20 function invocations per turn gives 23,400 invocations. One twenty-minute tracking session daily adds about 4,680 polls. At an assumed 1,000 tokens per inference, 30 model turns per day would consume about 1.17 million tokens over that interval. Traffic bursts, overlapping viewers and hourly quotas can still cause failures.

SQLAlchemy pre-pings connections and bounds checkout to four seconds, with three pooled and two overflow connections per worker. No guarantee is inferred about Neon pooler endpoints, aggregate database limits, Groq balance, Vercel maximum duration, cold-start delay or service uptime. Check those account dashboards through January 31. See the [capacity assumptions](docs/PHASE2.md).


## Identity and MCP request flow

```mermaid
sequenceDiagram
    participant U as Browser or client
    participant API as FastAPI
    participant P as Planner
    participant M as MCP endpoint
    participant D as Commerce storage
    U->>API: Signup, login or evaluator request
    API->>D: Create or verify principal
    API-->>U: Expiring bearer
    U->>API: Authenticated chat
    API->>P: Text and compact context
    P-->>API: Validated proposal or fallback
    API->>M: Initialize and call tool with bearer
    M->>D: Apply policy under user lock
    D-->>M: Result or refusal
    M-->>API: Structured response
    API-->>U: Sanitized events and final message
```

External clients use the bearer directly at /mcp. The Streamable HTTP handler does not trust a caller-supplied owner ID. server.auth validates the subject, server.invoke supplies that identity and core.execute scopes state access. client.connect pins production calls to the Vercel production host. Chat progress uses a separate POST to /api/stream with SSE frames. Tool arguments omit approval IDs in visible traces. stream.stream cancels the producer on client disconnect. A committed operation may survive that cancellation.

## Browser and deployment

```mermaid
flowchart LR
    Site[Browser] --> Web[Vercel FastAPI]
    Web --> Assets[HTML and ui assets]
    Web --> Agent[agent.converse]
    Web --> Group[groups.group]
    Agent --> Provider[Groq]
    Agent --> Remote[HTTPS MCP]
    Remote --> Web
    Group --> DB[(Neon)]
    Web --> DB
    Guest[Guest cart] -->|Explicit share| Group
    Host[Host cart] -->|Review and approval| Group
```

index.html provides semantic views. ui/icons.js draws the SVG system. ui/views.js switches panels, constructs cards and renders server state. ui/app.js owns the session, streaming requests, profile, groups, speech and tracking. ui/report.js fetches recorded cohorts and builds filters. ui/style.css defines both themes. There is no client-side price authority. Dish cards use prices and estimates from the server. The cart uses /api/me after changes. Starting a conversation invalidates approval and suggestions while retaining the cart, hard constraints and history. Preferences can be changed explicitly.

deploy.ps1 stages runtime files and the ui directory. Test clocks, raw sample intents, logs and credentials stay outside that bundle. Configuration comes from the Vercel environment. The frontend has no compilation step. A pinned-host HTTPS hop costs latency but tests the same tool surface as an external client. The deployment digest includes normalized UI assets. A successful deployment does not establish provider capacity or uninterrupted service.
