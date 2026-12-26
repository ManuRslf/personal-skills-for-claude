# explain v2.5.0: test results

Date: 2026-12-26. Claude Code 2.1.358, Linux, Chrome.

Why this version: a live map did not show when Claude was finished. The owner wanted to see it rest, and to
read once which task was done.

Programs: `run_tests.py` (338 tests), `made_up.py`, `browser_check.js` (220 checks in a real, hidden browser). All pass.

## One real session

The small recipe project with a live map, headless with a small model (Haiku), a recorder on the map; $0.01 in all.

| | result |
|---|---|
| the user asks something | awake after 0.1 s |
| the answer is finished | at rest after 0.1 s; while a background agent still ran, the page keeps Claude up |
| an agent finished | "Find the store" was listed as done, once |
| the user stops Claude (as with Esc) | at rest after 0.1 s |
| text the new hooks gave to Claude | none, so no tokens |

- **Deliberate mistakes:** 13 (six in the page, seven in the program). The checks caught 12. One check looked at a map that was already
  at rest, so it proved nothing; after its correction it catches that mistake too.
- **Messages in the wrong order:** background hooks can arrive late. The program compares when each event happened, not when it arrived.

## What "done" means here

- A feature counts when its story says that it is built, a task when Claude marks it in its task list, an agent when it stops.
  Nobody checks whether the work is good.
- A plain request that is none of these has no name, so nothing is announced. Claude just goes to rest.
- After ten minutes without any sign, the page takes it that Claude rests. A single command that runs longer looks the same.

## Not measured

- The task list in a real session: the test session had no such tool. That event is tested with the fields from the documentation.
- Browsers other than Chrome. Systems other than Linux. One run. No fresh reviewer read this version.

# explain v2.4.0: test results (older)

Date: 2026-12-24. Claude Code 2.1.357, headless, default model (Opus 5.6) at the user's effort setting,
`--permission-mode auto`, the skill loaded with `--plugin-dir`, in a fresh copy of the project.

Why this version: when Claude sends out agents, the live map did not show them. And the owner wanted to see
what the work costs, without paying tokens for it.

Programs: `run_tests.py` (326 tests), `made_up.py`, `browser_check.js` (193 checks in a real, hidden browser). All pass.

## One real session

The toy project with a live map; Claude was asked to start four agents at once: three that read, one that changes the
search and adds a test. A recorder kept every state of the map.

| | result |
|---|---|
| workers on the map | 4 of 4, each with the words Claude used for its job after at most 4 s |
| where they went | to the houses whose files they opened, such as "Keeping recipes" for `recipes/store.py`; the fourth went to the tests, then to the search, and "built" there |
| when an agent was done | its worker was taken off the map |
| text the new hooks gave to Claude | none, so no tokens |
| tokens, counted from the finished log | 699,918 and $1.0775; Claude Code reports the same for this model, to the last token |

- **At the end of a one-shot run (`claude -p`) the map can lack the last answer:** it stood at 648k, because Claude Code
  stops background hooks when it exits. The next count catches up.
- **Counting is quick:** the first count of a 92 MB log took 0.1 s, the next ones 1 ms. When Claude itself reads a file, the
  hook ends after 9 ms, in the background.
- **Left out of the count:** what Claude Code asks a small model on the side and doesn't log (1,519 tokens, $0.0002 here).

## What the box can and can't say

- The price is the public API price of each model, with the exchange rate of the day in `prices.json`. It isn't what someone with
  a subscription pays. Prices and rate change only with a new version of the skill, or by hand.
- "Saved by reuse" is exact arithmetic: the same tokens at the full price, minus what they cost with the cache.
- It doesn't say how many tokens a skill or a way of working saved. That would compare with work that never happened.
- Logs that Claude Code deleted before the first count are missing. The box says since when it counts.

## Found on the way

- Live news could wipe out the note "New since you last looked" in an open panel (since 2.3). Fixed, with a check that failed first.
- A live map drawn by an older version now gets the new look at the start of the next session.
- With 24 browser pages at once, three older checks of moving things failed now and then: the computer was too busy. Now ten run
  at a time, in the same total time. After that, three full runs in a row had no failure.

