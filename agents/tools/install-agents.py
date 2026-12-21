#!/usr/bin/env python3
"""
install-agents.py — Generate spawnable Claude Code subagents from the Varsha graph.

The kit's SSOT agent files (agents/{orchestrators,specialists,micro,optional}/**/*.md) are
deliberately frontmatter-FREE so they read as plain prose specs. Claude Code, however, only
discovers and SPAWNS a markdown file as a subagent if it has YAML frontmatter (name/description,
optional model/tools). This script reads graph.json (the structured SSOT), and for every node that
points at a spec file it:

  1. reads the kit spec file,
  2. PREPENDS generated frontmatter derived from the node (name/description/model/tools),
  3. writes the result as a COPY under the TARGET repo's .claude/agents/, mirroring the kit's
     orchestrators/ specialists/ micro/ tree (identity = `name:`, not path — subfolders are fine).

The SSOT files are never mutated. Frontmatter lives only in the per-project install.

Spawn grants: an orchestrator can spawn its children only if its tools list includes Agent.
We emit plain `Agent` for any node with reportees, and plain tools for leaf agents (they are
read-only researchers per the graph's file_writing rule — only Varsha writes files).

NOTE (changed): earlier versions emitted `Agent(child1,child2,...)`. Claude Code does NOT honour a
parenthesised reportee list — at best it is ignored, and it may be read as an unknown tool name, in
which case the orchestrator gets no Agent tool and cannot spawn at all. Containment is expressed by
the `tools:` allowlist (which IS enforced) and the reportee list in `description:`, not by Agent(...).

Usage:
  python3 install-agents.py <project-root>
  python3 install-agents.py /path/to/repo --dry-run

Re-running overwrites the generated copies (idempotent). Names are asserted unique within the
batch and checked against ~/.claude/agents/ (a collision there would silently drop one agent).
"""

from __future__ import annotations  # PEP 604 "set | None" hints on Python 3.9 (macOS system python3)

import argparse
import json
import re
import sys
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent.parent          # <kit>/agents
GRAPH = KIT_ROOT / "graph.json"
OPTIONAL_PREFIX = "agents/optional"
USER_AGENTS = Path.home() / ".claude" / "agents"

# Nodes whose generic agent must DEFER to a hand-tuned project agent: append a fallback clause to
# the description so Claude Code's auto-delegation prefers the project agent of the same domain.
FALLBACK = {
    "frontend-orchestrator": (
        " FALLBACK ONLY for storefront / UI / .tsx / React / Vite work — PREFER the project's "
        "fe-lead when one exists; spawn this only if no tuned project frontend agent is present."
    ),
    "devops-orchestrator": (
        " FALLBACK ONLY for deploy / docker-compose / prod work — PREFER the project's devops "
        "agent when one exists; spawn this only if no tuned project deploy agent is present."
    ),
}


def yaml_escape(s: str) -> str:
    """One-line scalar safe for a `key: value` line — collapse whitespace, quote if needed."""
    s = re.sub(r"\s+", " ", s).strip()
    if any(c in s for c in ':#') or s.startswith(("'", '"', '-', '[', '{', '*', '&', '!', '|', '>')):
        return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
    return s


def pick_model(node: dict) -> str:
    """The node's declared tier. Every spec node MUST declare `model` in graph.json.

    There is deliberately no fallback. The old heuristic (micro/ -> haiku, else sonnet) meant a
    node that declared nothing still installed as sonnet, so scripts/check_specs.py could never
    catch an untiered agent - and 9 agents AGENT_SYSTEM.md documents as haiku were quietly
    installing as sonnet, against the kit's own cost argument. An absent tier is now an error.
    """
    model = node.get("model")
    if not model:
        raise SystemExit(
            f"ERROR: node `{node['id']}` declares no `model` in graph.json. "
            f"Every agent must name its tier - an untiered agent inherits the default (Opus)."
        )
    return model


