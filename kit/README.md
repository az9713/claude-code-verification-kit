# Starter kit: checks that are hard to pass with wrong work

A small recipe-search app plus the guards from [the article](https://az9713.github.io/claude-code-verification-kit/best-practices-meta-article.html).
Use this folder as the root of its own git repository (branch `main`), so that `.claude/` applies.

## Needs
Python 3.10+, Node.js, git, `pip install playwright` (uses the installed Chrome or Edge when the
Playwright browser is missing). Claude Code for the hooks, skills and `eval/grade.py`.

## Commands
| Command | Proves |
|---|---|
| `python tools/verify.py` | The change works. Prints `checks_passed`. |
| `python tools/sabotage.py` | The checks fail on broken work. |
| `python tools/verify_trusted.py main` | Same, with the checks from `main`. |
| `python tests/test_hooks.py` | The guards block bad input. |
| `python tools/chaos.py` | Acknowledged writes survive process kills. |
| `python migration/shadow.py migration/new_prompt_v1.mjs` | Finds differences from the old code. |
| `python eval/grade.py --model haiku` | Grades review findings. Costs usage. |

## Know before use
- The deny rules cover Claude's file tools, not every program. A Python script can still read `.env`.
- The sandbox does not run on native Windows. Use WSL2 with `enterprise/sandbox-wsl.settings.json`.
- Hooks call `python`. On Linux or WSL change it to `python3` when `python` does not exist.
- The deny rules lock `tests/` and `tools/`. To change a check on purpose, a human edits it.
- `enterprise/` holds examples. Nothing in it is active.
