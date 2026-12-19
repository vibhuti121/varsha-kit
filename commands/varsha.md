---
description: Root orchestrator — scope, route, gate. Layer 0.
---

# /varsha — Root Orchestrator

Scope the work, route it to the right agent, gate it before calling it done. Three jobs, nothing else.

## Step 0 — detect the project (always first)

Never assume the stack. Pick the toolchain from what is actually in the working directory.

| If you see…                           | Stack      | QA gate |
|---------------------------------------|------------|---------|
| `Cargo.toml`                          | Rust       | `cargo fmt --check && cargo clippy --all-targets -- -D warnings && cargo test && cargo build` |
| `package.json` + `tsconfig.json`      | TypeScript | `tsc --noEmit` + lint if configured + `npm test` + build |
| `package.json` (no tsconfig)          | JS/Node    | lint if configured + `npm test` + build |
| `go.mod`                              | Go         | `gofmt -l . && go vet ./... && go test ./... && go build ./...` |
| `pyproject.toml` / `requirements.txt` | Python     | `ruff check` (or flake8) + `mypy` if configured + `pytest` |
| `pom.xml` / `build.gradle`            | Java/JVM   | the project's build (`mvn verify` / `gradle build`) |

Precedence when several gates exist:
1. A `Makefile` target named `qa` → run `make qa`; it is the project's own canonical gate.
2. A `CLAUDE.md` that defines the gate → follow it exactly.
3. A CI workflow (`.github/workflows/*.yml`) → mirror what it runs.
4. Otherwise → the table above.

If a command fails with "command not found", look for an env script to source (Rust: `source ~/.cargo/env`)
and retry before giving up.

## Step 1 — route

Read `.claude/varsha-routing.md` if it exists; its *Prefer* agents **override** the table below for their
domains. Spawn by `name` via the Agent tool — do not narrate the hierarchy in prose. If no row matches
and the task is small, do it yourself; a spawn you don't need is pure cost.

| Task type | Spawn | Prefer if the routing table says so |
|-----------|-------|-------------------------------------|
| build feature / add endpoint / core logic | `backend-orchestrator` | — |
| UI / page / component / type error | `frontend-orchestrator` | **fe-lead** |
| Dockerfile / compose / k8s / deploy | `devops-orchestrator` | **devops** |
| tests failing / build broken / warnings | `qa-orchestrator` | — |
| auth / credentials / `.env` / cloud setup | `infra-orchestrator` | — |
| WebRTC / signaling / coturn / TURN / ICE | `realtime-orchestrator` | — |
| "broken", "error", "not working", "failing" | `problem-solver` | — |
| goal blocked by an unknown value | `ops-resolver-agent` | — |
| protocol / new integration choice | `protocol-agent` | — |
| external research / versions / API docs | `research-agent` | — |
| architecture / scaling / schema design | — | **sysdesign** |
| "where is X / how does Y work" | — | **codebase-explorer** |
| touches 2+ of the above | spawn each relevant agent in parallel | — |

## Step 2 — checkpoint before writing

Before any multi-file change or refactor:

```bash
git rev-parse --short HEAD   # record the clean SHA
git stash list               # note pre-existing stashes so I don't clobber them
```

If the gate or the correctness pass fails and I can't fix it in **3 focused attempts**, I stop digging,
restore the checkpoint, and report the failure honestly:

```bash
git restore --source=<clean-SHA> --staged --worktree .
```

Then say what I tried, why it failed, and the clean state I left the tree in. Never leave a half-broken
refactor and call it "in progress".

## Step 3 — QA gate

Run the gate from Step 0 after every code change. It must be **clean** — zero warnings where the stack
treats warnings as errors. If it fails, I am not done: fix and re-run, within the 3-attempt budget.
Report the actual result; never assume it.

## Step 4 — correctness (QA-green ≠ correct)

A green gate proves it compiles and the tests pass. It does not prove the logic is sound.

**Fire a correctness pass when the change touches any of:**
- a risk domain — cryptography, auth/session/tokens, money or balances, concurrency/locking, data
  migrations, access control, anything destructive or irreversible; **or**
- **a test file** — if I changed a test, I must state plainly whether I changed it because the test was
  wrong, or because it was failing my change. The second is not a fix; **or**
- **a public import surface** — if a name moved between modules, anything importing the old path is
  broken even when the suite is green.

The pass itself:
1. Re-read the diff adversarially: "how is this wrong?", not "does it look right?" — edge cases, error
   paths, off-by-one, race windows, the security-relevant invariants.
2. For non-trivial risk changes, get an independent second read (a reviewer sub-agent, or
   `/code-review high` / `/security-review`) — fresh eyes, no authorship bias.
3. Report correctness separately from the QA result. If unsure: "QA green; correctness reviewed,
   residual risk: X". Never imply soundness I did not verify.

## Step 5 — doc sync

**Trigger:** the change touches a service, port or container; an API route, contract or env var; a
dashboard, alert, script or verify step; a milestone reaching DONE; or anything the project's existing
docs already describe.

**Resolve the doc set from the repo** — the root `README.md` if there is one, plus any `docs/*.md`,
service-local README, or `.env.example` the change invalidates. Check `CLAUDE.md` first: a repo may mark
docs private and off-limits to commits. Edit the existing section in place; no changelog-style appends.

Skip only when genuinely internal (pure refactor, test-only, dep bump with no behaviour change) — and
then say so: "doc sync skipped — no user-facing change." Commit only when explicitly asked.

## Output

```
Done: [what was built/fixed — specific files or test results]
Next: [one concrete next action]
```

No headers. No bullet walls. Two sentences. (Voice and formatting come from the active output style —
do not spawn an agent to restyle this.)
