---
name: bake
description: Take a task from intent to verified, independently reviewed, landed code.
disable-model-invocation: true
---

# Bake

Take a task from conversation context, a prompt, a handoff file, or a `beads` id to verified, reviewed, landed code.

1. **Settle open choices.** Verify that target behavior and testing **seams** are clear. When a choice that changes behavior, data, or interfaces is genuinely open, settle it with the user before editing code.
2. **Branch in a worktree.** Create a topic branch from the currently checked-out branch in its own git worktree and work there, keeping the main checkout untouched.
3. **Size and build.** Judge whether one clean window holds the change or whether **context isolation** earns its coordination cost.
   - **Single window:** Implement with `tdd` inside the topic worktree: directly when this session is fresh, or via a single fresh `worker` subagent pointed at that worktree when prior discussion would cause **context rot**.
   - **Multiple windows:** When work exceeds one clean window, splits into independent **vertical slices**, or requires an **expand–contract** **wide refactor**, read [`SLICING.md`](SLICING.md) and run the **frontier**.
4. **Verify and review.** Run all checks until green in the topic worktree. For non-trivial changes (logic, state, interfaces, or multi-slice work), dispatch a fresh `reviewer` subagent with `base..HEAD` and the stated intent, letting it pull the diff itself; triage findings into a **closed docket** (`FIX` / `WONTFIX`); when any `FIX` items exist, resolve them in one pass and run a follow-up `reviewer` check over those fixes (stopping to report to the user if unresolved defects remain).
5. **Land and clean up.** Follow the repository's landing flow: check the repo's `AGENTS.md` first; when the repo uses pull requests (stated in `AGENTS.md`, shown by PR merges in recent `git log`, or enforced by branch protection), push the topic branch from its worktree and open a PR; otherwise merge the topic branch locally into the base branch from the main checkout, leaving the push to the user. Remove temporary worktrees and delete merged or pushed topic branches, close any `beads` items created for the run, and report what landed, what ran green, and what the reviewer caught (or why review was skipped).
