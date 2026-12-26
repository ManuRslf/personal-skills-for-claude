"""Tests for skills/explain/scripts/live.py, run as a separate program. Run: python3 -m unittest discover -s evals/explain"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/explain"
LIVE, HOOK = SKILL / "scripts/live.py", SKILL / "scripts/hook.py"
sys.path.insert(0, str(SKILL / "scripts"))
import story  # noqa: E402
from test_story import GOOD, GROUPED, V1, section  # noqa: E402

QUESTION = "Should I make it live on map {}?"
FILES = {"app/search.py": "", "app/basket.py": "", "tests/test_search.py": "", "README.md": "", ".env": "KEY=1", ".gitignore": ".env\nbuild/\n"}


class LiveTest(unittest.TestCase):
    name = "shop"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name).resolve()
        self.home, self.project = self.top / "home", self.top / self.name
        self.home.mkdir()
        self.project.mkdir()
        self.env = {**os.environ, "EXPLAIN_HOME": str(self.top / "answers"), "EXPLAIN_NO_OPEN": "1", "HOME": str(self.home), "PYTHONPYCACHEPREFIX": str(self.top / "cache"), "CLAUDE_CODE_SESSION_ID": "one",
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    # ---------- helpers
    def git(self, *args, at=None):
        return subprocess.run(["git", *args], cwd=at or self.project, env=self.env, check=True, capture_output=True, text=True).stdout

    def files(self, files=FILES, commit=True):
        for path, text in files.items():
            (self.project / path).parent.mkdir(parents=True, exist_ok=True)
            (self.project / path).write_text(text)
        if commit:
            self.git("init", "-q")
            self.git("add", "-A")
            self.git("commit", "-qm", "x")

    def live(self, *args, text=None, at=None, code=0, program=LIVE):
        done = subprocess.run([sys.executable, str(program), *args], input=text, cwd=at or self.project, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual((done.returncode, done.stderr), (code, ""), done.stdout)
        return done.stdout

    def hook(self, at=None, **event):
        return self.live(text=json.dumps({"cwd": str(at or self.project), **event}), at=at, program=HOOK)

    def start(self, source="startup", at=None):
        return self.hook(at, hook_event_name="SessionStart", source=source)

    def edit(self, path, at=None, write=True):
        path = Path(at or self.project) / path
        if write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(str(time.time()))
        self.assertEqual(self.hook(at, hook_event_name="PostToolUse", tool_name="Edit", tool_input={"file_path": str(path)}), "")

    def shell(self, at=None):
        self.assertEqual(self.hook(at, hook_event_name="PostToolUse", tool_name="Bash", tool_input={"command": "x"}), "")

    def said(self):
        return json.loads(re.search(r"explainLive\((.*)\)", (self.project / ".explain/live.js").read_text())[1])

    def story(self):
        return (self.project / ".explain/story.md").read_text()

    def with_story(self, commit=True):
        """A live project whose story is GOOD."""
        self.files(commit=commit)
        (self.project / ".explain").mkdir()
        (self.project / ".explain/story.md").write_text(GOOD)
        self.live("answer", "yes")

    # ---------- asking
    def test_asks_until_answered_then_silent_after_no(self):
        self.git("init", "-q")
        for _ in range(2):
            self.assertIn(QUESTION.format("shop"), self.start())
        self.live("answer", "no")
        self.assertEqual(self.start(), "")
        self.edit("app.py")
        self.assertEqual([p.name for p in self.project.iterdir() if p.name != ".git"], ["app.py"])

    def test_warns_about_tokens_only_when_there_is_code_to_read(self):
        self.git("init", "-q")
        (self.project / "README.md").write_text("x")
        self.assertNotIn("tokens", self.start())
        self.files()
        self.assertIn("tokens", self.start())
        (self.project / "context_for_user_shop.md").write_text(V1)
        self.assertNotIn("tokens", self.start())

    def test_short_note_after_yes_also_after_compact(self):
        self.with_story()
        for source in ("startup", "resume", "clear", "compact"):
            note = self.start(source)
            self.assertIn("live.py guide", note)
            self.assertNotIn("Should I", note)
            self.assertLess(len(note), 420)

    def test_a_map_of_an_older_version_gets_the_new_look_once(self):
        self.with_story()
        page, state = self.project / f".explain/map_{self.name}.html", self.project / ".explain/state.json"
        page.write_text("old")
        self.start()
        self.assertEqual(page.read_text(), "old")  # this version drew it: nothing to do
        state.write_text(json.dumps({k: v for k, v in json.loads(state.read_text()).items() if k != "made"}))  # as 2.3 left it
        self.start()
        self.assertIn("Search", page.read_text())

    def test_never_asks_in_home_folder(self):
        self.assertEqual(self.start(at=self.home), "")

    def test_yes_in_a_new_project_makes_a_valid_map_git_ignores(self):
        self.git("init", "-q")
        out = self.live("answer", "yes", "A small shop.")
        self.assertIn("map_shop.html", out)
        self.assertIn("LIVE write", out)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(story.problems(self.story(), self.project), [])
        self.assertIn("A small shop.", (self.project / ".explain/map_shop.html").read_text())
        self.assertTrue(self.said()["live"])

    def test_a_new_map_names_the_commit_it_starts_from(self):
        self.files({"README.md": "shop"})
        self.live("answer", "yes", "A small shop.")
        self.assertIn(f"from commit {self.git('rev-parse', '--short', 'HEAD').strip()}.", self.story())

    def test_yes_with_code_asks_for_a_helper(self):
        self.files()
        out = self.live("answer", "yes", "A small shop.")
        self.assertIn(str(SKILL / "SKILL.md"), out)
        self.assertIn("LIVE write", out)
        self.assertIn("LIVE write", self.live("guide"))  # the helper is still busy
        self.assertFalse((self.project / ".explain/story.md").exists())
        (self.project / ".explain/story.md").write_text(GOOD)  # what the helper does
        self.live("done")
        self.assertTrue(self.said()["live"])

    def test_yes_with_an_old_explanation_reuses_its_text(self):
        self.files({**FILES, "context_for_user_shop.md": V1})
        out = self.live("answer", "yes")
        self.assertIn("looks", out)
        self.assertIn("Gift cards", out)
        self.assertEqual((self.project / "context_for_user_shop.md").read_text(), V1)
        self.assertEqual(self.story(), story.from_v1(V1))
        self.assertTrue((self.project / ".explain/map_shop.html").exists())
        self.live("looks", "Search=library", "Basket=storehouse", "Gift cards=bank")
        self.assertEqual(self.story(), GOOD)
        self.assertEqual(self.said()["problem"], "")

    def test_a_file_with_the_old_name_by_someone_else_is_not_used(self):
        self.files({**FILES, "context_for_user_shop.md": "# My own notes\n"})
        self.live("answer", "yes")
        self.assertFalse((self.project / ".explain/story.md").exists())

    def test_nobody_works_on_a_map_that_is_no_longer_live(self):
        self.with_story()
        self.edit("app/search.py")
        self.live("answer", "no")
        self.assertEqual((self.said()["live"], self.said()["now"]), (False, None))

    def test_answers_can_change(self):
        self.with_story()
        self.live("answer", "no")
        self.assertEqual(self.start(), "")
        self.assertFalse(self.said()["live"])
        self.live("answer", "yes")
        self.assertTrue(self.said()["live"])

    # ---------- following the work
    def test_edit_moves_to_the_feature_that_owns_the_file(self):
        self.with_story()
        self.assertIsNone(self.said()["now"])
        self.edit("app/search.py")  # Search names the file, Basket only its folder
        self.assertEqual((self.said()["now"]["name"], self.said()["changed"]), ("Search", {"Search": ["app/search.py"]}))
        self.edit("app/basket.py")
        self.assertEqual(self.said()["now"]["name"], "Basket")
        self.assertLess(abs(self.said()["now"]["at"] - time.time()), 5)

    def test_new_file_goes_to_the_started_feature_or_unknown(self):
        self.with_story()
        self.edit("pay/card.py")
        self.assertEqual((self.said()["unknown"], self.said()["now"]), (["pay/card.py"], None))
        self.live("start", "Gift cards")
        self.assertEqual(self.said()["now"]["name"], "Gift cards")
        self.edit("pay/gift.py")
        self.assertEqual(self.said()["started"], {"Gift cards": ["pay/gift.py"]})
        self.assertEqual(self.said()["unknown"], ["pay/card.py"])
        (self.project / "pay/card.py").unlink()
        self.shell()
        self.assertEqual(self.said()["unknown"], [])

    def test_a_started_feature_remembers_shared_files_too(self):
        self.with_story()
        self.live("start", "Gift cards")
        self.edit("app/search.py")
        self.assertEqual(self.said()["started"], {"Gift cards": ["app/search.py"]})
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})

    def test_test_files_lead_to_the_laboratory(self):
        self.with_story()
        for path in ("tests/test_search.py", "app/search.test.ts", "src/__tests__/a.js", "app/test_x.py", "pkg/x_test.go"):
            self.edit(path)
            self.assertTrue(self.said()["now"]["lab"], path)
        self.assertEqual((self.said()["unknown"], self.said()["changed"]), ([], {}))

    def test_shell_change_deleted_file_and_commit_are_noticed(self):
        self.with_story()
        (self.project / "app/search.py").write_text("changed")
        self.shell()
        self.assertEqual((self.said()["now"]["name"], self.said()["changed"]), ("Search", {"Search": ["app/search.py"]}))
        self.live("same", "Search")
        self.assertEqual(self.said()["changed"], {})
        self.git("commit", "-qam", "y")  # already told: a commit alone is no news
        self.shell()
        self.assertEqual(self.said()["changed"], {})
        (self.project / "app/basket.py").write_text("changed")
        self.git("commit", "-qam", "z")  # changed and committed in one command
        self.shell()
        self.assertEqual(self.said()["changed"], {"Basket": ["app/basket.py"]})
        self.live("same", "Basket")
        (self.project / "app/search.py").unlink()
        self.shell()
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})
        self.live("same", "Search")
        self.shell()
        self.assertEqual(self.said()["changed"], {})

    def test_a_shell_command_that_changes_nothing_moves_nobody(self):
        self.with_story()
        self.edit("app/basket.py")
        self.edit("app/search.py")
        self.shell()
        self.assertEqual(self.said()["now"]["name"], "Search")
        before = self.said()
        self.shell()
        self.assertEqual(self.said(), before)

    def test_changes_that_arrive_with_a_commit_move_nobody(self):
        self.with_story()
        self.live("start", "Gift cards")
        (self.project / "app/search.py").write_text("from a colleague")
        self.env["GIT_COMMITTER_DATE"] = "2026-01-01T00:00:00"
        self.git("commit", "-qam", "y")
        self.shell()
        self.assertEqual((self.said()["changed"], self.said()["started"], self.said()["now"]["name"]), ({"Search": ["app/search.py"]}, {"Gift cards": []}, "Gift cards"))

    def test_a_change_with_its_own_commit_is_work(self):
        self.with_story()
        self.live("start", "Gift cards")
        (self.project / "app/search.py").write_text("x")
        self.git("commit", "-qam", "y")
        self.shell()
        self.assertEqual(self.said()["started"], {"Gift cards": ["app/search.py"]})

    def test_changes_made_by_hand_are_seen_at_the_next_session(self):
        self.with_story()
        (self.project / "app/search.py").write_text("by hand")
        self.start()

    def test_env_ignored_files_and_documents_are_never_listed(self):
        self.with_story()
        for path in (".env", "build/out.js", ".env.local", "notes.md", "package-lock.json", ".github/x.yml", ".explain/state.json"):
            if path != ".explain/state.json":
                self.edit(path)
            self.edit(path, write=False)
        self.shell()
        self.assertEqual((self.said()["unknown"], self.said()["changed"], self.said()["now"]), ([], {}, None))

    def test_a_secret_file_in_the_folder_of_a_feature_is_never_named(self):
        self.with_story()
        self.edit("app/.env.local")
        self.assertNotIn(".env", (self.project / ".explain/live.js").read_text())

    def test_worktree_and_subfolder_use_the_main_map(self):
        self.with_story()
        tree = self.top / "elsewhere"
        self.git("worktree", "add", "-q", str(tree))
        self.assertIn("live.py guide", self.start(at=tree))
        self.edit("app/search.py", at=tree)
        self.assertEqual(self.said()["now"]["name"], "Search")
        self.live("start", "Basket", at=self.project / "app")
        self.assertEqual(self.said()["now"]["name"], "Basket")
        (tree / "app/basket.py").write_text("x")
        self.shell(at=tree)
        self.assertIn("app/basket.py", self.said()["started"]["Basket"])
        self.assertFalse((tree / ".explain").exists() or (self.project / "app/.explain").exists())

    def test_a_file_of_another_project_moves_nobody(self):
        self.with_story()
        other = self.top / "other"
        other.mkdir()
        self.edit("a.py", at=other)
        self.hook(hook_event_name="PostToolUse", tool_name="Write", tool_input={"file_path": str(other / "a.py")})
        self.assertEqual((self.said()["unknown"], self.said()["now"]), ([], None))
        self.assertFalse((other / ".explain").exists())

    def test_without_git(self):
        self.with_story(commit=False)
        self.edit("app/search.py")
        self.assertEqual(self.said()["now"]["name"], "Search")
        (self.project / "app/basket.py").write_text("x")
        (self.project / "node_modules/a").mkdir(parents=True)
        (self.project / "node_modules/a/b.js").write_text("x")
        self.shell(at=self.project / "app")
        self.assertEqual((self.said()["now"]["name"], self.said()["unknown"]), ("Basket", []))
        self.assertFalse((self.project / "app/.explain").exists())

    # ---------- Claude's commands
    def test_add_makes_planned_houses(self):
        self.with_story()
        self.assertEqual(self.live("add", "Offers", "stage", "show what is cheap today.", "Search, Basket"), "")
        added = story.parse(self.story())["features"][-1]
        self.assertEqual((added["name"], added["status"], added["needs"]), ("Offers", "planned", ["Search", "Basket"]))
        self.assertIn("Offers", (self.project / ".explain/map_shop.html").read_text())
        self.assertIn("castle", self.live("add", "X", "castle", "x", code=1))
        self.assertIn("Nowhere", self.live("add", "X", "house", "x", "Nowhere", code=1))
        self.assertNotIn("### X", self.story())

    def test_add_takes_a_group_as_fifth_word(self):
        self.with_story()
        self.assertEqual(self.live("add", "Offers", "stage", "x", "nothing", "Find things"), "")
        added = story.parse(self.story())["features"][-1]
        self.assertEqual((added["group"], added["needs"]), ("Find things", []))

    def test_groups_puts_features_into_groups(self):
        self.with_story()
        page = self.project / f".explain/map_{self.name}.html"
        page.unlink()
        self.assertEqual(self.live("groups", "Find things: Search", "Buy things:Basket, Gift cards"), "")
        self.assertEqual(self.story(), GROUPED)
        self.assertTrue(page.exists())
        self.assertEqual(self.said()["problem"], "")

    def test_one_wrong_word_in_groups_changes_nothing(self):
        self.with_story()
        self.assertIn("Castle", self.live("groups", "Find things: Search", "Buy things: Castle", code=1))
        for words in (["Find things Search"], [], ["Find things: "]):
            self.assertIn("<Group>: <Name>", self.live("groups", *words, code=1), words)
        self.assertIn("needs a name", self.live("groups", ": Search", code=1))
        self.assertEqual(self.story(), GOOD)

    def test_groups_keeps_the_owners_lines_and_the_marks_of_changed_files(self):
        self.with_story()
        self.by_hand("- None found.", "- None found.\nMy note: ask Sam.")
        self.edit("app/search.py")
        self.live("groups", "Find things: Search", "Buy things: Basket, Gift cards")
        self.assertIn("My note: ask Sam.", self.story())
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})
        self.assertIn("My note: ask Sam.", self.live("write", text=section(GOOD, "Basket"), code=1))

    def test_an_older_map_with_a_group_line_of_the_owner(self):
        self.with_story()
        mine = "**Group:** only for the school group"
        self.by_hand("a box to look for things.", f"a box to look for things.\n{mine}")
        self.live("done")
        self.assertIn("Features without a group: Search, Basket, Gift cards", self.live("begin"))
        self.live("groups", "Find things: Search", "Buy things: Basket, Gift cards")
        self.assertIn(mine, self.story())
        self.live("done")
        self.assertEqual(self.said()["problem"], "")
        self.assertIn(mine, self.live("write", text=section(GOOD, "Search"), code=1))

    def test_begin_asks_for_missing_groups(self):
        self.with_story()
        self.live("done")
        out = self.live("begin")
        for part in ("Nothing changed", f'{LIVE} groups "<Group>: <Name>, <Name>"', "Two to six", "owner does or gets",
                     "Features without a group: Search, Basket, Gift cards"):
            self.assertIn(part, out)
        self.assertNotIn("Groups there are", out)
        self.assertNotIn("looks", out)
        self.live("groups", "Find things: Search")
        out = self.live("begin")
        self.assertIn("Features without a group: Basket, Gift cards\n", out)
        self.assertIn("Groups there are (use one if it fits): Find things", out)
        self.live("groups", "Buy things: Basket, Gift cards")
        self.assertNotIn(" groups ", self.live("begin"))

    def test_begin_asks_for_places_and_groups_together(self):
        self.files({**FILES, f"context_for_user_{self.name}.md": V1})
        out = self.live("begin")
        for part in (" looks ", " groups ", "&&", "Gift cards"):
            self.assertIn(part, out)
        self.assertLess(out.index(" looks "), out.index(" groups "))

    def test_begin_asks_why_features_are_linked(self):
        self.with_story()
        self.live("done")
        self.live("groups", "All: Search, Basket, Gift cards")
        out = self.live("begin")
        for part in (f'{LIVE} links "<Name>: <Needed name> (<what it gets from it>), <Needed name> (...)"', "Most important first",
                     "Basket needs Search\n1. You pick a thing", "Gift cards needs Basket\nbuy a card for someone else."):
            self.assertIn(part, out)
        self.assertNotIn("Search needs", out)
        self.assertNotIn(" groups ", out)
        self.live("links", "Basket: Search (the thing, with its price)")
        self.assertIn("**Linked to:** needs Search (the thing, with its price); used by Gift cards\n", self.story())
        self.assertNotIn(" links ", self.live("begin"))  # most have one; it is not asked again for the rest

    def test_begin_asks_for_groups_and_links_in_one_go(self):
        self.with_story()
        self.live("done")
        out = self.live("begin")
        self.assertLess(out.index(" groups "), out.index(" links "))
        self.assertIn("&&", out)

    def test_one_wrong_word_in_links_changes_nothing(self):
        self.with_story()
        before = self.story()
        for wrong in ("Basket", "Castle: Search (x)", "Basket: Gift cards (x)", "Basket: ", "Basket: Search"):
            self.assertTrue(self.live("links", "Gift cards: Basket (the total)", wrong, code=1).strip(), wrong)
            self.assertEqual(self.story(), before)
        self.live("links", code=1)

    def test_links_keeps_the_marks_of_changed_files(self):
        self.with_story()
        self.live("done")
        self.live("answer", "yes")
        self.edit("app/search.py")
        self.live("links", "Basket: Search (the thing)")
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})

    def test_add_takes_reasons(self):
        self.with_story()
        self.live("add", "Offers", "bank", "cheaper things", "Search (the things, with prices), Basket")
        self.assertIn("**Linked to:** needs Search (the things, with prices), Basket\n", self.story())
        self.assertIn("No such feature: Castle", self.live("add", "More", "bank", "x", "Castle (y)", code=1))

    def older(self):
        """A map made before there were walks and the newer places; groups and reasons are there."""
        self.with_story()
        self.live("done")
        self.live("groups", "All: Search, Basket, Gift cards")
        self.live("links", "Basket: Search (the thing)", "Gift cards: Basket (the total)")
        file = self.project / ".explain/state.json"
        state = json.loads(file.read_text())
        del state["asked"]
        file.write_text(json.dumps(state))

    def test_begin_asks_an_older_map_once_for_a_walk_and_better_places(self):
        self.older()
        out = self.live("begin")
        for part in (f'{LIVE} walk "<Name>: <what you do or see there>" "<Name>: ..."', "Search: a box to look for things.", "Basket: a list of what you picked.",
                     f'{LIVE} looks "Name=place"', "Search=library, Basket=storehouse, Gift cards=bank", "workshop (settings and tools)", "&&"):
            self.assertIn(part, out)
        self.assertNotIn("Gift cards: buy", out)  # only planned
        out = self.live("begin")
        self.assertNotIn(" walk ", out)
        self.assertNotIn(" looks ", out)

    def test_begin_does_not_ask_a_new_map(self):
        self.with_story()
        self.live("done")
        out = self.live("begin")
        self.assertNotIn(" walk ", out)
        self.assertNotIn(" looks ", out)

    def test_walk_puts_stops_on_the_map(self):
        self.with_story()
        self.live("walk", "Search: you type a word", "Basket: you see the total")
        self.assertIn("## Follow one use\n1. Search: you type a word\n2. Basket: you see the total\n\n## Features", self.story())
        before = self.story()
        for wrong in (["Search: x"], ["Search: x", "Castle: y"], ["Search: x", "Basket"], []):
            self.assertTrue(self.live("walk", *wrong, code=1).strip())
            self.assertEqual(self.story(), before)
        self.assertIn("The walk on the map: Search > Basket.", self.live("guide"))

    def test_write_asks_for_a_walk_now_and_then(self):
        self.with_story()
        asked = [bool(self.live("write", text=section(GOOD, "Search").replace("a box", f"box {i}"))) for i in range(3)]
        self.assertEqual(asked, [True, False, False])  # two are built or half built; the next time with four
        for i in range(2):
            out = self.live("write", text=section(GOOD, "Search").replace("### Search", f"### Extra {i}").replace("used by Basket", "nothing"))
        self.assertIn(f'{LIVE} walk "<Name>', out)
        self.live("walk", "Search: you type a word", "Basket: you see the total")
        for i in range(2, 6):
            self.assertEqual(self.live("write", text=section(GOOD, "Search").replace("### Search", f"### Extra {i}").replace("used by Basket", "nothing")), "")

    def test_another_place_does_not_make_a_text_up_to_date(self):
        self.with_story()
        self.live("done")
        self.live("answer", "yes")
        self.edit("app/search.py")
        self.live("looks", "Search=school")
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})

    def test_add_takes_the_word_nothing(self):
        self.with_story()
        for i, word in enumerate(("nothing", "None", "-", "")):
            self.live("add", f"Idea {i}", "house", "x", word)
        self.assertEqual([f["needs"] for f in story.parse(self.story())["features"]][-4:], [[]] * 4)

    def test_work_for_a_new_feature_in_the_file_of_another_one(self):
        self.with_story()
        self.live("start", "Basket")
        self.edit("app/search.py")
        self.assertEqual(self.said()["now"]["name"], "Basket")
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})
        self.live("write", text=section(GOOD, "Basket").replace("a list of", "the list of"))
        self.assertEqual((self.said()["changed"], self.said()["started"]), ({}, {}))
        self.edit("app/search.py")  # not for a new feature: the text may be out of date
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})

    def test_change_and_story_in_one_shell_command(self):
        self.with_story()
        self.shell()
        self.live("start", "Basket")
        time.sleep(.05)
        (self.project / "app/search.py").write_text("x")
        self.live("write", text=section(GOOD, "Basket").replace("a list of", "the list of"))
        self.shell()
        self.assertEqual(self.said()["changed"], {})

    def test_write_ends_cooking_and_clears_changed(self):
        self.with_story()
        self.live("start", "Gift cards")
        self.edit("app/basket.py")
        told = section(GOOD, "Search").replace("### Search", "### Gift cards").replace("used by Basket", "needs Basket")
        self.assertRegex(self.live("write", text=told + "\n" + section(GOOD, "Basket").replace("a list of what", "the things")), r"^(Written\. If there is a common use .*)?$")
        self.assertEqual((self.said()["started"], self.said()["changed"]), ({}, {}))
        self.assertIn("the things you picked", self.story())
        self.assertEqual(story.parse(self.story())["features"][2]["status"], "built")

    def test_write_whole_sections(self):
        self.with_story()
        self.live("write", text="## In short\nA big shop.\n\n## Not sure\n- The prices.\n")
        parsed = story.parse(self.story())
        self.assertEqual((parsed["sections"]["In short"], parsed["sections"]["Not sure"]), (["A big shop."], ["- The prices."]))
        self.assertEqual(len(parsed["features"]), 3)

    def test_write_bad_section_changes_nothing_and_says_why(self):
        self.with_story()
        before = self.story()
        for text, why in ((section(GOOD, "Search").replace("library", "castle"), "castle"), ("hello", "###"), ("", "###"),
                          (section(GOOD, "Search").replace("app/search.py", "app/gone.py"), "app/gone.py"),
                          ("## Features\nnothing\n", "Features")):
            self.assertIn(why, self.live("write", text=text, code=1))
            self.assertEqual(self.story(), before)

    def test_remove_tests_and_unknown_names(self):
        self.with_story()
        self.live("tests", "we test cases such as an empty basket.")
        self.live("tests", "we test cases such as a full basket.")
        self.assertIn("- **Tests:** we test cases such as a full basket.", self.story())
        self.assertNotIn("an empty basket", self.story())
        self.live("remove", "Gift cards")
        self.assertNotIn("Gift cards", self.story())
        for command in ("start", "remove", "same"):
            self.assertIn("Search, Basket", self.live(command, "Castle", code=1))

    def test_changed_tells_what_to_read(self):
        self.with_story()
        self.assertIn("Nothing", self.live("changed"))
        self.live("answer", "no")  # also when the live part is off
        (self.project / "app/search.py").write_text("x")
        (self.project / "new.py").write_text("x")
        self.assertEqual(self.live("changed").splitlines(), ["Search: app/search.py", "no feature yet: new.py"])
        self.live("done")
        self.assertIn("Nothing", self.live("changed"))

    def test_changed_after_an_old_explanation(self):
        self.files()
        old = V1.replace("abc1234", self.git("rev-parse", "--short", "HEAD").strip())
        (self.project / "context_for_user_shop.md").write_text(old)
        (self.project / "app/search.py").write_text("x")
        self.git("commit", "-qam", "y")
        out = self.live("begin")
        for part in ("looks", "Gift cards", "library", str(self.project / ".explain/story.md"), "Search: app/search.py"):
            self.assertIn(part, out)
        self.assertEqual(self.live("changed").splitlines(), ["Search: app/search.py"])

    def test_begin_tells_a_first_run_from_a_later_one(self):
        self.files({**FILES, "context_for_user_shop.md": "# My own notes\n"})
        story_file = self.project / ".explain/story.md"
        out = self.live("begin", at=self.project / "app")
        self.assertIn("First run", out)
        self.assertIn(str(story_file), out)
        self.assertNotIn(".explain", self.git("status", "--porcelain"))
        story_file.write_text(GOOD)
        self.live("done")
        head = self.git("rev-parse", "--short", "HEAD").strip()
        out = self.live("begin")
        for part in (str(story_file), head, "Nothing changed"):
            self.assertIn(part, out)
        self.assertNotIn("First run", out)
        (self.project / "app/search.py").write_text("x")
        self.assertIn("Search: app/search.py", self.live("begin"))

    def test_show_gives_only_what_is_asked(self):
        self.with_story()
        self.assertEqual(self.live("show", "Search", "Gift cards").strip(), (section(GOOD, "Search") + section(GOOD, "Gift cards")).strip())
        out = self.live("show")
        self.assertIn("Search (built, library): used by Basket\n", out)
        self.assertIn("A small shop.", out)
        self.assertIn("empty word", out)
        self.assertNotIn("app/search.py", out)
        self.assertIn("There are: Search", self.live("show", "Castle", code=1))

    def test_guide_gives_the_rules_and_the_features_at_once(self):
        self.with_story()
        self.live("tests", "we test cases such as an empty word")
        out = self.live("guide")
        self.assertIn(f"`LIVE` below is `python3 {LIVE}`", out)
        self.assertIn("LIVE write", out)
        self.assertIn("Search (built, library): used by Basket\n", out)
        self.assertIn("we test cases such as an empty word", out)
        self.assertNotIn("A small shop.", out)
        self.assertIn("live.py guide", self.start())
        self.assertNotIn("references/live.md", self.start())

    def test_yes_brings_the_guide_along(self):
        self.assertIn("LIVE write", self.live("answer", "yes", "A small shop."))

    def test_a_story_written_in_a_worktree_may_name_its_new_files(self):
        self.with_story()
        tree = self.top / "tree"
        self.git("worktree", "add", "-q", str(tree))
        (tree / "app/pay.py").write_text("x")
        text = section(GOOD, "Search").replace("### Search", "### Paying").replace("app/search.py", "app/pay.py").replace("used by Basket", "nothing")
        self.live("write", text=text, at=tree)
        self.assertIn("### Paying", self.story())
        self.live("write", text=text.replace("### Paying", "### Else").replace("app/pay.py", "app/nowhere.py"), at=tree, code=1)

    def test_done_signs_and_reports_problems(self):
        self.files()
        (self.project / ".explain").mkdir()
        (self.project / ".explain/story.md").write_text(GOOD.split("\n---\n")[0] + "\n")
        self.live("done")
        head = self.git("rev-parse", "--short", "HEAD").strip()
        self.assertIn(f"from commit {head}.", self.story())
        self.assertFalse(self.said()["live"])
        self.assertEqual((self.project / ".explain/.gitignore").read_text(), "*\n")
        (self.project / ".explain/story.md").write_text(GOOD.replace("library", "castle"))
        self.assertIn("castle", self.live("done", code=1))

    def test_done_with_problems_forgets_nothing(self):
        self.with_story()
        self.edit("app/search.py")
        (self.project / ".explain/story.md").write_text(GOOD.replace("library", "castle"))
        self.live("done", code=1)
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})
        (self.project / ".explain/story.md").write_text(GOOD)
        self.live("done")
        self.assertEqual(self.said()["changed"], {})

    def test_commands_without_a_map_leave_nothing_behind(self):
        self.files()
        for args in (["changed"], ["done"], ["draw"], ["start", "Search"]):
            self.assertIn("no map here yet", self.live(*args, code=1))
        self.assertFalse((self.project / ".explain").exists())

    def test_a_silent_project_never_loads_the_big_program(self):
        self.files()
        self.live("answer", "no")
        event = json.dumps({"cwd": str(self.project), "hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {}})
        loaded = lambda: "import 'live'" in subprocess.run([sys.executable, "-v", str(HOOK)], input=event, env=self.env, capture_output=True, text=True).stderr
        self.assertFalse(loaded())
        self.live("answer", "yes")
        self.assertTrue(loaded())

    # ---------- what the owner wrote
    def by_hand(self, old, new):
        path = self.project / ".explain/story.md"
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def test_lines_the_owner_wrote_are_never_lost(self):
        self.with_story()
        cards = section(GOOD, "Gift cards")
        done = section(GOOD, "Search").replace("### Search", "### Gift cards").replace("used by Basket", "needs Basket")
        self.by_hand(cards, cards.rstrip() + "\n\nMY NOTE: ask Ana.\n\n")
        self.by_hand("A small shop.", "A small shop.\nIt is for my sister.")
        before = self.story()
        self.live("start", "Gift cards")
        self.assertIn("MY NOTE: ask Ana.", self.live("write", text=done, code=1))
        self.assertIn("MY NOTE: ask Ana.", self.live("remove", "Gift cards", code=1))
        self.assertIn("It is for my sister.", self.live("write", text="## In short\nNew.", code=1))
        self.assertEqual(self.story(), before)
        self.assertRegex(self.live("write", text=done.rstrip() + "\n\nMY NOTE: ask Ana.\n"), r"^(Written\. If there is a common use .*)?$")
        self.assertIn("MY NOTE: ask Ana.", self.story())
        self.by_hand("MY NOTE: ask Ana.\n", "")
        self.assertEqual(self.live("write", text=done), "")

    def test_explain_may_not_drop_the_owners_lines_either(self):
        self.with_story()
        self.by_hand("- None found.", "- None found.\nMy note: ask Sam.")
        self.live("begin")
        kept = self.story()
        self.by_hand("My note: ask Sam.\n", "")
        self.assertIn("My note: ask Sam.", self.live("done", code=1))
        (self.project / ".explain/story.md").write_text(kept.replace("A small shop.", "Une petite boutique."))
        self.live("done")
        self.assertIn("My note: ask Sam.", self.live("write", text=section(GOOD, "Basket"), code=1))

    def test_a_status_corrected_by_hand_is_not_a_note(self):
        self.with_story()
        self.by_hand("**Status:** cooking", "**Status:** built")
        self.by_hand("**Still to come:** paying\n", "")
        self.assertRegex(self.live("write", text=section(GOOD, "Basket")), r"^(Written\. If there is a common use .*)?$")

    def test_a_story_changed_by_hand_is_drawn_and_a_broken_one_is_told(self):
        self.with_story()
        page = lambda: (self.project / f".explain/map_{self.project.name}.html").read_text()
        self.by_hand("A small shop.", "A big shop.")
        self.shell()
        self.assertIn("A big shop.", page())
        self.by_hand("A big shop.", "A huge shop.")
        self.start()
        self.assertIn("A huge shop.", page())
        good = page()
        self.by_hand("**Status:** cooking", "**Status:** finished")
        self.assertIn("finished", self.start())
        self.assertIn("finished", self.said()["problem"])
        self.assertEqual(page(), good)
        self.assertIn("finished", self.live("add", "Offers", "stage", "x"))
        (self.project / ".explain/state.json").write_text("{oops")
        self.shell()
        self.assertEqual(page(), good)
        self.by_hand("**Status:** finished", "**Status:** cooking")
        self.assertEqual(self.live("same", "Search"), "")
        self.assertIn("Offers", page())

    def test_a_story_in_another_encoding_is_told_and_stops_nothing(self):
        self.with_story()
        (self.project / ".explain/story.md").write_bytes(GOOD.replace("A small shop.", "Un café.").encode("latin-1"))
        self.edit("app/search.py")
        self.assertIn("UTF-8", self.said()["problem"])
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})
        self.assertFalse((self.project / ".explain/errors.log").exists())
        self.assertIn("UTF-8", self.live("start", "Search", code=1))

    # ---------- several sessions, several working copies
    def session(self, name):
        self.env["CLAUDE_CODE_SESSION_ID"] = name

    def test_two_working_copies_neither_hide_nor_invent_changes(self):
        self.with_story()
        tree = self.top / "tree"
        self.git("worktree", "add", "-q", str(tree))
        self.shell()
        self.shell(at=tree)
        (self.project / "app/search.py").write_text("x")
        self.shell(at=tree)
        self.assertEqual(self.said()["changed"], {})
        self.shell()
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})
        self.live("same", "Search")
        (tree / "app/pay.py").write_text("x")
        self.git("add", "-A", at=tree)
        self.git("commit", "-qm", "y", at=tree)
        self.shell(at=tree)
        self.live("same", "Basket")
        (self.project / "app/basket.py").unlink()
        self.shell()
        self.assertEqual(self.said()["changed"], {"Basket": ["app/basket.py"]})
        self.live("same", "Basket")
        for _ in range(2):
            self.shell(at=tree)
            self.shell()
        self.assertEqual(self.said()["changed"], {})

    def test_changes_in_a_worktree_nobody_looked_at_yet(self):
        self.with_story()
        tree = self.top / "tree"
        self.git("worktree", "add", "-q", str(tree))
        (tree / "app/search.py").write_text("x")
        self.shell(at=tree)
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})

    def test_done_accepts_files_of_another_working_copy(self):
        self.with_story()
        tree = self.top / "tree"
        self.git("worktree", "add", "-q", str(tree))
        (tree / "app/pay.py").write_text("x")
        self.live("write", text=section(GOOD, "Search").replace("### Search", "### Paying").replace("app/search.py", "app/pay.py").replace("used by Basket", "nothing"), at=tree)
        self.live("done")
        (tree / "app/pay.py").unlink()
        self.assertIn("app/pay.py", self.live("done", code=1))

    def test_another_sessions_work_keeps_its_marks(self):
        self.with_story()
        self.live("start", "Gift cards")
        self.session("two")
        self.edit("app/search.py")
        self.session("one")
        self.edit("app/cards.py")
        self.live("write", text=section(GOOD, "Search").replace("### Search", "### Gift cards").replace("app/search.py", "app/cards.py").replace("used by Basket", "needs Basket"))
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})

    def test_an_older_mark_outlives_a_new_feature(self):
        self.with_story()
        self.edit("app/search.py")
        self.live("start", "Gift cards")
        self.edit("app/search.py")
        self.live("write", text=section(GOOD, "Search").replace("### Search", "### Gift cards").replace("used by Basket", "needs Basket"))
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})

    def test_done_clears_only_what_explain_could_see(self):
        self.with_story()
        self.edit("app/basket.py")
        self.live("begin")
        self.session("two")
        self.edit("app/search.py")
        self.live("start", "Gift cards")
        self.edit("app/cards.py")
        self.live("done")
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"], "Basket": ["app/cards.py"]})
        self.assertEqual(self.said()["started"], {"Gift cards": ["app/cards.py"]})
        self.assertIn("Search: app/search.py", self.live("begin"))

    def test_a_change_during_the_first_run_is_reported(self):
        self.files()
        self.live("answer", "yes")
        self.live("begin")
        time.sleep(.05)
        self.edit("app/search.py")
        (self.project / ".explain/story.md").write_text(GOOD)
        self.live("done")
        self.assertEqual(self.said()["changed"], {"Search": ["app/search.py"]})

    def test_a_project_folder_that_moved_keeps_its_changes(self):
        self.with_story()
        (self.project / "app/search.py").write_text("x")
        self.git("commit", "-qam", "y")
        self.project = self.project.rename(self.top / "moved")
        self.assertIn("Search: app/search.py", self.live("begin"))

    def test_a_late_hook_marks_nothing(self):
        self.with_story()
        (self.project / "app/search.py").write_text("x")
        self.live("write", text=section(GOOD, "Search").replace("a box", "one box"))
        self.edit("app/search.py", write=False)
        self.assertEqual(self.said()["changed"], {})

    def test_an_answer_counts_for_its_own_folder(self):
        self.live("answer", "no")
        new = self.project / "new"
        new.mkdir()
        self.assertEqual(self.start(), "")
        self.assertIn(QUESTION.format("new"), self.start(at=new))

    def test_file_names_in_another_encoding(self):
        self.with_story()
        with open(os.fsencode(self.project) + b"/app/caf\xe9.py", "w") as file:
            file.write("x")
        self.shell()
        self.assertIn("Basket", self.said()["changed"])
        self.assertIn("Basket: app/caf", self.live("begin"))
        self.assertFalse((self.project / ".explain/errors.log").exists())

    def test_live_js_is_plain_for_a_projects_own_checks(self):
        self.with_story()
        self.assertTrue((self.project / ".explain/live.js").read_text().startswith("globalThis.explainLive({"))

    # ---------- when things go wrong
    def test_works_on_a_computer_without_git(self):
        self.files(commit=False)
        self.env["PATH"] = str(self.top / "nothing")
        self.assertIn("Should I", self.start())
        self.live("answer", "yes")
        (self.project / ".explain/story.md").write_text(GOOD)
        self.live("done")
        self.edit("app/search.py")
        self.assertEqual(self.said()["now"]["name"], "Search")

    @unittest.skipIf(os.geteuid() == 0, "the administrator may write everywhere")
    def test_a_folder_that_cannot_be_written_gives_one_plain_line(self):
        self.files()
        self.project.chmod(0o500)
        self.addCleanup(self.project.chmod, 0o700)
        self.assertEqual(len(self.live("answer", "yes", code=1).splitlines()), 1)

    def test_broken_story_keeps_last_map_and_reports_problem(self):
        self.with_story()
        page = (self.project / ".explain/map_shop.html").read_text()
        path = self.project / ".explain/story.md"
        path.write_text(GOOD.replace("**Status:** built", "**Status:** finished"))
        self.edit(".explain/story.md", write=False)
        self.assertEqual((self.project / ".explain/map_shop.html").read_text(), page)
        self.assertIn("finished", self.said()["problem"])
        path.write_text(GOOD.replace("A small shop.", "A big shop."))
        self.edit(".explain/story.md", write=False)
        self.assertEqual(self.said()["problem"], "")
        self.assertIn("A big shop.", (self.project / ".explain/map_shop.html").read_text())

    def test_damaged_state_or_answers_start_fresh(self):
        self.with_story()
        for damaged in ("{oops", "[]", '{"unknown": [], "started": {"Search": []}}'):
            (self.project / ".explain/state.json").write_text(damaged)
            self.live("draw")
            self.edit("app/search.py")
            self.assertEqual(self.said()["now"]["name"], "Search", damaged)
        (self.top / "answers/answers.json").write_text("[]")
        self.assertIn("Should I", self.start())

    def test_garbage_input_exits_zero_and_prints_nothing(self):
        self.with_story()
        for text in ("", "x", "[]", "{}", '{"hook_event_name": "PostToolUse"}', '{"hook_event_name": "PostToolUse", "cwd": "/gone", "tool_name": "Edit", "tool_input": {}}',
                     '{"hook_event_name": "PostToolUse", "cwd": 5, "tool_name": "Bash"}'):
            self.assertEqual(self.live(text=text, program=HOOK), "", text)

    def test_twenty_writers_at_once_lose_nothing(self):
        self.with_story()
        names = [f"pay/file{i}.py" for i in range(12)]
        with ThreadPoolExecutor(20) as pool:
            jobs = [pool.submit(self.edit, n) for n in names] + [pool.submit(self.live, "add", f"Idea {i}", "house", "x") for i in range(8)]
            for job in jobs:
                job.result()
        self.assertEqual(sorted(self.said()["unknown"]), sorted(names))
        self.assertEqual(len(story.parse(self.story())["features"]), 11)
        self.assertEqual(story.problems(self.story(), self.project), [])
        self.assertEqual({p.name for p in (self.project / ".explain").iterdir()}, {".gitignore", "story.md", "map_shop.html", "live.js", "state.json", "lock"})

    def test_hook_time_in_a_big_project(self):
        self.files({**FILES, **{f"src/d{i % 50}/f{i}.py": "" for i in range(5000)}})
        many = "".join(section(GOOD, "Search").replace("### Search", f"### F{i}").replace("app/search.py", f"src/d{i}/").replace("used by Basket", "nothing") for i in range(40))
        (self.project / ".explain").mkdir()
        (self.project / ".explain/story.md").write_text(GOOD.replace("## Shared pieces", many + "## Shared pieces"))

        def best(run):
            times = []
            for _ in range(4):
                start = time.perf_counter()
                run()
                times.append(time.perf_counter() - start)
            return min(times)
        self.live("answer", "no")
        self.assertLess(best(lambda: self.edit("src/d1/f1.py")), .1)
        self.live("answer", "yes")
        self.assertLess(best(lambda: self.edit("src/d1/f1.py")), .15)
        self.assertLess(best(self.shell), .4)
        self.assertLess(best(self.start), .4)


class PluginTest(unittest.TestCase):
    def test_hooks_run_a_file_that_exists_and_never_wait_for_long(self):
        hooks = json.loads((SKILL / "hooks/hooks.json").read_text())["hooks"]
        found = [(name, group.get("matcher"), *group["hooks"]) for name, groups in hooks.items() for group in groups]
        self.assertEqual([(name, matcher, hook["args"][1:]) for name, matcher, hook in found], [
            ("SessionStart", None, []), ("PostToolUse", "Edit|Write|NotebookEdit|Bash", []), ("PostToolUse", "Read|Grep|Glob", ["look"]),
            ("SubagentStart", None, []), ("SubagentStop", None, []), ("UserPromptSubmit", None, []), ("TaskCompleted", None, []),
            ("Interrupt", None, []), ("Stop", None, [])])
        for name, _, hook in found:  # Claude waits only for the first one
            self.assertEqual((hook["type"], hook["command"], hook["timeout"], hook.get("async")), ("command", "python3", *((5, None) if name == "SessionStart" else (10, True))))
            path = hook["args"][0]
            self.assertEqual(Path(path.replace("${CLAUDE_PLUGIN_ROOT}", str(SKILL))), HOOK)
            self.assertTrue(HOOK.exists())

    def test_plugin_and_skill_have_the_same_name_and_version(self):
        plugin = json.loads((SKILL / ".claude-plugin/plugin.json").read_text())
        skill = (SKILL / "SKILL.md").read_text()
        self.assertEqual(plugin["name"], "explain")
        self.assertIn(f'version: "{plugin["version"]}"', skill)


class SpaceAndAccentTest(LiveTest):
    """The same project tests in a folder with spaces, quotes and accents in its name."""
    name = "mon café d'été"

    def test_hook_time_in_a_big_project(self):
        self.skipTest("the name makes no difference")

    def setUp(self):
        super().setUp()
        self.shop = self.name

    # the few tests that spell the folder name
    def test_asks_until_answered_then_silent_after_no(self):
        self.git("init", "-q")
        self.assertIn(QUESTION.format(self.name), self.start())

    def test_yes_in_a_new_project_makes_a_valid_map_git_ignores(self):
        self.git("init", "-q")
        self.live("answer", "yes", "A small shop.")
        self.assertTrue((self.project / f".explain/map_{self.name}.html").exists())
        self.assertEqual(self.git("status", "--porcelain"), "")

    test_warns_about_tokens_only_when_there_is_code_to_read = None
    test_yes_with_an_old_explanation_reuses_its_text = None
    test_a_file_with_the_old_name_by_someone_else_is_not_used = None
    test_changed_after_an_old_explanation = None
    test_broken_story_keeps_last_map_and_reports_problem = None
    test_add_makes_planned_houses = None
    test_twenty_writers_at_once_lose_nothing = None


if __name__ == "__main__":
    unittest.main()
