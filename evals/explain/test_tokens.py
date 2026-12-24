"""Tests for the count of tokens and francs on a live map. Run: python3 -m unittest discover -s evals/explain"""
import json
import re
import time
import unittest

import test_live as base
import tokens

OPUS = {"input_tokens": 16, "output_tokens": 8151, "cache_read_input_tokens": 312537, "cache_creation_input_tokens": 33362,
        "cache_creation": {"ephemeral_1h_input_tokens": 33362, "ephemeral_5m_input_tokens": 0}, "speed": "standard", "inference_geo": "global"}
SMALL = {"input_tokens": 100, "output_tokens": 10}


def answer(number, usage=SMALL, model="claude-opus-5-6", cwd="/x", at="2026-12-24T10:00:00Z"):
    return json.dumps({"type": "assistant", "cwd": cwd, "timestamp": at, "message": {"id": f"msg_{number}", "model": model, "content": [{"type": "text", "text": "private words"}], "usage": usage}}) + "\n"


class PriceTest(unittest.TestCase):
    def dollars(self, usage, model="claude-opus-5-6"):
        return tokens.price(model, usage)[1]

    def test_the_same_price_as_claude_code_reports(self):
        """A real session: Claude Code itself said 0.49248739999999996 dollars for these numbers."""
        count, dollars, saved = tokens.price("claude-opus-5-6", OPUS)
        self.assertEqual(count, 16 + 8151 + 312537 + 33362)
        self.assertAlmostEqual(dollars, .4924874, 9)
        self.assertAlmostEqual(saved, (312537 * (4 - .2) - 33362 * (8 - 4)) / 1e6, 9)

    def test_other_models_and_ways(self):
        million = {"input_tokens": 0, "output_tokens": 1_000_000}
        for model, price in (("claude-sonnet-5-6", 10), ("claude-opus-4-5-20251101", 25), ("claude-haiku-5-5", .5), ("claude-opus-4-1-20250805", 75), ("claude-fable-5", 50), ("claude-fable-5-2", 40), ("claude-opus-5-6[1m]", 20)):
            self.assertAlmostEqual(self.dollars(million, model), price, 6, model)
        self.assertAlmostEqual(self.dollars({**million, "speed": "fast"}), 40, 6)
        self.assertAlmostEqual(self.dollars({**million, "inference_geo": "us"}), 22, 6)
        self.assertAlmostEqual(self.dollars({**million, "cache_read_input_tokens": 100_001}, "claude-haiku-5-5"), 2.5 + .1 * .05, 5)
        self.assertAlmostEqual(self.dollars({"cache_creation_input_tokens": 1_000_000}), 5, 6)  # older logs don't say how long
        self.assertAlmostEqual(self.dollars({"server_tool_use": {"web_search_requests": 3}}), .03, 6)

    def test_a_model_that_came_later(self):
        self.assertAlmostEqual(self.dollars({"output_tokens": 1_000_000}, "claude-opus-7"), 20, 6)  # like the newest one of its family
        self.assertIsNone(tokens.price("something-else", {"output_tokens": 5})[1])

    def test_the_price_list_says_where_it_comes_from(self):
        self.assertRegex(tokens.PRICES["checked"], r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(tokens.PRICES["currency"], "CHF")
        self.assertTrue(.3 < tokens.PRICES["per_dollar"] < 3)


class CountTest(unittest.TestCase):
    name = "shop"
    setUp, git, files, live, hook = (getattr(base.LiveTest, name) for name in ("setUp", "git", "files", "live", "hook"))
    edit, said, with_story, start = (getattr(base.LiveTest, name) for name in ("edit", "said", "with_story", "start"))

    def log(self, session, *lines, at=None, more=""):
        """Write to a log as Claude Code does: one folder for each project folder, named after its path."""
        path = self.top / "claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(at or self.project)) / f"{session}{more}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as file:
            file.write("".join(lines))
        return path

    def line(self, number, usage=SMALL, at=None, **more):
        return answer(number, usage, cwd=str(at or self.project), **more)

    def stop(self, log, at=None, event="Stop"):
        self.assertEqual(self.hook(at, hook_event_name=event, transcript_path=str(log)), "")
        self.assertFalse((self.project / ".explain/errors.log").exists())
        return self.said()["tokens"]

    def test_this_session_and_the_whole_project(self):
        self.with_story()
        self.log("old", self.line(1), self.line(2))
        now = self.log("new", self.line(3))
        said = self.stop(now)
        self.assertEqual((said["now"][0], said["all"][0]), (110, 330))
        self.assertAlmostEqual(said["now"][1], (100 * 4 + 10 * 20) / 1e6 * tokens.PRICES["per_dollar"], 6)
        self.assertEqual((said["currency"], said["counting"], said["since"]), ("CHF", False, "2026-12-24"))
        self.log("new", self.line(4))
        self.assertEqual([self.stop(now)[k][0] for k in ("now", "all")], [220, 440])

    def test_one_answer_on_many_lines_counts_once(self):
        self.with_story()
        log = self.log("new", self.line(1, {"input_tokens": 100, "output_tokens": 1}), '{"type": "user", "message": "usage"}\n', self.line(1), self.line(1))
        self.assertEqual(self.stop(log)["now"][0], 110)
        self.log("new", self.line(1))  # and also when the rest comes later
        self.assertEqual(self.stop(log)["now"][0], 110)

    def test_a_copied_conversation_counts_once(self):
        self.with_story()
        self.stop(self.log("one", self.line(1), self.line(2)))
        said = self.stop(self.log("two", self.line(1), self.line(2), self.line(3)))
        self.assertEqual((said["now"][0], said["all"][0]), (110, 330))

    def test_agents_belong_to_their_session(self):
        self.with_story()
        log = self.log("new", self.line(1))
        self.log("new", self.line(2), more="/subagents/agent-a1")
        self.log("new", self.line(3), more="/subagents/workflows/w/agent-a2")
        self.assertEqual(self.stop(log)["now"][0], 330)

    def test_a_line_that_is_still_being_written(self):
        self.with_story()
        whole = self.line(2)
        log = self.log("new", self.line(1), whole[:40])
        self.assertEqual(self.stop(log)["now"][0], 110)
        self.log("new", whole[40:])
        self.assertEqual(self.stop(log)["now"][0], 220)

    def test_working_copies_and_subfolders_count_a_neighbour_does_not(self):
        self.with_story()
        log = self.log("new", self.line(1))
        self.log("sub", self.line(2, at=None), at=self.project / "app")
        neighbour = self.project.with_name("shop-2")  # its folder of logs begins with the same letters
        self.log("other", answer(3, cwd=str(neighbour)), at=neighbour)
        copy = self.top / "elsewhere"
        self.git("worktree", "add", "-q", str(copy))
        self.assertEqual(self.stop(log)["all"][0], 220)
        self.assertEqual(self.stop(self.log("copy", answer(4, cwd=str(copy)), at=copy), at=copy)["all"][0], 330)
        self.assertEqual(self.stop(log)["all"][0], 330)  # and it is not forgotten

    def test_logs_that_claude_code_cleaned_up_stay_in_the_sum(self):
        self.with_story()
        old = self.log("old", self.line(1))
        now = self.log("new", self.line(2))
        self.stop(now)
        old.unlink()
        self.assertEqual(self.stop(now)["all"][0], 220)

    def test_while_claude_works_it_counts_now_and_then(self):
        self.with_story()
        log = self.log("new", self.line(1))
        event = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "x"}, "transcript_path": str(log)}
        self.assertEqual(self.hook(**event), "")
        self.assertEqual(self.said()["tokens"]["now"][0], 110)
        self.log("new", self.line(2))
        self.hook(**event)
        self.assertEqual(self.said()["tokens"]["now"][0], 110)  # too soon to count again
        self.assertEqual(self.stop(log)["now"][0], 220)  # but always when Claude is done

    def test_a_new_session_begins_at_zero(self):
        self.with_story()
        self.stop(self.log("one", self.line(1)))
        self.start("resume")
        self.assertEqual(self.said()["tokens"]["now"][0], 110)
        self.start("startup")
        self.assertEqual((self.said()["tokens"]["now"][0], self.said()["tokens"]["all"][0]), (0, 110))

    def test_only_on_a_live_map_and_only_numbers(self):
        self.with_story()
        log = self.log("new", self.line(1))
        self.stop(log)
        for path in (self.project / ".explain").iterdir():
            self.assertNotIn("private words", path.read_text(), path.name)
        self.live("answer", "no")
        self.hook(hook_event_name="Stop", transcript_path=str(log))
        self.assertIsNone(self.said()["tokens"])

    def test_an_unknown_model_counts_tokens_and_says_that_the_price_is_too_low(self):
        self.with_story()
        said = self.stop(self.log("new", self.line(1), self.line(2, model="mystery"), self.line(3, model="<synthetic>", usage={"input_tokens": 0, "output_tokens": 0})))
        self.assertEqual((said["now"][0], said["more"]), (220, True))

    def test_no_log_no_numbers(self):
        self.with_story()
        for path in ("", str(self.top / "gone/x.jsonl"), 5):
            self.assertEqual(self.hook(hook_event_name="Stop", transcript_path=path), "")
            self.assertIsNone(self.said()["tokens"])

    def test_a_damaged_count_starts_again(self):
        self.with_story()
        log = self.log("new", self.line(1), "{oops usage assistant\n", self.line(2))
        self.stop(log)
        for damaged in ("{oops", "[]", '{"format": 1}'):
            (self.project / ".explain/tokens.json").write_text(damaged)
            self.assertEqual(self.stop(log)["all"][0], 220, damaged)

    def test_a_long_history_is_counted_in_parts(self):
        """The hook has little time; what it didn't manage comes with the next one."""
        self.with_story()
        folder = self.project / ".explain"
        self.log("old", *(self.line(i) for i in range(2000)))
        log = self.log("new", self.line("n"))
        said = tokens.count(folder, self.project, log, seconds=0)
        self.assertTrue(said["counting"])
        for _ in range(3000):
            if not said["counting"]:
                break
            said = tokens.count(folder, self.project, log, seconds=.002)
        self.assertEqual((said["now"][0], said["all"][0], said["counting"]), (110, 2001 * 110, False))

    def test_a_big_log_is_read_fast(self):
        self.with_story()
        filler = json.dumps({"type": "user", "message": "x" * 20000}) + "\n"
        log = self.log("new", *(line for i in range(2500) for line in (filler, self.line(i))))  # 50 MB
        start = time.perf_counter()
        self.assertFalse(tokens.count(self.project / ".explain", self.project, log)["counting"])
        self.assertLess(time.perf_counter() - start, 2)
        start = time.perf_counter()
        tokens.count(self.project / ".explain", self.project, log)
        self.assertLess(time.perf_counter() - start, .1)


if __name__ == "__main__":
    unittest.main()
