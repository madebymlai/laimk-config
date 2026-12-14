# laimk-config

Personal monorepo for agentic software engineering workflows, mirrored across **Claude Code**, **Antigravity**, and **Pi** (plus **Beads** for multi-window slicing).

Built for daily personal use and kept opinionated as models improve, with everything free to use, fork, or cherry-pick if any piece fits your own setup.

Companion monorepo: [laimk-teach](https://github.com/madebymlai/laimk-teach) (single-subject Obsidian study vaults taught by the same three agents).

## Philosophy

As models get smarter, agent workflows should get simpler. Instead of heavy multi-stage pipelines and permanent spec documents, this setup splits engineering work into two user-invoked phases (`shape` and `bake`), backed by a small set of sharp model-invoked skills and five focused subagents.

## Core workflow

1. **`/shape`** thinks through a problem with you before any production code is written. It tests tacit assumptions, pushes back conclusion-first when a premise fails, looks up repository facts itself, weighs genuinely different designs (dispatching `designer` when an interface, flow, or system design is costly to reverse, or using `prototype` when throwaway code settles a question), and distills settled choices, testing seams, and deferred items into a short brief in chat.
2. **`/bake`** takes a brief from chat, a prompt, a handoff file, or a `beads` id to verified, reviewed, delivered code inside an isolated git worktree:
   - Execution mode: picks `sliced` (independent vertical slices or wide multi-file sweeps tracked in `beads` via `bake/SLICING.md`), `isolated` (a `worker` subagent when the window is heavy/compacted or edit-verify churn would crowd the main thread), or `direct` (in-place with `tdd` when the window is light and the loop is short).
   - Verification and review: runs checks green, dispatches a fresh `reviewer` over `base..HEAD` for non-trivial changes, triages findings into a closed `FIX` / `WONTFIX` docket, and lands via PR or local merge depending on the repository's flow.

## Skills and subagents

All three tools share a single [`skills/`](skills/) directory with 8 skills:

- **User-invoked:** `shape`, `bake` (+ `SLICING.md`), `handoff` (write a fresh-session handoff file outside the workspace), `improve-codebase-architecture` (identify shallow modules and propose deepening refactors).
- **Model-invoked:** `tdd` (test-first at agreed seams with non-laundered expectations), `diagnosing-bugs` (tight red loop, minimal repro, falsifiable hypotheses, mechanism gate before edits), `prototype` (throwaway code to answer a design or UI question), `writing-for-agents` (context pointers, leading words, and pruning no-ops).

Claude Code and Antigravity ship the same 5 subagents (with Pi providing subagent support via its extension):

- `scout`: fast read-only codebase recon.
- `worker`: end-to-end TDD implementation inside a brief.
- `reviewer`: read-only defect review returning concrete triggering inputs or states.
- `designer`: interface and system design proposals with real trade-offs.
- `researcher`: sourced web research for questions the repo cannot answer.

## Layout

Shared skills, root plugin/package manifests, baseline rules, Beads tooling, and one directory per tool:

- [`skills/`](skills/): Shared skills consumed by Claude Code (`.claude-plugin/plugin.json`), Antigravity (`.antigravity-plugin/plugin.json`), Pi (`package.json` / `pi/setup-settings.sh`), and `npx skills`.
- [`agents/`](agents/): Antigravity subagent definitions (paired with `.antigravity-plugin/plugin.json` at the repo root).
- [`claude/`](claude/README.md): Claude Code settings, Catppuccin Mocha Powerline status line, and Claude subagent definitions (`claude/agents/`).
- [`antigravity/`](antigravity/README.md): Antigravity settings and status line.
- [`pi/`](pi/README.md): Pi extensions (Powerline footer, subagents, background terminals, `fd`/`rg`, ask-user, Firecrawl) and theme ([setup](pi/SETUP.md)).
- [`beads/`](beads/setup-bd.sh): Global `PRIME.md` and `setup-bd` initializer for ephemeral multi-slice work.
- [`AGENTS.md`](AGENTS.md): Shared rules for git flow, review triage, domain types, and complexity.

## Install or borrow pieces

All three harnesses can install the skills and subagents straight from GitHub without cloning:

- **Claude Code:** `/plugin marketplace add madebymlai/laimk-config`, then `/plugin install laimk@laimk-config`
- **Antigravity:** `agy plugin install https://github.com/madebymlai/laimk-config`
- **Pi:** `pi install git:github.com/madebymlai/laimk-config`
- **Skills only (any harness):** `npx skills add madebymlai/laimk-config`

For the status lines, Beads setup, or personal settings overrides, clone the repo and follow the tool's guide:

```sh
git clone https://github.com/madebymlai/laimk-config ~/git/laimk-config
```

- [Claude Code](claude/README.md): install only the status line (`./setup-statusline.sh`), or run `./setup-settings.sh`.
- [Antigravity](antigravity/README.md): install only the status line (`./setup-statusline.sh`) or the full setup (`./setup-settings.sh`).
- [Pi](pi/SETUP.md): run `./setup-settings.sh` (pass `--deps` to install extension dependencies).

Note: the full `setup-settings.sh` scripts merge personal defaults, including permissive auto-approval settings. If you are adopting parts of this repo, read each tool's README first or cherry-pick just the plugin, status line, or individual skills.

## License

Released under the [MIT License](LICENSE). Use it as-is, fork it, or lift individual skills, agents, or scripts into your own setup.
