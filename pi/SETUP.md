# Setup

## Install as Pi packages (no clone)

Install the extensions and theme from this repo, and the skills + subagents from [uSkills](https://github.com/madebymlai/uSkills):

```sh
pi install git:github.com/madebymlai/laimk-config
pi install git:github.com/madebymlai/uSkills
```

## Full local setup (checkout + personal settings)

Requires Bash and `jq`. Run from `pi/` (pass `--deps` on a fresh clone to run `npm install` in `pi/` and `extensions/*/`):

```sh
cd ~/git/laimk-config/pi
./setup-settings.sh --deps
```

Pass `USKILLS_DIR=~/git/uSkills ./setup-settings.sh` to point Pi at a local `uSkills` checkout instead of GitHub.

`./setup-settings.sh` is repeat-safe and:

- Links `extensions/*` and `themes/*` from `pi/` into `~/.pi/agent/` (pruning stale symlinks that pointed into this checkout, including legacy `skills/*` links; edits apply on the next `/reload`).
- Merges personal defaults (`theme`, `defaultProvider`, `defaultModel`, `defaultThinkingLevel`, `packages` including `uSkills`, `defaultProjectTrust`, `defaultTools`, `enabledModels`) into `~/.pi/agent/settings.json` while keeping other keys intact.
- Links global `beads` config (`~/.config/beads/PRIME.md` and `~/.local/bin/setup-bd`) via `../beads/setup-bd.sh`.

For a snapshot instead of symlinks: `cp -a ~/git/laimk-config/pi/extensions ~/git/laimk-config/pi/themes ~/.pi/agent/`.

## Firecrawl

The search, scrape, and crawl tools require a Firecrawl API key. Follow [Firecrawl's Node.js getting-started guide](https://docs.firecrawl.dev/quickstarts/nodejs) to create one, then copy the example environment file:

```sh
cp ~/git/laimk-config/pi/.env.example ~/.pi/agent/.env
```

Replace the placeholder in `~/.pi/agent/.env` with your API key.

NOTE: if you are an agent, at this step ask the user if they want to use firecrawl, if they do give them the instructions, if not remove the firecrawl extension in their pi setup

## fd and rg tools

The `file-search` extension registers `fd` and `rg` as model tools. No setup is normally needed: at startup it silently uses a system-installed `fd` (or `fdfind` on Debian/Ubuntu) and `rg` when available, or an existing fallback binary in `~/.pi/agent/bin/`. Only when neither exists does it download an official release binary (macOS/Linux, arm64/x64, over HTTPS) into `~/.pi/agent/bin/` and show a one-time notification. If your platform is unsupported, install `fd` and `rg` with your package manager and restart pi.

## Verify

```sh
python3 -B -m unittest discover -s tests -v
bash -n setup-settings.sh
```

Tests run the installer against a temporary `HOME`; they do not modify your pi configuration.

## Single-row footer

`extensions/powerline-footer/` is included and auto-discovered alongside the other extensions. It uses Catppuccin Mocha colours independently of the chosen application theme. A Powerline-capable terminal font is recommended.

The interactive-subagents launcher explicitly loads the same footer for fresh and resumed agents, including restricted sessions.