def build_frontmatter(node: dict, installed: set | None = None) -> str:
    """Frontmatter for one node.

    `installed` is the set of node ids this run actually writes. The description must not name a
    reportee that is being skipped: an orchestrator told to spawn an agent absent from
    .claude/agents/ just fails at run time. Pass None to mean "everything is installed".
    """
    nid = node["id"]
    role = node.get("role", "").rstrip(". ")
    trigger = node.get("trigger", "").rstrip(". ")
    declared = node.get("reportees", []) or []
    reportees = [r for r in declared if installed is None or r in installed]

    desc = f"{role}. Trigger: {trigger}."
    if reportees:
        desc += f" Spawns {', '.join(reportees)}."
    desc += FALLBACK.get(nid, "")

    tools = list(node.get("tools", []) or [])
    if reportees:
        tools.append("Agent")
    if not tools:
        # An OMITTED tools: line means the subagent inherits every tool, Write/Edit/Bash
        # included - the exact inverse of the deny this allowlist is for. Never omit it.
        raise SystemExit(
            f"ERROR: node `{nid}` declares no tools. Omitting `tools:` grants the subagent "
            f"ALL tools, including Write and Edit. Declare an explicit allowlist in graph.json."
        )

    lines = ["---", f"name: {nid}", f"description: {yaml_escape(desc)}"]
    lines.append(f"model: {pick_model(node)}")
    lines.append(f"tools: {', '.join(tools)}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def has_agent_grant(node: dict) -> str:
    r = node.get("reportees") or []
    return f"Agent (-> {len(r)} reportees)" if r else "—"


def existing_user_agent_names() -> set:
    names = set()
    if not USER_AGENTS.is_dir():
        return names
    for f in USER_AGENTS.rglob("*.md"):
        try:
            head = f.read_text(errors="ignore")[:2000]
        except Exception:
            continue
        m = re.search(r"^name:\s*(.+)$", head, re.MULTILINE)
        if m:
            names.add(m.group(1).strip())
    return names


def main():
    ap = argparse.ArgumentParser(description="Install Varsha kit agents into a target repo.")
    ap.add_argument("target", help="Target repo root (installs into <target>/.claude/agents/)")
    ap.add_argument("--dry-run", action="store_true", help="Report only; write nothing")
    ap.add_argument(
        "--with-realtime",
        action="store_true",
        help="Also install agents/optional/realtime/ (WebRTC, TURN/ICE, signaling, session state). "
             "Skipped by default: they are dormant unless the PROJECT PROFILE says realtime: yes, "
             "and an unused agent is still prompt weight at selection time.",
    )
    ap.add_argument(
        "--prune",
        action="store_true",
        help="Delete generated copies left at a path this version no longer uses. Without it, "
             "stale copies are reported and kept. Only files whose `name:` is a kit agent are "
             "ever considered - a project's own agents are never touched.",
    )
    args = ap.parse_args()

    target = Path(args.target).expanduser().resolve()
    if not target.is_dir():
        sys.exit(f"ERROR: target repo not found: {target}")

    graph = json.loads(GRAPH.read_text())
    nodes = [n for n in graph["nodes"] if n.get("spec")]

    skipped_optional = []
    if not args.with_realtime:
        keep = []
        for n in nodes:
            if n["spec"].startswith(f"{OPTIONAL_PREFIX}/"):
                skipped_optional.append(n["id"])
            else:
                keep.append(n)
        nodes = keep

    installed = {n["id"] for n in nodes}

    # Filtering the fleet must not leave a node that nothing can spawn. A node whose only boss is
    # skipped is installed but unreachable - dead weight at selection time, and a silent gap in the
    # domain it owns. (A boss with no spec of its own, such as `varsha`, is the root and is fine.)
    specced = {n["id"] for n in graph["nodes"] if n.get("spec")}
    unreachable = sorted(
        n["id"] for n in nodes
        if (b := n.get("boss")) is not None and b in specced and b not in installed
    )
    if unreachable:
        print(f"WARNING: installed but unreachable - their only boss was skipped: "
              f"{', '.join(unreachable)}\n")

    # within-batch uniqueness
    ids = [n["id"] for n in nodes]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        sys.exit(f"ERROR: duplicate node ids in graph: {sorted(dupes)}")

    # collision with user-level agents (would silently drop one)
    user_names = existing_user_agent_names()
    clashes = sorted(set(ids) & user_names)
    if clashes:
        print(f"WARNING: kit names also exist in ~/.claude/agents/ (project copy wins for cwd, "
              f"but verify): {clashes}\n")

    dest_root = target / ".claude" / "agents"

    # Every spec's Step 0 says "see .claude/agents/PROJECT-PROFILE.md", which is a path in the
    # TARGET repo, not in the kit. Copy it in, or that instruction resolves to nothing - the
    # defect this installer previously shipped.
    profile_src = KIT_ROOT.parent / "PROJECT-PROFILE.md"
    if not profile_src.is_file():
        sys.exit(f"ERROR: {profile_src} is missing; every spec references it at Step 0")
    profile_dest = dest_root / "PROJECT-PROFILE.md"
    # The whole point of this file is that a project fills it in. Overwriting an edited copy
    # would throw that away silently, so only write it when it is absent or unchanged.
    if profile_dest.is_file() and profile_dest.read_text() != profile_src.read_text():
        print(f"KEPT   {profile_dest} - it differs from the kit's copy, so it looks filled in.\n"
              f"       Delete it and re-run if you want the generic profile back.\n")
    elif args.dry_run:
        print(f"WOULD COPY PROJECT-PROFILE.md -> {profile_dest}\n")
    else:
        dest_root.mkdir(parents=True, exist_ok=True)
        profile_dest.write_text(profile_src.read_text())
        print(f"COPIED PROJECT-PROFILE.md -> {profile_dest}\n")

    rows = []
    written = 0
    for node in nodes:
        spec_rel = node["spec"]                       # e.g. agents/orchestrators/backend-orchestrator.md
        src = (KIT_ROOT.parent / spec_rel).resolve()  # KIT_ROOT.parent == the kit root
        if not src.is_file():
            print(f"WARNING: spec missing on disk, skipped: {spec_rel}")
            continue
        sub_rel = Path(spec_rel).relative_to("agents") # orchestrators/backend-orchestrator.md
        dest = dest_root / sub_rel

        body = src.read_text()
        if body.lstrip().startswith("---"):
            print(f"WARNING: SSOT file already has frontmatter (skipped to protect SSOT): {spec_rel}")
            continue
        content = build_frontmatter(node, installed) + body

        if not args.dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content)
            written += 1
        rows.append((node["id"], pick_model(node), has_agent_grant(node),
                     str(sub_rel.parent)))

    # summary
    rows.sort(key=lambda r: (r[3], r[0]))
    w = max((len(r[0]) for r in rows), default=4)
    print(f"{'AGENT'.ljust(w)}  {'MODEL':8}  {'SPAWN-GRANT':40}  FOLDER")
    print("-" * (w + 2 + 8 + 2 + 40 + 2 + 6))
    for nid, model, grant, folder in rows:
        print(f"{nid.ljust(w)}  {model:8}  {grant:40}  {folder}")

    if skipped_optional:
        print(f"\nSKIPPED {len(skipped_optional)} optional realtime agent(s): "
              f"{', '.join(sorted(skipped_optional))}")
        print("Pass --with-realtime if the project has a realtime surface "
              "(coturn, socket.io, RTCPeerConnection, a signaling or videocall service).")

    # A spec that moved between versions leaves its old generated copy behind, still carrying
    # valid frontmatter and still spawnable. Re-running cannot overwrite what it no longer writes,
    # so find those by `name:` and report them. Only kit agents are candidates; a project's own
    # agents (fe-lead, codebase-explorer, ...) are never considered.
    kit_ids = {n["id"] for n in graph["nodes"] if n.get("spec")}
    expected = {
        (dest_root / Path(n["spec"]).relative_to("agents")).resolve()
        for n in graph["nodes"] if n.get("spec")
    }
    stale = []
    if dest_root.is_dir():
        for f in sorted(dest_root.rglob("*.md")):
            if f.resolve() in expected:
                continue
            m = re.search(r"^name:\s*(.+)$", f.read_text(errors="ignore")[:2000], re.MULTILINE)
            if m and m.group(1).strip() in kit_ids:
                stale.append(f)
    if stale:
        rel = [str(f.relative_to(dest_root)) for f in stale]
        if args.prune and not args.dry_run:
            for f in stale:
                f.unlink()
            print(f"PRUNED {len(stale)} stale generated copy(ies): {', '.join(rel)}\n")
        else:
            print(f"WARNING: {len(stale)} stale generated copy(ies) from an older kit version are "
                  f"still spawnable at paths this version does not write:\n"
                  f"         {', '.join(rel)}\n"
                  f"         Re-run with --prune to delete them.\n")

    action = "WOULD WRITE" if args.dry_run else "WROTE"
    print(f"\n{action} {len(rows) if args.dry_run else written} agents -> {dest_root}")
    by_folder = {}
    for r in rows:
        by_folder[r[3]] = by_folder.get(r[3], 0) + 1
    print("By folder: " + ", ".join(f"{k}={v}" for k, v in sorted(by_folder.items())))


if __name__ == "__main__":
    main()
