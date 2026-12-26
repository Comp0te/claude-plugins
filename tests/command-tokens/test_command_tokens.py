"""Tests for scripts/command-tokens.py."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("command_tokens", ROOT / "scripts/command-tokens.py")
ct = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ct)

STAMP = "2026-12-01T00:00:00Z"


def human(text):
    return {"type": "user", "timestamp": STAMP, "origin": {"kind": "human"}, "message": {"content": text}}


def command(name):
    return human(f"<command-name>/{name}</command-name>")


def meta(text):
    return {"type": "user", "isMeta": True, "timestamp": STAMP, "message": {"content": text}}


def reply(id, model="claude-opus-5-6", read=0, write=0, output=0, tools=()):
    return {"type": "assistant", "timestamp": STAMP, "message": {
        "id": id, "model": model,
        "content": [{"type": "tool_use", "id": t, "name": n, "input": i} for t, n, i in tools],
        "usage": {"input_tokens": 1, "cache_read_input_tokens": read, "output_tokens": output,
                  "cache_creation_input_tokens": write,
                  "cache_creation": {"ephemeral_1h_input_tokens": write}}}}


class RequestTests(unittest.TestCase):
    def test_records_of_one_request_count_once_with_the_final_output(self):
        rows = ct.requests([reply("a", output=5), reply("a", output=9), reply("b", output=1)])
        self.assertEqual([r["output"] for r in rows], [9, 1])

    def test_synthetic_replies_are_not_requests(self):
        self.assertEqual(ct.requests([reply("a", model="<synthetic>")]), [])

    def test_cost_uses_the_model_and_cache_duration(self):
        row = {"model": "claude-opus-5-6", "input": 0, "write_5m": 1e6, "write_1h": 1e6,
               "read": 1e6, "output": 1e6}
        self.assertAlmostEqual(ct.cost(row), 5 + 8 + .2 + 20)

    def test_unknown_model_has_no_cost(self):
        self.assertIsNone(ct.summarise(ct.requests([reply("a", model="other")]))["cost"])

    def test_haiku_price_depends_on_context(self):
        self.assertEqual(ct.prices("claude-haiku-5-5", 100_000)[0], .1)
        self.assertEqual(ct.prices("claude-haiku-5-5", 100_001)[0], .5)


class RunBoundaryTests(unittest.TestCase):
    def runs(self, records):
        return [(c, [r["message"]["id"] for r in run if r["type"] == "assistant"])
                for c, _, run in ct.split_runs(records, "review-flow", {"pr-review"})]

    def test_run_ends_at_the_next_human_message(self):
        self.assertEqual(self.runs([command("review-flow:pr-review"), meta("body"), reply("a"),
                                    human("thanks"), reply("b")]), [("pr-review", ["a"])])

    def test_an_agent_report_does_not_end_the_run(self):
        report = {**meta("report"), "origin": {"kind": "peer"}}
        self.assertEqual(self.runs([command("pr-review"), reply("a"), report, reply("b")]),
                         [("pr-review", ["a", "b"])])

    def test_a_skill_call_starts_a_run(self):
        call = reply("a", tools=[("t", "Skill", {"skill": "review-flow:pr-review"})])
        self.assertEqual(self.runs([human("review it"), call, reply("b")]), [("pr-review", ["b"])])

    def test_another_plugins_command_is_ignored(self):
        self.assertEqual(self.runs([command("other:pr-review"), reply("a")]), [])


class CollectTests(unittest.TestCase):
    def test_joins_dispatches_and_keeps_the_fullest_copy_of_a_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            agents = project / "s1" / "subagents"
            agents.mkdir(parents=True)
            call = ("t1", "Agent", {"prompt": "brief"})
            records = [command("review-flow:pr-review"), meta("x" * 40),
                       reply("a", write=100, tools=[call]), reply("b", read=100)]
            for name, part in (("s1", records), ("s2", records[:3])):
                (project / f"{name}.jsonl").write_text("\n".join(map(json.dumps, part)))
            (agents / "agent-1.meta.json").write_text(
                json.dumps({"agentType": "review-flow:fix-verifier", "toolUseId": "t1"}))
            (agents / "agent-1.jsonl").write_text(json.dumps(reply("c", write=50, output=7)))

            runs = ct.collect(Path(tmp), "review-flow", {"pr-review"})
            self.assertEqual(ct.collect(Path(tmp), "review-flow", {"pr-review"}, "2026-12-02"), [])

        self.assertEqual(len(runs), 1)
        self.assertEqual((runs[0]["requests"], runs[0]["prompt_chars"]), (2, 40))
        d, = runs[0]["dispatches"]
        self.assertEqual((d["agent"], d["brief_chars"], d["output"]), ("fix-verifier", 5, 7))
        self.assertIn("| fix-verifier | opus-5-6 | 1 |", ct.render(runs))


if __name__ == "__main__":
    unittest.main()
