---
name: improve-codebase-architecture
description: Scan a codebase for deepening opportunities, present them as a visual HTML report, then prep whichever one you pick.
disable-model-invocation: true
---

# Improve Codebase Architecture

Surface structural friction across a codebase and propose high-leverage deepening refactors that turn shallow modules into deep ones, improving testability and AI-navigability.

Read [DEEPENING.md](DEEPENING.md) first and use its exact vocabulary, dependency categories, and seam principles throughout.

## Process

### 1. Scope via hotspots and change coupling

Deepening pays off where code changes often and is hard to reason about (YAGNI): routine edits to simple files and complex files nobody touches both earn little from refactoring.

- If the user named a direction (a module, subsystem, or pain point), scope to that area.
- Otherwise, mine git history (`git log --name-only`) for two objective signals across both application and test code: hotspots (files with high churn and high nesting, branching, or size) and change coupling (files across separate modules that repeatedly change in the same commits). Widen the net only if history shows no clear hotspot.

### 2. Scout and verify candidates

Send a `laimk:scout` subagent to trace the scoped seams, locating definitions, callers, and tests, and reading representative call sites to find structural friction:

- Shallow pass-throughs and classitis: modules that fail the deletion test (deleting them makes complexity vanish rather than spread across callers) or force readers to bounce across tiny wrappers to understand one concept.
- Branch and mode sprawl: ad-hoc booleans, nullable modes, or special cases bolted onto existing flows that a cleaner state model, pulling complexity downward, or defining errors out of existence would eliminate.
- Seam leakage and wrong ownership: feature logic leaking into shared paths, co-changing files split across misplaced seams, or bespoke helpers duplicating a canonical module.
- Weak contracts: casts, unnecessary optionality, or silent fallbacks papering over unclear invariants, or non-atomic multi-step flows that can leave partial state.
- Test friction: pure helpers extracted solely for unit testing while real bugs hide in caller wiring, or code that cannot be tested cleanly through its external interface.

Apply a strict materiality gate before accepting any candidate. Re-open the cited callers and tests to confirm no caller relies on the behavior you plan to change, and verify the proposal spends complexity well: the new structure must delete more complexity (branches, modes, wrappers, leaked invariants) than it adds. Reject candidates that merely relocate complexity, optimize for file line count, chase style, or introduce speculative abstractions where boring direct code is clearer.

Gate: at most 3 to 5 verified, high-conviction candidates ranked by leverage (or report explicitly that nothing cleared the materiality bar and stop).

### 3. Present candidates as an HTML report

Read [HTML-REPORT.md](HTML-REPORT.md) and render the verified candidates as a self-contained HTML file in the OS temp directory (`$TMPDIR`, falling back to `/tmp` or `%TEMP%` on Windows) at `<tmpdir>/architecture-review-<timestamp>.html` so nothing lands in the repo. Open it for the user (`xdg-open`, `open`, or `start`) and print the absolute path.

Stop after writing and opening the report; hold interface proposals until the user picks a candidate, then ask: "Which of these would you like to explore?"

### 4. Prep loop

Once the user picks a candidate, read [`../prep/SKILL.md`](../prep/SKILL.md) and work through constraints, dependencies, the shape of the deepened module, what sits behind the seam, and what tests survive. Pass [DEEPENING.md](DEEPENING.md) vocabulary and the dependency category if `prep` dispatches `laimk:designer`.
