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


GROUPED = GOOD.replace("**Looks like:** library\n", "**Looks like:** library\n**Group:** Find things\n")
GROUPED = GROUPED.replace("**Looks like:** storehouse\n", "**Looks like:** storehouse\n**Group:** Buy things\n")
GROUPED = GROUPED.replace("**Looks like:** bank\n", "**Looks like:** bank\n**Group:** Buy things\n")


def made(*features):
    """A parsed story of (name, group, needs) without files."""
    return story.parse("## Features\n" + "".join(
        f"### {name}\n**Status:** built\n**Group:** {group}\n**Linked to:** {'needs ' + needs if needs else 'nothing'}\n" if group else
        f"### {name}\n**Linked to:** {'needs ' + needs if needs else 'nothing'}\n" for name, group, needs in features))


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
        out = story.add_planned(GOOD, "Dark mode", "lighthouse", "a dark look for the evening.", {"Search": ""})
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

    def test_a_group_line_is_optional(self):
        self.assertEqual(self.problems(GROUPED), [])
        self.assertEqual([f["group"] for f in story.parse(GROUPED)["features"]], ["Find things", "Buy things", "Buy things"])
        self.assertEqual([f["group"] for f in story.parse(GOOD)["features"]], ["", "", ""])
        self.assertNotIn("**Group:** Find things", story.free_lines(GROUPED))
        self.assertEqual(story.free_lines(GROUPED), story.free_lines(GOOD))

    def test_a_group_line_in_the_wrong_place_or_empty_is_a_problem(self):
        late = GOOD.replace("**What is planned:**", "**Group:** Buy things\n**What is planned:**")
        self.assertEqual(self.problems(late), [])  # right after "Looks like"
        early = GOOD.replace("**Looks like:** bank", "**Group:** Buy things\n**Looks like:** bank")
        self.assertEqual(self.problems(early), ["Gift cards: label out of order: Looks like"])
        twice = GROUPED.replace("**Group:** Find things\n", "**Group:** Find things\n**Group:** Find things\n")
        self.assertTrue(all(p.startswith("Search: label") for p in self.problems(twice)) and self.problems(twice))
        self.assertEqual(self.problems(GROUPED.replace("**Group:** Find things", "**Group:**")), ["Search: Group is empty"])

    def test_a_group_line_of_the_owner_elsewhere_is_just_text(self):
        mine = "**Group:** only for the school group"
        old = GOOD.replace("a box to look for things.", f"a box to look for things.\n{mine}")  # a map of 2.0
        self.assertEqual(self.problems(old), [])
        self.assertEqual(story.parse(old)["features"][0]["group"], "")
        self.assertIn(mine, story.free_lines(old))
        self.assertIn(mine, story.parse(old)["features"][0]["parts"]["What you see"])
        new = story.set_groups(old, {"Search": "Find things"})
        self.assertEqual(new, old.replace("**Looks like:** library\n", "**Looks like:** library\n**Group:** Find things\n"))
        self.assertEqual(self.problems(new), [])

    def test_a_second_group_line_at_the_end_does_not_win(self):
        last = "**Linked to:** used by Basket\n"
        two = GROUPED.replace(last, last + "**Group:** Second\n")
        self.assertEqual(story.parse(two)["features"][0]["group"], "Find things")
        self.assertEqual(story.parse(story.set_groups(two, {"Search": "New"}))["features"][0]["group"], "New")

    def test_a_value_on_the_next_line_keeps_its_label(self):
        apart = GOOD.replace("**Looks like:** library", "**Looks like:**\nlibrary")
        self.assertEqual(self.problems(apart), [])
        new = story.set_groups(apart, {"Search": "Find things"})
        self.assertEqual(self.problems(new), [])
        self.assertEqual([story.parse(new)["features"][0][k] for k in ("looks", "group")], ["library", "Find things"])

    def test_a_changed_value_on_the_next_line_leaves_nothing_behind(self):
        apart = GROUPED.replace("**Group:** Find things", "**Group:**\nFind things").replace("**Linked to:** used by Basket", "**Linked to:**\nused by Basket")
        self.assertEqual(self.problems(apart), [])
        self.assertEqual(story.set_groups(apart, {"Search": "Look"}).count("Find things"), 0)
        self.assertNotIn("used by Basket", section(story.remove_feature(apart, "Basket"), "Search"))

    def test_groups_keep_the_order_of_the_story_and_ignore_capitals_and_spaces(self):
        parsed = made(("A", "Find the way", ""), ("B", "Ask", ""), ("C", "find  the Way", ""))
        self.assertEqual(story.groups(parsed), [("Find the way", ["A", "C"]), ("Ask", ["B"])])
        self.assertEqual(story.groups(made()), [])

    def test_features_without_a_group_are_grouped_by_their_links(self):
        parsed = made(("Core", "", ""), ("Few", "", "Core"), ("A", "", "Core, Few"), ("B", "", "Core"), ("C", "Mine", ""))
        self.assertEqual(story.groups(parsed), [("Mine", ["C"]), ("Needed by many", ["Core"]),
                                                ("Needed by a few", ["Few"]), ("Needed by nothing else", ["A", "B"])])

    def test_needed_by_many_means_three_and_a_third(self):
        two = made(("Core", "", ""), ("A", "", "Core"), ("B", "", "Core"))  # two thirds, but only 2
        self.assertEqual(story.groups(two)[0], ("Needed by a few", ["Core"]))
        rest = [(f"F{i}", "", "") for i in range(6)]
        users = [("A", "", "Core"), ("B", "", "Core"), ("C", "", "Core")]
        self.assertEqual(story.groups(made(("Core", "", ""), *users, *rest[:5]))[0][0], "Needed by many")  # 3 of 9
        self.assertEqual(story.groups(made(("Core", "", ""), *users, *rest))[0][0], "Needed by a few")  # 3 of 10

    def test_a_changed_feature_keeps_its_group(self):
        out = story.set_feature(GROUPED, section(GOOD, "Basket"))
        self.assertEqual(out, GROUPED)
        out = story.set_feature(GROUPED, section(GROUPED, "Basket").replace("Buy things", "Pay"))
        self.assertEqual(story.parse(out)["features"][1]["group"], "Pay")
        self.assertEqual(self.problems(out), [])

    def test_add_planned_with_a_group(self):
        out = story.add_planned(GOOD, "Dark mode", "lighthouse", "dark.", {}, "Feel  at home")
        added = story.parse(out)["features"][-1]
        self.assertEqual(added["labels"], ["Status", "Looks like", "Group", "What is planned", "Linked to"])
        self.assertEqual(added["group"], "Feel at home")
        self.assertEqual(self.problems(out), [])

    def test_set_groups_changes_and_adds(self):
        out = story.set_groups(GOOD, {"Search": "Find things", "Basket": "Buy things", "Gift cards": "Buy things"})
        self.assertEqual(out, GROUPED)
        self.assertEqual(story.parse(story.set_groups(out, {"Search": "Look"}))["features"][0]["group"], "Look")
        with self.assertRaisesRegex(ValueError, "Search, Basket, Gift cards"):
            story.set_groups(GOOD, {"Castle": "Look"})
        with self.assertRaises(ValueError):
            story.set_groups(GOOD, {"Search": " "})

    def test_set_groups_before_there_are_places(self):
        bare = re.sub(r"\*\*Looks like:.*\n", "", GOOD)
        out = story.set_groups(bare, {"Search": "Find things", "Basket": "Buy things", "Gift cards": "Buy things"})
        out = story.set_looks(out, {"Search": "library", "Basket": "storehouse", "Gift cards": "bank"})
        self.assertEqual(out, GROUPED)

    def test_the_overview_names_the_groups(self):
        out = story.show(GROUPED, [])
        self.assertIn("Search (built, library, Find things): used by Basket", out)
        self.assertIn("Search (built, library): used by Basket", story.show(GOOD, []))

    def test_skeleton_has_no_problems(self):
        text = story.sign(story.skeleton("shop", "A small shop."), None)
        self.assertEqual(self.problems(text), [])
        self.assertEqual(story.parse(text)["sections"]["In short"], ["A small shop."])
        self.assertEqual(self.problems(story.add_planned(text, "Basket", "house", "x", {})), [])

    def test_sign_replaces_the_line_and_keeps_notes(self):
        out = story.sign(GOOD + "\nMy note.\n", "def5678", "2027-01-02")
        self.assertEqual(out, GOOD.replace("2026-12-22 from commit abc1234", "2027-01-02 from commit def5678") + "\nMy note.\n")
        unsigned = GOOD.split("\n---\n")[0]
        self.assertTrue(story.sign(unsigned, None, "2027-01-02").endswith("\n---\nWritten by /explain on 2027-01-02 without git.\n"))


