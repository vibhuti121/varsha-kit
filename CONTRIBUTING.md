# Contributing

## Ground rules

1. **Every agent spec declares `model:` and `tools:`.** An agent with no `model:` inherits Opus. A
   read-only agent that declares write tools is a bug.
2. **No project identity.** No real hostnames, IPs, account names, bucket names, brand names or
   business rules. Example blocks use `ExampleApp` / `example-monorepo` and are prefixed
   `> **Example — ExampleApp (illustrative, not prescriptive):**`.
3. **No secrets, ever** — not in examples, not in defaults. CI fails the build on a secret hit.
4. **Claims need evidence.** If you add a line saying the kit does something, say where it was
   measured. Unmeasured claims belong in `docs/SCOPE.md` under limits, not in the README.
5. **Mechanisms over prose.** If a rule matters, enforce it with a hook or a `tools:` allowlist.

## Local checks

```bash
make check          # everything CI runs
```

Or individually:

```bash
python3 -m py_compile agents/tools/install-agents.py
python3 -c "import json; json.load(open('agents/graph.json'))"
python3 scripts/check_links.py
bash scripts/check_identity.sh
shellcheck hooks/*.sh scripts/*.sh
python3 agents/tools/install-agents.py /tmp/scratch-repo --dry-run
```

## Pull requests

- One concern per PR. A sanitization PR does not also refactor the graph.
- CI must be green before merge.
- Releases are tagged `vMAJOR.MINOR.PATCH`; note any behaviour change in the release notes.
