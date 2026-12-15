#!/usr/bin/env bash
# Initialize a stealth .beads workspace and configure epic/task lint sections:
#   setup-bd init [dir]
# Installed into ~/.local/bin/setup-bd by ../install.py. Safe to run again.
set -euo pipefail

self=$(readlink -f "${BASH_SOURCE[0]}")

EPIC_SECTIONS="Context, Decisions, Testing Seams"
TASK_SECTIONS="What to Build"

init_workspace() {
  local dir=${1:-.}
  command -v bd >/dev/null || { echo "setup-bd: bd is required" >&2; exit 1; }
  [[ -d $dir ]] || { echo "setup-bd: directory not found: $dir" >&2; exit 1; }
  (
    cd "$dir"
    bd init --init-if-missing --quiet --stealth --skip-hooks --skip-agents --non-interactive
    bd config set lint.sections.epic "$EPIC_SECTIONS" >/dev/null
    bd config set lint.sections.task "$TASK_SECTIONS" >/dev/null
  )
  echo "setup-bd: initialized beads workspace in $(cd "$dir" && pwd)"
}

case ${1:-} in
  init)
    init_workspace "${2:-.}"
    ;;
  -h|--help|"")
    sed -n '2,4p' "$self" | sed 's/^# \{0,1\}//'
    [[ -n ${1:-} ]] || exit 2
    ;;
  *)
    echo "usage: setup-bd init [dir]" >&2
    exit 2
    ;;
esac
