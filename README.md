# Personal skills for Claude Code

Custom [skills](https://code.claude.com/docs/en/skills) I use with Claude Code: versioned, tested, and ready to install.

A skill is a Markdown file that gives Claude Code extra instructions. Claude loads it only when the task matches its description.

## Skills

| Skill | What it does | Author |
|---|---|---|
| [explain](skills/explain/SKILL.md) | A friendly, interactive map that helps developers keep track of their features: what each one does, how they are linked, and what Claude is building right now | Me |
| [token-efficiency](skills/token-efficiency/SKILL.md) | Saves time and tokens on multi-file changes, without skipping checks | Me |
| [vercel-react-best-practices](skills/vercel-react-best-practices/SKILL.md) | 70 performance rules for React and Next.js | [Vercel](https://github.com/vercel-labs/agent-skills), unmodified |
| [web-design-guidelines](skills/web-design-guidelines/SKILL.md) | Reviews UI code for design and accessibility | [Vercel](https://github.com/vercel-labs/agent-skills), unmodified |

## explain

A friendly, interactive map that helps developers keep track of their features. It draws your project as a small village in the browser, like a 2D game, so that what Claude builds is never a black box:

![A small recipe program drawn as a village: houses on named squares, and a builder at work on one of them. The mouse points at that house, and the houses linked to it are ringed in blue and pink](evals/explain/map.png)

- **Each feature is a house that looks like what it does:** a library to search, a clock tower for dates, a workshop for settings, a laboratory for the tests. Features that belong together stand on one named square.
- **Colours show the status:** green is built, orange with a builder is cooking (being made now), gray is planned.
- **A gold star marks the three features that help the most others.**
- **Follow one use:** the character walks from house to house through one common use of your project. At each stop you read what you do or see there, and what it gets from the stops before.
- **Point at a house to see its links:** blue for what it needs, pink for what it helps. The four main ones get a thick ring, and what isn't linked fades, so a big project stays readable.
- **Click it for the close-up and its story:** what it needs on the left, what it helps on the right, each with a few words that say why ("gives the books to choose from"), and beside them what you see, what happens step by step, which files do the work, and the choices hidden in the code, such as limits and defaults.
- **A red flag marks what is new** or changed since you last looked. It goes away when you open the house. Your browser remembers this, so it costs no tokens.

### Live, while Claude builds

When you start building in a project, Claude asks once: *"Should I make it live on map \<project\>?"*

- **Yes:** the map opens and follows the work. Agreed features appear in gray, the character walks to the feature Claude works on, and its story is written when it is finished.
- **No:** Claude doesn't ask again in that project. Type `/explain` whenever you want a map.

On a live map you also see, without using any tokens:

![The same village while five agents work: small workers with magnifying glasses look around the houses, two builders are busy, and a box shows the tokens of this session and of the whole project with their price in francs](evals/explain/live.png)

- **Agents as small workers:** when Claude sends out agents, each one walks from the village square to the house whose files it reads, and looks around there with a magnifying glass. If it changes files, it carries a hammer. When it is done, it goes home. Open the house to read what it was asked to do.
- **What it costs:** a small box counts the tokens of this session and of the whole project, and what they would cost in Swiss francs without a subscription. It also shows how much was saved because Claude reads its earlier text again at a low price. The numbers come from the logs that Claude Code keeps on your computer. Prices and exchange rate are in [prices.json](skills/explain/assets/prices.json), where you can also set another currency.

| Type | What happens |
|---|---|
| `/explain` | Makes the map, or updates it. It reads only what changed since last time |
| `/explain live` | Turns the live part on |
| `/explain stop` | Turns it off |
| `/explain in French` | Any wish about the text |

Everything stays on your computer, in a folder `.explain` that git ignores. It is told never to open files with passwords or keys and never to commit; it did neither in any test.

### What does it cost?

| | Tokens |
|---|---:|
| A feature built without a map | 259k |
| The same feature with the live map | 254k (price 5% higher, 8 s longer) |
| First map of a toy project with `/explain` | 132k to 140k |
| Saying yes in the same project, then building the feature | 744k |
| First explanation of a large web app (version 1.0) | 1.7M to 2.0M |
| A later run, or a map from an older version | 89k to 315k |

- **Following the work uses no tokens:** a small program on your computer does it. Claude only writes the stories.
- **The first map is the expensive part:** Claude has to read the project. In a new project there is nothing to read yet, so it is almost free.
- **Small sample:** one to four runs each.
- **Facts:** I compared 53 of its statements with the code of the test projects. All were right.

[Full results and method](evals/explain/RESULTS.md) · [Test scripts](evals/explain)

### Good to know

- It needs Python 3 and Linux or macOS (tested on Linux only).
- Claude Code may ask if it can run `live.py`. Choose "don't ask again" to keep the map live without questions.
- You can write your own notes in `.explain/story.md`. The program doesn't let Claude drop them.
- If the project checks its formatting with Prettier, add `.explain` to `.prettierignore`.
- Coming from an older 2.x version? Your maps keep working. The next `/explain` adds what is missing once: the groups, why the features are linked, the walk, and houses that fit better.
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

Start a new Claude Code session. The skill loads by itself when a task fits, or type `/token-efficiency`. `explain` is different: it asks by itself when you start building, or starts when you type `/explain`.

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