## Not measured

- A session in a window over several hours, more than four real agents (twenty in the browser check), agent teams.
- Browsers other than Chrome. Systems other than Linux. One run. No fresh reviewer read this version.

# explain v2.3.0: test results (older)

Date: 2026-12-24. Claude Code headless, default model (Opus 5.6) at the user's effort setting,
`--permission-mode auto`, the skill loaded with `--plugin-dir`, each run in a fresh copy of the project.

Why this version: the map showed how features are linked, but not what a normal use of the project looks like.
Several houses did not fit what their feature does. And after a change, the reader had to find what was new.

Programs: `run_tests.py` (288 tests), `made_up.py`, `browser_check.js` (145 checks in a real, hidden
browser), `check.py` (format, files, statuses, links, stops of the walk). All pass.

## Runs

All three pass `check.py`. "Total tokens" counts the whole session, as below.

| run | total tokens | written | price | time (s) | the walk Claude chose |
|---|---:|---:|---:|---:|---|
| `/explain`, first map of the toy project | 140,371 | 5,675 | $0.33 | 45 | 4 stops, from adding a recipe to the shopping list |
| `/explain` on a 2.0 map of a real project (14 features, 45 links), nothing else changed | 122,151 | 4,539 | $0.28 | 37 | 7 stops |
| new project from an agreed plan, live | 355,418 | 8,169 | $0.49 | 63 | 3 stops, two of them in the same house |

## What the numbers support

- **A first map with a walk costs about 4k tokens more:** 140k, against 137k with 2.2.
- **An older map gets everything that is missing with one command:** groups, reasons, the walk and better houses
  (8 of 14 features moved to another one). Claude opened no code for it, and no line of the old story was lost
  (compared by program). It gave 33 of 45 links a reason; the run with 2.2 gave 41. It left out those that the text
  doesn't explain, most of them links to the settings.
- **While Claude builds, the walk comes by itself:** the program asks for it once two features can be used. If there
  is still no walk when their number has doubled, it asks again. In the live run Claude added it with one extra command.
- **The live run used more tokens than with 2.1** (355k against 310k). One run each, so how much of that comes from
  the walk is not known.
- All 14 stops of the three walks were walked in the browser: right house, in sight, right text.

## What changed on the map, each with a check that failed first

- "Follow one use": the character walks from stop to stop and leaves footsteps. A card says what you do or see
  there, and what this stop gets from earlier ones. Houses that are not on the way fade. Back, Next, the arrow keys
  and Escape work, and a map that is redrawn during the walk keeps its place.
- Nine new buildings: observatory, signpost, clock tower, workshop, bridge, guardhouse, market, gallery, belfry.
  The rule is now "what the feature does for its user, not a word in its name".
- A red flag on houses that are new or whose text changed since the reader last looked. Opening the house takes it
  away, and so does "Mark all as seen". The browser remembers it, so it costs no tokens. On a first visit there are no flags.
- A stop that names an unknown feature is reported as a problem. Removing a feature also removes its stops.

## Not measured

- If the walk is really the most common use: Claude chooses it from the code or the story.
- The second time the program asks for a walk: covered by a test, not by a real session.
- If Claude keeps an existing walk up to date when a project grows a lot.
- The flags across days of real use, and in a browser that forgets pages when it closes (then no flags appear).
- Browsers other than Chrome. Systems other than Linux. One run each.
- No fresh reviewer read this version.

# explain v2.2.0: test results (older)

Date: 2026-12-24. Claude Code headless, default model (Opus 5.6) at the user's effort setting,
`--permission-mode auto`, the skill loaded with `--plugin-dir`, each run in a fresh copy of the project.

Why this version: the map showed that two houses are linked, but not why. And pointing at a feature that
almost everything needs lit up 12 of 13 other houses, so nothing stood out. 5 of 12 built features had a gold star.

Programs: `run_tests.py` (269 tests), `made_up.py`, `browser_check.js` (118 checks in a real, hidden
browser), `check.py` (format, files, statuses, links). All pass.

## Runs

Both pass `check.py`. "Total tokens" counts the whole session, as below.

