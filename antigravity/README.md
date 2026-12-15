# Antigravity

Personal Antigravity defaults ([`cli-settings.json`](cli-settings.json), [`app-config.json`](app-config.json)) and shared Catppuccin Mocha Powerline status line ([`shared/statusline.py`](../shared/statusline.py)): the Antigravity counterpart of [`claude/`](../claude/).

Skills and subagents live in [μSkills](https://github.com/madebymlai/uSkills).

## Install μSkills only

Install the `uskills` plugin straight from GitHub, with no checkout:

```sh
agy plugin install https://github.com/madebymlai/uSkills
```

## Install the status line only

Requires Python 3 and a terminal font with Powerline glyphs.

```sh
../install.py antigravity --statusline-only
```

This replaces only `statusLine` in `~/.gemini/antigravity-cli/settings.json`. The command points at [`shared/statusline.py`](../shared/statusline.py) in this checkout; rerun the installer after moving it. The row matches `claude/`'s: model and effort (omitted when the model label already names it), `↑` input and `↓` output tokens in the current context, a ten-cell context bar, and the directory and Git branch when space permits. See [Status line customization](https://antigravity.google/docs/cli/statusline) for the JSON the CLI sends.

## Install all personal settings

```sh
../install.py antigravity
```

This installs the status line, then merges:

- **`~/.gemini/antigravity-cli/settings.json`** from [`cli-settings.json`](cli-settings.json): maximum permissions (`toolPermission: always-proceed`, `agentMode: accept-edits`, `artifactReviewPolicy: always-proceed`, non-workspace access on, terminal sandbox off, and allow rules `read_file(*)`, `write_file(*)`, `read_url(*)`, `execute_url(*)`, `command(*)`, `mcp(*)`), plus model and display preferences. Existing allow rules are kept; deny and ask rules still apply, since Antigravity evaluates deny > ask > allow.
- **`~/.gemini/config/config.json`** from [`app-config.json`](app-config.json): the App/IDE Turbo permission preset, the `uskills` plugin enabled, and the built-in `swarm` plugin disabled.
- **`~/.gemini/config/plugins/uskills`**: installed from GitHub via `agy plugin install https://github.com/madebymlai/uSkills` by default, or symlinked when `--uskills-dir ~/git/uSkills` (or `USKILLS_DIR`) is passed for live local editing.

Other keys are preserved. The CLI rewrites `settings.json` in its own format at startup, dropping keys set to their defaults. Restart `agy` to pick up changes.

## Verify

```sh
../scripts/verify.sh
```
