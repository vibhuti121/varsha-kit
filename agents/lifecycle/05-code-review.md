# Phase 05 — Code Review Agent

> **Step 0 (read profile):** This lifecycle stage reads the `PROJECT PROFILE` from the run ledger.
> Services, stacks, ports, entities, and deploy identity come from there (or live detection) —
> never assume ExampleApp's. Apply stack-specific checks only to the stacks the PROFILE actually
> lists, and realtime checks only when PROFILE `realtime: yes`. See `.claude/agents/PROJECT-PROFILE.md`.

**Layer:** 1 (Orchestrator)
**Triggered by:** Testing phase — all tests passing

## Inputs
| Input | Source |
|-------|--------|
| All source files | Development agent |
| Test results | Testing agent |
| `specs/api-contracts.md` | Architecture agent |

## Review Checklist

### Security
- [ ] No secrets hardcoded in source
- [ ] Auth token (JWT/session) validated on every protected route
- [ ] SQL/NoSQL injection not possible (parameterised queries / ORM, e.g. Spring Data)
- [ ] CORS restricted to known origins
- [ ] Auth header stripped before forwarding to internal services (gateway, if PROFILE has one)
- [ ] Gateway-injected user header (e.g. `X-User-Id`) trusted from gateway only — not accepted from client

### Correctness
- [ ] All API contracts in specs/api-contracts.md implemented
- [ ] Error responses return correct HTTP status codes
- [ ] *(realtime only — PROFILE `realtime: yes`)* ICE candidate buffering handles race conditions
- [ ] *(realtime only — PROFILE `realtime: yes`)* connection disconnect triggers session/room cleanup

### Code Quality
- [ ] No unused imports or dead code
- [ ] Service layer has no transport types (e.g. no `HttpServletRequest` in a Spring service)
- [ ] Controllers delegate to services — no business logic in controllers
- [ ] *(TS stacks)* TypeScript strict mode — no `any` in hooks or pages
- [ ] *(JS/TS frontend)* No `console.log` left in production frontend code

### Test Quality
- [ ] Unit tests cover happy path and at least one error path per method
- [ ] No mocking of the class under test
- [ ] Test names describe behaviour, not implementation

## Outputs
| Output | Format |
|--------|--------|
| Review findings | Inline code comments or `review-findings.md` |
| LGTM signal | Boolean — proceed to CI/CD phase |

## Sub-agents Spawned
| Agent | Task |
|-------|------|
| Security Reviewer | Scan for OWASP top-10 patterns |
| Contract Verifier | Compare implemented endpoints vs api-contracts.md |

## Failure Modes
- Critical security issue → block CI/CD, report to Layer 0
- Minor style issue → note but do not block
- Missing endpoint → return to Development agent for that endpoint only
