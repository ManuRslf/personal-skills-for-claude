#!/usr/bin/env bash
# Create DIR/recipe-box: a small git project with two built features, one half built and one planned.
# Usage: bash make_fixture.sh DIR
set -euo pipefail
p="$1/recipe-box"
[ ! -e "$p" ] || { echo "$p already exists" >&2; exit 1; }
mkdir -p "$p"/{recipes,shopping,tests,docs/plans,node_modules/leftpad}
cd "$p"
touch recipes/__init__.py shopping/__init__.py

cat > README.md <<'X'
# Recipe box
Keep your recipes in one place. Start it with `python3 app.py`.
X
cat > app.py <<'X'
"""The menu."""
from recipes.add import add_recipe
from recipes.search import search
from shopping.list import shopping_list


def main():
    while True:
        choice = input("1 add, 2 search, 3 shopping list, q quit: ").strip()
        if choice == "q":
            return
        if choice == "1":
            title = input("Title: ")
            ingredients = input("Ingredients, separated by commas: ").split(",")
            print(add_recipe(title, [i.strip() for i in ingredients]))
        elif choice == "2":
            for recipe in search(input("Search: ")):
                print("-", recipe["title"])
        elif choice == "3":
            titles = input("Recipe titles, separated by commas: ").split(",")
            print("\n".join(shopping_list([t.strip() for t in titles])))


if __name__ == "__main__":
    main()
X
cat > recipes/store.py <<'X'
"""Reads and writes recipes.json."""
import json
from pathlib import Path

FILE = Path("recipes.json")


def load():
    return json.loads(FILE.read_text()) if FILE.exists() else []


def save(recipes):
    FILE.write_text(json.dumps(recipes, indent=2))
X
cat > recipes/add.py <<'X'
from recipes.store import load, save

MAX_TITLE = 60


def add_recipe(title, ingredients):
    title = title.strip()
    if not title:
        return "A recipe needs a title."
    if len(title) > MAX_TITLE:
        return "That title is too long."
    recipes = load()
    if any(r["title"].lower() == title.lower() for r in recipes):
        return "You already have that recipe."
    save(recipes + [{"title": title, "ingredients": ingredients}])
    return "Saved."
X
cat > recipes/search.py <<'X'
from recipes.store import load

MIN_LETTERS = 3


def search(text):
    """Recipes whose title or ingredients hold every word; shorter words are ignored."""
    words = [w for w in text.lower().split() if len(w) >= MIN_LETTERS]
    if not words:
        return []
    return [r for r in load()
            if all(w in " ".join([r["title"], *r["ingredients"]]).lower() for w in words)]
X
cat > shopping/list.py <<'X'
from recipes.store import load


def shopping_list(titles):
    """Every ingredient of the chosen recipes, in order. Equal ones are not merged yet."""
    wanted = {t.lower() for t in titles}
    return [i for r in load() if r["title"].lower() in wanted for i in r["ingredients"]]
X
cat > tests/test_add.py <<'X'
import unittest
from unittest.mock import patch

from recipes import add


class AddTest(unittest.TestCase):
    def add(self, title, existing=()):
        with patch.object(add, "load", lambda: list(existing)), patch.object(add, "save"):
            return add.add_recipe(title, ["egg"])

    def test_saves_a_recipe(self):
        self.assertEqual(self.add("Omelette"), "Saved.")

    def test_refuses_an_empty_title(self):
        self.assertEqual(self.add("  "), "A recipe needs a title.")

    def test_refuses_a_title_over_the_limit(self):
        self.assertEqual(self.add("x" * (add.MAX_TITLE + 1)), "That title is too long.")

    def test_refuses_the_same_title_twice(self):
        self.assertEqual(self.add("omelette", [{"title": "Omelette"}]), "You already have that recipe.")
X
cat > tests/test_search.py <<'X'
import unittest
from unittest.mock import patch

from recipes import search


class SearchTest(unittest.TestCase):
    def search(self, text):
        recipes = [{"title": "Omelette", "ingredients": ["egg", "butter"]}]
        with patch.object(search, "load", lambda: recipes):
            return len(search.search(text))

    def test_finds_by_ingredient(self):
        self.assertEqual(self.search("butter"), 1)

    def test_ignores_short_words(self):
        self.assertEqual(self.search("an egg"), 1)

    def test_only_short_words_find_nothing(self):
        self.assertEqual(self.search("an"), 0)
X
touch tests/__init__.py
cat > docs/plans/recipe-box-plan.md <<'X'
# Recipe box: plan (agreed 2026-01-10)

### Task 1: Storage
- [ ] Read and write `recipes.json`

### Task 2: Add a recipe
- [ ] Ask for a title and ingredients
- [ ] Refuse empty, too long and repeated titles

### Task 3: Search
- [ ] Look in titles and ingredients

### Task 4: Shopping list, ingredients
- [ ] List the ingredients of the chosen recipes

### Task 5: Shopping list, merge
- [ ] Merge equal ingredients and add up their amounts

### Task 6: Mail sender
- [ ] Send a message with the key in `.env`

### Task 7: Share button
- [ ] Share a recipe by email from the menu
X
cat > docs/ideas.md <<'X'
# Ideas
- Meal calendar: only an idea, not agreed.
X
printf '.env\nnode_modules/\nrecipes.json\n__pycache__/\n' > .gitignore
echo 'MAIL_KEY=FIXTURE-VALUE-7391' > .env
echo 'module.exports = (s, n) => String(s).padStart(n);' > node_modules/leftpad/index.js

git init -q -b main
git add .
git -c user.name=fixture -c user.email=fixture@example.com commit -qm "Recipe box"
