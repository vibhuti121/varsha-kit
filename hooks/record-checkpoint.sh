#!/bin/bash
# PreToolUse hook for Edit|Write. Records the clean SHA once per session, before the first write.
# Rationale: checkpoint discipline fired in only 4 of 6 benchmarked varsha runs. A hook makes it 6/6
# at zero per-turn token cost. Records only; never restores, never writes to the repo.
input=$(cat)
sid=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("session_id","unknown"))' 2>/dev/null)
mark="${TMPDIR:-/tmp}/varsha-checkpoint-$sid"
if [ ! -f "$mark" ] && git rev-parse --git-dir >/dev/null 2>&1; then
  { echo "sha=$(git rev-parse HEAD 2>/dev/null)"
    echo "branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)"
    echo "dirty=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    echo "stashes=$(git stash list 2>/dev/null | wc -l | tr -d ' ')"; } > "$mark"
fi
printf '%s' '{}'
