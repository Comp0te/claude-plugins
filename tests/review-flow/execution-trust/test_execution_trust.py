"""Tests for plugins/review-flow/scripts/execution-trust.py."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "plugins/review-flow/scripts/execution-trust.py"


def verdict(stdin, viewer="me"):
    if not isinstance(stdin, str):
        stdin = json.dumps(stdin)
    run = subprocess.run([sys.executable, str(SCRIPT), "--viewer", viewer],
                         input=stdin, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    return run.stdout.split()[0]


def pr(cross, owner="stranger"):
    return {"isCrossRepository": cross,
            "headRepositoryOwner": {"login": owner} if owner else None}


class ExecutionTrust(unittest.TestCase):
    def test_same_repo(self):
        self.assertEqual(verdict(pr(False)), "trusted")

    def test_same_repo_without_viewer(self):
        self.assertEqual(verdict(pr(False), viewer=""), "trusted")

    def test_foreign_fork(self):
        self.assertEqual(verdict(pr(True)), "untrusted")

    def test_own_fork_ignores_case(self):
        self.assertEqual(verdict(pr(True, "Me")), "trusted")

    def test_own_pr_from_foreign_fork(self):
        data = {**pr(True, "some-org"), "author": {"login": "me"}}
        self.assertEqual(verdict(data), "untrusted")

    def test_fork_without_owner(self):
        self.assertEqual(verdict(pr(True, None)), "unknown")
        self.assertEqual(verdict({"isCrossRepository": True}), "unknown")

    def test_fork_without_viewer(self):
        self.assertEqual(verdict(pr(True), viewer=""), "unknown")

    def test_empty_input(self):
        self.assertEqual(verdict(""), "unknown")

    def test_not_json(self):
        self.assertEqual(verdict("HTTP 401"), "unknown")

    def test_field_missing_or_not_boolean(self):
        self.assertEqual(verdict({"headRepositoryOwner": {"login": "me"}}), "unknown")
        self.assertEqual(verdict(pr("false")), "unknown")


if __name__ == "__main__":
    unittest.main()
