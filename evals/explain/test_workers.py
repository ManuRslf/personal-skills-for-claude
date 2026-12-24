"""Tests for the workers on the map: one for each agent that works for Claude. Run: python3 -m unittest discover -s evals/explain"""
import json
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import test_live as base


class WorkersTest(unittest.TestCase):
    name = "my shop"
    setUp, git, files, live, hook = (getattr(base.LiveTest, name) for name in ("setUp", "git", "files", "live", "hook"))
    edit, said, with_story = (getattr(base.LiveTest, name) for name in ("edit", "said", "with_story"))

    def agent(self, who, event="PostToolUse", at=None, kind="Explore", **more):
        """Something the agent `who` did. It must stay silent: whatever a hook prints can cost tokens."""
        self.assertEqual(self.hook(at, hook_event_name=event, agent_id=who, agent_type=kind, **more), "")
        self.assertFalse((self.project / ".explain/errors.log").exists())

    def reads(self, who, path, tool="Read", at=None):
        self.agent(who, at=at, tool_name=tool, tool_input={"file_path" if tool == "Read" else "path": str((at or self.project) / path)})

    def runs(self, who, command):
        self.agent(who, tool_name="Bash", tool_input={"command": command})

    def workers(self):
        return {w["id"]: w for w in self.said()["workers"]}

    def where(self, who):
        return self.workers()[who]["name"]

    def test_a_worker_comes_looks_around_and_goes_home(self):
        self.with_story()
        self.assertEqual(self.said()["workers"], [])
        self.agent("a1", "SubagentStart")
        self.assertEqual((self.where("a1"), self.workers()["a1"]["kind"]), ("", "Explore"))
        self.reads("a1", "app/search.py")
        self.assertEqual({k: self.workers()["a1"][k] for k in ("name", "file", "does", "lab")}, {"name": "Search", "file": "app/search.py", "does": "look", "lab": False})
        self.reads("a1", "app/basket.py")
        self.assertEqual(self.where("a1"), "Basket")
        self.agent("a1", "SubagentStop")
        self.assertEqual(self.said()["workers"], [])

    def test_reading_moves_nobody_else_and_marks_nothing(self):
        self.with_story()
        self.reads("a1", "app/search.py")
        self.assertEqual((self.said()["now"], self.said()["changed"]), (None, {}))

    def test_a_late_message_does_not_bring_a_worker_back(self):
        self.with_story()
        self.agent("a1", "SubagentStart")
        self.agent("a1", "SubagentStop")
        self.reads("a1", "app/search.py")
        self.assertEqual(self.said()["workers"], [])
        self.agent("a1", "SubagentStart")  # Claude sends it out again
        self.reads("a1", "app/search.py")
        self.assertEqual(self.where("a1"), "Search")

    def test_a_worker_nobody_announced_is_shown_too(self):
        self.with_story()
        self.reads("a7", "app/search.py")
        self.assertEqual(self.where("a7"), "Search")

    def test_a_worker_that_changes_a_file_builds_and_claude_stays_where_it_is(self):
        self.with_story()
        self.edit("app/search.py")
        path = self.project / "app/basket.py"
        path.write_text("new")
        self.agent("a1", tool_name="Edit", tool_input={"file_path": str(path)})
        self.assertEqual((self.where("a1"), self.workers()["a1"]["does"]), ("Basket", "build"))
        self.assertEqual(self.said()["now"]["name"], "Search")
        self.assertIn("Basket", self.said()["changed"])  # the story still hears of it
        self.reads("a1", "app/basket.py")
        self.assertEqual(self.workers()["a1"]["does"], "look")

    def test_a_change_after_goodbye_still_counts_for_the_story(self):
        self.with_story()
        self.agent("a1", "SubagentStop")
        path = self.project / "app/basket.py"
        path.write_text("new")
        self.agent("a1", tool_name="Edit", tool_input={"file_path": str(path)})
        self.assertIn("Basket", self.said()["changed"])
        self.assertEqual((self.said()["workers"], self.said()["now"]), ([], None))

    def test_commands_and_folders(self):
        self.with_story()
        for command in ("cat app/basket.py | head", f"grep -n x '{self.project}/app/basket.py'", "sed -n 1,9p ./app/basket.py; echo 'it", "rg total app/basket.py && ls"):
            self.reads("a1", "app/search.py")
            self.runs("a1", command)
            self.assertEqual(self.where("a1"), "Basket", command)
        self.runs("a1", "ls && git log")  # says nothing about a place: it stays
        self.assertEqual(self.where("a1"), "Basket")
        self.reads("a1", "app/search.py", "Grep")
        self.assertEqual(self.where("a1"), "Search")
        self.reads("a1", "app", "Glob")  # more than one feature lives there
        self.assertEqual(self.where("a1"), "Search")

    def test_a_command_that_changes_a_file_is_building(self):
        self.with_story()
        self.runs("a1", "ls")
        (self.project / "app/basket.py").write_text("new")
        self.runs("a1", "sed -i s/a/b/ app/basket.py")
        self.assertEqual((self.where("a1"), self.workers()["a1"]["does"]), ("Basket", "build"))
        self.assertIsNone(self.said()["now"])

    def test_tests_are_read_in_the_laboratory(self):
        self.with_story()
        self.reads("a1", "tests/test_search.py")
        self.assertEqual((self.where("a1"), self.workers()["a1"]["lab"]), ("Tests", True))

    def test_never_names_a_file_with_keys_or_one_outside(self):
        self.with_story()
        self.agent("a1", "SubagentStart")
        for path in (".env", "../secret.py", ".explain/story.md", "README.md"):
            self.reads("a1", path)
            self.assertEqual((self.where("a1"), self.workers()["a1"]["file"]), ("", ""), path)
        self.runs("a1", "cat .env")
        self.assertEqual(self.workers()["a1"]["file"], "")

    def test_a_worker_in_another_working_copy(self):
        self.with_story()
        copy = self.top / "copy"
        self.git("worktree", "add", "-q", str(copy))
        self.reads("a1", "app/search.py", at=copy)
        self.assertEqual(self.where("a1"), "Search")

    def test_says_what_the_agent_was_asked(self):
        self.with_story()
        log = self.top / "logs/one.jsonl"
        (log.parent / "one/subagents").mkdir(parents=True)
        (log.parent / "one/subagents/agent-a1.meta.json").write_text(json.dumps({"agentType": "Explore", "description": "Find where prices come from " + "x" * 200}))
        self.agent("a1", "SubagentStart", transcript_path=str(log))
        self.assertTrue(self.workers()["a1"]["job"].startswith("Find where prices come from"))
        self.assertLess(len(self.workers()["a1"]["job"]), 90)
        self.agent("a2", "SubagentStart", transcript_path=str(log))
        self.assertEqual(self.workers()["a2"]["job"], "")

    def test_only_on_a_live_map(self):
        self.with_story()
        self.live("answer", "no")
        before = (self.project / ".explain/state.json").read_text()
        self.agent("a1", "SubagentStart")
        self.reads("a1", "app/search.py")
        self.assertEqual((self.said()["workers"], (self.project / ".explain/state.json").read_text()), ([], before))

    def test_forgets_workers_that_never_said_goodbye(self):
        self.with_story()
        self.reads("a1", "app/search.py")
        path = self.project / ".explain/state.json"
        state = json.loads(path.read_text())
        state["workers"]["a1"]["at"] -= 7200
        path.write_text(json.dumps(state))
        self.reads("a2", "app/search.py")
        self.assertEqual(list(self.workers()), ["a2"])

    def test_many_at_once(self):
        self.with_story()
        with ThreadPoolExecutor(12) as pool:
            list(pool.map(lambda n: self.reads(f"a{n}", ("app/search.py", "app/basket.py")[n % 2]), range(12)))
        self.assertEqual(len(self.workers()), 12)
        self.assertEqual({self.where(f"a{n}") for n in range(0, 12, 2)}, {"Search"})

    def test_what_claude_itself_reads_costs_no_time(self):
        """Claude reads a lot, so the program must stop at once if it wasn't an agent."""
        self.with_story()
        event = json.dumps({"hook_event_name": "PostToolUse", "cwd": str(self.project), "tool_name": "Read", "tool_input": {"file_path": str(self.project / "app/search.py")}})
        before, times = (self.project / ".explain/state.json").read_text(), []
        for _ in range(4):
            start = time.perf_counter()
            self.assertEqual(self.live("look", text=event, program=base.HOOK), "")
            times.append(time.perf_counter() - start)
        self.assertEqual((self.project / ".explain/state.json").read_text(), before)
        self.assertLess(min(times), .06)

    def test_garbage_from_an_agent(self):
        self.with_story()
        for text in ('{"hook_event_name": "SubagentStart"}', '{"hook_event_name": "SubagentStop", "cwd": "/gone", "agent_id": 5}',
                     json.dumps({"hook_event_name": "PostToolUse", "cwd": str(self.project), "agent_id": "a", "tool_name": "Grep", "tool_input": {"pattern": "x"}}),
                     json.dumps({"hook_event_name": "PostToolUse", "cwd": str(self.project), "agent_id": "a", "tool_name": "Bash", "tool_input": {}})):
            self.assertEqual(self.live(text=text, program=base.HOOK), "", text)


if __name__ == "__main__":
    unittest.main()
