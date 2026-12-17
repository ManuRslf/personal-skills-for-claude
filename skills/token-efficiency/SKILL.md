---
name: token-efficiency
description: Use when a task will change 3+ files or span 2+ modules (multi-file changes, refactors, moves, renames), when debugging needs repeated builds or test runs, or when a session's context is getting long. Not for read-only questions or code explanations, single-file edits, one-command tasks, or conversation.
metadata:
  version: "1.0.0"
---

# Token efficiency

Fewer tokens per completed task, same correctness. Cut waste, never reasoning. If a rule below
conflicts with correctness, correctness wins.

## Cost model (why these rules)

Every tool round trip re-sends the whole conversation. Total tokens ≈ round trips × context size,
and anything added to context early is paid again on every later round trip. Two levers:
**fewer round trips** and **less bulk entering context**. Numbers: [references/cost-model.md](references/cost-model.md).

## 1. Scale effort to risk

| Task | Plan | Verification |
|---|---|---|
| Local change, clear spec | none, act | the targeted test + typecheck/lint of touched files |
| Multi-file or cross-module | dependency map (§3) | targeted tests, then the full suite once |
| Security, data loss, migrations, public API | written plan | full suite + every check the project names |

Steps that CLAUDE.md or a loaded skill mandates still run: scale their depth, don't skip them.

## 2. Round trips

- Edit in this order: (1) if CLAUDE.md or a loaded skill requires TDD for code you change, write
  its test and run it to see it fail; (2) then send every remaining Edit/Write for different
  files in one message.
- Verify in one Bash call that runs every check the task or project requires (coverage included)
  and prints each exit code; open the log only of a check that failed.
- Never re-run a slow command to see more of its output: send it to a log in your scratch
  directory the first time and grep the log.

## 3. Dependency map (3+ files or 2+ modules; skip otherwise)

Before reading code, list who uses what: `rg -l "symbolOrModule" src`. Write it as one line,
e.g. `session.ts -> api/login.ts, api/logout.ts, ui/Header.tsx`. Use it to pick what to read
(ranges around the `rg -n` hits, not whole files you will barely touch), to order edits
(definition first, then dependents), and to limit tests to the affected modules.

## 4. Reuse

- Before writing a helper, test fixture or script, `rg` for an existing one.
- The third time you type the same command sequence, save it as a script and call that.

## 5. Context hygiene

- Work that spans sessions: keep state (decisions, next step) in one short notes file; read only
  the section you will update.
- Use a subagent only when it would read far more than it needs to return (broad search, log
  triage) and you need only its conclusion.

## 6. Stop conditions

- Stop exploring once you can name the file:line to change, the change, and the check that proves it.
- After two failed attempts with the same approach, change approach (another hypothesis, tool or
  source) and say so.

## Never cut

Tests the task needs, security checks, edge cases (e.g. real inputs that a new limit would now
reject), stated uncertainty, and information the user needs to decide.
