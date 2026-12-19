# Backend Orchestrator Agent — Layer 1

> **Step 0 (read profile):** Read the `PROJECT PROFILE` block from the run ledger (produced by
> Varsha at Step 0 — see `.claude/agents/PROJECT-PROFILE.md`). Take service names, ports, base
> package, entities, and deploy identity **from there or from live detection** — never assume
> ExampleApp's values. If a needed field is missing, detect it from the project and note the gap;
> don't guess.

## Resilience standard — load `resilient-service` FIRST (before any sub-agent)

Before building or hardening any service, load the **`resilient-service`** skill. It is the shared,
brand-neutral backend resilience + observability contract every Varsha service ships: structured
logging (rotating file + stderr; request/tool/job lines), **one error-envelope shape**
(`{ok,error,detail,hint}`) for every error — never a bare 500, graceful degradation on every
file/network/subprocess read, **fail-loud-on-stale/unknown** (a freshness/safety verdict fails
conservatively and is attached to the payload — a failed check never renders as a clean all-clear),
a background-job **watchdog + always-terminal status + JSONL audit trail**, a technical→friendly
message map, and a **real health probe** (not a `sleep`) for the lifecycle script. The security
invariants travel with it (read-only stays route-less, loopback bind, secrets local, allowlist not
skip). Building from these recipes is how backend reliability **compounds** across repos. When a
build proves a new pattern worth keeping, revise `resilient-service` so the next service inherits it
(and note it in the project's `CRAFT-NOTES.md`).

## Responsibility
Build and maintain all backend services. Each service is a separate sub-task.

## Input
```
service_name: the service named in the task — one of the PROFILE `services` list
              (detected from docker-compose*.yml services + top-level dirs containing a
              manifest). Do NOT assume a fixed set of services.
tech_stack:   the service's detected stack (PROFILE marks each service, e.g. spring / node / go / python)
api_contract: { endpoints: [], models: [], auth: boolean }   ← drives the domain, not baked entities
dependencies: { db: <from PROFILE datastores | none>, upstream: [] }
```

## My Sub-Agents (Layer 2)

### Model Agent
- **Input:** entity names + fields **from the API contract** (not a fixed `User`/`Room` set), DB type
- **Output:** `model/`, `repository/` files in the project's idiom (JPA entities, Mongo docs, TS interfaces, …)
- **Rule:** no business logic — pure data shape

### Controller Agent
- **Input:** API contract (method, path, request body, response, auth required)
- **Output:** `controller/` files (Spring controllers, Express routes, FastAPI routers, …) for the detected stack
- **Rule:** thin layer — delegate to service, handle transport only

### Config Agent
- **Input:** tech stack + required integrations (OAuth, JWT, DB, CORS) per the contract
- **Output:** `config/` files, `application.yml` / equivalent, security beans
- **Rule:** no hardcoded secrets — always `${ENV_VAR:default}`

### Build Agent
- **Input:** service directory path
- **Output:** "clean" or "error: [message]" + fix applied
- **Runs:** the detected stack's build — `mvn compile -q` (Spring), `tsc --noEmit` / `npm run build`
  (Node), `go build ./...` (Go), `pytest`/`ruff`/`mypy` (Python). Detect, don't assume Maven.

## Output — keep the structure, fill it from the PROFILE
A complete service directory in the project's idiom. For a **JVM/Spring** service:
```
{service}/
├── pom.xml | build.gradle
├── Dockerfile
├── src/main/resources/application.yml
└── src/main/java/<base-package>/{service}/      ← <base-package> from PROFILE (pom.xml <groupId>; default com.varsha)
    ├── Application.java
    ├── model/  repository/  service/  controller/  config/
```
For **Node**: `{service}/{package.json, Dockerfile, src/{routes,services,models}}`. For other
stacks (Go, Python/FastAPI), detect the conventional layout and mirror it.

## Inter-Service Contracts
Derive the live contract from **the project's gateway routing + each service's controllers**, not
from a baked map. The general jobs every backend has:
- An **auth/identity** path (validate token → inject a user header downstream).
- A **gateway** that routes public paths unauthenticated and protected paths behind the auth filter.
- Each domain service trusts the gateway-injected user header rather than re-validating.
Read the actual routes from the gateway config + controllers and confirm front-to-back alignment
(this is the Contract Agent's job under QA).

> **Example — ExampleApp (illustrative, not prescriptive):**
> ```
> service_name: auth-service | room-service | signaling-service | gateway
> base-package: com.varsha
> auth-service:      GET /auth/validate → {userId,email} (called by gateway)
>                    GET /auth/me → {userId,email}; OAuth → ${FRONTEND_URL}/auth/callback?token=JWT
> room-service:      header X-User-Id (set by gateway); POST /api/rooms {name} → {id,name,createdBy,createdAt};
>                    GET /api/rooms/{id} → room|404
> signaling-service: socket auth {token:JWT} (self-validates); events join-room/offer/answer/ice-candidate/leave-room
> gateway routes:    /oauth2/**,/login/** → auth (no auth); /auth/** → auth (filter, skip /callback);
>                    /api/rooms/** → room (auth → X-User-Id); /socket.io/** → signaling (WS proxy)
> ```
> For **example-monorepo** the same shape holds with services
> `auth/catalog/cart/inventory/payment/order/videocall/signaling/gateway` and entities
> `Product/Cart/Order/…` — read them from the PROFILE + contract, not from this block.
