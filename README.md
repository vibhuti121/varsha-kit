# varsha-kit (portable)

A stack-agnostic Claude Code agent kit: a trimmed root orchestrator, 54 generic subagent specs, two
enforcement hooks, and an output style. Sanitized for use in any repo — no personal accounts, hosts,
keys or project identity inside.

## What is actually in here

| Path | What it is |
|---|---|
| `commands/varsha.md` | the root orchestrator (v2, ~119 lines) — scope, route, gate |
| `agents/` | 54 specs + `graph.json` — 48 install by default (7 orchestrators, 33 specialists, 8 micro) |
| `agents/optional/realtime/` | 6 WebRTC / TURN / signaling specs; **not installed** unless `--with-realtime` |
| `docs/lifecycle/` | 8 SDLC phase playbooks — **documentation**, not installable agents |
| `agents/tools/install-agents.py` | generates spawnable frontmatter from `graph.json` into a target repo |
| `hooks/guard-test-edits.sh` | asks before a test file is edited |
| `hooks/record-checkpoint.sh` | records the clean SHA before the first write of a session |
| `output-styles/founder.md` | voice and formatting, with no sub-agent round-trip |
| `settings-fragment.json` | the hooks block to merge into `~/.claude/settings.json` |
| `PROJECT-PROFILE.md` | the runtime parameterization layer every spec reads at Step 0 |
| `docs/SCOPE.md` | who it is for, who it is not for, and the measured result |
| `docs/GENERALIZATION.md` | the six rules that keep a spec stack-agnostic |

## Install

Clone it anywhere — nothing in the kit assumes a particular location.

```bash
git clone https://github.com/vibhuti121/varsha-kit.git
cd varsha-kit
export KIT="$PWD"
```

The command, output style and hooks are **user-level**:

```bash
mkdir -p ~/.claude/commands ~/.claude/output-styles ~/.claude/hooks
cp "$KIT/commands/varsha.md"       ~/.claude/commands/
cp "$KIT/output-styles/founder.md" ~/.claude/output-styles/
cp "$KIT/hooks/"*.sh               ~/.claude/hooks/
chmod +x ~/.claude/hooks/*.sh
# then merge settings-fragment.json's "hooks" block into ~/.claude/settings.json
```

The agent fleet is installed **per repo**, not globally:

```bash
python3 "$KIT/agents/tools/install-agents.py" /path/to/repo --dry-run
python3 "$KIT/agents/tools/install-agents.py" /path/to/repo
```

That writes **48** agents plus `PROJECT-PROFILE.md` into `/path/to/repo/.claude/agents/`. Every
spec's Step 0 points at `.claude/agents/PROJECT-PROFILE.md`, so the profile has to travel with the
agents — the installer copies it for you.

The 6 realtime specs (WebRTC, TURN/ICE, signaling, session state) are skipped unless the project
actually has a realtime surface — `coturn/`, a `socket.io` dependency, `RTCPeerConnection` in `src`,
or a signaling / videocall service:

```bash
python3 "$KIT/agents/tools/install-agents.py" /path/to/repo --with-realtime   # 54 agents
```

Re-running overwrites the generated copies and never touches the kit's own specs. If a spec moved
between kit versions, the old generated copy is still there and still spawnable — the installer
reports those and `--prune` deletes them. Only files whose `name:` is a kit agent are ever
considered, so a project's own agents are never touched.

## Read this before you expect it to help

These come from 16 benchmarked runs (`plain Claude Code` vs `/varsha`), not from intuition.

- **On a small or fresh repo the layer loses.** Measured: plain 5/5 on hidden verifiers, varsha 4/5,
  at +85% cost and +73% wall time. If the fleet is not installed, routing degrades to narration.
- **The win is the explorer, not the prompt.** On a large legacy codebase the only finding the plain
  arm missed came from a `codebase-explorer` subagent — which costs **$0.0056** a run because it
  declares `model: haiku`. The 338-line prompt it replaced cost $0.071 an invocation and found nothing.
- **Write a repo-local explorer.** The highest-value thing you can add is one read-only navigator for
  *your* codebase (`model: haiku`, `tools: Read, Bash`) plus a codemap for it to read first.
- **Declare `model:` on every agent.** An agent with no `model:` inherits the default (Opus). A
  formatting-only agent on Opus cost ~$0.245 a call; the same work on Haiku costs ~$0.007.
- **Prose is a suggestion; a mechanism is enforcement.** The prompt's "behaviour must not change" did
  not stop a run from editing a test to green its own refactor. `hooks/guard-test-edits.sh` does.
- **Claude Code ignores `Agent(child1,child2)`.** Containment comes from the `tools:` allowlist, which
  is enforced. The installer now emits plain `Agent`.

## Caveats
- `n=1` per benchmark cell, across 7 tasks and 2 repos. The ~1.3x coverage gain on a large codebase was
  measured once.
- The hooks are written and smoke-tested but have not yet been measured over a full task set.
- Agent specs still carry example text from the project they were written against. It is illustrative,
  not functional — but read a spec before trusting it in a new stack.
