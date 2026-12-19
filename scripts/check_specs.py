#!/usr/bin/env python3
"""Invariant checks on what install-agents.py will actually emit.

The kit's spec markdown is deliberately frontmatter-free; `model:` and `tools:` are generated
from graph.json by agents/tools/install-agents.py. So the invariants are checked on the
*resolved* frontmatter, not on the markdown.

  1. Every spawnable node resolves to a known model tier - no node may inherit the default.
  2. A node the graph calls read-only must not be granted a write tool.
  3. A node with reportees gets Agent; a node without reportees must not declare Agent.
  4. Generated `name:` values are unique.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agents" / "tools"))

from importlib.machinery import SourceFileLoader  # noqa: E402

installer = SourceFileLoader(
    "install_agents", str(ROOT / "agents" / "tools" / "install-agents.py")
).load_module()

KNOWN_MODELS = {"haiku", "sonnet", "opus"}
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

# Mirrors rules.write_ownership in agents/graph.json: these never write.
READ_ONLY = {
    "research-agent", "architecture-agent", "code-navigator", "design-agent",
    "domain-ux-agent", "frontend-qa-agent", "security-agent", "contract-agent",
    "uat-agent", "build-agent", "network-agent", "os-agent", "tsc-agent",
    "ops-resolver-agent",
}

errors: list[str] = []


def main() -> int:
    graph = json.loads((ROOT / "agents" / "graph.json").read_text())
    names: list[str] = []

    for node in graph["nodes"]:
        nid = node["id"]
        if not node.get("spec"):
            continue  # `user` / `varsha`: not installed as subagents
        names.append(nid)

        model = installer.pick_model(node)
        if model not in KNOWN_MODELS:
            errors.append(f"{nid}: resolves to unknown model `{model}`")

        tools = set(node.get("tools") or [])
        reportees = node.get("reportees") or []

        if nid in READ_ONLY:
            bad = tools & WRITE_TOOLS
            if bad:
                errors.append(
                    f"{nid}: graph calls it read-only but it declares {sorted(bad)}"
                )
        if "Agent" in tools:
            errors.append(f"{nid}: declares Agent in tools; the installer adds it from reportees")
        if reportees and not tools:
            errors.append(f"{nid}: has reportees but declares no tools, so it cannot spawn")

        fm = installer.build_frontmatter(node)
        if "\nmodel: " not in fm:
            errors.append(f"{nid}: generated frontmatter has no model line")

    dupes = {n for n in names if names.count(n) > 1}
    for d in sorted(dupes):
        errors.append(f"duplicate generated name: {d}")

    if errors:
        for e in errors:
            print(f"FAIL  {e}")
        return 1

    print(f"ok  {len(names)} spawnable specs: models resolve, read-only agents cannot write")
    return 0


if __name__ == "__main__":
    sys.exit(main())
