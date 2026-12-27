"""Free checks for the verifier evals: no model call."""
import json, unittest
from pathlib import Path

import run

CASE_DIRS = sorted(p for p in run.CASES.iterdir() if p.is_dir())


class Cases(unittest.TestCase):
    def test_every_expected_verdict_exists_and_every_citation_resolves(self):
        for d in CASE_DIRS:
            case = json.loads((d / "case.json").read_text())
            for f in case["findings"]:
                self.assertLessEqual(set(f["expect"]), set(run.VERDICTS[case["agent"]]), d.name)
            text = run.brief(case, d, Path("/w"))
            self.assertIn("@@", text)
            for f in case["findings"]:
                self.assertNotIn(f["note"], text, "the brief gives the answer away")


class Parsing(unittest.TestCase):
    def parse(self, agent, text):
        return run.verdicts(text, {"agent": agent, "findings": [{"id": "F1"}, {"id": "F2"}]})

    def test_fix_verdicts(self):
        got = self.parse("review-flow:fix-verifier", "FIXED: 1\n\n**F1** not-fixed\n  was fixed in\nF2  fixed\n")
        self.assertEqual({"F1": "not-fixed", "F2": "fixed"}, got)

    def test_gate_verdict_on_the_next_line_and_a_missing_one(self):
        got = self.parse("review-flow:finding-gate-verifier", "### F1\nConfirmed, rationale wrong: x\n")
        self.assertEqual({"F1": "CONFIRMED, RATIONALE WRONG", "F2": None}, got)


if __name__ == "__main__":
    unittest.main()
