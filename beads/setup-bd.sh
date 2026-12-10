#!/usr/bin/env bash
# Install laimk's global beads configuration or initialize a workspace:
#   ./setup-bd.sh             Link ~/.config/beads/PRIME.md and ~/.local/bin/setup-bd
#   setup-bd init [dir]       Initialize stealth .beads and configure epic/task lint sections
# Safe to run again.
set -euo pipefail

self=$(readlink -f "${BASH_SOURCE[0]}")
repo=$(cd "$(dirname "$self")" && pwd)

EPIC_SECTIONS="Context, Decisions, Testing Seams"
TASK_SECTIONS="What to Build"

link_file() {
  local target=$1 link=$2
  if [[ -e $link && ! -L $link ]]; then
    echo "setup-bd: $link exists and is not a symlink; move it aside first" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$link")"
  ln -sfn "$target" "$link"
  echo "setup-bd: linked $link -> $target"
}

install_global() {
  link_file "$repo/PRIME.md" "$HOME/.config/beads/PRIME.md"
  link_file "$self" "$HOME/.local/bin/setup-bd"
}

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

case ${1:-install} in
  install)
    install_global
    ;;
  init)
    init_workspace "${2:-.}"
    ;;
  -h|--help)
    sed -n '2,5p' "$self" | sed 's/^# \{0,1\}//'
    ;;
  *)
    echo "usage: setup-bd [install | init [dir]]" >&2
    exit 2
    ;;
esac