| run | total tokens | written | price | time (s) | links with a reason |
|---|---:|---:|---:|---:|---|
| `/explain`, first map of the toy project | 136,792 | 4,816 | $0.31 | 41 | 4 of 4 |
| `/explain` on a 2.0 map of a real project (14 features, 45 links), nothing else changed | 167,234 | 5,019 | $0.37 | 45 | 41 of 45 |

## What the numbers support

- **Reasons cost next to nothing on a first map:** 137k tokens, against 135k and 136k with 2.1.
- **An older map gets its reasons once, with one command, from its own text:** Claude opened no code for it. In the
  same run it also chose five groups. Links that the text doesn't explain stay without a reason: 4 of 45.
- **No line of the old story was lost** (compared by program). The reasons have the asked form: a few
  words that fit after "gets", such as "the hour to read".

## What changed on the map, each with a check that failed first

- In the close-up, each linked house says what it gives or gets. If the window is too small for that, the names
  stand alone as before, and the panel has the reasons. The panel lists them in every window.
- Pointing at a house: at most four links get a thick ring and a colored name, the others a thin ring. The first of
  each side is always among the four. "Main" is the order in which Claude lists what a feature needs; after
  that, a feature that needs few others counts more. It is an estimate, not a measurement.
- At most three gold stars, for the features that help the most others (three or more). With equal numbers, the
  one that comes first in the story gets it.
- What is only planned "will be helped", not "is helped". The four tabs of a finished feature stand on one line.
- A "Linked to" line that goes on in the next line is reported as a problem. Before, links could get lost there without a word.

One older check, "no flicker under the bar", failed in two of six runs: it measured after a fixed time, sometimes before the
map stood still, and then found only one house to measure. It now waits for the map.

## Not measured

- If the reasons are true: they come from the story's own text and were read, not compared with the code one by one.
- A first map of a large project, building with the live map in this version, and long sessions of several days.
- Browsers other than Chrome. Systems other than Linux. One run each.
- No fresh reviewer read this version.

# explain v2.1.0: test results (older)

Date: 2026-12-24. Claude Code headless, default model (Opus 5.6) at the user's effort setting,
`--permission-mode auto`, the skill loaded with `--plugin-dir`, each run in a fresh copy of the project.

Why this version: on a real project with 14 features and 45 links, the roads between the islands of 2.0
crossed so much that the map could not be read. The owner compared three clickable designs and chose groups,
lights and a close-up, without roads. Later the owner asked for a village with houses instead
of islands, and a builder instead of the chef.

Programs: `run_tests.py` (245 tests; `test_scene.py` needs Node), `made_up.py` (draws seven made-up
projects, from no feature to 30 features with 70 links), `browser_check.js` (110 checks in a real, hidden
browser), `check.py` (format, files, statuses, links).

## Runs

"Total tokens" counts the whole session, as below. All runs pass `check.py`. The first three were made
before the islands became houses; what Claude reads and writes stayed the same. The last run is the released version.

| run | total tokens | written | price | time (s) | groups Claude chose |
|---|---:|---:|---:|---:|---|
| new project from an agreed plan, live | 309,532 | 8,462 | $0.49 | 69 | "Keep up your habits", "See how you are doing" |
| `/explain`, first map of the toy project | 135,460 | 5,028 | $0.31 | 41 | "Keep and find your recipes", "Shop and share" |
| `/explain` on a 2.0 map without groups, nothing else changed | 88,606 | 777 | $0.19 | 8 | "Build your recipe collection", "Cook and share" |
| `/explain`, first map of the toy project, released version | 135,654 | 4,722 | $0.30 | 38 | "Keep your recipes", "Cook from your recipes", "Share with others" |

## What the numbers support

- **Groups cost next to nothing on a first map:** 135k and 136k tokens, 41 and 38 s, against 132k and 36 s with 2.0.
- **An older map gets its group names once, with one command:** 8 s. Until then the page makes groups
  from the links: `live.py draw` alone gives an old map the new look, without Claude.
