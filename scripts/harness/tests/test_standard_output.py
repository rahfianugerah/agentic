"""Tests for scripts/harness/standard.py: The written JSON and the atomic write. Every folder is temporary; nothing reads or writes the real home or report folder.

Run: python -m unittest test_standard_output
"""

import json
import os
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import standard  # noqa: E402
from fixtures import FakeOs, StandardFixture  # noqa: E402


class OutputTest(StandardFixture):
    def test_the_json_is_written_inside_the_project_report_folder_only(self):
        self.own_standard(agent="x\n")
        before = sorted(p.relative_to(self.project).as_posix() for p in self.project.rglob("*"))
        done = self.cli("--slug", "smoke-run")
        self.assertEqual(done.returncode, 0, done.stderr)
        expected = self.engine / "report" / "proj" / "run-smoke-run-standard.json"
        self.assertEqual(Path(done.stdout.strip()).resolve(), expected.resolve())
        self.assertEqual(sorted(p.relative_to(self.project).as_posix() for p in self.project.rglob("*")), before)
        self.assertEqual(sorted(p.name for p in expected.parent.iterdir()), ["run-smoke-run-standard.json"])
        data = json.loads(expected.read_text(encoding="utf-8"))
        keys = {"slug", "project", "project_root", "standard_root", "source", "via", "reply_language", "ai_attribution"}
        keys |= {"memory_index", "files", "floor", "aliases", "missing", "shadowed", "engine", "warnings"}
        self.assertEqual(set(data), keys)

    def test_a_refusal_prints_one_error_line_and_writes_nothing(self):
        done = self.cli("--slug", "smoke-run", "--standard", str(self.home / "nowhere"))
        self.assertEqual(done.returncode, 2)
        self.assertEqual(done.stdout, "")
        self.assertEqual(done.stderr.strip(), "error: --standard is not a folder")
        self.assertFalse(list((self.engine / "report").rglob("*.json")))

    def test_a_flag_outside_its_enum_exits_2(self):
        done = self.cli("--slug", "smoke-run", "--ai-attribution", "other")
        self.assertEqual(done.returncode, 2)
        self.assertEqual(done.stdout, "")

    def test_a_failed_write_leaves_no_temporary_file(self):
        folder = self.reports / "proj"
        folder.mkdir()
        with mock.patch.object(standard.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                standard.write_atomic(folder / "x.json", "{}")
        self.assertEqual(list(folder.iterdir()), [])

    def test_a_write_leaves_no_temporary_file_and_uses_line_feeds(self):
        folder = self.reports / "proj"
        folder.mkdir()
        standard.write_atomic(folder / "x.json", "a\nb\n")
        self.assertEqual([p.name for p in folder.iterdir()], ["x.json"])
        self.assertEqual((folder / "x.json").read_bytes(), b"a\nb\n")

    def test_a_linked_report_folder_is_refused(self):
        real = self.tmp / "elsewhere"
        real.mkdir()
        self.link(self.reports / "proj", real)
        self.assertEqual(self.refused(self.resolve), "the report folder is a link")
        self.assertEqual(list(real.iterdir()), [])

    def test_a_linked_report_root_is_refused(self):
        real = self.tmp / "elsewhere"
        real.mkdir()
        alias = self.tmp / "alias-reports"
        self.link(alias, real)
        self.assertEqual(self.refused(self.resolve, report_root=alias), "the report folder is a link")

    def test_a_failure_before_the_write_leaves_no_file_in_the_report_folder(self):
        self.refused(self.resolve, slug="smoke")
        self.assertEqual(list(self.reports.rglob("*.json")), [])


class WriteAtomicRetryTest(StandardFixture):
    def setUp(self):
        super().setUp()
        self.target = self.put(self.tmp / "out" / "x.json", "old\n")

    def leftovers(self):
        return [p.name for p in self.target.parent.iterdir() if p.name.startswith(".part-")]

    def test_the_retry_count_is_40(self):
        self.assertEqual(standard.REPLACE_TRIES, 40)

    def test_a_reader_holding_the_target_open_briefly_does_not_fail_the_write(self):
        holding, release = threading.Event(), threading.Event()

        def hold():
            with self.target.open("rb"):
                holding.set()
                release.wait(5)

        reader = threading.Thread(target=hold)
        reader.start()
        self.addCleanup(reader.join)
        self.addCleanup(release.set)
        holding.wait(5)
        threading.Timer(0.3, release.set).start()
        standard.write_atomic(self.target, "new\n")
        self.assertEqual(self.target.read_bytes(), b"new\n")
        self.assertEqual(self.leftovers(), [])

    def test_a_transient_permission_error_is_retried_on_nt(self):
        genuine, calls = os.replace, []

        def flaky(source, target):
            calls.append(source)
            if len(calls) < 4:
                raise PermissionError("in use")
            return genuine(source, target)

        with mock.patch.object(standard, "os", FakeOs("nt", flaky)), mock.patch.object(standard.time, "sleep"):
            standard.write_atomic(self.target, "new\n")
        self.assertEqual(len(calls), 4)
        self.assertEqual(self.target.read_bytes(), b"new\n")
        self.assertEqual(self.leftovers(), [])

    def test_a_persistent_permission_error_is_raised_after_40_tries_on_nt(self):
        replace = mock.Mock(side_effect=PermissionError("in use"))
        with mock.patch.object(standard, "os", FakeOs("nt", replace)), mock.patch.object(standard.time, "sleep") as sleep:
            with self.assertRaises(PermissionError):
                standard.write_atomic(self.target, "new\n")
        self.assertEqual(replace.call_count, standard.REPLACE_TRIES)
        self.assertEqual(sleep.call_count, standard.REPLACE_TRIES - 1)
        self.assertEqual(self.target.read_bytes(), b"old\n")
        self.assertEqual(self.leftovers(), [])

    def test_a_permission_error_is_raised_at_once_elsewhere(self):
        replace = mock.Mock(side_effect=PermissionError("denied"))
        with mock.patch.object(standard, "os", FakeOs("posix", replace)), mock.patch.object(standard.time, "sleep") as sleep:
            with self.assertRaises(PermissionError):
                standard.write_atomic(self.target, "new\n")
        self.assertEqual(replace.call_count, 1)
        sleep.assert_not_called()
        self.assertEqual(self.target.read_bytes(), b"old\n")
        self.assertEqual(self.leftovers(), [])

    def test_another_error_is_never_retried(self):
        replace = mock.Mock(side_effect=OSError("disk full"))
        with mock.patch.object(standard, "os", FakeOs("nt", replace)), mock.patch.object(standard.time, "sleep"):
            with self.assertRaises(OSError):
                standard.write_atomic(self.target, "new\n")
        self.assertEqual(replace.call_count, 1)
        self.assertEqual(self.leftovers(), [])


if __name__ == "__main__":
    unittest.main()
