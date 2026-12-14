#!/usr/bin/env bash
# Install laimk's pi configuration:
#   ~/.pi/agent/{extensions,skills,themes}/*  symlinks into this checkout (prunes stale ones)
#   ~/.pi/agent/settings.json                 personal defaults merged; other keys kept
#   ~/.config/beads/PRIME.md + setup-bd       via ../beads/setup-bd.sh
# Pass --deps to also run npm install in pi/ and extensions/*/. Safe to run again.
set -euo pipefail

command -v jq >/dev/null || { echo "setup-settings: jq is required" >&2; exit 1; }

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$(dirname "$repo")
agent_dir=$HOME/.pi/agent
settings=$agent_dir/settings.json

source_dir() {
  if [[ $1 == skills ]]; then
    echo "$root/skills"
  else
    echo "$repo/$1"
  fi
}

install_deps=false
case ${1:-} in
  "") ;;
  --deps) install_deps=true ;;
  -h|--help)
    sed -n '2,6p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit 0
    ;;
  *)
    echo "usage: setup-settings.sh [--deps]" >&2
    exit 2
    ;;
esac

if [[ $install_deps == true ]]; then
  for d in "$repo" "$repo"/extensions/*/; do
    [[ -f "$d/package.json" ]] && npm install --prefix "$d"
  done
fi

# Verify no target path is occupied by a real file or directory before mutating anything.
for kind in extensions skills themes; do
  src_root=$(source_dir "$kind")
  for src in "$src_root"/*; do
    [[ -e $src ]] || continue
    dst=$agent_dir/$kind/$(basename "$src")
    if [[ -e $dst && ! -L $dst ]]; then
      echo "setup-settings: $dst exists and is not a symlink; move it aside first" >&2
      exit 1
    fi
  done
done

for kind in extensions skills themes; do
  src_root=$(source_dir "$kind")
  mkdir -p "$agent_dir/$kind"
  # Prune broken symlinks that pointed into this checkout.
  for entry in "$agent_dir/$kind"/*; do
    if [[ -L $entry && ! -e $entry ]]; then
      target=$(readlink "$entry")
      if [[ $target == "$src_root/"* ]]; then
        rm "$entry"
        echo "setup-settings: pruned stale link $entry"
      fi
    fi
  done
  for src in "$src_root"/*; do
    [[ -e $src ]] || continue
    dst=$agent_dir/$kind/$(basename "$src")
    ln -sfn "$src" "$dst"
  done
  echo "setup-settings: linked $agent_dir/$kind/*"
done

ours=$(cat <<'JSON'
{
  "defaultProvider": "openai-codex",
  "defaultModel": "gpt-6.2-astra",
  "defaultThinkingLevel": "high",
  "theme": "github-dark-default",
  "packages": [
    "npm:pi-better-render",
    "npm:pi-goal"
  ],
  "defaultProjectTrust": "always",
  "defaultTools": [
    "+codemode"
  ],
  "enabledModels": [
    "deepseek/deepseek-flash",
    "openai-codex/gpt-6.2-sol",
    "openai-codex/gpt-6.2-astra"
  ]
}
JSON
)

mkdir -p "$agent_dir"
[[ -f $settings ]] || echo '{}' >"$settings"
tmp=$(mktemp "$settings.XXXXXX")
trap 'rm -f "$tmp"' EXIT
jq --argjson ours "$ours" '. * $ours' "$settings" >"$tmp"
chmod 644 "$tmp"
mv "$tmp" "$settings"
echo "setup-settings: merged into $settings"

"$(dirname "$repo")/beads/setup-bd.sh"
