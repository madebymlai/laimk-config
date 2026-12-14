#!/usr/bin/env bash
# Install laimk's pi configuration:
#   ~/.pi/agent/{extensions,themes}/*  symlinks into this checkout (prunes stale ones)
#   ~/.pi/agent/settings.json          personal defaults + uSkills package merged; other keys kept
#   ~/.config/beads/PRIME.md + setup-bd  via ../beads/setup-bd.sh
# Set USKILLS_DIR=/path/to/uSkills to register a local checkout instead of GitHub.
# Pass --deps to also run npm install in pi/ and extensions/*/. Safe to run again.
set -euo pipefail

command -v jq >/dev/null || { echo "setup-settings: jq is required" >&2; exit 1; }

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$(dirname "$repo")
agent_dir=$HOME/.pi/agent
settings=$agent_dir/settings.json
uskills_git="git:github.com/madebymlai/uSkills"
uskills_dir=${USKILLS_DIR:-}

install_deps=false
case ${1:-} in
  "") ;;
  --deps) install_deps=true ;;
  -h|--help)
    sed -n '2,7p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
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
for kind in extensions themes; do
  src_root=$repo/$kind
  for src in "$src_root"/*; do
    [[ -e $src ]] || continue
    dst=$agent_dir/$kind/$(basename "$src")
    if [[ -e $dst && ! -L $dst ]]; then
      echo "setup-settings: $dst exists and is not a symlink; move it aside first" >&2
      exit 1
    fi
  done
done

for kind in extensions themes; do
  src_root=$repo/$kind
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

# Prune legacy skill symlinks that pointed into this checkout (skills now come from uSkills).
if [[ -d $agent_dir/skills ]]; then
  for entry in "$agent_dir/skills"/*; do
    if [[ -L $entry ]]; then
      target=$(readlink "$entry")
      if [[ $target == "$root/skills/"* ]]; then
        rm "$entry"
        echo "setup-settings: pruned legacy skill link $entry"
      fi
    fi
  done
fi

if [[ -n $uskills_dir ]]; then
  uskills_pkg=$(cd "$uskills_dir" && pwd)
else
  uskills_pkg=$uskills_git
fi

ours=$(cat <<'JSON'
{
  "defaultProvider": "openai-codex",
  "defaultModel": "gpt-6.2-astra",
  "defaultThinkingLevel": "high",
  "theme": "github-dark-default",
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

base_packages='["npm:pi-better-render", "npm:pi-goal"]'

mkdir -p "$agent_dir"
[[ -f $settings ]] || echo '{}' >"$settings"
tmp=$(mktemp "$settings.XXXXXX")
trap 'rm -f "$tmp"' EXIT
jq --argjson ours "$ours" --argjson base "$base_packages" --arg uskills "$uskills_pkg" --arg git_pkg "$uskills_git" '
  . * $ours
  | .packages = (
      ((.packages // [])
        | map(select(. != $git_pkg and . != $uskills))
      ) + $base + [$uskills]
      | unique
    )
' "$settings" >"$tmp"
chmod 644 "$tmp"
mv "$tmp" "$settings"
echo "setup-settings: merged into $settings"

"$root/beads/setup-bd.sh"
