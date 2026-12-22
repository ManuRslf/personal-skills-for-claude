"""Tests for check.py. Run: python3 -m unittest discover -s evals/explain"""
import tempfile
import unittest
from pathlib import Path

from check import check, parse

GOOD = """# shop, explained

## In short
A small shop.

## Map
```
Search --> Basket
```

## Features

### Search
**Status:** built
**What you see:** a box to look for things.
**Where it lives:**
- `app/search.py`: finds the matching things
**What happens:**
1. You type a word (`app/search.py`)
**Choices made in the code:**
- Words under 3 letters are ignored. To change this: `app/search.py`
**Linked to:** used by Basket

### Basket
**Status:** cooking
**What you see:** a list of what you picked.
**Where it lives:**
- `app/`: holds the list
**What happens:**
1. You pick a thing
**Choices made in the code:**
- None found.
**Still to come:** paying
**Linked to:** needs Search

### Gift cards
**Status:** planned
**What is planned:** buy a card for someone else.
**Linked to:** needs Basket

## Shared pieces
None.

## Everything else
- `tests/`: we test cases such as an empty word.

## Not sure
Nothing.

---
Written by /explain on 2026-12-22 from commit abc1234.
"""


class CheckTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / "shop"
        (self.project / "app").mkdir(parents=True)
        (self.project / "app" / "search.py").write_text("")

    def problems(self, text=GOOD, name="context_for_user_shop.md", expect=None, no_feature=()):
        file = self.project / name
        file.write_text(text)
        return check(file, self.project, expect or {}, list(no_feature))

    def assert_one_problem(self, problems, *words):
        self.assertEqual(len(problems), 1, problems)
        for word in words:
            self.assertIn(word, problems[0])

    def test_parse_reads_features_and_commit(self):
        parsed = parse(GOOD)
        self.assertEqual([f["name"] for f in parsed["features"]], ["Search", "Basket", "Gift cards"])
        self.assertEqual(parsed["features"][0]["status"], "built")
        self.assertEqual(parsed["features"][0]["paths"], ["app/search.py"])
        self.assertEqual(parsed["commit"], "abc1234")

    def test_valid_file_has_no_problems(self):
        self.assertEqual(self.problems(), [])

    def test_update_section_is_allowed_first(self):
        text = GOOD.replace("## In short", "## What changed since last time\nA lot.\n\n## In short")
        self.assertEqual(self.problems(text), [])

    def test_wrong_file_name(self):
        self.assert_one_problem(self.problems(name="notes.md"), "context_for_user_shop.md")

    def test_missing_section(self):
        self.assert_one_problem(self.problems(GOOD.replace("## Map\n", "")), "Map")

    def test_sections_in_wrong_order(self):
        text = GOOD.replace("## Map\n", "").replace("\n---\n", "\n## Map\nx\n\n---\n")
        self.assert_one_problem(self.problems(text), "Map")

    def test_unknown_status(self):
        text = GOOD.replace("**Status:** cooking", "**Status:** done")
        self.assertTrue(any("Basket" in p and "done" in p for p in self.problems(text)))

    def test_path_that_does_not_exist(self):
        text = GOOD.replace("- `app/search.py`: finds", "- `app/find.py`: finds")
        self.assert_one_problem(self.problems(text), "Search", "app/find.py")

    def test_path_outside_the_project(self):
        text = GOOD.replace("- `app/search.py`: finds", "- `../shop/app/search.py`: finds")
        self.assert_one_problem(self.problems(text), "Search", "../shop/app/search.py")

    def test_built_feature_without_files(self):
        text = GOOD.replace("- `app/search.py`: finds the matching things\n", "")
        self.assert_one_problem(self.problems(text), "Search", "no file")

    def test_planned_feature_with_files(self):
        text = GOOD.replace("**What is planned:** buy a card for someone else.",
                            "**What is planned:** buy a card.\n**Where it lives:**\n- `app/search.py`: x")
        self.assert_one_problem(self.problems(text), "Gift cards", "Where it lives")

    def test_missing_label(self):
        text = GOOD.replace("**Still to come:** paying\n", "")
        self.assert_one_problem(self.problems(text), "Basket", "Still to come")

    def test_links_use_the_fixed_wording(self):
        text = GOOD.replace("**Linked to:** needs Basket", "**Linked to:** follows Basket")
        self.assert_one_problem(self.problems(text), "Gift cards", "Linked to")

    def test_links_name_existing_features(self):
        text = GOOD.replace("**Linked to:** needs Basket", "**Linked to:** needs Basket, Search page")
        self.assert_one_problem(self.problems(text), "Gift cards", "Search page")

    def test_links_may_be_nothing_or_both(self):
        for links in ("nothing", "needs nothing; used by Search", "needs Search; used by Basket, Search."):
            text = GOOD.replace("**Linked to:** needs Basket", f"**Linked to:** {links}")
            self.assertEqual(self.problems(text), [], links)

    def test_expected_status(self):
        self.assert_one_problem(self.problems(expect={"search": "planned"}), "Search", "planned")
        self.assertEqual(self.problems(expect={"SEARCH": "built"}), [])

    def test_expected_feature_is_missing(self):
        self.assert_one_problem(self.problems(expect={"refund": "built"}), "refund")

    def test_unwanted_feature(self):
        self.assert_one_problem(self.problems(no_feature=["gift"]), "Gift cards")

    def test_tests_are_not_a_feature(self):
        def renamed(name):
            return GOOD.replace("### Search", f"### {name}").replace("needs Search", f"needs {name}")
        self.assert_one_problem(self.problems(renamed("Unit tests")), "Unit tests")
        self.assertEqual(self.problems(renamed("Latest news")), [])

    def test_last_line(self):
        last = "Written by /explain on 2026-12-22 from commit abc1234."
        self.assert_one_problem(self.problems(GOOD.replace(last, "")), "last line")
        self.assertEqual(self.problems(GOOD.replace("from commit abc1234.", "without git.")), [])

    def test_notes_after_the_last_line_are_allowed(self):
        text = GOOD + "\nMy note: show this to Sam.\n"
        self.assertEqual(self.problems(text), [])
        self.assertEqual(parse(text)["commit"], "abc1234")


if __name__ == "__main__":
    unittest.main()
