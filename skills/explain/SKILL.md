---
name: explain
description: Writes or updates context_for_user_PROJECT.md, a plain-words guide to where each feature of the project lives, how it works, how features are linked, and which are built, being built or planned. Runs only when the user types /explain. Not for answering a question about one file.
argument-hint: "[language or other wish]"
disable-model-invocation: true
context: fork
background: false
metadata:
  version: "1.0.0"
---

# Explain this project to its owner

Write or update `context_for_user_<project>.md`. The reader owns the project, had Claude build it,
and wants to follow and check what the code does instead of trusting a black box. Use everyday
words; explain a technical word you can't avoid the first time.

The user's extra wish (may be empty): $ARGUMENTS

## 1. Find the file

Go to the main folder first: git's top folder, even when you start in a subfolder; without git, the
current folder. `<project>` is its name, and the file goes there.

- No such file: first run (§2).
- It has a line that starts with `Written by /explain on`: later run (§3). Anything after that line is
  the user's own notes.
- Same name without that line: someone else wrote it. Change nothing, say so, stop.

## 2. First run

Put as much as you can in each command: every round trip costs tokens.

1. List the files (`git ls-files -co --exclude-standard`; without git, skip installed and generated
   folders) and search all import lines, to see where the program starts and which file uses which.
2. Read the headings of the plans, then only the parts you need. Plans are often in a folder that git
   ignores, such as `docs/`: look there too, on later runs as well. In tests, read only the titles.
3. Open the code behind each feature: the parts that decide what it does, not every file in full.
4. Write the file in one go (§5). Don't run the program or its tests.

## 3. Later run

The `Written by` line names the date and the commit the file was written from.

1. `git diff --stat <commit>` and `git status --short` show what changed since, committed or not
   (ignore the explanation itself). Without git, look for files changed since that date, and for files
   the explanation names that are gone.
2. Nothing changed and no new wish from the user: say so and stop. Git doesn't know the commit: do §2,
   and keep the user's notes.
3. Otherwise read the explanation and the changes, without files that hold keys
   (`git diff <commit> -- . ':(exclude,glob)**/.env*'`), and open only what they touch. With small
   edits, correct everything the changes make untrue: the features, new and removed ones, the map, both
   sides of each link, and the other sections. Lines that are still true stay as they are. A line that
   doesn't fit the format is the user's own note: keep it where it is, word for word.
4. Replace the text under "What changed since last time" and the `Written by` line.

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

Copy the headings, bold labels and status words exactly, in this order, and in English even when the
text isn't: a program reads them.

````markdown
# <project>, explained

## What changed since last time
Later runs only. Leave this section out of a first run.

## In short
What the project is for and what you can do with it, in a few sentences.

## Map
```
one plain-text diagram with arrows: every feature, and what links them
```

## Features

### <Feature name>
**Status:** built
**What you see:** what it does for the person using the project.
**Where it lives:**
- `path/from/main/folder.py`: its job in a few words
**What happens:**
1. One step, with the file behind it (`file`)
**Choices made in the code:**
- A limit, rule or default that decides how it behaves. To change this: `file`
**Linked to:** needs A, B; used by C

## Shared pieces
Files that several features use, explained once.

## Everything else
The rest in groups, a line or two each.

## Not sure
What you couldn't work out or didn't read.

---
Written by /explain on <YYYY-MM-DD> from commit <short hash>.
````

- A cooking feature also has `**Still to come:**`, just before `**Linked to:**`.
- A planned feature has only `**Status:**`, `**What is planned:**` and `**Linked to:**`.
- "Linked to" is always `needs ...; used by ...`, each side a list of exact feature names with commas,
  or `nothing`. So no commas in feature names. Put how they are linked in "What happens".
- "Where it lives": one existing file or folder per line, and only the ones that matter.
- "Choices made in the code" is what a black box hides: look for limits, defaults, things ignored
  or refused without a message, and what happens when something fails.
- "Everything else": for tests, say what is tested, not how ("in this folder we test cases such as
  a wrong password or an empty form"). Leave out installed packages and generated files.
- Check a link or a step in the code before you write it. If you didn't, it goes under "Not sure".
- Without git or without any commit, the `Written by` line ends with `without git.` instead.

## 6. Limits

- Never open a file that holds passwords or keys, such as `.env`. Say it exists and what it is for.
- Change no other file, and don't commit.
- Write in the language the user asks for above, else the one the file already uses, else English.
- Your final message is a link to the file and two or three lines: the features by status, and
  anything surprising. Don't repeat the file.
