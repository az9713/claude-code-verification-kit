---
name: verify
description: Prove that a change works by running the real recipe app. Use after every code change and before every commit.
---

# Verify

1. Run `python tools/verify.py`. The run is good only when it prints `METRIC checks_passed=2/2`.
2. Open `.claude/evidence.png`. Describe what the screenshot shows. Compare it with the request.
3. Run `python tools/checklist.py -` with the changed file names on stdin. Answer each item that it prints.
4. When you changed a check or added a feature, run `python tools/sabotage.py`. Every line must say `CAUGHT`.
5. When you changed `app/server.py`, run `python tools/chaos.py`.

## Rules

- Fix the code. Do not edit `tests/`, `tools/`, or `tests/golden/` to get a pass.
- Do not skip a test, add a sleep, or retry until a test passes. Find the cause.
- When a check still fails after three rounds, stop. Report the failing output to the human.
- Report the commands that you ran and their output. "It works" is not evidence.
