#!/usr/bin/env bash
# The only way to publish: tools/ship.sh   Stops at the first problem; nothing reaches h2ftrainer.com unless all pass.
# Run supabase/check.sql on the database first when a server function changed.
set -euo pipefail
cd "$(dirname "$0")/.."
stop() { echo "NOT SHIPPED: $1"; exit 1; }
[ -z "$(git status --porcelain)" ] || stop "there are unsaved changes"
git fetch -q origin
git merge-base --is-ancestor origin/main HEAD || stop "this branch is behind the live version"
ver() { git show "$1:sw.js" | grep -o "const V='[^']*'"; }
if ! git diff --quiet origin/main HEAD -- index.html sw.js ph icons fonts video vendor; then
  [ "$(ver HEAD)" != "$(ver origin/main)" ] || stop "the app changed but its version did not, so phones would keep the old one"
fi
node tools/gate.mjs || stop "the gate found a problem"
[ "${TESTED:-}" = "$(git rev-parse HEAD)" ] || python3 tests/run_all.py || stop "a test failed"
git push -q origin HEAD:main
echo "SHIPPED $(git rev-parse --short HEAD) $(ver HEAD)"
