#!/usr/bin/env python3
"""Structural checks on agents/graph.json.

Fails the build if the graph is internally inconsistent: duplicate ids, dangling
reportee/boss/edge references, or a `spec:` pointing at a file that is not in the repo.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPH = ROOT / "agents" / "graph.json"

errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def main() -> int:
    try:
        graph = json.loads(GRAPH.read_text())
    except Exception as exc:  # noqa: BLE001 - want the message, not the class
        print(f"FAIL  agents/graph.json does not parse: {exc}")
        return 1

    for key in ("description", "nodes", "edges", "rules"):
        if key not in graph:
            err(f"top-level key missing: {key}")
    if errors:
        for e in errors:
            print(f"FAIL  {e}")
        return 1

    nodes = graph["nodes"]
    ids: list[str] = []
    for i, node in enumerate(nodes):
        nid = node.get("id")
        if not nid:
            err(f"nodes[{i}] has no id")
            continue
        ids.append(nid)
        for key in ("label", "role", "layer"):
            if key not in node:
                err(f"{nid}: missing required key `{key}`")

    dupes = {i for i in ids if ids.count(i) > 1}
    for d in sorted(dupes):
        err(f"duplicate node id: {d}")

    known = set(ids)

    for node in nodes:
        nid = node.get("id")
        if not nid:
            continue
        for r in node.get("reportees") or []:
            if r not in known:
                err(f"{nid}: reportee `{r}` is not a node")
        boss = node.get("boss")
        if boss is not None and boss not in known:
            err(f"{nid}: boss `{boss}` is not a node")
        if boss and nid not in (
            next((n.get("reportees") or [] for n in nodes if n.get("id") == boss), [])
        ):
            err(f"{nid}: boss `{boss}` does not list it as a reportee")
        spec = node.get("spec")
        if spec and not (ROOT / spec).is_file():
            err(f"{nid}: spec `{spec}` does not exist")

    for i, edge in enumerate(graph["edges"]):
        for end in ("from", "to"):
            if edge.get(end) not in known:
                err(f"edges[{i}]: `{end}` = {edge.get(end)!r} is not a node")
        if not edge.get("type"):
            err(f"edges[{i}]: missing `type`")

    specs = {ROOT / n["spec"] for n in nodes if n.get("spec")}
    on_disk = {p for p in (ROOT / "agents").rglob("*.md") if p.name != "AGENT_SYSTEM.md"}
    known_orphans = {
        ROOT / line.strip()
        for line in (ROOT / "scripts" / "known_orphans.txt").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    }
    orphans = on_disk - specs
    for orphan in sorted(orphans - known_orphans):
        err(f"spec file not referenced by any node: {orphan.relative_to(ROOT)}")
    for stale in sorted(known_orphans - orphans):
        err(f"known_orphans.txt lists `{stale.relative_to(ROOT)}`, which is no longer an orphan "
            f"- delete the line")
    if orphans & known_orphans:
        n = len(orphans & known_orphans)
        print(f"warn  {n} spec file(s) are a tracked gap: they do not install "
              f"(see scripts/known_orphans.txt)")

    if errors:
        for e in errors:
            print(f"FAIL  {e}")
        return 1

    print(f"ok  graph.json: {len(nodes)} nodes, {len(graph['edges'])} edges, all refs resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
