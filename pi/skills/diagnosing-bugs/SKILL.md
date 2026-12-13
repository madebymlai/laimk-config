---
name: diagnosing-bugs
description: Diagnosis loop for hard bugs, intermittent failures, and performance regressions. Use when the root cause is unclear or the user asks to diagnose or debug.
---

# Diagnosing Bugs

Each phase ends on a gate. Move to the next phase only when the gate holds.

## Phase 1: Build a tight feedback loop

This phase is the skill: with a tight signal that goes red on the bug, everything after it is mechanical. If you catch yourself reading code to form a theory before a red command exists, stop and build the loop first.

Pick the fastest automated signal that reaches the bug:

- Standard paths: a failing test at the nearest seam, a curl or HTTP script against a dev server, a CLI run diffed against a known-good snapshot, or a headless browser script (Playwright or Puppeteer) asserting on DOM, console, or network.
- Trace replay: save a real request, payload, or event log to disk and replay it through the code path in isolation.
- Minimal harness: boot the smallest subsystem (mocking unrelated dependencies) that invokes the failing path directly.
- Property or fuzz loop: run hundreds of generated inputs to expose "sometimes wrong output" bugs.
- Bisection or differential loop: automate a check for `git bisect run`, or run the same input across old vs new versions or configs and diff outputs.
- Human-in-the-loop (last resort): when UI clicks are unavoidable, drive the user with `scripts/hitl-loop.template.sh` so answers come back as structured output.

Tighten the loop until it is fast (seconds, not minutes), deterministic (pinned clock, seeded RNG, isolated state and network), unattended, and sharp (asserts the user's exact symptom rather than merely crashing or exiting non-zero). For intermittent bugs or Heisenbugs, amplify the reproduction rate first by repeating 100x, parallelizing, adding contention, constraining resources, or narrowing timing windows until it reproduces reliably (a 50% flake is debuggable; 1% is not).

If you genuinely cannot build a loop, stop, list what you tried, and ask the user for environment access, a captured artifact (such as a HAR, logs, core dump, or recording), or temporary instrumentation. Wait for a loop before hypothesizing.

Gate: one named command, already run with its output shown, that goes red on the user's exact symptom, runs fast and unattended, and repeats reliably.

## Phase 2: Reproduce and minimize

Re-run the command to verify it hits the exact symptom the user reported (not an adjacent failure) and record the baseline error, output, or timing.

Minimize the repro by cutting inputs, callers, config, data, and steps one at a time, re-running after each cut. Fewer moving parts shrink the hypothesis space and yield a clean regression test.

Gate: removing any single remaining element turns the loop green.

## Phase 3: Hypothesize

Write 3 to 5 ranked, falsifiable hypotheses before testing any of them; single-hypothesis debugging anchors on the first plausible guess. State each as a concrete prediction: if X is the cause, changing Y will clear the failure or changing Z will worsen it. Discard or sharpen any guess that cannot make a falsifiable prediction.

Share the ranked list with the user before testing so domain context can re-rank or prune it, then continue with your ranking without blocking.

## Phase 4: Instrument and bisect

Design each probe to discriminate between competing hypotheses, and change one variable at a time to avoid confounding factors or observer effects that mask timing bugs.

Prefer a debugger or REPL inspection where available; otherwise place targeted logs at module boundaries that separate hypotheses, tagged with a unique prefix such as `[DEBUG-a4f2]` so cleanup is one grep.

For performance regressions, establish a baseline measurement first, such as a timing harness, profiler, or query plan, and bisect before changing code.

Gate: before editing production code, state the confirmed mechanism in two sentences: where the wrong state originates (not merely where it threw) and why it produces the symptom.

## Phase 5: Fix and lock down

Fix the mechanism where the wrong state originates; swallowing exceptions, widening guards, adding retries, or loosening assertions at the throw site only suppresses the symptom.

Write a regression test before fixing when a real seam exists: a boundary that reproduces the bug pattern as callers actually hit it, asserting the mechanism rather than "does not throw". If every available seam is too shallow to reproduce the real chain or concurrency pattern, report the missing seam as a finding and skip the shallow test.

Watch the regression test fail on the expected symptom (when present), apply the fix, watch it pass, and re-run the un-minimized Phase 1 command to confirm the original symptom is gone.

## Phase 6: Cleanup

Before declaring done: grep for your `[DEBUG-...]` prefix and remove every temporary log, delete any throwaway harness or debug script, verify the Phase 1 loop and regression test stay green after cleanup (or note the missing seam), and record the confirmed mechanism in the commit or PR message.
