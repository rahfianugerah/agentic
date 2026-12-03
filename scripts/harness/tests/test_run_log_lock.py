"""Tests for run_log under load and bad input: the lock, sixteen commands at once, and a deeply nested closing JSON.

Run: python -m unittest discover -s scripts/harness/tests -p "test_run_log_lock.py" -v
"""

import json
import os
import subprocess
import sys
import time
import threading
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import run_log  # noqa: E402

from run_log_fixture import SECRETS, Fixture, valid_report  # noqa: E402

class LockTest(Fixture):
    """L-1: one command at a time reads, changes, and rewrites a run log."""

    def setUp(self):
        super().setUp()
        self.cli("--help")  # makes the temporary copy of the scripts
        self.cli_log = self.cli_folder / "run-run-one-log.json"
        self.lock = Path(f"{self.cli_log}.lock")
        self.feed = 0

    def spawn(self, *args, stdin=b""):
        """Start a command without waiting, its stdin a file so that it can begin at once."""
        self.feed += 1
        source = self.put(self.tmp / f"feed-{self.feed}.bin", data=stdin)
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)}
        scripts = self.engine / "scripts" / "harness"
        with source.open("rb") as handle:
            return subprocess.Popen(
                [sys.executable, str(scripts / "run_log.py"), *args], stdin=handle, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=self.project, env=env
            )

    @staticmethod
    def finish(process):
        out, err = process.communicate(timeout=120)
        return process.returncode, out.decode("utf-8"), err.decode("utf-8")

    def start_cli(self, slug="run-one"):
        code, _, err = self.cli("start", "--slug", slug, "--base", "abcdef1", "--request", "-", stdin=b"Add it")
        self.assertEqual(code, 0, err)

    def logged(self, key):
        return json.loads(self.cli_log.read_text(encoding="utf-8"))[key]

    def sixteen(self, make):
        processes = [self.spawn(*make(number)[0], stdin=make(number)[1]) for number in range(16)]
        for process in processes:
            code, out, err = self.finish(process)
            self.assertEqual((code, err), (0, ""), out)

    def test_sixteen_decisions_at_once_are_all_kept(self):
        self.start_cli()
        self.sixteen(lambda n: (["decide", "--slug", "run-one", "--input", "-"], json.dumps({"what": f"choice {n}", "why": "because"}).encode()))
        self.assertEqual(sorted(r["what"] for r in self.logged("decisions")), sorted(f"choice {n}" for n in range(16)))

    def test_sixteen_results_at_once_are_all_kept(self):
        self.start_cli()

        def make(number):
            report = self.cli_folder / f"report-backend-engineer-to-user-run-one-{number}.md"
            self.put(report, valid_report())
            raw = {"status": "Done", "report": str(report), "summary": f"done {number}", "next": "user"}
            return ["result", "--slug", "run-one", "--task", f"T-{number + 10}", "--json", "-"], json.dumps(raw).encode()

        self.sixteen(make)
        self.assertEqual(sorted(r["task"] for r in self.logged("results")), sorted(f"T-{n + 10}" for n in range(16)))

    def test_no_lock_or_temporary_file_is_left_after_any_of_them(self):
        self.start_cli()
        self.sixteen(lambda n: (["decide", "--slug", "run-one", "--input", "-"], b'{"what": "x", "why": "y"}'))
        self.assertEqual([p.name for p in self.cli_folder.iterdir()], ["run-run-one-log.json"])

    def test_no_lock_is_left_after_a_success_or_a_refusal(self):
        self.start()
        lock = Path(f"{self.log_path()}.lock")
        self.assertFalse(lock.exists())
        self.note()
        self.assertFalse(lock.exists())
        self.refused(self.decide, {"what": "x", "why": SECRETS["github token"]})
        self.assertFalse(lock.exists())
        self.refused(self.result, self.closing(status="nope"))
        self.assertFalse(lock.exists())
        self.refused(self.start)
        self.assertFalse(lock.exists())
        self.assertEqual([p.name for p in self.folder.iterdir() if not p.name.startswith("report-")], [self.log_path().name])

    def test_a_lock_older_than_30_seconds_is_broken_with_a_warning(self):
        self.start_cli()
        self.lock.write_text("", encoding="utf-8")
        old = time.time() - 60
        os.utime(self.lock, (old, old))
        code, out, err = self.cli("decide", "--slug", "run-one", "--input", "-", stdin=b'{"what": "x", "why": "y"}')
        self.assertEqual(code, 0, err)
        self.assertIn("warning: removed a stale lock left by a command that did not finish", err)
        self.assertEqual(len(self.logged("decisions")), 1)
        self.assertFalse(self.lock.exists())

    def test_a_fresh_lock_makes_the_command_refuse(self):
        self.start()
        lock = Path(f"{self.log_path()}.lock")
        lock.write_text("", encoding="utf-8")
        before = self.log_path().read_bytes()
        with mock.patch.object(run_log, "LOCK_WAIT", 0.2):
            message = self.refused(self.note)
        self.assertEqual(message, "another command is writing this run log; run the command again")
        self.assertEqual(self.log_path().read_bytes(), before)
        self.assertTrue(lock.exists(), "a lock this command did not take must not be removed")

    def test_a_fresh_lock_refuses_every_writing_command(self):
        self.start()
        Path(f"{self.log_path()}.lock").write_text("", encoding="utf-8")
        with mock.patch.object(run_log, "LOCK_WAIT", 0.2):
            for call in (self.note, lambda: self.decide({"what": "x", "why": "y"}), self.result, self.start):
                self.assertEqual(self.refused(call), "another command is writing this run log; run the command again")

    def test_a_lock_that_is_released_in_time_lets_the_command_through(self):
        self.start()
        lock = Path(f"{self.log_path()}.lock")
        lock.write_text("", encoding="utf-8")
        self.assertEqual(run_log.LOCK_STALE, 30.0)
        timer = threading.Timer(0.3, lock.unlink)
        timer.start()
        self.addCleanup(timer.cancel)
        self.note()
        self.assertEqual(len(self.state()["decisions"]), 1)

    def test_two_starts_at_the_same_moment_make_exactly_one_log(self):
        for number in range(5):
            slug = f"race-{number}"
            pair = [self.spawn("start", "--slug", slug, "--base", "abcdef1", "--request", "-", stdin=text) for text in (b"first request", b"second request")]
            results = sorted(self.finish(process) for process in pair)
            self.assertEqual([r[0] for r in results], [0, 2], results)
            self.assertIn("error: this run already has a log", results[1][2])
            state = json.loads((self.cli_folder / f"run-{slug}-log.json").read_text(encoding="utf-8"))
            self.assertIn(state["request"], ("first request", "second request"))
            self.assertEqual([p.name for p in self.cli_folder.glob(f"*{slug}*")], [f"run-{slug}-log.json"])



class DefectExtrasTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def test_a_next_that_is_a_list_or_an_object_is_a_refusal(self):
        for value in (["security-engineer"], {"a": 1}, [], {}):
            with self.subTest(next=value):
                message = self.refused_unchanged(self.result, self.closing(next=value))
                self.assertEqual(message, "next is not a known agent, user, or none")

    def start_cli(self):
        code, _, err = self.cli("start", "--slug", "run-one", "--base", "abcdef1", "--request", "-", stdin=b"x")
        self.assertEqual(code, 0, err)

    def test_a_deeply_nested_closing_json_is_a_refusal_not_a_crash(self):
        self.start_cli()
        # 64 KB is the input cap, so the deepest nesting that reaches the parser is about 32,000 arrays or 10,000 objects.
        for label, text in (("arrays", "[" * 30000 + "]" * 30000), ("objects", '{"a":' * 10000 + "1" + "}" * 10000)):
            with self.subTest(label):
                code, out, err = self.cli("result", "--slug", "run-one", "--task", "T-05", "--json", "-", stdin=text.encode())
                self.assertEqual((code, out), (2, ""))
                self.assertEqual(err.strip(), "error: result is not valid JSON")
                self.assertNotIn("Traceback", err)

    def test_nesting_60000_deep_is_refused_for_its_size_without_a_crash(self):
        self.start_cli()
        text = "[" * 60000 + "]" * 60000
        code, out, err = self.cli("result", "--slug", "run-one", "--task", "T-05", "--json", "-", stdin=text.encode())
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("error: "), err)
        self.assertNotIn("Traceback", err)

    def test_a_deeply_nested_decision_is_a_refusal_too(self):
        self.start_cli()
        code, out, err = self.cli("decide", "--slug", "run-one", "--input", "-", stdin=("[" * 30000 + "]" * 30000).encode())
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.strip(), "error: decision is not valid JSON")


if __name__ == "__main__":
    unittest.main()
