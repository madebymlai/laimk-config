# Pi

Opinionated Pi setup: extensions, `github-dark-default` theme, and personal defaults ([`settings.json`](settings.json)). Skills and subagents live in [μSkills](https://github.com/madebymlai/uSkills).

## Included extensions

- [`powerline-footer/`](extensions/powerline-footer/): single-row Catppuccin Mocha Powerline footer with model, effort, cumulative tokens, context bar (green < 256k, peach >= 256k, red >= 512k), `bash-guard` status badge, and project/branch.
- [`interactive-subagents/`](extensions/interactive-subagents/README.md): tmux-backed interactive subagents with `pi.subagents.agents` package discovery.
- [`bash-guard/`](extensions/bash-guard/README.md): hard-blocks catastrophic `bash` calls by default; toggle interactive prompts with `/bash-guard`.
- [`browser/`](extensions/browser/README.md): opt-in (`/browser on`) Playwright headless Chromium tools for live SPA debugging.
- [`prompt-snippets/`](extensions/prompt-snippets/README.md): toggleable per-message prompt snippets (`alt+s` or `/snippets`).
- [`web-search/`](extensions/web-search/): Exa neural search (`EXA_API_KEY` or `extensions/web-search/auth.json`; see [`auth.example.json`](extensions/web-search/auth.example.json)).
- [`web-fetch/`](extensions/web-fetch/): HTML/PDF extraction via Defuddle and `unpdf`.
- [`ask-user-question.ts`](extensions/ask-user-question.ts): multiple-choice question tool for the model.
- [`custom-header.ts`](extensions/custom-header.ts): minimal custom TUI header.

## Install as Pi packages (no clone)

Install the extensions and theme from this repo, and the skills + subagents from [μSkills](https://github.com/madebymlai/uSkills):

```sh
pi install git:github.com/madebymlai/laimk-config
pi install git:github.com/madebymlai/uSkills
```

## Full local setup (checkout + personal settings)

Run from the repo root (pass `--deps` on a fresh clone to run `npm install` in `pi/` and `pi/extensions/*/`):

```sh
../install.py pi --deps
```

Pass `--uskills-dir ~/git/uSkills` to point Pi at a local μSkills checkout instead of GitHub.

`install.py pi` is idempotent and:

- Links `pi/extensions/*` and `pi/themes/*` into `~/.pi/agent/` (pruning stale symlinks that pointed into this checkout; edits apply on `/reload`).
- Deep-merges [`settings.json`](settings.json) into `~/.pi/agent/settings.json` while keeping unrelated keys and existing packages intact.

For Playwright browser tools, install Chromium once after `--deps`:

```sh
npx --prefix extensions/browser playwright install chromium
```

For `web_search`, export `EXA_API_KEY` or copy `extensions/web-search/auth.example.json` to `extensions/web-search/auth.json`.

## Powerline footer

```text
 gpt-6.2-astra high  ↑635k ↓116k  ▰▰▰▰▱▱▱▱▱▱ 123k  BG ON  laimk-config  main 
```

The bar represents the model's effective context limit; the number beside it is **tokens currently used**, not the limit or a percentage. Context color turns peach at 256k and red at 512k independently of the model limit. The footer is also loaded for fresh and resumed subagents without granting extra tools. Use a Powerline-capable font (most Nerd Fonts include the separator glyphs).

## Verify

```sh
npm run verify            # check + lint + unit & integration tests + load check
../scripts/verify.sh      # repo-wide verification
```
