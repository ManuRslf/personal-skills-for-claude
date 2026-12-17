# token-efficiency v1.0.0: A/B results

Date: 2026-12-17. Claude Code 2.1.348, headless (`claude -p`), default model (Opus 5.5) at the
user's effort setting, `--permission-mode auto`. Each run starts in a fresh copy of the same
commit of a private ~11k-line TypeScript/React app (another project than this library).
Runner: `run.sh`; metrics: `analyze.py`. Raw transcripts stay local (`raw/`, gitignored): they
contain the private project's code.

## Tasks

- **T1, small edit:** lower a validation limit in one module and move its unit test to the new
  boundary (2 code files + the project's progress note).
- **T2, multi-file change:** move a pure helper and its tests to another module, update every
  importer, leave no re-export (8 files; project rules require TDD in the target module).
- **T3, codebase question:** explain how the app handles a share link with one missing
  parameter, naming files and functions (read-only).

## Arms

- **off:** skill absent (r1, before it existed) or switched off with
  `--settings '{"skillOverrides":{"token-efficiency":"off"}}'` (r2).
- **on:** skill available; the agent decides whether to load it. The skill changed between
  runs: r1 = first draft; T1/T3 r2 and T2 r2 = narrowed description; T2 r3 = trimmed body;
  T2 r4 = TDD guard as a bullet; T2 r5 = final v1.0.0.

## Results

"Total tokens" = input (fresh + cache write + cache read) + output, summed over API calls. Dollar
cost is not compared: parallel runs warm the prompt cache for each other, which moved
cache-write cost by up to 40% between runs whose transcripts were otherwise alike.

| run | skill loaded | API calls | tool calls | total tokens | time (s) | typecheck/test/lint |
|---|---|---|---|---|---|---|
| off-T1-r1 | no | 9 | 10 | 395,076 | 46 | PASS/PASS/PASS |
| on-T1-r1 | no | 10 | 11 | 430,810 | 47 | PASS/PASS/PASS |
| on-T1-r2 | no | 10 | 11 | 430,708 | 47 | PASS/PASS/PASS |
| off-T2-r1 | no | 14 | 22 | 746,682 | 119 | PASS/PASS/PASS |
| off-T2-r2 | no | 12 | 19 | 624,273 | 127 | PASS/PASS/PASS |
| on-T2-r1 | yes | 11 | 18 | 544,313 | 91 | PASS/PASS/PASS |
| on-T2-r2 | yes | 12 | 19 | 625,121 | 106 | PASS/PASS/PASS |
| on-T2-r3 | yes | 12 | 11 | 584,900 | 84 | PASS/PASS/PASS |
| on-T2-r4 | yes | 11 | 12 | 525,108 | 76 | PASS/PASS/PASS |
| on-T2-r5 | yes | 11 | 18 | 552,240 | 77 | PASS/PASS/PASS |
| off-T3-r1 | no | 6 | 5 | 264,247 | 34 | PASS/PASS/PASS |
| off-T3-r2 | no | 7 | 7 | 330,585 | 42 | PASS/PASS/PASS |
| on-T3-r1 | yes | 7 | 6 | 319,041 | 45 | PASS/PASS/PASS |
| on-T3-r2 | no | 6 | 6 | 269,845 | 41 | PASS/PASS/PASS |

Correctness was the same in all 14 runs. T1: correct new limit, test checks both sides of the
boundary. T2: same 8 files, no re-export left. T3: every expected fact present.

## What the numbers support

- **Triggering:** T1 never loaded the skill (3/3). T2 always did (5/5). T3 loaded the first
  draft; after the description excluded read-only questions, it did not (1/1).
- **T2:** the skill averaged 566k tokens vs 685k without it (−17%), and 87 s vs 123 s (−29%).
  Every with-skill run was faster than both baseline runs. On tokens, the ranges overlap
  (on-r2 625k vs off-r2 624k). With n = 2 baseline runs, the token saving is a trend, not a
  measured effect. The final version ran once (r5).
- **Noise floor:** identical setups differed by 17% (T2 off) and 25% (T3 off). On T1 the skill
  never loaded, yet runs differed by 9%. Differences below ~25% in a single pair mean nothing.

## Behaviour that changed (read from the transcripts)

- **Edit batching:** with the skill, all the writes after the test-first step went out in one
  message in 4/5 runs (r4 used 2). Without it, they were split over 2 messages (2/2). This saves
  about one round trip (~45-55k tokens at that context size).
- **Verification:** one call printing every exit code in r1 and r3-r5. The baseline used 3-4
  calls and in one run re-ran the coverage suite to read more output.
- **Regression found and fixed:** the batching rule made the agent skip the required
  failing-test run before writing the implementation (r2-r4; both baseline runs did it). A
  separate bullet did not fix this (r4). Putting it as step 1 of an ordered edit recipe did
  (r5, n = 1).

## Rules removed after the runs

- "Gather everything in one message" and "write slow output to a log file": the baseline already
  did both, so they restated default behaviour.
- "Never re-read a range": zero re-reads in every run, either arm.
- Final-message format: answers were no shorter with the skill.
- Whole-file vs range reads: the skill did not change it (whole-file reads in 2 of 3 applicable
  runs). Kept only as a clause of the dependency-map rule.

## Not measured

These rules were never exercised by the three tasks, so their effect is unknown:

- effort scaling for security or migration work;
- the dependency map (no run wrote one out);
- reuse;
- notes files across sessions;
- subagent use;
- stop conditions after failures (no run failed).

They stay because the brief requires them, and each is cut to one or two lines.
