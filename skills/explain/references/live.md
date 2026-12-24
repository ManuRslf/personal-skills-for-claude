# Keep the live map up to date

The map shows the user what is built, what you are building and what comes later. A program already sees every file you
change. Tell it only what it can't see, in the same command as your other work, so that it costs no extra turn. No output
means that it worked; don't check. Run it inside the project. `LIVE` below is `python3 <folder of this skill>/scripts/live.py`.

**A plan is agreed:** add its features in one command, each one after those it needs.
`LIVE add "<Name>" <place> "<what it will do, in one sentence>" "<needs: Name (what it gets from it), Name (...), or nothing>" "<Group>" && LIVE add ...`
A feature is something the owner would name: a whole login, not its form and its table. Ideas don't count.
A group says what the owner does or gets there ("Plan the garden", not "Core"); two to six in all, reused if one fits.

**You start one:** `LIVE start "<Name>"`. Not on the map yet: `add` it first.
**It works:** write its story, from what you already know. Don't open files again for this.
```
LIVE write <<'EOF'
### <Name>
**Status:** built
**Looks like:** <place>
**Group:** <group>
**What you see:** what it does for the person using the project.
**Where it lives:**
- `path/from/main/folder.py`: its job in a few words
**What happens:**
1. One step, with the file behind it (`file`)
**Choices made in the code:**
- A limit, a default, something refused without a message. To change this: `file`
**Linked to:** needs A (what it gets from A), B (what it gets from B); used by C
EOF
```

- `needs` and `used by` take exact feature names, or write `nothing`. The other side is changed for you. The most important first, each
  needed one with 2 to 6 words that fit after "gets": `needs Search (the books to choose from)`. All on one line.
- Only part of it is done: `cooking`, with `**Still to come:**` just before `**Linked to:**`. A planned one has only `**Status:**`,
  `**Looks like:**`, `**Group:**`, `**What is planned:**` and `**Linked to:**`.
- Your work made the story of another feature untrue: `LIVE show "<Other>"`, and send its corrected text in
  the same `write`. Gone from the code: `LIVE remove "<Name>"`.
- A small change to a finished feature, without `start`: correct its story, or `LIVE same "<Name>"` if it is still true.
- Tests are not under "Where it lives", but have one line for the whole project. If the list below has none
  yet: `LIVE tests "we test different cases, such as <two examples>"`. This replaces an old line.
- Use everyday words. Write only what you did or checked, and nothing from files with passwords or keys.

Places: library (look things up), training (practice), school (questions and learning), studio (write and draw), tower (progress), camp (saved work), lighthouse
(light and dark), storehouse (content is kept), courthouse (rules), launchpad (put online), stage (listen), bank (money), postoffice (messages), gate (people come
in), factory (work done by itself), observatory (look ahead), signpost (places and maps), clocktower (dates and times), workshop (settings and tools), bridge (links
with other programs), guardhouse (safety and privacy), market (buy and sell), gallery (pictures), belfry (warnings and reminders), house (nothing else fits)
