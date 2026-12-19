#!/usr/bin/env python3
"""Every in-repo path a doc or spec points at must exist.

A spec that says "see <file>" when <file> is not there is worse than one that says nothing:
the agent follows the instruction, finds nothing, and carries on silently. That is exactly how
PROJECT-PROFILE.md went missing for the whole of the benchmark.

Two kinds of reference are checked:
  * Markdown links - [text](path) - resolved relative to the file holding them.
  * Backticked repo paths that look like files, e.g. `agents/graph.json`.
  * Bare repo paths, e.g. a spec path sitting in a markdown table cell.

`.claude/agents/...` is deliberately exempt: it is a path in the TARGET repo the kit installs
into, created by install-agents.py, not a path in this repo.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MD_LINK = re.compile(r"\[[^\]]*\]\((?!https?://|#|mailto:)([^)#]+)(?:#[^)]*)?\)")
_DIRS = "agents|scripts|docs|hooks|commands|output-styles"
BACKTICK_PATH = re.compile(rf"`((?:{_DIRS})/[^`\s]+)`")
# Bare paths too: AGENT_SYSTEM.md lists every spec as a plain table cell, and those went
# unchecked until a spec move left seven of them pointing at nothing.
BARE_PATH = re.compile(rf"(?<![`\w/.])((?:{_DIRS})/[\w./-]+\.(?:md|py|sh|json|yml))(?![`\w])")

# Paths that belong to the repo the kit is installed INTO, not to this repo. They cannot be
# resolved here, but the one the specs actually depend on IS verified - see check_install_paths().
EXEMPT_PREFIXES = (".claude/",)

# What install-agents.py writes, relative to the target repo root.
INSTALL_PROFILE_PATH = ".claude/agents/PROJECT-PROFILE.md"

errors: list[str] = []


def check_install_paths() -> None:
    """The specs' Step 0 path must be the path the installer actually writes.

    ~50 specs tell the agent to read `.claude/agents/PROJECT-PROFILE.md`. That is a path in the
    TARGET repo, so the generic link check cannot resolve it - but it can be checked against the
    installer, which is the thing that creates it. Drift here is silent and total: the agent
    follows the instruction, finds nothing, and carries on.
    """
    installer = (ROOT / "agents" / "tools" / "install-agents.py").read_text()
    if 'dest_root / "PROJECT-PROFILE.md"' not in installer:
        errors.append(
            "agents/tools/install-agents.py no longer writes PROJECT-PROFILE.md into "
            "<target>/.claude/agents/, but the specs still tell the agent to read it there"
        )

    citing = [
        p.relative_to(ROOT)
        for p in ROOT.rglob("*.md")
        if ".git/" not in str(p) and INSTALL_PROFILE_PATH in p.read_text()
    ]
    if not citing:
        errors.append(
            f"no spec references {INSTALL_PROFILE_PATH} - the Step 0 instruction has gone missing"
        )
    return len(citing)


def main() -> int:
    checked = 0
    for md in sorted(ROOT.rglob("*.md")):
        if ".git/" in str(md):
            continue
        rel = md.relative_to(ROOT)
        text = md.read_text()

        for m in MD_LINK.finditer(text):
            target = m.group(1).strip()
            if target.startswith(EXEMPT_PREFIXES):
                continue
            resolved = (md.parent / target).resolve()
            checked += 1
            if not resolved.exists():
                errors.append(f"{rel}: link -> `{target}` does not exist")

        for m in BARE_PATH.finditer(text):
            target = m.group(1).strip()
            if target.startswith(EXEMPT_PREFIXES):
                continue
            checked += 1
            if not (ROOT / target).exists():
                errors.append(f"{rel}: path `{target}` does not exist")

        for m in BACKTICK_PATH.finditer(text):
            target = m.group(1).strip()
            if target.startswith(EXEMPT_PREFIXES) or target.endswith("/"):
                continue
            # Skip globs and brace expansions - they are prose, not a path.
            if any(c in target for c in "*{}<>"):
                continue
            checked += 1
            if not (ROOT / target).exists():
                errors.append(f"{rel}: backticked path `{target}` does not exist")

    citing = check_install_paths()

    if errors:
        for e in sorted(set(errors)):
            print(f"FAIL  {e}")
        return 1

    print(f"ok  {checked} in-repo references all resolve; the {citing} files citing "
          f"{INSTALL_PROFILE_PATH} match what the installer writes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
