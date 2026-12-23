"""Checks for the level 8 harness. See workbook/HARNESS_SPEC.md.

Run the checks for one tier:
  python -m unittest discover -s harness/checks -p "check_*.py" -t . -k Bronze

Each check makes a temporary git repository with a small backlog. Then it runs
`python -m harness` there with the fake coder. It never calls a real agent.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from harness.cards import read_cards

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BACKLOG = """# Test backlog

## Conventions for all cards

1. Each card has its tests in `tests/test_<slug>.py`.

## C10 alpha
Size: S | Parallel safe: yes | Level: L8 | Needs: -
Outcome: Alpha.
- Tests: tests/test_alpha.py passes.

## C11 beta
Size: S | Parallel safe: yes | Level: L8 | Needs: C10
Outcome: Beta.
- Tests: tests/test_beta.py passes.

## C12 gamma
Size: S | Parallel safe: yes | Level: L8 | Needs: -
Outcome: Gamma.
- Tests: tests/test_gamma.py passes.

## C13 delta
Size: S | Parallel safe: yes | Level: L8 | Needs: C99
Outcome: Delta.
- Tests: tests/test_delta.py passes.

## C14 epsilon
Size: S | Parallel safe: yes | Level: L8 | Needs: -
Outcome: Epsilon.
- Tests: tests/test_epsilon.py passes.

