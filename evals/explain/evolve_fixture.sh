#!/usr/bin/env bash
# Change an explained recipe-box the way its owner would: a note added by hand to the explanation
# (not committed), and a new title limit in the code (committed).
# Usage: bash evolve_fixture.sh PROJECT
set -euo pipefail
cd "$1"
python3 - <<'X'
from pathlib import Path
file = Path("context_for_user_recipe-box.md")
lines = file.read_text().splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith("### ") and "add" in l.lower())
end = next(i for i in range(lines.index("**Choices made in the code:**", start) + 1, len(lines))
           if not lines[i].startswith("- "))
lines.insert(end, "My note: ask Sam about this limit.")
file.write_text("\n".join(lines) + "\n")
X
sed -i 's/^MAX_TITLE = 60$/MAX_TITLE = 80/' recipes/add.py
grep -q '^MAX_TITLE = 80$' recipes/add.py
git -c user.name=fixture -c user.email=fixture@example.com commit -qm "Allow longer titles" -- recipes/add.py
