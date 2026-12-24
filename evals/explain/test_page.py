"""Tests for skills/explain/scripts/page.py. Run: python3 -m unittest discover -s evals/explain"""
import json
import re
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/explain/scripts"))
import page  # noqa: E402
import story  # noqa: E402
from test_story import GOOD, V1, section  # noqa: E402

TESTS = "- **Tests** (`tests/`): we test cases such as an empty word.\n- **Settings:** one file."


class Reader(HTMLParser):
    """Every tag with its attributes, and the text of each <article>."""

    def __init__(self, text):
        super().__init__()
        self.tags, self.articles, self.current = [], {}, None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag == "article":
            self.current = dict(attrs)["data-i"]
            self.articles[self.current] = ""

    def handle_endtag(self, tag):
        if tag == "article":
            self.current = None

    def handle_data(self, data):
        if self.current is not None:
            self.articles[self.current] += data


class PageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / "my shop"
        (self.project / "app").mkdir(parents=True)
        (self.project / "app" / "search.py").write_text("")
        (self.project.parent / "secret.txt").write_text("")

    def made(self, text=GOOD):
        out = page.render(text, self.project)
        data = json.loads(re.search(r"^const D=(.*);$", out, re.M)[1])
        return out, data, Reader(out)

    def panel(self, name, text=GOOD):
        _, data, read = self.made(text)
        return read.articles[str([f["name"] for f in data["feats"]].index(name))]

    def test_every_feature_has_a_panel_and_a_house(self):
        _, data, read = self.made()
        self.assertEqual([f["name"] for f in data["feats"]], ["Search", "Basket", "Gift cards", "shop"])
        self.assertEqual([f["st"] for f in data["feats"]], ["built", "cooking", "planned", "built"])
        self.assertEqual([f["look"] for f in data["feats"]], ["library", "storehouse", "bank", "town"])
        self.assertEqual(set(read.articles), {"0", "1", "2", "3"})
        self.assertEqual(data["edges"], [{"a": 1, "b": 0}, {"a": 2, "b": 1}])

    def test_the_walk_is_in_the_page(self):
        walk = "## Follow one use\n1. Search: you type a `word`\n2. Gift cards: later\n3. Basket: you see <b>it</b>\n\n"
        out, data, read = self.made(GOOD.replace("## Features\n", walk + "## Features\n"))
        self.assertEqual(data["walk"], [{"i": 0, "say": "You type a word."}, {"i": 1, "say": "You see <b>it</b>"}])  # what is only planned can't be used yet
        self.assertNotIn("Follow one use", read.articles["3"])
        self.assertNotIn("<b>it</b>", out)
        self.assertEqual(self.made()[1]["walk"], [])

    def test_the_mark_of_a_feature_changes_with_its_own_text_only(self):
        def marks(text):
            return [f.get("mark") for f in self.made(text)[1]["feats"]]
        self.assertEqual(marks(GOOD)[3], None)
        self.assertEqual(marks(GOOD.replace("used by Basket", "used by Basket, Gift cards")), marks(GOOD))
        changed = marks(GOOD.replace("a box to look", "a field to look"))
        self.assertNotEqual(changed[0], marks(GOOD)[0])
        self.assertEqual(changed[1:], marks(GOOD)[1:])

    def test_the_panel_says_why_features_are_linked(self):
        text = GOOD.replace("needs Search;", "needs Search (the <b>thing</b> you picked);").replace("needs Basket", "needs Basket (the total)")
        out, data, _ = self.made(text)
        self.assertEqual(data["edges"], [{"a": 1, "b": 0, "why": "the <b>thing</b> you picked"}, {"a": 2, "b": 1, "why": "the total"}])
        self.assertIn("It needsSearchgives the <b>thing</b> you pickedIt helpsGift cardswill get the total", self.panel("Basket", text))
        self.assertIn("It needsBasketwill give the total", self.panel("Gift cards", text))
        self.assertNotIn("<b>thing</b>", out.split("const D=")[0])
        self.assertIn("It needsSearchIt helpsGift cards", self.panel("Basket"))  # an older story, without reasons

    def test_every_feature_is_in_one_group_and_the_places_in_none(self):
        text = GOOD.replace("**Looks like:** library\n", "**Looks like:** library\n**Group:** Find it\n")
        text = text.replace("- `tests/`: we test cases such as an empty word.", TESTS)
        self.assertEqual(self.made(text)[1]["groups"][0], {"name": "Find it", "of": [0]})
        for text in (text, GOOD, V1):
            groups = self.made(text)[1]["groups"]
            self.assertEqual(sorted(i for g in groups for i in g["of"]), [0, 1, 2])
            self.assertTrue(all(g["name"] for g in groups))

    def test_features_that_need_each_other_are_two_links(self):
        text = GOOD.replace("used by Basket", "needs Basket; used by Basket")
        self.assertEqual(self.made(text)[1]["edges"], [{"a": 0, "b": 1}, {"a": 1, "b": 0}, {"a": 2, "b": 1}])

    def test_panels_tell_the_story(self):
        self.assertIn("You type a word", self.panel("Search"))
        self.assertIn("paying", self.panel("Basket"))
        self.assertIn("buy a card for someone else.", self.panel("Gift cards"))
        self.assertIn("A small shop.", self.panel("shop"))
        self.assertIn("Nothing.", self.panel("shop"))

    def test_town_shows_what_changed(self):
        text = GOOD.replace("## In short", "## What changed since last time\nA new door.\n\n## In short")
        self.assertIn("A new door.", self.panel("shop", text))

    def test_text_cannot_run(self):
        name = 'A</script><img src=x onerror=1> & "B" \'C\''
        out, data, read = self.made(GOOD.replace("Search", name).replace("a box to look", "<b onclick=x>a box</b> to look"))
        self.assertEqual(data["feats"][0]["name"], name)
        self.assertNotIn("img", [tag for tag, _ in read.tags])
        self.assertFalse([a for _, a in read.tags if any(key.startswith("on") for key in a)])
        self.assertIn(name, read.articles["0"])
        self.assertEqual(out.count("</script>"), len(re.findall(r"<script\b", out)))

    def test_links_only_to_files_inside_the_project(self):
        text = GOOD.replace("- `app/search.py`: finds", "- `../secret.txt`: a\n- `/etc/passwd`: b\n- `app/gone.py`: c\n- `app/search.py`: finds")
        links = {a["href"] for tag, a in self.made(text)[2].tags if tag == "a"}
        self.assertEqual({link for link in links if "secret" in link or "passwd" in link or "gone" in link}, set())
        self.assertIn("vscode://file" + str(self.project).replace(" ", "%20") + "/app/search.py", links)

    def test_tests_go_to_the_laboratory(self):
        text = GOOD.replace("- `tests/`: we test cases such as an empty word.", TESTS)
        _, data, _ = self.made(text)
        self.assertEqual([f["look"] for f in data["feats"]][-2:], ["laboratory", "town"])
        self.assertIn("an empty word", self.panel("Tests", text))
        self.assertNotIn("an empty word", self.panel("shop", text))
        self.assertIn("one file", self.panel("shop", text))

    def test_no_laboratory_without_tests(self):
        self.assertNotIn("laboratory", [f["look"] for f in self.made()[1]["feats"]])

    def test_missing_or_unknown_place_draws_a_house(self):
        for text in (V1, GOOD.replace("library", "castle")):
            self.assertEqual(self.made(text)[1]["feats"][0]["look"], "house")

    def test_a_feature_may_be_named_like_the_project(self):
        _, data, _ = self.made(GOOD.replace("Search", "shop"))
        self.assertEqual([f["look"] for f in data["feats"]], ["library", "storehouse", "bank", "town"])

    def test_a_project_without_features(self):
        _, data, read = self.made(story.sign(story.skeleton("shop", "A small shop."), None))
        self.assertEqual([f["look"] for f in data["feats"]], ["town"])

    def test_half_written_story_still_draws(self):
        for text in ("", "# x", "## Features\n### A\n**Status:** maybe", section(GOOD, "Search")):
            self.made(text)

    def test_page_loads_nothing_from_the_internet(self):
        out, _, read = self.made()
        for tag, attrs in read.tags:
            for key in ("src", "href"):
                self.assertFalse(re.match(r"(https?:)?//", attrs.get(key) or ""), (tag, attrs))
        self.assertNotRegex(out, r"url\(|@import|fetch\(|XMLHttpRequest")

    def test_stamp_follows_the_story(self):
        self.assertEqual(self.made()[1]["stamp"], page.stamp(GOOD))
        self.assertNotEqual(page.stamp(GOOD), page.stamp(GOOD + "x"))

    def test_nothing_is_left_to_fill_in(self):
        self.assertNotRegex(self.made()[0], r"\{\{[A-Z]+\}\}")
        self.assertIn("{{DATA}}", self.made(GOOD.replace("A small shop.", "It fills in {{DATA}} for you."))[0])

    def test_a_section_of_the_owner_is_shown_in_the_town(self):
        text = GOOD.replace("## Shared pieces", "## My <own> ideas\nA blue door.\n\n## Shared pieces")
        town = list(Reader(page.render(text, "/tmp/shop")).articles.values())[-1]
        self.assertIn("My <own> ideas", town)
        self.assertIn("A blue door.", town)


if __name__ == "__main__":
    unittest.main()