## C15 zeta
Size: S | Parallel safe: no | Level: After | Needs: -
Outcome: Zeta.
- Tests: tests/test_zeta.py passes.
"""

BASE_TEST = "import unittest\n\n\nclass BaseTest(unittest.TestCase):\n    def test_base(self):\n        pass\n"


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=False)


class HarnessCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        (self.repo / "tests").mkdir(parents=True)
        (self.repo / "BACKLOG.md").write_text(BACKLOG, encoding="utf-8")
        (self.repo / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (self.repo / "tests" / "test_base.py").write_text(BASE_TEST, encoding="utf-8")
        (self.repo / ".gitignore").write_text(".harness/\n__pycache__/\n", encoding="utf-8")
        config = {"harness_command": ["{python}", "-m", "harness.fake_coder"], "harness_timeout": 60}
        (self.repo / "config.json").write_text(json.dumps(config), encoding="utf-8")
        git(self.repo, "init", "-q", "-b", "work")
        git(self.repo, "config", "user.name", "Harness Check")
        git(self.repo, "config", "user.email", "check@example.invalid")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")

    def tearDown(self):
        self.tmp.cleanup()

    def harness(self, *args, **fake):
        """Run the harness with the fake coder. The checks pass --fake, so the harness accepts it."""
        return self.run_harness(["--fake", *args], fake)

    def run_harness(self, args, fake):
        env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT), **fake}
        started = time.monotonic()
        result = subprocess.run(
            [sys.executable, "-m", "harness", *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            env=env,
            timeout=180,
        )
        result.seconds = time.monotonic() - started
        return result

    def row(self, card_id):
        """The report row for a card: [card, result, tries, seconds, reason...]."""
        report = (self.repo / ".harness" / "report.md").read_text(encoding="utf-8")
        for line in report.splitlines():
            if line.startswith(card_id + " "):
                return line.split()
        self.fail(f"{card_id} is not in the report:\n{report}")

    def on_branch(self, path):
        return (self.repo / path).is_file()

    def assert_clean(self):
        self.assertEqual(git(self.repo, "status", "--porcelain").stdout.strip(), "")
        self.assertEqual(len(git(self.repo, "worktree", "list").stdout.strip().splitlines()), 1)
        self.assertEqual(git(self.repo, "branch", "--list", "harness/*").stdout.strip(), "")


class BronzeCheck(HarnessCheck):
    def test_fake_coder_without_fake_option_is_refused(self):
        start = git(self.repo, "rev-parse", "HEAD").stdout.strip()
        result = self.run_harness(["--cards", "C10"], {})
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 2, output)
        self.assertIn("harness_command", output)
        self.assertIn("step 3", output)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD").stdout.strip(), start)
        self.assertFalse(self.on_branch("tests/test_alpha.py"))
        self.assertFalse((self.repo / ".harness").exists())
        self.assert_clean()

    def test_does_cards_in_sequence_and_integrates_them(self):
        result = self.harness("--cards", "C10,C12")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.on_branch("tests/test_alpha.py"))
        self.assertTrue(self.on_branch("tests/test_gamma.py"))
        self.assertEqual(self.row("C10")[1], "PASS")
        self.assertEqual(self.row("C12")[1], "PASS")
        self.assert_clean()

    def test_card_that_fails_its_tests_is_not_integrated(self):
        result = self.harness("--cards", "C10,C12", KIT_FAKE_CODER_FAIL="C12")
        self.assertEqual(result.returncode, 1)
        self.assertTrue(self.on_branch("tests/test_alpha.py"))
        self.assertFalse(self.on_branch("tests/test_gamma.py"))
        self.assertEqual(self.row("C12")[1], "FAIL")
        self.assertIn("tests", " ".join(self.row("C12")[4:]))
        self.assert_clean()

    def test_card_with_no_test_file_fails(self):
        result = self.harness("--cards", "C10", KIT_FAKE_CODER_NOTHING="C10")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.row("C10")[1], "FAIL")
        self.assert_clean()

    def test_report_is_also_on_the_screen(self):
        result = self.harness("--cards", "C10")
        self.assertIn("C10", result.stdout)
        self.assertIn("PASS", result.stdout)


class SilverCheck(HarnessCheck):
    def test_agents_work_in_parallel(self):
        result = self.harness("--cards", "C10,C12,C14", "--parallel", "3", KIT_FAKE_CODER_SLEEP="2")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertLess(result.seconds, 60, "Three 2-second cards took too long to run in parallel.")
        for card_id in ("C10", "C12", "C14"):
            self.assertEqual(self.row(card_id)[1], "PASS")
        self.assert_clean()

    def test_card_waits_for_its_needs(self):
        result = self.harness("--cards", "C11,C10", "--parallel", "2")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        log = git(self.repo, "log", "--reverse", "--format=%s").stdout
        self.assertLess(log.index("C10"), log.index("C11"))

    def test_card_with_needs_that_cannot_complete_is_blocked(self):
        result = self.harness("--cards", "C13")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.row("C13")[1], "BLOCKED")
        self.assertIn("C99", " ".join(self.row("C13")[4:]))

    def test_next_selects_parallel_safe_cards_that_are_not_complete(self):
        (self.repo / "tests" / "test_alpha.py").write_text(BASE_TEST, encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "C10 by hand")
        result = self.harness("--next", "2")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.row("C11")[1], "PASS")
        self.assertEqual(self.row("C12")[1], "PASS")
        report = (self.repo / ".harness" / "report.md").read_text(encoding="utf-8")
        self.assertNotIn("C10 ", report)
        self.assertNotIn("C15 ", report)

    def test_merge_conflict_is_cancelled(self):
        result = self.harness("--cards", "C10,C12", "--parallel", "2", KIT_FAKE_CODER_SHARED="C10,C12")
        self.assertEqual(result.returncode, 1)
        results = sorted([self.row("C10")[1], self.row("C12")[1]])
        self.assertEqual(results, ["FAIL", "PASS"])
        self.assert_clean()

    def test_dirty_working_tree_stops_the_harness(self):
        (self.repo / "notes.txt").write_text("not committed", encoding="utf-8")
        result = self.harness("--cards", "C10")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.on_branch("tests/test_alpha.py"))


class GoldCheck(HarnessCheck):
    def test_retry_gives_the_agent_the_test_output(self):
        result = self.harness("--cards", "C10", "--retry", KIT_FAKE_CODER_FAIL_FIRST="C10")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.row("C10")[1:3], ["PASS", "2"])
        self.assert_clean()

    def test_no_retry_without_the_option(self):
        result = self.harness("--cards", "C10", KIT_FAKE_CODER_FAIL_FIRST="C10")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.row("C10")[1:3], ["FAIL", "1"])


class CardsCheck(unittest.TestCase):
    """The card reader is complete. These checks show how it reads the real backlog."""

    def test_reads_the_real_backlog(self):
        cards = {card.id: card for card in read_cards(PROJECT_ROOT / "BACKLOG.md")}
        self.assertEqual(len(cards), 50)
        self.assertEqual(cards["C34"].needs, ["C11", "C33"])
        self.assertEqual(cards["C45"].level, "L7 (orchestrator)")
        self.assertEqual(cards["C50"].test_file, "tests/test_code_blocks.py")
        self.assertEqual(cards["C08"].test_file, "tests/test_library_page.py")
        self.assertFalse(cards["C04"].parallel_safe)

    def test_each_card_names_its_own_test_file(self):
        """The harness finds complete cards from their test files. C04 extends the C03 tests on purpose."""
        cards = read_cards(PROJECT_ROOT / "BACKLOG.md")
        self.assertEqual([card.id for card in cards if not card.test_file], [])
        owners = {}
        for card in cards:
            owners.setdefault(card.test_file, []).append(card.id)
        shared = {path: ids for path, ids in owners.items() if len(ids) > 1}
        self.assertEqual(shared, {"tests/test_search.py": ["C03", "C04"]})


if __name__ == "__main__":
    unittest.main()
