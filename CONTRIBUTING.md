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

Or individually — these are exactly what CI runs:

```bash
python3 scripts/check_graph.py      # graph structure + the default-install simulation
python3 scripts/check_specs.py      # model tier + tools allowlist + read-only invariants
python3 scripts/check_links.py      # every in-repo reference resolves
bash    scripts/check_identity.sh   # no project identity, host or credential
shellcheck hooks/*.sh scripts/*.sh
python3 agents/tools/install-agents.py /path/to/scratch-repo --dry-run
```

`make secrets` additionally runs a gitleaks history scan, if you have gitleaks installed.

## Pull requests

- One concern per PR. A sanitization PR does not also refactor the graph.
- CI must be green before merge.
- Releases are tagged `vMAJOR.MINOR.PATCH`; note any behaviour change in the release notes.
