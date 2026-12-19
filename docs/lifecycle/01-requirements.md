# Phase 01 — Requirements Agent

> **Step 0 (read profile):** This lifecycle stage reads the `PROJECT PROFILE` from the run ledger.
> Services, stacks, ports, entities, and deploy identity come from there (or live detection) —
> never assume ExampleApp's. See `.claude/agents/PROJECT-PROFILE.md`.

**Layer:** 1 (Orchestrator)
**Triggered by:** Layer 0 (Varsha root) with a product idea description

## Inputs
| Input | Source | Format |
|-------|--------|--------|
| Product idea | User / Layer 0 | Natural language paragraph |
| Stakeholders | User | List of user roles |
| Constraints | User | Tech stack, timeline, out-of-scope items |

## Process
1. Decompose idea into user stories using **US-XX** format
2. Write acceptance criteria (Given/When/Then) for each story
3. Mark MVP vs Phase 2 scope
4. Identify integration contracts needed (what APIs will be required)
5. Flag ambiguities back to Layer 0 before writing final spec

## Outputs
| Output | Destination | File |
|--------|-------------|------|
| User stories + ACs | Architecture agent | `specs/requirements.md` |
| API surface hints | Backend orchestrator | Inline in requirements.md |
| Out-of-scope list | All orchestrators | Inline in requirements.md |

## Deliverable Format (specs/requirements.md)
```
## User Stories
### US-01 — <Title>
**As a** <role>, **I want to** <action>, **so that** <benefit>
**Acceptance Criteria:**
- Given ... When ... Then ...
**Scope:** MVP | Phase 2
```

## Failure Modes
- Ambiguous requirement → ask Layer 0 before proceeding
- Missing actor → default to "authenticated user"
- Conflicting requirements → flag both and request resolution

## Sub-agents Used
None — Requirements agent is a single-step research + write task.
