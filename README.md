# laimk-config

Personal dotfiles and harness configuration for **Claude Code**, **Antigravity**, and **Pi** (plus **Beads** for multi-window slicing).

Companion repositories:
- [uSkills](https://github.com/madebymlai/uSkills) — portable skills (`shape`, `bake`, `tdd`, `diagnosing-bugs`, `prototype`, `handoff`, `improve-codebase-architecture`, `writing-for-agents`) and subagents (`scout`, `designer`, `worker`, `reviewer`, `researcher`) packaged for Antigravity, Claude Code, and Pi.
- [laimk-teach](https://github.com/madebymlai/laimk-teach) — single-subject Obsidian study vaults taught by the same three agents.

## Layout

- [`claude/`](claude/README.md): Claude Code personal settings, Catppuccin Mocha Powerline status line, and `uSkills` marketplace registration.
- [`antigravity/`](antigravity/README.md): Antigravity personal settings, status line, and `uSkills` plugin wiring.
- [`pi/`](pi/README.md): Pi extensions (Powerline footer, `interactive-subagents` with `pi.subagents.agents` package discovery, background terminals, `fd`/`rg`, ask-user, Firecrawl) and theme ([setup](pi/SETUP.md)).
- [`beads/`](beads/setup-bd.sh): Global `PRIME.md` and `setup-bd` initializer for ephemeral multi-slice work.
- [`AGENTS.md`](AGENTS.md): Shared rules for git flow, review triage, domain types, and complexity.

## Setup

Clone the repo and run each harness's installer:

```sh
git clone https://github.com/madebymlai/laimk-config ~/git/laimk-config
```

- [Claude Code](claude/README.md): `./setup-statusline.sh` (status line only) or `./setup-settings.sh`.
- [Antigravity](antigravity/README.md): `./setup-statusline.sh` (status line only) or `./setup-settings.sh`.
- [Pi](pi/SETUP.md): `./setup-settings.sh` (pass `--deps` on a fresh clone to install extension dependencies).

All three `setup-settings.sh` installers wire [uSkills](https://github.com/madebymlai/uSkills) from GitHub by default. Pass `USKILLS_DIR=~/git/uSkills` to point at a local checkout for live editing.

Note: the full `setup-settings.sh` scripts merge personal defaults, including permissive auto-approval settings. If you only want the skills and subagents, install [uSkills](https://github.com/madebymlai/uSkills) directly instead.

## License

Released under the [MIT License](LICENSE).
