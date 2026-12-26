"""Tests for Claude at rest and for tasks that are done. Run: python3 -m unittest discover -s evals/explain"""
import json
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

import test_live as base

BUILT = """### Basket
**Status:** {}
**Looks like:** market
**What you see:** you collect what you want to buy.
**Where it lives:**
- `app/basket.py`: keeps the basket
**What happens:**
1. You press a button (`app/basket.py`)
**Choices made in the code:**
- None found.
**Linked to:** needs Search
"""


class RestTest(unittest.TestCase):
    setUp, git, files, live, hook = (getattr(base.LiveTest, name) for name in ("setUp", "git", "files", "live", "hook"))
    edit, shell, said, with_story, name = (getattr(base.LiveTest, name) for name in ("edit", "shell", "said", "with_story", "name"))

    def tell(self, event, **more):
        """An event of a session. It must stay silent: whatever a hook prints can cost tokens."""
        self.assertEqual(self.hook(hook_event_name=event, **{"session_id": "s1", **more}), "")
        self.assertFalse((self.project / ".explain/errors.log").exists())

    def awake(self):
        return time.time() - self.said()["awake"] < 60

    def done(self):
        return [task["name"] for task in self.said()["done"]]

    def agent_with_job(self, who, job):
        log = self.project.parent / "log.jsonl"
        notes = log.with_suffix("") / "subagents"
        notes.mkdir(parents=True, exist_ok=True)
        log.touch()
        (notes / f"agent-{who}.meta.json").write_text(json.dumps({"description": job}))
        return {"agent_id": who, "agent_type": "Explore", "transcript_path": str(log)}

    # ---------- at rest
    def test_rests_until_the_user_asks_something_and_after_the_answer(self):
        self.with_story()
        self.assertEqual(self.said()["awake"], 0)
        self.tell("UserPromptSubmit", prompt="add a basket, my password is hunter2")
        self.assertTrue(self.awake())
        self.assertNotIn("hunter2", "".join(f.read_text() for f in (self.project / ".explain").iterdir() if f.is_file()))
        self.tell("Stop")
        self.assertEqual(self.said()["awake"], 0)

    def test_work_wakes_and_esc_ends_it(self):
        self.with_story()
        self.edit("app/search.py")
        self.assertTrue(self.awake())
        self.tell("Interrupt", source="user", reason="stop", session_id="")
        self.assertEqual(self.said()["awake"], 0)
        self.shell()
        self.assertTrue(self.awake())

    def test_another_session_goes_on_working(self):
        self.with_story()
        self.tell("UserPromptSubmit")
        self.tell("UserPromptSubmit", session_id="s2")
        self.tell("Stop")
        self.assertTrue(self.awake())
        self.tell("Stop", session_id="s2")
        self.assertEqual(self.said()["awake"], 0)

    def test_messages_in_the_wrong_order(self):
        """The last change can be noted after the end of the answer, and the end of the answer after the next question."""
        self.with_story()
        sys.path.insert(0, str(base.LIVE.parent))
        import live
        for order in ([(1, True), (3, False), (2, True)], [(1, True), (4, True), (3, False)]):
            sessions = {}
            for at, up in order:
                live.note_awake(sessions, "s1", 1000 + at, up)
            self.assertEqual(live.awake_since(sessions), 1004 if (4, True) in order else 0)

    def test_agents_do_not_wake_claude(self):
        self.with_story()
        self.tell("SubagentStart", agent_id="a1", agent_type="Explore")
        self.tell("PostToolUse", agent_id="a1", agent_type="Explore", tool_name="Read", tool_input={"file_path": str(self.project / "app/search.py")})
        self.assertEqual(self.said()["awake"], 0)

    # ---------- done
    def test_a_finished_feature_is_done_once(self):
        self.with_story()
        self.assertEqual(self.said()["done"], [])
        self.live("start", "Basket")
        self.live("write", text=BUILT.format("cooking").replace("**Linked", "**Still to come:**\n- The sum\n**Linked"))
        self.assertEqual(self.done(), [])
        self.live("start", "Basket")
        self.live("write", text=BUILT.format("built"))
        self.assertEqual(self.done(), ["Basket"])
        self.live("write", text=BUILT.format("built"))
        self.assertEqual(self.done(), ["Basket"])

    def test_changed_but_the_text_is_still_true(self):
        self.with_story()
        self.live("same", "Search")
        self.assertEqual(self.done(), [])
        self.live("start", "Search")
        self.live("same", "Search")
        self.assertEqual(self.done(), ["Search"])

    def test_a_task_of_the_list_of_claude(self):
        self.with_story()
        self.tell("TaskCompleted", task_id="1", task_subject="Add up\nthe  amounts", task_description="a secret plan")
        self.tell("TaskCompleted", task_id="2", task_subject="add up the amounts")  # the same again
        self.tell("TaskCompleted", task_id="3", task_subject="x" * 200)
        self.tell("TaskCompleted", task_id="4")
        self.assertEqual((self.done()[0], len(self.done()), len(self.done()[1])), ("Add up the amounts", 2, 81))
        self.assertNotIn("secret plan", (self.project / ".explain/state.json").read_text())

    def test_the_job_of_an_agent(self):
        self.with_story()
        job = self.agent_with_job("a1", "Find the slow part")
        self.tell("SubagentStart", **job)
        self.assertEqual(self.done(), [])
        self.tell("SubagentStop", **job)
        self.tell("SubagentStop", **job)
        self.tell("SubagentStop", **self.agent_with_job("a2", "Never seen before"))  # such as the own helpers of Claude Code
        self.assertEqual(self.done(), ["Find the slow part"])

    def test_every_task_has_its_own_rising_number_and_old_ones_go(self):
        self.with_story()
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda k: self.tell("TaskCompleted", task_subject=f"Task {k}"), range(36)))
        numbers = [task["n"] for task in self.said()["done"]]
        self.assertEqual((len(numbers), numbers), (30, sorted(set(numbers))))

    def test_a_map_that_is_not_live_tells_nothing(self):
        self.with_story()
        self.tell("UserPromptSubmit")
        self.tell("TaskCompleted", task_subject="Add up")
        self.live("answer", "no")
        self.assertEqual((self.said()["awake"], self.said()["done"]), (0, []))
        before = (self.project / ".explain/state.json").read_text()
        for event in ("UserPromptSubmit", "TaskCompleted", "Interrupt", "Stop"):
            self.tell(event, task_subject="Something else")
        self.assertEqual((self.project / ".explain/state.json").read_text(), before)

    def test_no_map_and_broken_events(self):
        for event in ("UserPromptSubmit", "TaskCompleted", "Interrupt"):
            self.assertEqual(self.hook(hook_event_name=event), "")
        self.assertFalse((self.project / ".explain").exists())
        self.with_story()
        for text in ('{"hook_event_name": "TaskCompleted"}', '{"hook_event_name": "UserPromptSubmit", "cwd": 5}', '{"hook_event_name": "Interrupt", "cwd": "/gone"}'):
            self.assertEqual(self.live(text=text, program=base.HOOK), "")


if __name__ == "__main__":
    unittest.main()
