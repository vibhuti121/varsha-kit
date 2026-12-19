# SDLC phase playbooks

Eight documents, one per phase: requirements, architecture, development, testing, code review,
CI/CD, deploy, monitor. Each gives the phase's inputs, process, outputs and hand-off.

## Status: documentation, not agents

Read this before you rely on them.

These files describe themselves as "**Layer 1 (Orchestrator)**, triggered by Layer 0", and the
README used to count them among the kit's installable specs. They are **not** agents:

- no node in `agents/graph.json` references them, so `agents/tools/install-agents.py` has never
  installed them;
- `commands/varsha.md` has no notion of a phase at all — no phase map, no routing to one;
- so nothing in the kit can spawn them, and nothing ever has.

They moved from `agents/lifecycle/` to `docs/lifecycle/` to stop implying otherwise.
`scripts/check_graph.py` now fails on any file under `agents/` that no graph node references, so
the gap cannot reappear silently.

## They are still worth reading

As a human playbook they are sound: each phase names what it needs, what it produces, and who it
hands to. Use them to plan a greenfield build, or to check that a phase has not been skipped.

## The open question

Five of the eight overlap an agent that already exists and already installs:

| Phase | Existing agent |
|---|---|
| 02 architecture | `architecture-agent` |
| 03 development | `backend-orchestrator`, `frontend-orchestrator` |
| 04 testing | `qa-orchestrator` |
| 06 CI/CD | `devops-orchestrator` |
| 07 deploy | `devops-orchestrator` |

Three do not: **01 requirements**, **05 code review**, **08 monitor**.

Making all eight spawnable would put two agents in the routing table for the same job, and agent
selection is already measurably non-deterministic (`docs/SCOPE.md`). Promoting only the three
without an equivalent is the smaller, more defensible change — but it is a design decision about
what the kit is for, not a cleanup, so it is left open rather than taken quietly.