WHY = GOOD.replace("needs Search; used by Gift cards", "needs Search (the thing you picked, with its price); used by Gift cards")
WHY = WHY.replace("**Linked to:** needs Basket", "**Linked to:** needs Basket (the total (in euros); no names), Search")


class ReasonTest(unittest.TestCase):
    """Why two features are linked: 'needs Search (the books to choose from)'."""

    def features(self, text):
        return {f["name"]: f for f in story.parse(text)["features"]}

    def test_a_link_can_say_what_it_brings(self):
        found = self.features(WHY)
        self.assertEqual((found["Basket"]["needs"], found["Basket"]["used_by"]), (["Search"], ["Gift cards"]))
        self.assertEqual(found["Basket"]["why"]["needs"], {"Search": "the thing you picked, with its price"})
        self.assertEqual(found["Gift cards"]["why"]["needs"], {"Basket": "the total (in euros); no names", "Search": ""})
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual([p for p in story.problems(WHY, folder) if story.MISSING not in p], [])

    def test_a_reason_counts_from_either_side(self):
        text = GOOD.replace("used by Gift cards", "used by Gift cards (the total)")
        self.assertEqual(story.reasons(story.parse(text)), {("Gift cards", "Basket"): "the total"})
        self.assertEqual(story.reasons(story.parse(WHY))["Basket", "Search"], "the thing you picked, with its price")
        self.assertEqual(story.reasons(story.parse(GOOD)), {})

    def test_a_name_may_have_parentheses_itself(self):
        text = WHY.replace("### Search", "### Search (new)").replace("needs Search (the thing", "needs Search (new) (the thing")
        text = text.replace("no names), Search", "no names), Search (new)")
        found = self.features(text)
        self.assertEqual(found["Basket"]["why"]["needs"], {"Search (new)": "the thing you picked, with its price"})
        self.assertEqual(found["Gift cards"]["needs"], ["Basket", "Search (new)"])

    def test_names_with_an_odd_parenthesis_still_work(self):
        text = GOOD.replace("### Search", "### Search :(").replace("needs Search;", "needs Search :(;")
        self.assertEqual(self.features(text)["Basket"]["needs"], ["Search :("])
        self.assertEqual(self.features(text)["Basket"]["used_by"], ["Gift cards"])

    def test_a_line_that_goes_on_below_is_a_problem_and_not_a_lost_link(self):
        for wrapped in ("needs Search (the thing\nyou picked); used by Gift cards", "needs Search,\nGift cards", "needs Search;\nused by Gift cards"):
            text = GOOD.replace("needs Search; used by Gift cards", wrapped)
            self.assertIn("Basket: Linked to is not 'needs ...; used by ...' on one line", story.problems(text, "/nowhere"))
        note = GOOD.replace("needs Search; used by Gift cards", "needs Search; used by Gift cards\nMy own note, for later")
        self.assertNotIn("Linked to is not", str(story.problems(note, "/nowhere")))

    def test_the_most_important_links_come_first(self):
        links = story.edges(made(("A", "", "C, B"), ("B", "", ""), ("C", "", "B"), ("D", "", "B, C, A")))
        self.assertEqual(links, [("C", "B"), ("A", "C"), ("D", "B"), ("A", "B"), ("D", "C"), ("D", "A")])

    def test_a_changed_neighbor_keeps_its_reasons(self):
        out = story.set_feature(WHY, section(WHY, "Search").replace("used by Basket", "used by Basket, Gift cards; needs Gift cards (a code)"))
        found = self.features(out)
        self.assertEqual(found["Basket"]["why"]["needs"], {"Search": "the thing you picked, with its price"})
        self.assertEqual(found["Gift cards"]["why"]["needs"], {"Basket": "the total (in euros); no names", "Search": ""})
        self.assertEqual(found["Gift cards"]["used_by"], ["Search"])
        self.assertEqual(self.features(story.remove_feature(WHY, "Search"))["Gift cards"]["why"]["needs"], {"Basket": "the total (in euros); no names"})

    def test_a_new_text_without_reasons_keeps_the_ones_it_had(self):
        plain = section(GOOD, "Gift cards").replace("needs Basket", "needs Search, Basket").replace("someone else", "a friend")
        found = self.features(story.set_feature(WHY, plain))["Gift cards"]
        self.assertEqual(list(found["why"]["needs"].items()), [("Search", ""), ("Basket", "the total (in euros); no names")])
        self.assertEqual(found["parts"]["What is planned"], ["buy a card for a friend."])
        other = section(GOOD, "Gift cards").replace("needs Basket", "needs Basket (what to pay)")
        self.assertEqual(self.features(story.set_feature(WHY, other))["Gift cards"]["why"]["needs"], {"Basket": "what to pay"})

    def test_set_reasons_orders_the_links_and_keeps_the_others(self):
        out = story.set_reasons(WHY, {"Gift cards": {"Search": "the name of the thing"}, "Basket": {"Search": "the price"}})
        found = self.features(out)
        self.assertEqual(list(found["Gift cards"]["why"]["needs"].items()), [("Search", "the name of the thing"), ("Basket", "the total (in euros); no names")])
        self.assertEqual((found["Basket"]["why"]["needs"], found["Basket"]["used_by"]), ({"Search": "the price"}, ["Gift cards"]))
        for wrong in ({"Search": {"Basket": "x"}}, {"Castle": {"Search": "x"}}, {"Basket": {"Castle": "x"}}):
            with self.assertRaises(ValueError):
                story.set_reasons(WHY, wrong)

    def test_a_link_known_only_from_the_other_side_can_get_a_reason(self):
        text = GOOD.replace("**Linked to:** needs Basket", "**Linked to:** nothing")
        out = story.set_reasons(text, {"Gift cards": {"Basket": "the total"}})
        self.assertEqual(story.reasons(story.parse(out)), {("Gift cards", "Basket"): "the total"})

    def test_a_planned_feature_can_say_why(self):
        out = story.add_planned(GOOD, "Dark mode", "lighthouse", "dark colors", {"Search": "the box, to color it"})
        self.assertIn("**Linked to:** needs Search (the box, to color it)\n", out)
        self.assertEqual(self.features(out)["Search"]["used_by"], ["Basket", "Dark mode"])



