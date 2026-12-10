---
name: improve-codebase-architecture
description: Scan a codebase for deepening opportunities, present them as a visual HTML report, then prep whichever one you pick.
disable-model-invocation: true
---

# Improve Codebase Architecture

Surface architectural friction and propose deepening opportunities: refactors that turn shallow modules into deep ones for testability and AI-navigability.

Read [DEEPENING.md](DEEPENING.md) first and use its exact vocabulary, dependency categories, and seam principles throughout.

## Process

### 1. Explore

Scope before scanning (YAGNI). Deepening pays off on code that changes often and is hard to reason about: routine edits to simple code and untouched complex code both earn little from refactoring.

- If the user named a direction (a module, subsystem, or pain point), start there.
- Otherwise, check recent commit history (`git log --oneline`) for files and areas that recur, then narrow to the ones that are long, deeply nested, or thick with branches. Widen the net if changes have no clear hotspot.

Send a `laimk:scout` subagent to trace the candidate seams, locating definitions, callers, and tests, and reading representative call sites to check where friction actually lives:

- Where does understanding one concept require bouncing across many small modules?
- Where are modules shallow, with an interface nearly as complex as the implementation?
- Where have pure functions been extracted just for testability while real bugs hide in how callers wire them (no locality)?
- Where do tightly coupled modules leak across their seams?
- Which areas are untested or hard to test through their current interface?

Apply the deletion test to anything you suspect is shallow: if deleting it makes complexity vanish rather than spread across callers, it was a pass-through hiding nothing real. Prefer reframings that eliminate branches, modes, or layers over ones that merely reorganize complexity.

### 2. Present candidates as an HTML report

Read [HTML-REPORT.md](HTML-REPORT.md) and render the report as a self-contained HTML file in the OS temp directory (`$TMPDIR`, falling back to `/tmp` or `%TEMP%` on Windows) at `<tmpdir>/architecture-review-<timestamp>.html` so nothing lands in the repo. Open it for the user (`xdg-open`, `open`, or `start`) and print the absolute path.

Stop after writing and opening the report; hold interface proposals until the user picks a candidate, then ask: "Which of these would you like to explore?"

### 3. Prep loop

Once the user picks a candidate, read [`../prep/SKILL.md`](../prep/SKILL.md) and work through constraints, dependencies, the shape of the deepened module, what sits behind the seam, and what tests survive. Pass [DEEPENING.md](DEEPENING.md) vocabulary and the dependency category if `prep` dispatches `laimk:designer`.