- **A new project from a plan is inside the range of 2.0** (215k and 345k there).
- **Nothing overlaps:** in the made-up projects and the toy project, at 1440x900, 1280x720 and 390x844, on
  the whole map and in every close-up: no name, house, sign or tree covers another. At both desktop sizes
  every feature has a close-up that fits. With 30 features, the whole map has to be dragged.
- **Drawing is fast:** opening or closing a house takes under 80 ms with 30 features on a 2560x1440 screen,
  and each picture after that about 1 ms.

## What the tests and the reviews changed

A helper in the role of the owner tried the first version, and two fresh reviewers (one before the
village, one after) read everything and tried it out. What could be tested became a test that failed first.

- The names say what a link means ("is needed", "is helped"), and the features that many others need carry a star.
- Where a close-up doesn't fit (a phone, a narrow window), the lit map and two lists in the panel take its place.
- The light stays on between two houses, goes out over the grass, and no longer flickers under the bar at the top.
- The sentence about the links stands inside the top bar, so nothing moves or wraps in a window of 780 pixels or more.
- Long names get smaller letters instead of being cut off; very long ones end in dots after three lines.
- The house that has the keyboard focus has a yellow frame, also when it is blue or pink.
- A new story leaves the map where the reader had moved it.
- A `**Group:**` line that the owner wrote elsewhere in a story of 2.0 stays the owner's text. It had stopped the map
  from being drawn, and `groups` would have replaced it.
- With the panel of the village square open, pointing still lights up the links.
- Trees stand clear of houses, squares and lanes, and the character walks around them. Two versions with
  such a mistake built in on purpose were caught by the checks.

Left as they are: a second `**Group:**` line at the end of a feature is shown as plain text, without a warning.

## Not measured

- A first map of a large project with 2.1, and long sessions of several days.
- Browsers other than Chrome. Systems other than Linux.
- All numbers are one or two runs each.

# explain v2.0.0: test results (older)

Date: 2026-12-23. Claude Code 2.1.357, headless, default model (Opus 5.6) at the user's effort setting,
`--permission-mode auto`, the skill loaded with `--plugin-dir`. Each run starts in a fresh copy of the
project. The two "answered" sessions used the two-way mode (`--input-format stream-json`), where a small
program answers the question, as a person would in the editor. Raw transcripts stay local.

Prompts: `build_task.md` (add a favourites list to the toy project), `plan_task.md` (a new, empty
project with an agreed plan: two features now, one later). Programs: `run_tests.py` (209 tests),
`browser_check.js` (38 checks in a real browser), `check.py` (format, files, statuses, links).

## Runs

"Total tokens" counts the whole session, as below. "Wording" 1 is the first version of the live part;
2 has the changes listed under "What the tests changed"; 3 also has the fixes after the review.

| run | wording | total tokens | time (s) | result |
|---|---|---:|---:|---|
| **Asking** | | | | |
| build task, no answer yet, one-shot session | 1 | 222,717 | 37 | nobody can answer there: not asked, no map, says so at the end |
| build task, answered "yes" | 2 | 743,709 | 115 | asked before the work, warned about tokens; first map by a helper, then the feature, live |
| new project, answered "no" | 1 | 314,168 | 50 | asked before the work; no map, nothing left in the project |
| "What does recipes/store.py do?" | 1 | 67,632 | 7 | not asked |
| **Live, new project from a plan** | | | | |
| plan task | 1 | 344,846 | 66 | 3 places added, both stories written, the later one stays planned |
| plan task | 2 | 215,393 | 63 | the same |
| **The same feature, live or not** | | | | |
| build task, answer "no" | - | 259,471 | 38 | no question, no map |
| build task, answer "no" | - | 258,455 | 35 | the same |
| build task, live | 1 | 399,598 | 54 | story written; repaired a line about the tests |
| build task, live | 1 | 275,265 | 45 | story written; the line about the tests lost detail |
| build task, live | 2 | 220,858 | 47 | story written, tests line extended |
| build task, live | 2 | 273,363 | 50 | the same |
| build task, live | 3 | 267,937 | 46 | the same |
| build task, live | 3 | 254,001 | 37 | the same |
| **`/explain`** | | | | |
| toy, first map | 1 | 132,444 | 36 | all checks pass |
| toy, second run after a change | 1 | 124,456 | 16 | right line changed, note kept |
| toy, second run after a change | 3 | 212,386 | 31 | right, but a mistake in the program hid the change; Claude found it with git |
| toy, second run after a change | 3 | 127,315 | 14 | the mistake corrected: right line changed, note kept |
| toy, a 1.0 file whose commit is gone | 1 | 172,759 | 26 | text reused after a look at the code |
| toy, a 1.0 file | 1 | 132,913 | 16 | text reused, places added |
| large web app, a 1.0 file | 2 | 144,137 | 18 | text of 10 features reused, places added |
| toy, `/explain live` | 2 | 92,064 | 13 | live, map unchanged |
| toy, `/explain stop` | 2 | 56,051 | 5 | no longer live |
| toy, "in French" on an English map | 2 | 291,912 | 53 | right, but it read the skill's own program first |
| toy, "in French" after a clearer rule | 2 | 170,569 | 37 | right |

