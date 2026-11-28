---
name: migrate
description: Port code to a new implementation with the old one as the oracle. Use for a rewrite or a language migration.
---

# Migrate against an oracle

The old implementation is the definition of correct. Do not edit it to make a comparison pass.

## Inner loop (local, seconds)
1. Run `python migration/shadow.py <candidate>`. Take the largest difference group.
2. Read the record: step, piece, first differing byte, lengths. Guess the cause.
3. Write one input that must show the difference. Run both versions on it.
4. When the outputs match, the guess was wrong. Guess again.
5. When they differ in the way the record shows, change the NEW code. Port what the old code does. Do not guess.
6. Add a test that fails before the change and passes after it.

## Human gate
Show the diff and the evidence. A human reviews it before it goes to the outer loop.
Say so openly when a fix only copies old output into the new code. That is not a fix.

## Outer loop (real traffic)
Compare builds with and without the fix on similar requests. The fingerprint must disappear.
When it stays, go back to the inner loop with the new evidence.

## Memory loop
After a correction, save three things: a rule in CLAUDE.md (with the reason), a search of the
codebase for the same mistake, and a test or lint that keeps it out.
