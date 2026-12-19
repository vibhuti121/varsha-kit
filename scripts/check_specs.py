#!/usr/bin/env python3
"""Invariants on what install-agents.py will actually emit.

The kit's spec markdown is deliberately frontmatter-free; `name`, `description`, `model` and
`tools` are generated from graph.json. So the invariants are checked against the graph and the
generated frontmatter, not against the markdown.

  1. Every spawnable node DECLARES a model tier. Checked on the raw `model` key, never on a
     resolved value - an earlier version checked the resolved value, which a fallback made
     impossible to fail, and 9 agents documented as haiku were installing as sonnet.
  2. Every spawnable node declares a non-empty tools allowlist. An omitted `tools:` line grants
     the subagent every tool, Write and Edit included - the inverse of the intended deny.
  3. An agent named in rules.read_only_agents declares no write tool.
  4. No node declares Agent by hand; the installer adds it from reportees.
  5. Generated names are unique, and the generated frontmatter carries model and tools.
"""
import json
import sys
from pathlib import Path
from importlib.machinery import SourceFileLoader

ROOT = Path(__file__).resolve().parent.parent

installer = SourceFileLoader(
    "install_agents", str(ROOT / "agents" / "tools" / "install-agents.py")
).load_module()

KNOWN_MODELS = {"haiku", "sonnet", "opus"}
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

errors: list[str] = []


def main() -> int:
    graph = json.loads((ROOT / "agents" / "graph.json").read_text())

    read_only = graph["rules"].get("read_only_agents")
    if not read_only:
        print("FAIL  rules.read_only_agents is missing - it is the source of truth for which "
              "agents never write")
        return 1
    read_only = set(read_only)

    all_ids = {n["id"] for n in graph["nodes"]}
    for rid in sorted(read_only - all_ids):
        errors.append(f"rules.read_only_agents names `{rid}`, which is not a node")

    names: list[str] = []
    tiers: dict[str, int] = {}

    for node in graph["nodes"]:
        nid = node["id"]
        if not node.get("spec"):
            continue  # `user` / `varsha`: not installed as subagents
        names.append(nid)

        declared_model = node.get("model")
        if not declared_model:
            errors.append(f"{nid}: declares no `model` - it would inherit the default (Opus)")
        elif declared_model not in KNOWN_MODELS:
            errors.append(f"{nid}: unknown model `{declared_model}`")
        else:
            tiers[declared_model] = tiers.get(declared_model, 0) + 1

        tools = set(node.get("tools") or [])
        if not tools:
            errors.append(
                f"{nid}: declares no tools - an omitted `tools:` line grants ALL tools"
            )
        if "Agent" in tools:
            errors.append(f"{nid}: declares Agent in tools; the installer adds it from reportees")

        if nid in read_only:
            bad = tools & WRITE_TOOLS
            if bad:
                errors.append(
                    f"{nid}: rules.read_only_agents says it never writes, but it declares "
                    f"{sorted(bad)}"
                )

        try:
            fm = installer.build_frontmatter(node)
        except SystemExit as exc:
            errors.append(f"{nid}: installer refuses to generate frontmatter - {exc}")
            continue
        for key in ("model: ", "tools: "):
            if f"\n{key}" not in fm:
                errors.append(f"{nid}: generated frontmatter has no `{key.strip()}` line")

    dupes = {n for n in names if names.count(n) > 1}
    for d in sorted(dupes):
        errors.append(f"duplicate generated name: {d}")

    if errors:
        for e in errors:
            print(f"FAIL  {e}")
        return 1

    tier_str = ", ".join(f"{v} {k}" for k, v in sorted(tiers.items()))
    print(f"ok  {len(names)} spawnable specs: every tier declared ({tier_str}), every tools list "
          f"explicit, {len(read_only)} read-only agents cannot write")
    return 0


if __name__ == "__main__":
    sys.exit(main())
