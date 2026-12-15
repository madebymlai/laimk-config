<!-- markdownlint-disable-next-line MD041 -->
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
    <img src="docs/assets/banner-dark.svg" alt="laimk-config" width="520">
  </picture>
</p>

## Introduction

`laimk-config` is a personal dotfile and harness configuration repository for **Claude Code**, **Antigravity**, and **Pi**, paired with **Beads** for ephemeral multi-window handoffs.

Portable skills and subagents live separately in [μSkills](https://github.com/madebymlai/uSkills) so anyone can adopt them without inheriting personal defaults. This repository holds the opinionated layer on top: declarative JSON defaults for each harness, a shared single-row Catppuccin Mocha Powerline status line, custom Pi extensions and theme, and a single idempotent Python installer that keeps every local setup in sync.

Companion repositories:
- [μSkills](https://github.com/madebymlai/uSkills): micro skills (`shape`, `bake`, `tdd`, `diagnosing-bugs`, `prototype`, `handoff`, `improve-codebase-architecture`, `writing-for-agents`) and subagents (`scout`, `designer`, `worker`, `reviewer`, `researcher`) packaged for all three harnesses.
- [laimk-teach](https://github.com/madebymlai/laimk-teach): single-subject Obsidian study vaults taught by the same three agents.

## Modules

| Module | Path | What it manages |
| :--- | :--- | :--- |
| **Claude Code** | [`claude/`](claude/README.md) | Personal defaults ([`settings.json`](claude/settings.json)), Powerline status line, and μSkills marketplace wiring |
| **Antigravity** | [`antigravity/`](antigravity/README.md) | CLI and App/IDE defaults ([`cli-settings.json`](antigravity/cli-settings.json), [`app-config.json`](antigravity/app-config.json)), Powerline status line, and plugin wiring |
| **Pi** | [`pi/`](pi/README.md) | Defaults ([`settings.json`](pi/settings.json)), GitHub Dark theme, and 9 extensions (`interactive-subagents`, `powerline-footer`, `bash-guard`, `browser`, `prompt-snippets`, `web-search`, `web-fetch`, `ask-user-question`, `custom-header`) |
| **Beads** | [`beads/`](beads/README.md) | Global [`PRIME.md`](beads/PRIME.md) prompt and [`setup-bd`](beads/setup-bd.sh) stealth workspace initializer |
| **Shared status line** | [`shared/statusline.py`](shared/statusline.py) | Single Catppuccin Mocha Powerline renderer shared by Claude Code and Antigravity |
| **Shared rules** | [`AGENTS.md`](AGENTS.md) | Baseline rules for git flow, closed-docket review triage, blind subagent briefs, domain types, and complexity |

## Quick start

Clone the repository and run the global installer. It merges declarative defaults, links Pi extensions and Beads globals, and wires μSkills idempotently while preserving unrelated keys and hooks:

```sh
git clone https://github.com/madebymlai/laimk-config ~/git/laimk-config
cd ~/git/laimk-config
./install.py
```

Common invocations:

```sh
# Preview planned changes without touching files or running external commands
./install.py --dry-run

# Install or update specific targets only (claude, antigravity, pi, beads, uskills)
./install.py claude pi

# Refresh or switch μSkills across Claude Code, Antigravity, and Pi
./install.py uskills
./install.py uskills --uskills-dir ~/git/uSkills

# Install only the shared Catppuccin Mocha Powerline status line (Claude Code & Antigravity)
./install.py --statusline-only

# Also run npm install in pi/ and pi/extensions/*/ on a fresh clone
./install.py --deps
```

`install.py` wires [μSkills](https://github.com/madebymlai/uSkills) from GitHub by default (`USKILLS_DIR` also works as an environment variable). Pass `-v` to show wrapped `agy`/`npm` subprocess logs at `DEBUG` level, or `--no-pace` to disable interactive log pacing. It uses `rich` when available (or `uv run ./install.py` to fetch it automatically) and falls back cleanly to standard Python logging.

Full installation merges opinionated personal defaults, including permissive auto-approval settings. If you only want the portable skills and subagents, install [μSkills](https://github.com/madebymlai/uSkills) directly; if you only want the Pi extensions and theme without cloning, run `pi install git:github.com/madebymlai/laimk-config`.

## Verification

Run the full repository test and check suite with one command:

```sh
./scripts/verify.sh
```

This runs the Python suites under [`tests/`](tests/) (installer, shared status line, and Beads), shell syntax checks, and Pi's TypeScript typecheck, `oxlint`, unit tests, and extension load-check. Pass `--integration` to include Pi's tmux subagent integration tests.

## License

Released under the [MIT License](LICENSE). Use it as-is, fork it, or lift whichever pieces fit your setup.
