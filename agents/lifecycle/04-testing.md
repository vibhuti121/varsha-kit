# Phase 04 — Testing Agent

> **Step 0 (read profile):** This lifecycle stage reads the `PROJECT PROFILE` from the run ledger.
> Services, stacks, ports, entities, and deploy identity come from there (or live detection) —
> never assume ExampleApp's. Spawn one unit-test agent **per service in the PROFILE `services`
> list**, using that service's stack test framework. See `.claude/agents/PROJECT-PROFILE.md`.

**Layer:** 1 (Orchestrator)
**Triggered by:** Development phase completing all source files

## Inputs
| Input | Source |
|-------|--------|
| All source files | Development agent |
| `specs/api-contracts.md` | Architecture agent |
| `specs/requirements.md` | Requirements agent |

## Test Pyramid

```
        ┌──────────┐
        │   E2E    │  tests/e2e/  (Playwright)
        ├──────────┤
        │Integration│ tests/integration/
        ├──────────┤
        │   Unit   │  Per-service test dirs
        └──────────┘
```

## Sub-agents Spawned

### Unit Test Agents (parallel) — one per PROFILE service
Pick the framework from each service's detected stack; the test dir is that stack's convention.
| Agent | Framework | Files |
|-------|-----------|-------|
| `<service>`-unit | `<stack test framework>` (Node/TS → Jest+ts-jest; JVM/Spring → JUnit5+Mockito; Go → `go test`; Python → pytest) | `<service>/src/test/` or `<service>/src/__tests__/` (stack convention) |

### Integration Test Agent
| Scope | Tool | Files |
|-------|------|-------|
| API contract tests (drive from `specs/api-contracts.md`) | the stack's contract/HTTP test tool (e.g. REST-assured / Supertest / pytest+httpx) | `tests/integration/` |

### TypeScript Check Agent (only for services with a TS stack)
| Scope | Tool |
|-------|------|
| each TS service / frontend in the PROFILE | `tsc --noEmit` |

## Per-service Test Requirements
For each PROFILE service, cover the units it actually owns (from its source + the API contract):
- **Domain/business layer:** create/read/update happy paths + at least one error path per method;
  ID assignment and field-setting; lookups present/absent.
- **Transport/controller layer:** each contract endpoint's success status + the documented error
  statuses (e.g. 201/400, 200/404, 401 on protected routes).
- **Auth/token layer (where present):** generate/validate happy path, expired, tampered, malformed, empty.
- **Realtime layer (only when PROFILE `realtime: yes`):** session/room join, leave, peer-lookup,
  find-by-connection; socket auth across valid/expired/tampered/malformed/empty.

## Outputs
| Output | Location |
|--------|----------|
| Unit test files | Per-service `src/test/` or `src/__tests__/` (stack convention) |
| Integration test files | `tests/integration/` |
| Coverage reports | `*/coverage/` or `*/target/site/jacoco/` (per stack) |

## Acceptance Gate
- All unit tests pass (each in its stack's runner — detect, don't assume one framework)
- TypeScript compilation clean (for TS services)
- Integration tests pass against the local Docker Compose stack

> **Example — ExampleApp (illustrative, not prescriptive):**
> | Agent | Framework | Files |
> |-------|-----------|-------|
> | signaling-unit | Jest + ts-jest | `signaling-service/src/__tests__/` |
> | auth-unit | JUnit5 + Mockito | `auth-service/src/test/` |
> | room-unit | JUnit5 + Mockito | `room-service/src/test/` |
>
> - **signaling-service (Jest):** roomManager join/leave/getOthers/findRoomBySocket; auth valid/expired/tampered/malformed/empty.
> - **auth-service (JUnit5):** JwtService generate/validate happy/expired/tampered; AuthController /health, /auth/validate success/401, /auth/me.
> - **room-service (JUnit5):** RoomService create (UUID assigned, fields set), findById present/absent; RoomController POST 201/400, GET 200/404.
>
> For another project, derive the service set, frameworks, and per-unit cases from the PROFILE +
> contract — not from this block.
