#!/usr/bin/env bash
# Run the full verification suite for laimk-config.
# Pass --integration to also run Pi's tmux integration tests.
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
integration=false

case ${1:-} in
  "") ;;
  --integration) integration=true ;;
  -h|--help)
    echo "usage: scripts/verify.sh [--integration]"
    exit 0
    ;;
  *)
    echo "usage: scripts/verify.sh [--integration]" >&2
    exit 2
    ;;
esac

echo "==> Python tests (installer, statusline, beads)"
python3 -B -m unittest discover -s "$root/tests" -v

echo "==> Shell syntax"
bash -n "$root/beads/setup-bd.sh" "$root/scripts/verify.sh"

echo "==> Pi checks (typecheck, lint, tests, extension load)"
npm --prefix "$root/pi" run check
npm --prefix "$root/pi" run lint
if [[ $integration == true ]]; then
  npm --prefix "$root/pi" run test:all
else
  npm --prefix "$root/pi" test
fi
npm --prefix "$root/pi" run check:load

echo "==> All checks passed"
