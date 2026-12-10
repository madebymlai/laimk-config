---
name: diagnosing-bugs
description: Diagnosis loop for hard bugs, intermittent failures, and performance regressions. Use when the root cause is unclear or the user asks to diagnose or debug.
---

# Diagnosing Bugs

## Phase 1: Build a tight feedback loop

Build a loop that goes red on the user's exact symptom before reading code to form a theory. Pick the fastest automated signal that reaches the bug: a failing test, CLI or HTTP check, trace replay, isolated minimal harness, property or fuzz loop, `git bisect run`, or a differential run comparing old and new behavior. Use `scripts/hitl-loop.template.sh` as a last resort when human interaction is unavoidable.

Tighten the loop until it is fast (seconds, not minutes), deterministic (pinned clocks, seeded RNG, isolated state), unattended, and asserts the specific symptom. For intermittent bugs, raise the reproduction rate first by repeating, parallelizing, adding contention, or narrowing timing windows until it fails reliably enough to debug.

If you cannot build a loop, stop, list what you tried, and ask the user for environment access, a captured artifact (HAR, logs, core dump, timestamped recording), or temporary instrumentation.

Done when you have run one repeatable command, shown its red output, and confirmed it catches the exact symptom.

## Phase 2: Reproduce and minimize

Re-run the loop to confirm repeatability and record the baseline error, output, or timing.

Shrink the repro to the smallest scenario that still goes red: strip inputs, callers, config, data, and steps one at a time, re-running after each cut.

Done when removing any single remaining element turns the loop green.

## Phase 3: Hypothesize

Write 3 to 5 ranked, falsifiable hypotheses before testing any of them. State each as a concrete prediction: if X is the cause, changing Y will clear the failure or changing Z will worsen it. Discard or sharpen any hypothesis without a falsifiable prediction.

Share the ranked list with the user before testing so domain context can re-rank or prune it, then proceed with your ranking without blocking.

## Phase 4: Instrument

Test one prediction and change one variable at a time. Prefer a debugger or REPL where available; otherwise place targeted logs at the boundaries that separate competing hypotheses, tagged with a unique prefix such as `[DEBUG-a4f2]` for single-grep cleanup.

For performance regressions, establish a baseline measurement (timing harness, profiler, query plan) and bisect before changing code.

## Phase 5: Fix and lock down

Turn the minimal repro into a failing regression test before fixing when a real seam exists: a boundary that reproduces the bug pattern as callers actually hit it. If every available seam is too shallow to reproduce the real chain or concurrency pattern, report the missing seam as a finding and skip the shallow test.

Watch the regression test fail on the expected symptom (when present), apply the fix, watch it pass, and re-run the un-minimized Phase 1 loop to confirm the original symptom is gone.

## Phase 6: Cleanup

Before declaring done: grep for your `[DEBUG-...]` prefix and remove every temporary log, delete any throwaway harness or debug script, verify the regression test passes (or note the missing seam), and state the confirmed root cause in the commit or PR message.
