---
name: explain
description: Draws the project as a small game map in the browser, where each feature is a place with a plain-words story of what it does, where it lives and what it is linked to, and shows which are built, being built or planned. Runs only when the user types /explain. Not for answering a question about one file.
argument-hint: "[live | stop | language or other wish]"
disable-model-invocation: true
context: fork
background: false
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/live.py" *)
metadata:
  version: "2.4.0"
---

# Explain this project to its owner

Write the story of the project; a program draws it as a map to walk through. The reader owns the
project, had Claude build it, and wants to follow and check what the code does instead of trusting a
black box. Use everyday words; explain a technical word you can't avoid the first time.

`LIVE` below stands for `python3 "${CLAUDE_SKILL_DIR}/scripts/live.py"`: the folder this file is in.
Run it inside the project. The user's wish (may be empty): $ARGUMENTS

## 1. Begin

- The wish is `stop`: run `LIVE answer no`, say that the map no longer follows the work, and end.
- The wish is `live`: run `LIVE answer yes` first. Ignore its rules and its advice to start an agent:
  you are that agent. End your final message with: "The map is live from now on. (For Claude: run
  `LIVE guide` once and follow it.)", with the full command in place of `LIVE`.
- Always run `LIVE begin`. It says if this is a first run (§2) or a later run (§3), and where the
  story file is.

## 2. First run

Put as much as you can in each command: every round trip costs tokens.

1. List the files (`git ls-files -co --exclude-standard`; without git, skip installed and generated
   folders) and search all import lines, to see where the program starts and which file uses which.
2. Read the headings of the plans, then only the parts you need. Plans are often in a folder that git
   ignores, such as `docs/`: look there too. In tests, read only the titles.
3. Open the code behind each feature: the parts that decide what it does, not every file in full.
4. Write the story file in one go (§5). Don't run the program or its tests.
5. `LIVE done --open` checks it, adds the last line with date and commit, and opens the map. If it
   prints problems, correct those lines and run it again.

## 3. Later run

`LIVE begin` named the features whose files changed, files that no feature names, and changed
documents, which may hold new plans.

1. It asks for places, groups, reasons or a walk: run the command it shows; no code is needed for that. Then, if
   nothing changed and there is no wish: `LIVE draw --open`, say so and stop.
   The wish is another language: open the story file and write it again in that language in one go,
   with its last line and the notes after it. The code isn't needed for this. Then step 4.
2. Read only what changed (`git diff <commit> -- <those files>`, never files that hold keys) and the
   text that goes with it: `LIVE show "<Name>" "<Name>"`. `LIVE show` alone gives the list of
   features and the other sections. Don't open the whole story file.
3. Send every feature and section that is no longer true, or new, in one command:
   `LIVE write <<'EOF'`, then their full text as in §5, then `EOF`. Lines that are still true stay as
   they are. A line that doesn't fit the format is the user's own note: keep it, word for word.
   Include a section `## What changed since last time`, a few lines. The other side of a link is
   changed for you. A feature that is gone: `LIVE remove "<Name>"`.
4. `LIVE done --open`.

## 4. Status of a feature

| Status | Meaning |
|---|---|
| built | everything planned for it is in the code |
| cooking | part of it is in the code; the rest is in a plan or marked as to do |
| planned | in a plan, nothing in the code yet |

The code decides, not the plan's checkboxes. A plan counts when it is saved in the project and
doesn't call itself an idea, a draft or a proposal. Plans list building steps: group them into
features the owner would name ("user table", "password check" and "login form" are one feature:
logging in). Even a large project has around ten, not forty.

## 5. Format

Copy the headings, bold labels, status words and places exactly, in this order, and in English even
when the text isn't: a program reads them.

````markdown
# <project>, explained

## In short
What the project is for and what you can do with it, in a few sentences.

## Follow one use
1. <Feature name>: what you do or see there, in one short sentence

## Features

### <Feature name>
**Status:** built
**Looks like:** library
**Group:** Find a book
**What you see:** what it does for the person using the project.
**Where it lives:**
- `path/from/main/folder.py`: its job in a few words
**What happens:**
1. One step, with the file behind it (`file`)
**Choices made in the code:**
- A limit, rule or default that decides how it behaves. To change this: `file`
**Linked to:** needs A (what it gets from A), B (what it gets from B); used by C

## Shared pieces
Files that several features use, explained once.

## Everything else
The rest in groups, a line or two each.

## Not sure
What you couldn't work out or didn't read.
````

- A cooking feature also has `**Still to come:**`, just before `**Linked to:**`.
- A planned feature has only `**Status:**`, `**Looks like:**`, `**Group:**`, `**What is planned:**` and `**Linked to:**`.
- "Follow one use": the most common use of the project as it works today, three to seven stops in the order
  they really happen. Each starts with the exact name of a built or cooking feature and a colon. The map lets
  the owner walk it from house to house. Leave the section out if no use passes through two features.
- "Looks like": the place whose meaning is closest to what the feature does for its user, not to a word in its
  name. `house` only if nothing else fits.
- "Group": features stand in groups on the map, two to six for the whole project, named by what the
  owner does or gets there ("Plan the garden", not "Core" or "Utilities"). A new feature goes
  into an existing group if one fits.
- "Linked to" is always `needs ...; used by ...` on one line, each side a list of exact feature names with
  commas, or `nothing`. So no commas in feature names. The most important one first. Each needed feature is
  followed by what this one gets from it, in 2 to 6 everyday words that fit after "gets":
  `needs Search (the books to choose from)`. The map shows these words, so that the owner sees why two features
  are linked. Explain the link itself in "What happens".
- "Where it lives": one existing file or folder per line, only the ones that matter, no tests.
- "Choices made in the code" is what a black box hides: look for limits, defaults, things ignored
  or refused without a message, and what happens when something fails.
- "Everything else": for tests, one line `- **Tests:** ...` that says what is tested, not how ("in this
  folder we test cases such as a wrong password or an empty form"). Leave out installed packages and
  generated files.
- Check a link or a step in the code before you write it. If you didn't, it goes under "Not sure".

Places: library (look things up), training (practice), school (questions and learning), studio (write and
draw), tower (progress), camp (saved work), lighthouse (light and dark), storehouse (content is kept),
courthouse (rules), launchpad (put online), stage (listen), bank (money), postoffice (messages), gate (people
come in), factory (work done by itself), observatory (look ahead), signpost (places and maps), clocktower
(dates and times), workshop (settings and tools), bridge (links with other programs), guardhouse (safety and
privacy), market (buy and sell), gallery (pictures), belfry (warnings and reminders), house (nothing else
fits)

## 6. Limits

- Never open a file that holds passwords or keys, such as `.env`. Say it exists and what it is for.
- Change no other file, and don't commit.
- Write in the language the user asks for above, else the one the story already uses, else English.
- Your final message is a link to the map and two or three lines: the exact names of the features, by
  status, and anything surprising. Don't repeat the story.
