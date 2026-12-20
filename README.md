# Personal skills for Claude Code

Custom [skills](https://code.claude.com/docs/en/skills) I use with Claude Code: versioned, tested, and ready to install.

A skill is a Markdown file that gives Claude Code extra instructions. Claude loads it only when the task matches its description.

## Skills

| Skill | What it does | Author |
|---|---|---|
| [token-efficiency](skills/token-efficiency/SKILL.md) | Saves time and tokens on multi-file changes, without skipping checks | Me |
| [vercel-react-best-practices](skills/vercel-react-best-practices/SKILL.md) | 70 performance rules for React and Next.js | [Vercel](https://github.com/vercel-labs/agent-skills), unmodified |
| [web-design-guidelines](skills/web-design-guidelines/SKILL.md) | Reviews UI code for design and accessibility | [Vercel](https://github.com/vercel-labs/agent-skills), unmodified |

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

Start a new Claude Code session. The skill loads by itself when a task fits, or type `/token-efficiency`.

- **Another skill:** change the name in the last line.
- **One project only:** link into `<project>/.claude/skills/` instead.
- **Update:** `git pull`.
- **Remove:** `rm ~/.claude/skills/token-efficiency` (deletes only the link).

## How I maintain it

- Each skill has its own version and Git tag. See the [changelog](CHANGELOG.md).
- New skills are tested with and without, on the same tasks.
- Rules that change nothing are removed.
- Third-party skills are read in full before import, and kept identical to the original.

The complete rules are in [context.md](context.md), which Claude Code also reads when it works on this repo.

## License

My work is under the [MIT license](LICENSE). The two Vercel skills belong to Vercel, which publishes them under MIT.
