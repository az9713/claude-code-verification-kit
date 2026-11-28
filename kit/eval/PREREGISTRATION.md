# Preregistration: written before the first grader run

**Construct.** A review finding is *correct* when both statements are true:
1. It quotes a line that exists in the code, exactly.
2. It describes the bug in the one-sentence answer key. For clean code, the only correct finding is "no bug".

**Not the construct.** Length, tone, confidence, politeness, caveats.

**Items.** `items.jsonl`, 12 items. 8 contain a seeded bug. 4 are clean controls.
Labels are in `author_label`. One author wrote them. They are NOT independent expert labels.

**Metrics.** Agreement with the labels, Cohen's kappa, and a 95% Wilson interval for the pass rate.

**Comparisons.** Rubric A vs rubric B (reworded) on one model. Rubric A on a second model.

**Decision rule.** Trust the grader on this item set only if all are true:
- kappa >= 0.8 in every run,
- no run changes the pass rate by more than 1 item,
- no item ends as ERROR.

**Known limit.** 12 items is a smoke test. The source guidance sets 100 items as the floor for a
multi-turn eval and 1,000 for a single-turn eval. Do not compare models with this set.
