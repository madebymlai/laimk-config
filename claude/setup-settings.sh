#!/usr/bin/env bash
# Merge laimk's Claude Code settings into the user settings file
# ($CLAUDE_CONFIG_DIR/settings.json, else ~/.claude/settings.json).
# Registers uSkills from GitHub by default, or from USKILLS_DIR when set for
# live local editing. The keys below overwrite the same keys there; every other
# key, hooks included, is kept. Also installs the shared Powerline status line.
# Safe to run again.
set -euo pipefail

command -v jq >/dev/null || { echo "setup-settings: jq is required" >&2; exit 1; }

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
config_dir=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
settings=$config_dir/settings.json
uskills_dir=${USKILLS_DIR:-}

"$repo/setup-statusline.sh"

ours=$(cat <<'JSON'
{
  "env": {
    "CLAUDE_CODE_MAX_CONTEXT_TOKENS": "240000",
    "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "1",
    "CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS": "1",
    "CLAUDE_CODE_DISABLE_ADVISOR_TOOL": "1"
  },
  "attribution": {
    "commit": "",
    "pr": ""
  },
  "permissions": {
    "defaultMode": "bypassPermissions"
  },
  "skipDangerousModePermissionPrompt": true,
  "model": "opus",
  "effortLevel": "xhigh",
  "modelSettings": {
    "claude-opus-5-5": {
      "effortLevel": "xhigh"
    }
  },
  "worktree": {
    "bgIsolation": "none",
    "baseRef": "head"
  },
  "enableArtifact": false,
  "enableWorkflows": false,
  "disableWorkflows": true,
  "disableBundledSkills": true,
  "syncClaudeAiSkills": false,
  "syncClaudeAiPlugins": false,
  "workflowKeywordTriggerEnabled": false,
  "enabledPlugins": {
    "uskills@uskills": true
  },
  "outputStyle": "Concise",
  "promptSuggestionEnabled": false,
  "awaySummaryEnabled": false,
  "dialogExpiry": "never",
  "tui": "fullscreen",
  "autoMemoryEnabled": false,
  "autoCompactEnabled": false,
  "switchModelsOnFlag": false,
  "autoContinueAtUsageLimit": false,
  "remoteControlAtStartup": false,
  "agentPushNotifEnabled": true,
  "useAutoModeDuringPlan": false,
  "feedbackDrafts": "off"
}
JSON
)

if [[ -n $uskills_dir ]]; then
  uskills_abs=$(cd "$uskills_dir" && pwd)
  marketplace=$(jq -n --arg path "$uskills_abs" '{uskills: {source: {source: "directory", path: $path}}}')
else
  marketplace='{"uskills": {"source": {"source": "github", "repo": "madebymlai/uSkills"}}}'
fi

mkdir -p "$config_dir"
[[ -f $settings ]] || echo '{}' >"$settings"

tmp=$(mktemp "$settings.XXXXXX")
trap 'rm -f "$tmp"' EXIT

jq --argjson ours "$ours" --argjson marketplace "$marketplace" '
  . * $ours
  | .extraKnownMarketplaces = ((.extraKnownMarketplaces // {}) + $marketplace | del(.["laimk-config"]))
  | del(.enabledPlugins["laimk@laimk-config"])
' "$settings" >"$tmp"
mv "$tmp" "$settings"

echo "setup-settings: merged into $settings"

"$(dirname "$repo")/beads/setup-bd.sh"
