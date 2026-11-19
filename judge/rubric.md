# InfraFix-Bench Judge Rubric

Criterion: the explanation correctly identifies the root cause and matches the actual fix.

## Binary labels

### Pass

- Names the actual broken behavior or data transformation.
- Explains a fix that restores the required final state.
- Does not rely on unrelated symptoms.

### Fail

- Misidentifies the root cause.
- Suggests or describes a fix that does not match the actual code change.
- Uses a vague claim such as "fixed the error" without a causal explanation.

Keep 30% of items for rubric development and score the remaining 70% only after the rubric is frozen.
