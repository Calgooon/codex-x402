#!/bin/sh
# Smoke the skill's commands against a stub wallet and the reference's door, locally.
# Needs node 22 or later and python3 with requests. Installs the helper harness's pinned
# packages into a scratch folder, never into the checkout. Pass --offline to skip the
# two free registry reads (list, discover).
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
harness="$here/upstream/scripts/reference-check"
work=$(mktemp -d "${TMPDIR:-/tmp}/codex-x402-smoke.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$harness"/package.json "$harness"/package-lock.json "$harness"/*.mjs "$here"/tools/*.mjs "$work"/
(cd "$work" && npm ci --no-audit --no-fund --silent)
"${PYTHON:-python3}" "$here/tools/smoke.py" "$work" "$@"
