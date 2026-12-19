#!/bin/bash
# PreToolUse hook for Edit|Write. Asks before a test file is modified.
# Rationale: in benchmark task T4 the agent edited tests/test_pricing.py so that its own
# refactor would pass, against a task that said "behaviour must not change". Prose did not
# stop it; this does.
input=$(cat)
path=$(printf '%s' "$input" | python3 -c 'import json,sys; print((json.load(sys.stdin).get("tool_input") or {}).get("file_path",""))' 2>/dev/null)
case "$path" in
  */test_*|*_test.*|*/tests/*|*/test/*|*.test.*|*.spec.*|*Test.java|*Tests.java)
    printf '%s' '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"This edits a test file. Confirm the test is wrong — not that it is failing your change."}}'
    ;;
  *) printf '%s' '{}' ;;
esac
