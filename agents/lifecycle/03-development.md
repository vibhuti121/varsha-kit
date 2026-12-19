# Phase 03 — Development Agent

> **Step 0 (read profile):** This lifecycle stage reads the `PROJECT PROFILE` from the run ledger.
> Services, stacks, ports, entities, base package, and deploy identity come from there (or live
> detection) — never assume ExampleApp's. Spawn one backend/frontend/realtime sub-tree **per
> service in the PROFILE `services` list**, in that service's detected stack. See
> `.claude/agents/PROJECT-PROFILE.md`.

**Layer:** 1 (Orchestrator)
**Triggered by:** Architecture phase completing specs/architecture.md + specs/api-contracts.md

## Inputs
| Input | Source |
|-------|--------|
| `specs/architecture.md` | Architecture agent |
| `specs/api-contracts.md` | Architecture agent |
| `specs/requirements.md` | Requirements agent |

## Sub-agents Spawned (all run in parallel)
Spawn the matching sub-tree for **each service in the PROFILE `services` list**, keyed to that
service's detected stack. The role templates below are stack-idiomatic — the **paths come from the
project's actual layout** (e.g. `<service>/src/main/java/<base-package>/...` for a JVM/Spring
service, `<service>/src/...` for Node/Go/Python). `<base-package>` = PROFILE `base-package`
(detected from `pom.xml <groupId>`; default `com.varsha`).

### Backend sub-tree — per JVM/Spring service
| Sub-agent | Domain | Output |
|-----------|--------|--------|
| Model Agent | Entity/Document classes (entities from the API contract) | `<service>/src/main/java/<base-package>/**/model/` |
| Repository Agent | Spring Data interfaces | `<service>/src/main/java/<base-package>/**/repository/` |
| Service Agent | Business logic | `<service>/src/main/java/<base-package>/**/service/` |
| Controller Agent | REST endpoints (routes from the API contract) | `<service>/src/main/java/<base-package>/**/controller/` |
| Config Agent | Security, CORS, OAuth | `<service>/src/main/java/<base-package>/**/config/` |
| Build Agent | build manifest, Dockerfile | `<service>/pom.xml`\|`build.gradle`, `<service>/Dockerfile` |

For a **Node/Go/Python** service, swap to that stack's idiom (e.g. Node →
`<service>/src/{routes,services,models}` + `package.json`; FastAPI → `app/{routers,services,models}`).

### Frontend sub-tree — per frontend service (e.g. PROFILE `frontend(react)`, `admin-app(react)`)
| Sub-agent | Domain | Output |
|-----------|--------|--------|
| Router Agent | app entry, routes | `<frontend>/src/App.tsx` (or framework equivalent) |
| Pages Agent | the views named in requirements/contract | `<frontend>/src/pages/` |
| Hooks Agent | reusable hooks (realtime hooks only when PROFILE `realtime: yes`) | `<frontend>/src/hooks/` |
| Auth Agent | token storage utils | `<frontend>/src/auth.ts` |
| Config Agent | env-based config | `<frontend>/src/config.ts` |
| Styles Agent | CSS files | `<frontend>/src/**/*.css` |

### Realtime/Signaling sub-tree — only when PROFILE `realtime: yes`
Operate on the project's actual signaling service (the `*signaling*` service in the PROFILE).
| Sub-agent | Domain | Output |
|-----------|--------|--------|
| Server Agent | Socket.io setup, auth middleware | `<signaling-service>/src/index.ts` |
| Handler Agent | WebRTC event handlers | `<signaling-service>/src/handlers/` |
| RoomManager Agent | In-memory session/room state | `<signaling-service>/src/<state-module>.ts` |

## Sequencing Rules
1. Model/Repository before Service before Controller
2. Auth/security config before all other framework security config (Spring Security, etc.)
3. Hooks before Pages (hooks are imported by pages)
4. All services before gateway config

## Outputs
All source files for **every service in the PROFILE `services` list** (in each service's idiom).

## Acceptance Gate
Run the build/typecheck appropriate to **each service's detected stack** — detect, don't assume Maven:
- **Node/TS** services → `tsc --noEmit` and/or `npm run build`
- **JVM/Spring** services → `mvn compile` (or `gradle build`)
- **Go** → `go build ./...`; **Python** → `pytest`/`ruff`/`mypy`
- All health endpoints respond

> **Example — ExampleApp (illustrative, not prescriptive):**
> Services `auth-service`, `room-service`, `signaling-service`, `gateway`, `frontend`;
> base package `com.varsha`; entities `User`/`Room`; frontend pages Login/Home/Room/Callback;
> hooks `useWebRTC`/`useBackgroundBlur`; signaling state `roomManager.ts`. Gates: `tsc --noEmit`
> for frontend + signaling-service, `mvn compile` for auth-service + room-service. For another
> project, read its service set, entities, and gates from the PROFILE + contract — not this block.
