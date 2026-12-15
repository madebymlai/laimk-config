# laimk-config

Personal dotfiles and harness configuration for **Claude Code**, **Antigravity**, and **Pi** (plus **Beads** for multi-window slicing).

Companion repositories:
- [μSkills](https://github.com/madebymlai/uSkills): portable skills (`shape`, `bake`, `tdd`, `diagnosing-bugs`, `prototype`, `handoff`, `improve-codebase-architecture`, `writing-for-agents`) and subagents (`scout`, `designer`, `worker`, `reviewer`, `researcher`) packaged for Antigravity, Claude Code, and Pi.
- [laimk-teach](https://github.com/madebymlai/laimk-teach): single-subject Obsidian study vaults taught by the same three agents.

## Quickstart

Clone the repo and run the single global installer. It sets up or updates all three harnesses and Beads idempotently with structured progress logs:

```sh
git clone https://github.com/madebymlai/laimk-config ~/git/laimk-config
cd ~/git/laimk-config
./install.py
```

Common flags:

```sh
./install.py --dry-run                      # preview changes without writing
./install.py claude pi                      # install or update specific targets only
./install.py uskills                        # install or refresh μSkills across all harnesses
./install.py --statusline-only              # status line only (Claude Code & Antigravity)
./install.py --deps                         # also run npm install for Pi and its extensions
./install.py --uskills-dir ~/git/uSkills    # link local μSkills checkout for live editing
```

`install.py` wires [μSkills](https://github.com/madebymlai/uSkills) from GitHub by default (`USKILLS_DIR` env var also works). It uses `rich` for console logging when available (or `uv run ./install.py` to fetch it automatically) and falls back cleanly to standard Python logging.

Note: full installation merges personal defaults, including permissive auto-approval settings. If you only want the skills and subagents, install [μSkills](https://github.com/madebymlai/uSkills) directly instead.

## Layout

```text
laimk-config/
├── install.py           # Global idempotent installer (Claude, Antigravity, Pi, Beads)
├── scripts/verify.sh    # Full verification suite (Python tests, shell checks, Pi checks)
├── shared/
│   └── statusline.py    # Shared Catppuccin Mocha Powerline status line (Claude & Antigravity)
├── claude/              # Claude Code defaults (settings.json) and notes
├── antigravity/         # Antigravity CLI/App defaults (cli-settings.json, app-config.json)
├── pi/                  # Pi defaults (settings.json), extensions, theme, and TS tooling
├── beads/               # Global PRIME.md and setup-bd workspace initializer
├── tests/               # Installer, status line, and Beads tests
├── AGENTS.md            # Shared rules for git flow, review triage, domain types, and complexity
└── package.json         # Root Pi package manifest (`pi install git:github.com/madebymlai/laimk-config`)
```

Module docs:
- [`claude/`](claude/README.md): Claude Code settings, Powerline status line semantics, and manual μSkills setup.
- [`antigravity/`](antigravity/README.md): Antigravity CLI/App settings, status line, and plugin wiring.
- [`pi/`](pi/README.md): Pi extensions (`interactive-subagents`, `powerline-footer`, `bash-guard`, `browser`, `prompt-snippets`, `web-search`, `web-fetch`, `ask-user-question`, `custom-header`) and theme.
- [`beads/`](beads/README.md): Global `PRIME.md` and `setup-bd init` workflow.

## Verify

```sh
./scripts/verify.sh
```

Pass `--integration` to include Pi's tmux integration tests.

## License

Released under the [MIT License](LICENSE).
