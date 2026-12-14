# Antigravity

Personal Antigravity settings and Powerline status line: the Antigravity
counterpart of [`claude/`](../claude/).

Skills and subagents live in [uSkills](https://github.com/madebymlai/uSkills).

## Install uSkills only

Install the `uskills` plugin straight from GitHub, with no checkout:

```sh
agy plugin install https://github.com/madebymlai/uSkills
```

## Install the status line only

Requires Bash, `jq`, Python 3, and a terminal font with Powerline glyphs.

```sh
./setup-statusline.sh
```

This replaces only `statusLine` in `~/.gemini/antigravity-cli/settings.json`.
The command points at `statusline.py` in this checkout; rerun the installer
after moving it. The row matches `claude/`'s: model and effort (omitted
when the model label already names it), `↑` input and `↓` output tokens in the
current context, a ten-cell context bar, and the directory and Git branch when
space permits. See [Status line customization](https://antigravity.google/docs/cli/statusline)
for the JSON the CLI sends.

## Install all personal settings

```sh
./setup-settings.sh
```

This installs the status line, then merges:

- **`~/.gemini/antigravity-cli/settings.json`**: maximum permissions
  (`toolPermission: always-proceed`, `agentMode: accept-edits`,
  `artifactReviewPolicy: always-proceed`, non-workspace access on, terminal
  sandbox off, and allow rules `read_file(*)`, `write_file(*)`, `read_url(*)`,
  `execute_url(*)`, `command(*)`, `mcp(*)`), plus model and display
  preferences. Existing allow rules are kept; deny and ask rules still apply,
  since Antigravity evaluates deny > ask > allow.
- **`~/.gemini/config/config.json`**: the App/IDE Turbo permission preset, the
  `uskills` plugin enabled, and the built-in `swarm` plugin disabled.
- **`~/.gemini/config/plugins/uskills`**: installed from GitHub via
  `agy plugin install https://github.com/madebymlai/uSkills` by default, or
  symlinked to `USKILLS_DIR` when set (`USKILLS_DIR=~/git/uSkills ./setup-settings.sh`)
  for live local editing.

Other keys are preserved. The CLI rewrites `settings.json` in its own format at
startup, dropping keys set to their defaults. Restart `agy` to pick up changes.

## Verify

```sh
python3 -B -m unittest discover -s tests -v
bash -n setup-settings.sh setup-statusline.sh
```

Tests run the installers against a temporary `HOME`; they do not modify your
Antigravity configuration.
