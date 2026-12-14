---
name: bake
description: Turn raw intent or a shaped brief into verified, reviewed, delivered code.
disable-model-invocation: true
---

# Bake

Take a task from conversation context, a prompt, a handoff file, or a `beads` id to verified, reviewed, delivered code.

1. Confirm the target behavior and testing seams; settle any open choice that changes behavior, data, or interfaces with the user before editing code.
2. Create a topic branch from the currently checked-out branch in its own git worktree and work there, keeping the main checkout untouched.
3. State your mode and why in one line, then proceed:
   - `sliced`: when work splits into independent vertical slices or a wide multi-file sweep, read [`SLICING.md`](SLICING.md) and run the frontier.
   - `fresh worker`: when one cohesive change follows context pollution or dead ends, delegate to a fresh worker subagent with the topic worktree as its working directory for a clean slate.
   - `direct`: when one cohesive change has focused prior context, implement in the topic worktree (loading `tdd`).
4. Run all checks until green in the topic worktree. For non-trivial changes, such as logic, state, interfaces, or multi-slice work, dispatch a fresh reviewer subagent with a blind brief (`base..HEAD` and the stated intent). Triage reviewer and any worker-reported findings into a closed docket (`FIX` / `WONTFIX`); when any `FIX` items exist, resolve them in one pass and run a follow-up reviewer subagent check over those fixes, stopping to report to the user if unresolved defects remain.
5. Land the topic branch per the repository's flow (push and open a PR from the worktree, or merge locally into the base branch from the main checkout), remove temporary worktrees, delete merged or pushed topic branches, close any `beads` items created for the run, and report what landed, what ran green, and what review or workers flagged (or why review was skipped).
