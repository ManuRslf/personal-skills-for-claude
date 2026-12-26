# Personal skills for Claude Code

Custom [skills](https://code.claude.com/docs/en/skills) I use with Claude Code: versioned, tested, and ready to install.

A skill is a Markdown file that gives Claude Code extra instructions. Claude loads it only when the task matches its description.

## Skills

| Skill | What it does | Author |
|---|---|---|
| [explain](skills/explain/SKILL.md) | An interactive map that helps developers keep track of features: what each one does, its dependencies, its status, and what Claude is working on | Me |
| [token-efficiency](skills/token-efficiency/SKILL.md) | Saves time and tokens on multi-file changes, without skipping checks | Me |
| [vercel-react-best-practices](skills/vercel-react-best-practices/SKILL.md) | 70 performance rules for React and Next.js | [Vercel](https://github.com/vercel-labs/agent-skills), unmodified |
| [web-design-guidelines](skills/web-design-guidelines/SKILL.md) | Reviews UI code for design and accessibility | [Vercel](https://github.com/vercel-labs/agent-skills), unmodified |

## explain

An interactive map that helps developers keep track of the features in a project. Claude reads the code, and a script renders the result as a local HTML page: what each feature does, its status and its dependencies. So what Claude builds is never a black box.

![The map of a small recipe program: its features are drawn as buildings, in named groups. The pointer is on one feature, and the features linked to it are outlined in blue and pink](evals/explain/map.png)

- **One building per feature:** its shape hints at the purpose, such as a library for search or a laboratory for the tests. Related features form a named group.
- **Status:** green is built, orange is in progress ("cooking"), gray is planned.
- **Dependencies:** point at a feature to highlight what it needs (blue) and what depends on it (pink). The four main links stand out and unrelated features fade, so a large project stays readable.
- **Details:** click a feature to read its behavior, its steps, its source files, and the choices hidden in the code, such as limits and defaults. Each dependency has a short reason.
- **Walkthrough:** follow one common use case, step by step, through the features it passes.
- **Most used:** a star marks the three features that most others depend on.
- **Changes:** a flag marks features that are new or changed since your last visit. The browser stores this locally.

### Live updates

When you start building in a project, Claude asks once: *"Should I make it live on map \<project\>?"*

- **Yes:** the map opens and stays in sync. Agreed features appear as planned, the one in progress is marked, and its description is written when it is finished.
- **No:** Claude doesn't ask again in that project. Type `/explain` whenever you want a map.

[Hooks](https://code.claude.com/docs/en/hooks) update a live map in the background. Apart from a short note at the start of a session, they add nothing to the conversation, so following the work uses no tokens. The page shows:

![The same map while five agents run: each one is shown at the feature whose files it reads, and a box lists the tokens of this session and of the whole project with their price in francs](evals/explain/live.png)

- **Current work:** the feature that Claude is changing, and the files so far.
- **Agents:** each running agent, at the feature whose files it reads or edits, with its task.
- **Finished tasks:** "\<name\> done", for a feature, an entry of Claude's task list or an agent. Each one is shown once, when the page has focus.
- **Idle state:** Claude is shown asleep when it has finished or has nothing to do.
- **Token usage:** the tokens of this session and of the whole project, what they would cost in Swiss francs without a subscription, and how much prompt caching saved. The numbers come from the local logs of Claude Code. Prices, exchange rate and currency are set in [prices.json](skills/explain/assets/prices.json).

| Type | What happens |
|---|---|
| `/explain` | Makes the map, or updates it. It reads only what changed since last time |
| `/explain live` | Turns live updates on |
| `/explain stop` | Turns them off |
| `/explain in French` | Any wish about the text |

Everything stays on your computer, in a folder `.explain` that git ignores. It is told never to open files with passwords or keys and never to commit; it did neither in any test.

### What does it cost?

| | Tokens |
|---|---:|
| A feature built without a map | 259k |
| The same feature with the live map | 254k (price 5% higher, 8 s longer) |
| First map of a small sample project with `/explain` | 132k to 140k |
| Saying yes in the same project, then building the feature | 744k |
| First explanation of a large web app (version 1.0) | 1.7M to 2.0M |
| A later run, or a map from an older version | 89k to 315k |

- **Live updates use no tokens:** hooks do the work on your computer. Claude only writes the descriptions.
- **The first map is the expensive part:** Claude has to read the project. In a new project there is nothing to read yet, so it is almost free.
- **Small sample:** one to four runs each.
- **Facts:** I compared 53 of its statements with the code of the test projects. All were right.

[Full results and method](evals/explain/RESULTS.md) · [Test scripts](evals/explain)

### Good to know

- It needs Python 3 and Linux or macOS (tested on Linux only).
- Claude Code may ask if it can run `live.py`. Choose "don't ask again" to keep the map live without questions.
- You can write your own notes in `.explain/story.md`. The program doesn't let Claude drop them.
- If the project checks its formatting with Prettier, add `.explain` to `.prettierignore`.
- Coming from an older 2.x version? Your maps keep working. The next `/explain` adds what is missing once: the groups, the reasons for the dependencies, the walkthrough and better matching buildings.
- Coming from 1.0? The first `/explain` turns your `context_for_user_<project>.md` into the map. You can then delete that file.

## token-efficiency

Every time Claude Code calls a tool, it sends the whole conversation again. So the skill aims for fewer round trips:

- group all file edits in one message;
- run typecheck, tests and lint in one command;
- find which files depend on the code before reading it;
- change approach after two failed attempts.

It never cuts tests, security checks or edge cases.

### Does it work?

I tested it with 14 automated Claude Code runs on a private TypeScript and React app, with and without the skill.

Average on the multi-file task:

| | Without (2 runs) | With (5 runs) | Difference |
|---|---:|---:|---:|
| Time | 123 s | 87 s | **−29%** |
| Tokens | 685k | 566k | **−17%** |
| Typecheck, tests, lint | all pass | all pass | same |

- **Small sample:** the token saving is a trend, not proof.
- **Small edits and questions:** no gain expected, so the skill is written to stay off.
- **A bug found by testing:** early versions made Claude skip the "see the test fail first" step. The final version fixes it, checked in one run.

[Full results and method](evals/token-efficiency/RESULTS.md) · [Test scripts](evals/token-efficiency)

## Install

```sh
git clone https://github.com/ManuRslf/personal-skills-for-claude.git
cd personal-skills-for-claude
mkdir -p ~/.claude/skills
ln -s "$PWD/skills/token-efficiency" ~/.claude/skills/token-efficiency
```

Start a new Claude Code session. The skill loads by itself when a task fits, or type `/token-efficiency`. `explain` is different: it asks by itself when you start building, or runs when you type `/explain`.

- **Another skill:** change the name in the last line.
- **One project only:** link into `<project>/.claude/skills/` instead.
- **Update:** `git pull`.
- **Remove:** `rm ~/.claude/skills/token-efficiency` (deletes only the link). For `explain`, your answers stay in `~/.claude/explain/` and each map in the folder `.explain` of its project; you can delete both.

## How I maintain it

- Each skill has its own version and Git tag. See the [changelog](CHANGELOG.md).
- New skills are tested with and without, on the same tasks.
- Rules that change nothing are removed.
- Third-party skills are read in full before import, and kept identical to the original.

The complete rules are in [context.md](context.md), which Claude Code also reads when it works on this repo.

## License

My work is under the [MIT license](LICENSE). The two Vercel skills belong to Vercel, which publishes them under MIT.
