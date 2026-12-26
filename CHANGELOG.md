# Changelog

One line per skill change: `YYYY-MM-DD <skill> vX.Y.Z: what changed`. Newest first.

- 2026-12-26 explain v2.5.0: on a live map, Claude sleeps when it is done or has nothing to do, and "<name> done" appears once for each finished feature, task or agent, when the page has focus; both without using tokens; README and descriptions in plain technical words (evals/explain/RESULTS.md)
- 2026-12-24 explain v2.4.0: on a live map, every agent is a small worker that walks to the house whose files it reads or changes; a box counts the tokens of the session and the project, with their price in francs and what reuse saved; both without using tokens; live news no longer wipes out the note about what is new (evals/explain/RESULTS.md)
- 2026-12-24 explain v2.3.0: "Follow one use" walks through a common use of the project, stop by stop; nine new buildings and a stricter rule for choosing one; a red flag on houses that are new or changed since the reader last looked; older maps get the walk and better houses with the next `/explain` (evals/explain/RESULTS.md)
- 2026-12-24 explain v2.2.0: each link says why it is there ("gives the books to choose from"), in the close-up and in the panel; pointing makes only the four main links stand out; gold stars for the top three only; older maps get their reasons with the next `/explain` (evals/explain/RESULTS.md)
- 2026-12-24 explain v2.1.0: the map is a village: houses on named squares, no roads; pointing at a house lights up what it needs and helps, a click opens a close-up; a builder instead of the chef; older maps keep working (evals/explain/RESULTS.md)
- 2026-12-23 explain v2.0.0: `/explain` now draws a game map in the browser instead of writing context_for_user_<project>.md, and the map can follow the work live; old files are taken over (evals/explain/RESULTS.md)
- 2026-12-22 explain v1.0.0: new skill; tested on a toy project, this library and two real projects (evals/explain/RESULTS.md)
- 2026-12-17 token-efficiency v1.0.0: new skill; A/B tested on 3 tasks (evals/token-efficiency/RESULTS.md)
- 2026-12-17 web-design-guidelines v1.1.0: imported unmodified from vercel-labs/agent-skills@18e8440 (MIT); identical to the previous local copy, now versioned
- 2026-12-17 vercel-react-best-practices v1.0.0: imported unmodified from vercel-labs/agent-skills@18e8440 (MIT); replaces local copy that still shipped AGENTS.md
