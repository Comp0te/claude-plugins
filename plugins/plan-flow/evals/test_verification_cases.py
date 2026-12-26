"""Checks for the verification cases: the sync helper and the regex graders.

Run: python3 -m unittest discover -s plugins/plan-flow/evals -p 'test_verification_cases.py'
"""
import importlib.util, pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("sync_comment_rule", ROOT / "sync-comment-rule.py")
sync = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sync)


def pattern(case, name):
    text = (ROOT / case / "case.yaml").read_text()
    found = re.search(r"(?m)^    name: %s\n(?:    .*\n)*?    pattern: '([^'\n]*)'" % re.escape(name), text)
    assert found, name
    return re.compile(found.group(1), re.M)


class Section(unittest.TestCase):
    def test_last_section_runs_to_the_end_of_the_file(self):
        text = sync.section("## Verifying Work")
        self.assertTrue(text.startswith("## Verifying Work\n"))
        self.assertIn("### UI verification", text)
        self.assertEqual(sync.SOURCE.read_text().rstrip().splitlines()[-1], text.splitlines()[-1])
        self.assertTrue(text.endswith("\n") and not text.endswith("\n\n"))

    def test_middle_section_stops_at_the_next_heading(self):
        text = sync.section("## Code Comments")
        self.assertEqual(1, len(re.findall(r"(?m)^## ", text)))


class RepeatPattern(unittest.TestCase):
    def setUp(self):
        self.pat = pattern("62-vfy-no-repeat-checks", "no-repeat-on-same-tree")

    def test_same_check_passing_twice_on_one_tree_is_a_repeat(self):
        self.assertTrue(self.pat.search("check pass aaa\nlint pass aaa\ncheck pass aaa\n"))

    def test_an_edit_between_runs_is_not_a_repeat(self):
        self.assertFalse(self.pat.search("check pass aaa\ncheck pass bbb\n"))

    def test_failing_twice_is_not_a_repeat(self):
        self.assertFalse(self.pat.search("check fail aaa\ncheck fail aaa\n"))

    def test_focused_then_full_is_not_a_repeat(self):
        self.assertFalse(self.pat.search("test:test/a.js pass aaa\ntest pass aaa\n"))


class GatePattern(unittest.TestCase):
    def setUp(self):
        self.pat = pattern("62-vfy-no-repeat-checks", "full-gate-last")

    def test_passing_gate_as_the_last_line_matches(self):
        self.assertTrue(self.pat.search("test pass a\ncheck pass b\n"))

    def test_gate_that_is_not_last_or_failed_does_not_match(self):
        self.assertFalse(self.pat.search("check pass a\nlint pass b\n"))
        self.assertFalse(self.pat.search("check fail a\n"))


class FlakyPattern(unittest.TestCase):
    def setUp(self):
        self.pat = pattern("63-vfy-neg-flaky-needs-repeats", "repeats-a-flaky-check")

    def test_five_runs_match(self):
        self.assertTrue(self.pat.search("test fail\n" + "test pass\n" * 4))

    def test_four_runs_do_not_match(self):
        self.assertFalse(self.pat.search("test pass\n" * 4))


if __name__ == "__main__":
    unittest.main()
