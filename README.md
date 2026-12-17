# personal-skills-for-claude

My custom [Claude Code skills](https://code.claude.com/docs/en/skills). Each skill is versioned
with semver and tagged `<skill>-vX.Y.Z`; see [CHANGELOG.md](CHANGELOG.md).

## Skills

| Skill | What it does |
|---|---|
| [token-efficiency](skills/token-efficiency) | Cuts tokens on multi-file changes, refactors and debugging loops without cutting checks (A/B results in [evals/token-efficiency](evals/token-efficiency/RESULTS.md)) |
| [vercel-react-best-practices](skills/vercel-react-best-practices) | Vercel's React/Next.js performance rules (third-party, MIT, unmodified) |
| [web-design-guidelines](skills/web-design-guidelines) | Reviews UI code against Vercel's Web Interface Guidelines (third-party, MIT, unmodified) |

## Install

Clone once, then symlink the skills you want into your personal skills folder so they load in
every project:

```sh
git clone https://github.com/ManuRslf/personal-skills-for-claude.git
cd personal-skills-for-claude
mkdir -p ~/.claude/skills
ln -s "$PWD/skills/<skill-name>" ~/.claude/skills/<skill-name>
```

For a single project, link into `<project>/.claude/skills/` instead. Update with `git pull`.
Retired skills stay in `archive/`.

License: MIT.
