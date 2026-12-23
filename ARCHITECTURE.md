# Architecture

```mermaid
flowchart LR
 Browser -->|chat and SSE| FastAPI
 FastAPI --> Agent
 Agent -->|optional query hint| Model
 Agent -->|SDK over ASGI| MCP
 External -->|Bearer Streamable HTTP| MCP
 MCP --> Commerce
 FastAPI -->|cart controls| Commerce
 Commerce --> Policy
 Commerce --> PostgreSQL
```

One FastAPI service keeps browser, REST and MCP on the same origin and avoids extra cloud round trips. HTML and browser APIs replace a Node build. The bounded Python controller is small enough to inspect without LangGraph. An SDK ClientSession sends JSON-RPC through HTTPX ASGITransport internally. External clients reach the same endpoint over HTTPS. The stateless SDK uses JSON responses. Chat progress uses a separate event stream.

```mermaid
erDiagram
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

After signup or login the browser sends a signed bearer token. Only its subject chooses the account. The model can suggest search text. Deterministic filters precede rating, ETA and price sorting. Six tool calls per turn, six seconds per call and a 20-second overall limit bound the controller. Blocking SQL can delay cancellation. Provider failures allow one retry with jitter then local parsing.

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