WALK = """## Follow one use
1. Search: you type a word
   and pick a thing
2. Basket: it is in your basket
3. Search: you look for the next one

"""
WALKED = GOOD.replace("## Features\n", WALK + "## Features\n")


class WalkTest(unittest.TestCase):
    """One common use, as stops on the map."""

    def problems(self, text):
        return [p for p in story.problems(text, "/nowhere") if story.MISSING not in p]

    def test_stops_are_read_in_order(self):
        self.assertEqual(story.walk(story.parse(WALKED)), [("Search", "you type a word and pick a thing"), ("Basket", "it is in your basket"),
                                                           ("Search", "you look for the next one")])
        self.assertEqual(story.walk(story.parse(GOOD)), [])
        self.assertEqual((self.problems(WALKED), self.problems(GOOD)), ([], []))

    def test_a_name_with_a_colon(self):
        text = WALKED.replace("### Search", "### Search: fast").replace("needs Search", "needs Search: fast").replace("Search: you", "Search: fast: you")
        self.assertEqual([name for name, _ in story.walk(story.parse(text))], ["Search: fast", "Basket", "Search: fast"])

    def test_a_stop_that_is_no_feature_is_a_problem(self):
        found = self.problems(WALKED.replace("2. Basket:", "2. Castle:"))
        self.assertEqual(found, ["Follow one use: a stop does not start with the name of a feature and a colon: Castle: it is in your basket"])
        self.assertEqual(len(self.problems(WALKED.replace("2. Basket: it", "2. Basket it"))), 1)

    def test_the_section_has_its_place(self):
        wrong = GOOD.replace("## Shared pieces\n", WALK + "## Shared pieces\n")
        self.assertIn("section out of order", str(self.problems(wrong)))

    def test_set_walk(self):
        steps = [("Search", "you type a word"), ("Basket", "you see  the\ntotal")]
        for text in (GOOD, WALKED):
            out = story.set_walk(text, steps)
            self.assertEqual(story.walk(story.parse(out)), [("Search", "you type a word"), ("Basket", "you see the total")])
            self.assertEqual(self.problems(out), [])
            self.assertLess(out.index("## In short"), out.index("## Follow one use"))
            self.assertLess(out.index("## Follow one use"), out.index("## Features"))
        for wrong in ([("Search", "x")], [("Search", "x"), ("Castle", "y")], [("Search", "x"), ("Basket", " ")], [("Search", "x"), ("Gift cards", "y")]):
            with self.assertRaises(ValueError):
                story.set_walk(GOOD, wrong)

    def test_a_removed_feature_leaves_the_walk(self):
        out = story.remove_feature(WALKED, "Search")
        self.assertEqual(self.problems(out), [])
        self.assertEqual(story.walk(story.parse(out)), [("Basket", "it is in your basket")])
        self.assertNotIn("Follow one use", story.remove_feature(out, "Basket"))

    def test_the_own_text_of_a_feature(self):
        """What a reader would read again: not its links, its group or its place."""
        def own(text):
            return [story.own_text(f) for f in story.parse(text)["features"]]
        same = GOOD.replace("used by Basket", "used by Basket, Gift cards").replace("**Looks like:** library\n", "**Looks like:** school\n**Group:** Find\n")
        self.assertEqual(own(same), own(GOOD))
        self.assertNotEqual(own(GOOD.replace("a box to look", "a field to look"))[0], own(GOOD)[0])
        self.assertNotEqual(own(GOOD.replace("**Status:** cooking", "**Status:** built"))[1], own(GOOD)[1])


if __name__ == "__main__":
    unittest.main()
