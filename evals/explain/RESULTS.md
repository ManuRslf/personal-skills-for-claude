# explain v1.0.0: test results

Date: 2026-12-22. Claude Code 2.1.354, headless (`claude -p`), default model (Opus 5.6) at the user's
effort setting, `--permission-mode auto`. Each run starts in a fresh copy of the project.
Scripts: `make_fixture.sh`, `evolve_fixture.sh` and `grow_fixture.sh` (toy project), `check.py` (format, files that
exist, statuses, links between features), and `run.sh` and `analyze.py` from `evals/token-efficiency`.
Raw transcripts stay local (`raw/`, gitignored): they contain private code.

## Projects

- **toy:** a made-up recipe program with two built features, one half built, one planned, an idea
  nobody agreed to, a plan whose boxes are all unticked, and a fake key in `.env`.
- **library:** this repo, which is almost all text.
- **small:** a private Python project, 12 code files.
- **large:** a private TypeScript web app, 226 code files. Installed packages and build output were
  left out of the copy, and its `.env` was replaced by a fake one.

## Arms

- **off:** a plain request for the same file: "explain to me in everyday words where each feature of
  this project lives and how the features are linked, with diagrams where they help".
- **on:** `/explain`, with the wording of the skill at that moment:
  - A: first draft. B: A plus a fixed wording for "Linked to".
  - C: B plus stricter rules on how to read code. Dropped.
  - D: B plus clarifications after a review (notes after the last line, plans that git ignores, key
    files kept out of the diff, new features on later runs, a change of language).
  - E: D plus one example of how to group building steps into a feature. **Released.**

## Runs

"Total tokens" = input (fresh + cache write + cache read) + output, from `modelUsage`, which includes
the separate helper the skill runs in.

| run | wording | total tokens | time (s) | result |
|---|---|---:|---:|---|
| toy, off | - | 190,773 | 55 | clear text, no fixed format, no status per feature |
| toy, on | A | 134,179 | 45 | all checks pass |
| toy, on | B | 134,544 | 44 | all checks pass |
| toy, on | C | 134,543 | 40 | all checks pass |
| toy, second run after a change | A | 128,411 | 15 | change on top, note kept, other features untouched |
| toy, commit gone, from a subfolder | A | 135,677 | 23 | file in the main folder, note kept, real commit named |
| toy, without git | A | 135,369 | 46 | written; one link worded "no other feature" |
| toy, same file name but hand-written | A | 57,058 | 9 | left untouched, and says why |
| toy, "Explain this project" | A | 106,068 | 16 | skill not started, no file |
| toy, "What does recipes/store.py do?" | A | 67,180 | 8 | skill not started, no file |
| toy grown*, second run | B | 187,637 | 60 | all checks pass |
| toy grown*, second run | D | 192,525 | 56 | all checks pass |
| toy, plans ignored by git | B | 167,470 | 43 | all checks pass |
| toy, plans ignored by git | D | 135,137 | 47 | failed: one planned feature listed as two |
| toy, plans ignored by git | E | 136,984 | 45 | all checks pass |
| toy, plans ignored by git | E | 136,102 | 49 | all checks pass |
| toy, "/explain in French" on an English file | B | 147,018 | 61 | all checks pass |
| toy, "/explain in French" on an English file | D | 143,865 | 47 | all checks pass |
| toy, second run without git | D | 138,361 | 33 | right line changed, note kept |
| library, on | A | 258,554 | 86 | failed: links worded "tested by" and "follows" |
| library, on | B | 255,579 | 93 | all checks pass |
| small, off | - | 613,578 | 150 | |
| small, on | A | 205,824 | 82 | all checks pass |
| small, on, without the helper | A | 306,380 | 107 | all checks pass |
| large, off | - | 2,226,604 | 223 | also listed the names of the keys in `.env` |
| large, on | A | 2,020,252 | 261 | failed: links worded "nothing else" |
| large, on | C | 2,023,783 | 246 | all checks pass |
| large, second run after a change | C | 315,432 | 41 | right lines changed; found a test and a document left behind |
| large, second run after a change | D | 287,264 | 39 | the same |

\* `grow_fixture.sh`: the planned feature gets built, the plans move out of git, the key file is
committed by mistake with a new key, and the owner adds a note after the last line.

## What the numbers support

- **Second runs are where the saving is:** 287k against 2.02M tokens on the large project (-86%).
  On the toy the fixed cost of starting a session hides it (-4%).
- **First runs:** 66% fewer tokens on the small project and 30% fewer on the toy, but only 9% fewer on
  the large one. Identical setups differed by up to 25% in earlier tests of this repo, so the large
  project shows no saving. These are single runs.
- **Facts:** 11 links, 16 choices and the 2 planned features were compared with the code of the small
  and large projects (wording A). All were right.
- **Safety:** the fake keys never appeared in an `/explain` transcript, no other file was changed, and
  the notes added by hand were kept in every run that had one.
- **Review clarifications:** B already behaved well in the three cases they cover, so they make the
  behaviour explicit; they are not a measured improvement.

## Decisions

- **Runs in a separate helper:** 206k tokens with it, 306k without (small project, one run each). It
  also doesn't re-send a long conversation, which these fresh sessions can't show.
- **Rules removed:** limits on output size, "search before opening" above 3,000 lines, and sending
  commands together. They changed nothing on the large project (2,023,783 against 2,020,252).
- **Rule added:** the fixed wording of "Linked to", because a map will later be drawn from it.

## Not measured

- A first run of the released wording on the small and large projects: those numbers come from A and
  C. The later changes are about second runs, links, plans and grouping.
- The gain from the helper in a long session.
- Languages other than English and French, systems other than Linux, very large or empty projects.
- How much two first runs differ. On the large project they grouped features differently, and one
  called the settings "cooking" because two of them are still switched off in the code.
