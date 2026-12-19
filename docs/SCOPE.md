# Scope

What `varsha-kit` is, what it is not, and what the evidence actually supports.

## Who it is for

Engineers running Claude Code on a **large, multi-service codebase** who want:

- a single entry command that scopes a task, routes it, and gates the finish;
- a fleet of narrow, cheap subagents with explicit `model:` and `tools:` declarations;
- two enforcement hooks that are mechanisms rather than prose.

## Who it is not for

Small, fresh, or single-stack repos. This is measured, not a disclaimer — see below.

## The honest result

From 16 benchmarked runs (`plain Claude Code` vs `/varsha`), Claude Code 2.1.353, same model both
arms, hidden verifiers kept outside the repo.

| Setting | Verdict |
|---|---|
| Toy repo, 6 tasks x 2 arms (12 runs) | **plain wins**: 5/5 vs 4/5 on hidden verifiers, at **+85% cost** and **+73% wall time** |
| Real repo, fleet installed (4 runs) | **kit wins**: only arm of four to find a live architecture violation, for +$0.65 |

So the rule is **split by repo**, not "install everywhere".

### What actually carries the win

- **The explorer, not the prompt.** The one finding the plain arm missed came from a read-only
  `codebase-explorer` subagent costing **$0.0056** a run, because it declares `model: haiku`. The
  338-line prompt it replaced cost **$0.071** an invocation and found nothing.
- **Declare `model:` on every agent.** No `model:` means the default (Opus). A formatting-only agent
  on Opus cost ~**$0.245** a call; the same work on Haiku costs ~**$0.007**.
- **Prose is a suggestion; a mechanism is enforcement.** The prompt's "behaviour must not change" did
  not stop a run from editing a test so its own refactor would pass. `hooks/guard-test-edits.sh` does.

### What was removed because it did not work

These were in the original 338-line command and are **gone** from the 119-line version here:

| Removed | Why |
|---|---|
| Execution Ledger | Premise was `TodoWrite`, which is absent from this build. Dead text, billed every turn. |
| `Agent(child1,child2)` containment | Claude Code ignores the parenthesised list. Containment comes from the `tools:` allowlist, which *is* enforced. |
| 30k context budget / fresh-eyes | Native auto-compact already does it. |
| Style-translator hop | ~54% of the measured premium, for formatting only. Use a native output style. |
| QA gate | Redundant — plain Claude Code ran `make qa` just as often (5/6 both arms). |

## Limits you should hold against it

- **n=1 per benchmark cell.** The cost and time gap was consistent across 12 runs, but the single
  task failure and the single architecture find are each one observation and could be variance.
- Routing variance was measured across **3 runs only**, and was **non-deterministic**: the arm with
  the strongest CLAUDE.md hint spawned nothing; the weakest spawned the agent.
- The hooks are written and smoke-tested but **have not been measured over a full task set**.
- SWE-bench Verified Mini was **not** run.
- Agent specs carry illustrative example text from the projects they were written against. It is
  marked as illustrative and is not functional — but read a spec before trusting it in a new stack.

## Known gaps

- The **8 SDLC phase playbooks** in `docs/lifecycle/` are documentation, not agents: nothing in the
  kit can spawn them. Five of the eight overlap an agent that already installs. See
  `docs/lifecycle/README.md` for the open design question.
- `hooks-agent` is named as though it writes React hooks generally; it only writes realtime media
  hooks, and lives in `agents/optional/realtime/`. Renaming it would change its `name:`, which a
  project routing table may reference.

## Non-goals

- Not a replacement for Claude Code's native agent selection.
- Not a productivity claim. On small work it is slower and dearer, and this repo says so.
- Not a secrets manager, a deploy tool, or a cloud-provisioning script.
