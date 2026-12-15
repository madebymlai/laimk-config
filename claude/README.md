# Claude Code

Personal Claude Code defaults ([`settings.json`](settings.json)) and shared Catppuccin Mocha Powerline status line ([`shared/statusline.py`](../shared/statusline.py)). Skills and subagents live in [μSkills](https://github.com/madebymlai/uSkills).

## Install μSkills only

Install the `uskills` skills and subagents straight from GitHub, with no checkout:

```text
/plugin marketplace add madebymlai/uSkills
/plugin install uskills@uskills
```

## Install the status line only

Requires Python 3 and a terminal font with Powerline glyphs. Git is optional; without it, the branch label is omitted.

```sh
../install.py claude --statusline-only
```

This replaces only `statusLine` in `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json`. Other settings, including hooks and permissions, are preserved. Re-running it is safe. The command points at [`shared/statusline.py`](../shared/statusline.py) in this checkout; keep the checkout in place, or rerun the installer after moving it.

The one-row Catppuccin Mocha Powerline footer shows:

- Current model and reasoning effort, when Claude supplies it.
- `↑` input and `↓` output tokens **in the current context**, not cumulative session totals. Input includes fresh input, cache writes, and cache reads.
- A ten-cell context bar labelled with **used input tokens only**: no percentage or printed maximum. Full scale is Claude's reported `context_window_size`, not an independently inferred compaction threshold. Output is excluded from the bar, matching Claude's occupancy calculation.
- Current directory basename and Git branch when space permits. These disappear first on narrower terminals; very narrow terminals use clipped compact text.

Startup/no usage shows a green empty bar, `▱▱▱▱▱▱▱▱▱▱ 0`, like Pi. Nonzero usage with unknown occupancy still shows `░░░░░░░░░░ ?`. Context colors are green below 256k input tokens, peach from 256k, and red from 512k, independently of the model's context limit.

Claude's **native permission-mode indicator remains below this row**. Claude 2.1.318 does not send the live mode to custom status lines; no hook tracking or potentially stale permission badge is added. The script does not read transcripts or change permission settings. Token semantics follow that version's [documented status-line data](https://code.claude.com/docs/en/statusline).

Claude picks up changes on its next status-line update, such as a permission-mode change. Restart Claude if needed. `disableAllHooks: true` or managed hook policy can prevent custom status lines from running.

## Install all personal settings

```sh
../install.py claude
```

This installs the status line, deep-merges [`settings.json`](settings.json), and registers `madebymlai/uSkills` as the `uskills` marketplace (pass `--uskills-dir ~/git/uSkills` to point at a local checkout for live editing). **Unlike `--statusline-only`, it changes model, effort, permissions, and other preferences**, including enabling permission bypass and disabling bundled/synced skills, workflows, and the built-in `Explore` and `Plan` subagents. Unrelated settings and existing hooks remain intact.

## Verify

```sh
../scripts/verify.sh
```
