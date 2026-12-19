# Phase 02 — Architecture Agent

> **Step 0 (read profile):** This lifecycle stage reads the `PROJECT PROFILE` from the run ledger.
> Services, stacks, ports, entities, and deploy identity come from there (or live detection) —
> never assume ExampleApp's. See `.claude/agents/PROJECT-PROFILE.md`.

**Layer:** 1 (Orchestrator)
**Triggered by:** Requirements phase completing specs/requirements.md

## Inputs
| Input | Source |
|-------|--------|
| `specs/requirements.md` | Requirements agent |
| Tech stack preferences | User / Layer 0 |

## Process
1. Identify bounded contexts → map to services
2. Choose storage per service (relational vs document vs in-memory)
3. Design auth flow end-to-end
4. Draw network topology (Docker → K8s path)
5. Define inter-service contracts (REST + WebSocket events)
6. Document technology decisions with rationale

## Outputs
| Output | Destination | File |
|--------|-------------|------|
| System architecture | All orchestrators | `specs/architecture.md` |
| API contracts | Backend orchestrator | `specs/api-contracts.md` |
| Data models | Backend orchestrator | Inline in architecture.md |

## Deliverable Format
- ASCII diagram of request flows
- Component table: service → responsibility → state type → storage
- Auth sequence steps numbered 1..N
- Data models as SQL DDL / JSON schema / TypeScript interface

## Key Decisions to Capture
- Why each storage engine was chosen
- Why each protocol was chosen (REST vs WebSocket vs SSE)
- Stateless vs stateful boundaries
- What is in-scope for Phase 1 (Docker Compose) vs Phase 2 (K8s)

## Sub-agents Spawned
| Sub-agent | Task |
|-----------|------|
| Data Model Agent | Design schemas for each service |
| API Contract Agent | Write OpenAPI-style endpoint specs |
