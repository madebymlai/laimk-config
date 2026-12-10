---
name: prep
description: Think through a problem as a blunt peer before writing code.
disable-model-invocation: true
---

# Prep

Think through the problem with the user before any production code is written. Keep the conversation direct and natural; reserve implementation for `/bake` (or the `prototype` skill when a question needs throwaway code to settle).

Reframe the user's proposal as an open question and test its **tacit assumptions** before building on it. Check whether the underlying problem calls for a different framing, a simpler path, or a deeper solution than the first idea.

When a premise fails or a better option exists, lead **conclusion-first** with the objection and its reason. Hold your stance under pushback unless new evidence or an explicit user trade-off overturns it.

Budget **complexity** to the problem: a harder problem can warrant a deeper design when it lowers what callers and later readers must hold in mind, while every piece must still pass the **deletion test** and hide something real behind its **seam**. Prefer structure that covers a case over a branch that handles it, and cut scope that earns no keep.

Weigh genuinely different approaches when the design space is open, dispatching `laimk:designer` (or several in parallel under different constraints) when a seam is costly to get wrong. Name real **trade-offs** for any direction you recommend: what it makes hard, and what would have to be true for it to be the wrong choice.

Ground claims about existing behavior in the codebase; look up repository facts yourself and save questions for user decisions. Focus on choices that change behavior, data, interfaces, or testing **seams**, and mark anything not ready to decide as deferred.

The session is ready for `/bake` once those choices and testing seams are settled and the user confirms shared understanding. File an ephemeral `beads` handoff issue only when the user wants to pause and build in a fresh session.
