"""The texts Claude reads must agree with the program. Run: python3 -m unittest discover -s evals/explain"""
import re
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/explain"
sys.path.insert(0, str(SKILL / "scripts"))
import live  # noqa: E402
import story  # noqa: E402

SKILL_TEXT, GUIDE = (SKILL / "SKILL.md").read_text(), (SKILL / "references/live.md").read_text()
BODY = SKILL_TEXT.split("---\n", 2)[2]


class WordsTest(unittest.TestCase):
    def test_short_enough(self):
        self.assertLess(len(BODY.splitlines()), 150)
        self.assertLessEqual(len(GUIDE.splitlines()), 45)

    def test_labels_agree(self):
        for text, statuses in ((BODY, ["built"]), (GUIDE, ["built"])):
            for status in statuses:
                block = re.search(r"^### <.*?(?=^## |^```|^EOF)", text, re.S | re.M)[0]
                self.assertEqual(re.findall(r"^\*\*(.+?):\*\*", block, re.M), story.GROUPED[status])
            for label in story.KNOWN:
                self.assertIn(f"**{label}:**", text)

    def test_links_with_reasons_can_be_read(self):
        for text in (BODY, GUIDE):
            line = re.search(r"^\*\*Linked to:\*\* (needs .+)", text, re.M)[1]
            needs, used_by = story.parse_links(line)
            self.assertEqual((list(needs), list(used_by)), (["A", "B"], ["C"]))
            self.assertTrue(all(needs.values()), line)
            example = re.search(r"`(needs Search \(.+?\))`", text)[1]
            self.assertEqual(story.parse_links(example), ({"Search": "the books to choose from"}, {}))
        self.assertIn('"<needs: Name (what it gets from it), Name (...), or nothing>"', GUIDE)

    def test_sections_agree(self):
        block = re.search(r"````markdown\n(.*?)````", BODY, re.S)[1]
        self.assertEqual(re.findall(r"^## (.+)", block, re.M), [story.SECTIONS[0], story.WALK, *story.SECTIONS[1:]])
        self.assertTrue(re.search(r"^## Follow one use\n1\. <Feature name>: ", block, re.M))

    def test_places_agree(self):
        drawn = re.findall(r"^([a-z]+):\['", (SKILL / "assets/places.js").read_text(), re.M)
        self.assertEqual(sorted(drawn), sorted([*story.PLACES, "town", "laboratory"]))
        for text in (BODY, GUIDE):
            listed = re.search(r"^Places: (.*?)\n\n", text + "\n\n", re.S | re.M)[1]
            self.assertEqual([re.match(r"\s*(\w+)", part)[1] for part in listed.split(",")], story.PLACES)

    def test_commands_exist(self):
        known = set(re.findall(r"^([a-z]+)\b", live.__doc__.split("\n\n", 1)[1], re.M))
        for text in (BODY, GUIDE):
            used = set(re.findall(r"LIVE ([a-z]+)", text))
            self.assertTrue(used)
            self.assertEqual(used - known, set())
        for name in known:
            done = subprocess.run([sys.executable, "-B", SKILL / "scripts/live.py", name], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, text=True)
            self.assertNotIn("Traceback", done.stderr, name)


if __name__ == "__main__":
    unittest.main()
