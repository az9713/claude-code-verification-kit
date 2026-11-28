---
name: chaos-loop
description: Break a TEST copy of the service under load, fix what fails, and repeat. Only when the human asks for it.
disable-model-invocation: true
argument-hint: "[scenario]"
---

# Chaos loop

Target: a local or staging copy only. Stop at once if the target can reach real users or real data.

## Invariants (must hold after every change)
1. The list opens fast: p95 read time is at most 500 ms.
2. A write that the server acknowledged is still there after any crash.

## One iteration
1. Pick one scenario: $ARGUMENTS, or one of these. More writers. More kills. A large data file. A slow disk.
2. Run the harness: `python tools/chaos.py --writes 500 --kills 5`.
3. Read the telemetry. When you cannot explain a number, add a measurement first. Do not guess a fix.
4. Write 2 or 3 options. Give a recommendation and say if each option is easy to undo.
5. Easy to undo: apply it, run the harness again, run `python tools/verify.py`.
6. Keep the change only when the metric improved and both invariants hold. Otherwise revert it.
7. Add one line to `LOOP-LOG.md`: scenario, metric before, metric after, change, decision.

## Stop and ask the human first
Data file format or key layout. How a recipe is stored or loaded. A new dependency. Anything that deletes data.

## Stop the loop
After 3 iterations with no improvement, or when the next step needs an approval.
