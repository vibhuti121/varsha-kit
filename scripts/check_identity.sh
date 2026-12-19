#!/usr/bin/env bash
# shellcheck disable=SC2001  # sed is the readable way to indent a multi-line capture
# Fails if a private project's identity has crept back into the kit.
#
# This kit is published from a repo where the agent specs were originally written against
# two private codebases. Example blocks must name only placeholders - `ExampleApp` and
# `example-monorepo` - never a real app, brand, host, account or business rule.
set -uo pipefail

cd "$(dirname "$0")/.." || exit 2

self="$(basename "$0")"
status=0

fail() {
  echo "FAIL  $1"
  status=1
}

# Terms that must never appear anywhere.
banned=(
  'FamilyCall' 'familycall' 'FAMILYCALL'
  'quick-ecommerce'
  'MaLLADE' 'MALLDE'
  'sslip.io'
  'ORACLE_IP'
)

for term in "${banned[@]}"; do
  hits=$(grep -rniF --exclude-dir=.git --exclude-dir=__pycache__ \
           --exclude-dir=node_modules --exclude="$self" -- "$term" . || true)
  if [ -n "$hits" ]; then
    fail "banned project identity '$term':"
    echo "$hits" | sed 's/^/        /'
  fi
done

# The maintainer's handle may appear only in the licence files and in the repo's own
# canonical URL (github.com/<owner>/varsha-kit), which the install instructions need.
name_hits=$(grep -rni --exclude-dir=.git --exclude-dir=__pycache__ \
              --exclude=LICENSE --exclude=NOTICE --exclude="$self" -e 'vibhuti' . \
            | grep -vE 'github\.com/vibhuti121/varsha-kit' \
            || true)
if [ -n "$name_hits" ]; then
  fail "maintainer name outside LICENSE/NOTICE and the repo URL:"
  echo "$name_hits" | sed 's/^/        /'
fi

# Real network identity and credential shapes. Documentation placeholders
# (0.0.0.0, 127.0.0.1, 192.0.2.x, example.test) are allowed.
leaks=$(grep -rnE --exclude-dir=.git --exclude-dir=__pycache__ \
          --exclude="$self" \
          -e '([0-9]{1,3}\.){3}[0-9]{1,3}' \
          -e '[A-Za-z0-9._%+-]+@(gmail|yahoo|outlook|hotmail)\.' \
          -e 'ghp_[A-Za-z0-9]{20,}' \
          -e 'AKIA[0-9A-Z]{16}' \
          -e 'BEGIN [A-Z ]*PRIVATE KEY' \
          . \
        | grep -vE '0\.0\.0\.0|127\.0\.0\.1|192\.0\.2\.|198\.51\.100\.|203\.0\.113\.|<[A-Z_]+>' \
        || true)
if [ -n "$leaks" ]; then
  fail "possible real host / credential:"
  echo "$leaks" | sed 's/^/        /'
fi

if [ "$status" -eq 0 ]; then
  echo "ok  no project identity, real host or credential found"
fi
exit "$status"