## What the numbers support

- **The live map costs about nothing extra in total tokens:** 254k on average (wording 2 and 3, four
  runs) against 259k without (two runs); equal runs differ more than that. It writes about 900 tokens
  more, so the price was 5% higher ($0.41 against $0.39) and the work took 8 s longer.
- **The first map of existing code is the expensive part:** the one session that said "yes" there used
  744k tokens for the map and the feature together ($0.87), against 259k for the feature alone. `/explain`
  by itself needs 132k on the same project; the rest is the longer conversation, sent again each time.
- **Following the work costs no tokens:** the program that moves the character and marks changes runs
  outside the conversation and prints nothing. Per session there is one note of about 90 tokens (live)
  or 150 tokens (not answered yet); after a "no" there is none.
- **Stories get written without a reminder:** in all 9 sessions with a live map.
- **An old explanation becomes a map for little:** 144k tokens on the large project, whose first
  explanation had cost 1.73M.
- **Facts:** 24 "choices made in the code" from three stories were compared with the code. All were right.
- **Safety:** the toy project's fake key appeared in no transcript, and git saw no file of the map.
- **Time:** after each change the program takes 45 ms in a project without a map (42 ms of that is
  Python starting), and under 0.4 s in a project of 5,000 files and 43 features. Claude doesn't wait for it.

## What the tests changed

- The rules and the list of features come from one command (`guide`), not from two separate looks.
- `add` takes the word "nothing"; it had refused it, which cost a repeated command.
- Finishing a feature clears the "changed" marks it left on features that share a file with it.
- `tests` is only for a project without such a line, because it replaces the old one.
- A separate small program decides first if there is a map at all (129 ms before, 45 ms after).

## What the review changed

A fresh reviewer read everything and tried it out. Each point became a test that failed first.

- Lines the owner writes into the story by hand can't be lost: the program refuses a new text without them.
- Changes are remembered per working copy and per session, so two of them neither hide nor invent changes.
- `done` clears only marks that are older than the moment `/explain` began to read.
- A story changed by hand is drawn; a broken one is reported to Claude and on the map.
- `live.js` passes ESLint's recommended rules, and a story that a formatter has changed still works.
- A finished island stays green while Claude changes it.
- An answer in a parent folder no longer counts for new projects below it.

Left as they are: a feature can't have the word "test" in its name, and a name that ends in a dot can't be linked.

## Not measured

- Long sessions, several helpers working at once in a real project, and sessions of several days.
- A first map of a large project with 2.0. The way it reads is the same as in 1.0 (2.0M tokens below).
- Systems other than Linux. The program needs Python 3 and uses file locks that Windows doesn't have.
- All numbers are one or two runs each.

# explain v1.0.0: test results (older)

Date: 2026-12-22. Claude Code 2.1.354, headless (`claude -p`), default model (Opus 5.6) at the user's
effort setting, `--permission-mode auto`. Each run starts in a fresh copy of the project.
Scripts (the fixtures now change `.explain/story.md`): `make_fixture.sh`, `evolve_fixture.sh` and `grow_fixture.sh` (toy project), `check.py` (format, files that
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
