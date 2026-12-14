#!/usr/bin/env bash
# Merge laimk's Antigravity settings:
#   ~/.gemini/antigravity-cli/settings.json  CLI preferences and maximum permissions
#   ~/.gemini/config/config.json             App/IDE permission preset, uskills enabled, swarm disabled
#   ~/.gemini/config/plugins/uskills         installed from GitHub (or symlinked when USKILLS_DIR is set)
# The keys below overwrite the same keys there; every other key is kept, and
# permission allow rules are added to the existing ones. Also installs the
# shared Powerline status line. Safe to run again.
set -euo pipefail

command -v jq >/dev/null || { echo "setup-settings: jq is required" >&2; exit 1; }

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$(dirname "$repo")
cli_settings=$HOME/.gemini/antigravity-cli/settings.json
config_dir=$HOME/.gemini/config
uskills_repo=${USKILLS_REPO:-https://github.com/madebymlai/uSkills}
uskills_dir=${USKILLS_DIR:-}

"$repo/setup-statusline.sh"

cli=$(cat <<'JSON'
{
  "$schema": "https://antigravity.google/schemas/v1/settings.json",
  "agentMode": "accept-edits",
  "toolPermission": "always-proceed",
  "artifactReviewPolicy": "always-proceed",
  "allowNonWorkspaceAccess": true,
  "enableTerminalSandbox": false,
  "model": "Gemini 4 Hydrogen (XHigh)",
  "altScreenMode": "always",
  "notifications": true,
  "showTips": false,
  "showFeedbackSurvey": false
}
JSON
)

allow='["read_file(*)", "write_file(*)", "read_url(*)", "execute_url(*)", "command(*)", "mcp(*)"]'

app=$(cat <<'JSON'
{
  "userSettings": {
    "permissionPreset": "AGENT_PERMISSION_PRESET_TURBO",
    "autoExecutionPolicy": "CASCADE_COMMANDS_AUTO_EXECUTION_EAGER",
    "nonWorkspaceFileAccessPolicy": "AGENT_SETTING_POLICY_ALLOW",
    "enableTerminalSandbox": false
  },
  "plugins": {
    "uskills": { "enabled": true },
    "swarm": { "enabled": false }
  }
}
JSON
)

# merge FILE PERMS JQ_FILTER [jq args...]: rewrite FILE through the filter.
merge() {
  local target=$1 perms=$2 filter=$3
  shift 3
  mkdir -p "$(dirname "$target")"
  [[ -f $target ]] || echo '{}' >"$target"
  local tmp
  tmp=$(mktemp "$target.XXXXXX")
  jq "$@" "$filter" "$target" >"$tmp" || { rm -f "$tmp"; exit 1; }
  chmod "$perms" "$tmp"
  mv "$tmp" "$target"
  echo "setup-settings: merged into $target"
}

merge "$cli_settings" 600 '
  . * $ours
  | .permissions.allow = (((.permissions.allow // []) + $allow) | unique)
' --argjson ours "$cli" --argjson allow "$allow"

merge "$config_dir/config.json" 644 '
  . * $ours
  | del(.plugins.laimk)
' --argjson ours "$app"

# Remove legacy laimk plugin symlink if it pointed at this checkout.
legacy_link=$config_dir/plugins/laimk
if [[ -L $legacy_link && $(readlink "$legacy_link") == "$root" ]]; then
  rm "$legacy_link"
  echo "setup-settings: removed legacy link $legacy_link"
fi

# Install uSkills from GitHub by default, or symlink USKILLS_DIR for live local editing.
mkdir -p "$config_dir/plugins"
plugin_path=$config_dir/plugins/uskills
if [[ -n $uskills_dir ]]; then
  uskills_abs=$(cd "$uskills_dir" && pwd)
  if [[ -e $plugin_path && ! -L $plugin_path ]]; then
    echo "setup-settings: $plugin_path exists and is not a symlink; move it aside first" >&2
    exit 1
  fi
  ln -sfn "$uskills_abs" "$plugin_path"
  echo "setup-settings: linked $plugin_path -> $uskills_abs"
elif command -v agy >/dev/null 2>&1; then
  if [[ -L $plugin_path ]]; then
    rm "$plugin_path"
  fi
  agy plugin install "$uskills_repo"
  echo "setup-settings: installed uskills from $uskills_repo"
else
  echo "setup-settings: agy not found; install uskills manually with: agy plugin install $uskills_repo" >&2
fi

"$root/beads/setup-bd.sh"
