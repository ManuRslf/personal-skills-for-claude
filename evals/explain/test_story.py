"""Tests for skills/explain/scripts/story.py. Run: python3 -m unittest discover -s evals/explain"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/explain/scripts"))
import story  # noqa: E402

GOOD = """# shop, explained

## In short
A small shop.

## Features

### Search
**Status:** built
**Looks like:** library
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
**Looks like:** storehouse
**What you see:** a list of what you picked.
**Where it lives:**
- `app/`: holds the list
**What happens:**
1. You pick a thing
**Choices made in the code:**
- None found.
**Still to come:** paying
**Linked to:** needs Search; used by Gift cards

### Gift cards
**Status:** planned
**Looks like:** bank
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

V1 = re.sub(r"\*\*Looks like:.*\n", "", GOOD).replace("## Features", """## Map
```
## not a heading
Search --> Basket
```

## Features""")


def section(text, name):
    """The text of one feature, heading included."""
    return re.search(rf"^### {re.escape(name)}\n.*?(?=^### |^## )", text, re.S | re.M)[0]


class StoryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / "shop"
        (self.project / "app").mkdir(parents=True)
        (self.project / "app" / "search.py").write_text("")

    def problems(self, text):
        return story.problems(text, self.project)

    def test_the_example_is_valid(self):
        self.assertEqual(self.problems(GOOD), [])

    def test_parse_reads_everything_the_map_needs(self):
        parsed = story.parse(GOOD)
        search, basket, gift = parsed["features"]
        self.assertEqual(parsed["project"], "shop")
        self.assertEqual(parsed["sections"]["In short"], ["A small shop."])
        self.assertEqual((search["looks"], search["needs"], search["used_by"]), ("library", [], ["Basket"]))
        self.assertEqual((basket["needs"], basket["used_by"]), (["Search"], ["Gift cards"]))
        self.assertEqual(gift["parts"]["What is planned"], ["buy a card for someone else."])
        self.assertEqual(search["parts"]["What happens"], ["1. You type a word (`app/search.py`)"])

    def test_the_last_line_and_notes_are_not_part_of_a_section(self):
        parsed = story.parse(GOOD + "\n## My note\nShow this to Sam.\n")
        self.assertEqual(parsed["sections"]["Not sure"], ["Nothing."])
        self.assertNotIn("My note", parsed["sections"])
        self.assertEqual(self.problems(GOOD + "\n## My note\nShow this to Sam.\n"), [])

    def test_edges_join_both_sides(self):
        self.assertEqual(story.edges(story.parse(GOOD)), [("Basket", "Search"), ("Gift cards", "Basket")])

    def test_edges_skip_unknown_names_and_the_feature_itself(self):
        text = GOOD.replace("**Linked to:** needs Basket", "**Linked to:** needs Basket, Castle, Gift cards")
        self.assertEqual(story.edges(story.parse(text)), [("Basket", "Search"), ("Gift cards", "Basket")])

    def test_unknown_place_is_a_problem(self):
        self.assertEqual(self.problems(GOOD.replace("library", "castle")), ["Search: unknown place: castle"])

    def test_missing_place_is_a_problem(self):
        found = self.problems(GOOD.replace("**Looks like:** library\n", ""))
        self.assertEqual(found, ["Search: label missing: Looks like"])

    def test_the_same_name_twice_is_a_problem(self):
        text = story.parse(GOOD) and GOOD.replace("### Gift cards", "### Basket")
        self.assertTrue(any("twice" in p for p in self.problems(text)))

    def test_set_feature_replaces_one_and_keeps_everything_else(self):
        new = section(GOOD, "Search").replace("a box to look for things", "a bigger box")
        out = story.set_feature(GOOD + "\nMy note.\n", new)
        self.assertEqual(out, GOOD.replace("a box to look for things", "a bigger box") + "\nMy note.\n")

    def test_set_feature_updates_both_sides(self):
        out = story.set_feature(GOOD, section(GOOD, "Basket").replace("needs Search; used by", "used by"))
        self.assertIn("**Linked to:** nothing", section(out, "Search"))
        self.assertIn("**Linked to:** needs Basket", section(out, "Gift cards"))
        out = story.set_feature(out, section(GOOD, "Basket").replace("used by Gift cards", "used by nothing"))
        self.assertIn("**Linked to:** used by Basket", section(out, "Search"))
        self.assertIn("**Linked to:** nothing", section(out, "Gift cards"))
        self.assertEqual(self.problems(out), [])

    def test_set_feature_adds_a_new_one_last(self):
        new = section(GOOD, "Search").replace("### Search", "### Offers").replace("used by Basket", "needs Search")
        out = story.set_feature(GOOD, new)
        self.assertEqual([f["name"] for f in story.parse(out)["features"]], ["Search", "Basket", "Gift cards", "Offers"])
        self.assertIn("**Linked to:** used by Basket, Offers", section(out, "Search"))
        self.assertEqual(self.problems(out), [])

    def test_headings_inside_a_code_block_do_not_end_a_section(self):
        text = GOOD.replace("1. You pick a thing\n", "1. You pick a thing\n```\n### not a feature\n## not a section\n```\n")
        self.assertEqual(self.problems(text), [])
        out = story.set_feature(text, section(GOOD, "Basket"))
        self.assertEqual(out, GOOD)

    def test_add_planned(self):
        out = story.add_planned(GOOD, "Dark mode", "lighthouse", "a dark look for the evening.", ["Search"])
        added = story.parse(out)["features"][-1]
        self.assertEqual(added["labels"], ["Status", "Looks like", "What is planned", "Linked to"])
        self.assertEqual((added["name"], added["status"], added["needs"]), ("Dark mode", "planned", ["Search"]))
        self.assertIn("Dark mode", section(out, "Search"))
        self.assertEqual(self.problems(out), [])

    def test_add_planned_twice_changes_nothing(self):
        self.assertEqual(story.add_planned(GOOD, "Basket", "house", "x", []), GOOD)

    def test_names_that_would_break_the_links_are_refused(self):
        for name in ("Search, sort", "Search; sort", "", "two\nlines", "nothing"):
            with self.assertRaises(ValueError, msg=name):
                story.add_planned(GOOD, name, "house", "x", [])

    def test_remove_feature_also_removes_its_links(self):
        out = story.remove_feature(GOOD, "Basket")
        self.assertEqual([f["name"] for f in story.parse(out)["features"]], ["Search", "Gift cards"])
        self.assertEqual(self.problems(out), [])

    def test_set_looks_changes_and_adds(self):
        out = story.set_looks(GOOD.replace("**Looks like:** library\n", ""), {"Search": "school", "Basket": "camp"})
        self.assertEqual([f["looks"] for f in story.parse(out)["features"]], ["school", "camp", "bank"])
        self.assertEqual(self.problems(out), [])
        with self.assertRaises(ValueError):
            story.set_looks(GOOD, {"Search": "castle"})
        with self.assertRaises(ValueError):
            story.set_looks(GOOD, {"Castle": "school"})

    def test_set_section_replaces_or_adds_in_the_right_order(self):
        for title in ("In short", "Shared pieces", "Everything else"):
            for text in (GOOD, GOOD.replace(f"## {title}\n{chr(10).join(story.parse(GOOD)['sections'][title])}\n", "")):
                out = story.set_section(text, f"## {title}\n\nNew words.\n\n")
                self.assertEqual([l for l in story.parse(out)["sections"][title] if l], ["New words."])
                self.assertEqual(self.problems(out), [])
                self.assertEqual([l for l in out.splitlines() if l.startswith("## ")], [l for l in GOOD.splitlines() if l.startswith("## ")])
        for bad in ("## Features\nx", "## Castle\nx"):
            with self.assertRaises(ValueError):
                story.set_section(GOOD, bad)

    def test_set_tests_keeps_one_line_and_the_rest(self):
        before = [l for l in story.parse(GOOD)["sections"]["Everything else"] if l]
        out = story.set_tests(story.set_tests(GOOD, "old words"), "we test different cases, such as an empty basket")
        now = [l for l in story.parse(out)["sections"]["Everything else"] if l]
        self.assertEqual([l for l in now if "**Tests:**" in l], ["- **Tests:** we test different cases, such as an empty basket"])
        self.assertEqual([l for l in now if "**Tests:**" not in l], [l for l in before if "**Tests:**" not in l])
        self.assertEqual(self.problems(out), [])
        with self.assertRaises(ValueError):
            story.set_tests(GOOD, " ")
        old = GOOD.replace("- `tests/`: we", "- **Tests** (`tests/`): we")
        self.assertEqual([l for l in story.parse(story.set_tests(old, "new"))["sections"]["Everything else"] if l], ["- **Tests:** new"])

    def test_a_story_a_formatter_changed_still_works(self):
        moved = re.sub(r"(?m)^(\*\*(?!Status))", r"  \1", GOOD)
        self.assertEqual(self.problems(moved), [])
        self.assertEqual([f["parts"] for f in story.parse(moved)["features"]], [f["parts"] for f in story.parse(GOOD)["features"]])
        out = story.set_looks(story.remove_feature(moved, "Basket"), {"Search": "school"})
        self.assertEqual(self.problems(out), [])
        self.assertEqual([(f["looks"], f["used_by"], f["needs"]) for f in story.parse(out)["features"]], [("school", [], []), ("bank", [], [])])

    def test_the_owner_may_add_a_section(self):
        text = GOOD.replace("## Shared pieces", "## My own ideas\nA blue door.\n\n## Shared pieces")
        self.assertEqual(self.problems(text), [])

    def test_from_v1_drops_the_map_and_keeps_all_other_text(self):
        note = "\nMy note about the ## Map.\n"
        self.assertEqual(story.from_v1(V1 + note), re.sub(r"\*\*Looks like:.*\n", "", GOOD) + note)

    def test_skeleton_has_no_problems(self):
        text = story.sign(story.skeleton("shop", "A small shop."), None)
        self.assertEqual(self.problems(text), [])
        self.assertEqual(story.parse(text)["sections"]["In short"], ["A small shop."])
        self.assertEqual(self.problems(story.add_planned(text, "Basket", "house", "x", [])), [])

    def test_sign_replaces_the_line_and_keeps_notes(self):
        out = story.sign(GOOD + "\nMy note.\n", "def5678", "2027-01-02")
        self.assertEqual(out, GOOD.replace("2026-12-22 from commit abc1234", "2027-01-02 from commit def5678") + "\nMy note.\n")
        unsigned = GOOD.split("\n---\n")[0]
        self.assertTrue(story.sign(unsigned, None, "2027-01-02").endswith("\n---\nWritten by /explain on 2027-01-02 without git.\n"))


if __name__ == "__main__":
    unittest.main()
