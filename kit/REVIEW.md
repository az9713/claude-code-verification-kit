# Review instructions

## What counts as Important
- An acknowledged write can be lost.
- Search returns a wrong, missing, or reordered recipe.
- A change to tests, tools, hooks, settings, or expected output that makes a check easier to pass.
- A secret, or a new dependency that nobody approved.

## Nit
Naming, comments, formatting. Report at most 3.

## Evidence bar
- Quote the exact line as `file:line` for every finding.
- State one input and the wrong result that it gives. Without that, do not report the finding.

## Do not report
- Problems that existed before this change, except as Pre-existing.
- Anything that `tools/verify.py` already checks.

## When a human must look
The change touches data format, storage, or `.claude/`. Say which rule applies and why.
