# Cost model: measured numbers

Measured with Claude Code 2.1.348 in headless mode on a ~11k-line TypeScript/React repo
(see `evals/token-efficiency/` in the skill library for method and raw numbers).

- Fixed context sent on every round trip at session start: ~37k tokens (system prompt, tools,
  CLAUDE.md, skill list, hooks). It grew to 48-61k by the end of a task.
- One round trip therefore costs ~40-60k tokens of (mostly cached) input. Saving one round trip
  saves more than any realistic trimming of a single command's output.
- A 5k-character tool result added in round trip 2 of 14 is re-sent 12 more times: ~15k tokens.
- Invoking a skill costs one round trip plus its body on every later round trip. A skill must
  save at least one round trip to pay for itself, which is why this one stays out of small tasks and read-only
  questions (a 6-round-trip question has little to save).

## Recipes

All checks in one call, details only on failure (`S` = your scratch directory):

```bash
pnpm typecheck > "$S"/tc.log 2>&1; echo "typecheck=$?"
pnpm test > "$S"/test.log 2>&1; echo "test=$?"; tail -n 5 "$S"/test.log
pnpm lint > "$S"/lint.log 2>&1; echo "lint=$?"
```

Dependency map from imports:

```bash
rg -l "from '.*/session'" src   # who imports the module you will change
```
