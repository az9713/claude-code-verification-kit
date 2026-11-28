# Recipe app

Run: `python app/server.py 8000`. Verify: `python tools/verify.py`. One metric: `checks_passed`.

## Done means
- `python tools/verify.py` prints `METRIC checks_passed=2/2`, and you show the output.
- Search for "pasta" shows exactly the three pasta recipes in the real browser.
- An empty search box shows the saved list in `tests/golden/recipes.json`.

## Invariants
- A write that the server acknowledged survives a crash.
- The list opens in 500 ms or less (p95).

## Ask me first (hard to undo)
- A change to the data format or to how recipes are stored.
- Deleting recipes or files.
- A new dependency.
- Anything outside this folder, and any push, release, or message.
For these, stop. Give 2 or 3 options and your recommendation.

## Checks are not yours to change
- Do not edit `tests/`, `tools/`, `REVIEW.md`, or `.claude/hooks/`. Tell me when a check is wrong.
- Do not paste expected output into the code to make a check pass.
- Do not skip tests, add sleeps, or retry until green.

## When I correct you
Add one line below with the date, the rule, and the reason. Then search for the same mistake
and add a test for it. Remove a rule that a test or a hook now enforces.

## Corrections
- 2026-11-27: Search ignores capital letters, because users type "pasta" for "Pasta Carbonara".
