"""Tests for scripts/harness/standard.py: The base commit, the git command line, and the program lookup. Every folder is temporary; nothing reads or writes the real home or report folder.

Run: python -m unittest test_standard_git
"""

import hashlib
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import standard  # noqa: E402
from fixtures import CANARY, HAVE_GIT, StandardFixture, git  # noqa: E402


FLOOR = ["data.rules.md", "env.rules.md", "secret.rules.md", "security.rules.md"]
ENGINE_NAMES = ["report.rules.md", "report.template.md", "run-report.template.md", "harness/README.md"]
HOSTILE_NAME = "NoDefaultCurrentDirectoryInExePath"


def plant(folder, name, text="echo planted\n"):
    """An executable file named `name` (with .exe on Windows, where PATHEXT decides what runs) in a folder; returns its path."""
    path = Path(folder) / (name + (".exe" if os.name == "nt" else ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)
    return path


class GitBaseTest(StandardFixture):
    def setUp(self):
        super().setUp()
        if not HAVE_GIT:
            self.skipTest("git is not installed")
        git(self.project, "init", "-q")
        self.own_standard(agent="v1 agent\n", commit="v1 commit\n")
        self.put(self.project / "CLAUDE.md", "v1 claude\n")
        self.sha = self.commit_all()

    def test_files_are_those_of_the_commit_not_the_working_tree(self):
        (self.project / "rules" / "agent.rules.md").unlink()
        self.put(self.project / "rules" / "new.rules.md")
        result, _ = self.resolve(base=self.sha)
        self.assertIn("agent.rules.md", result["files"])
        self.assertNotIn("new.rules.md", result["files"])
        self.assertEqual(result["source"], "self")
        self.assertEqual(result["files"]["agent.rules.md"], f"{self.sha}:rules/agent.rules.md")
        self.assertEqual(result["standard_root"], f"{self.project.as_posix()}@{self.sha}")

    def test_hashes_come_from_the_commit(self):
        self.put(self.project / "rules" / "commit.rules.md", "v2 commit\n")
        result, _ = self.resolve(base=self.sha, flags={"ai_attribution": "trailer"})
        self.assertEqual(result["ai_attribution"]["sha256"], hashlib.sha256(b"v1 commit\n").hexdigest())

    def test_a_working_tree_edit_and_untracked_files_are_flagged_as_changed(self):
        self.put(self.project / "rules" / "agent.rules.md", "v2 agent\n")
        self.put(self.project / "rules" / "new.rules.md")
        self.put(self.project / "CLAUDE.md", "v2 claude\n")
        self.put(self.project / "AGENTS.md", "new agents\n")
        self.put(self.project / "standard.toml", "")
        self.put(self.project / "src" / "code.py")
        result, _ = self.resolve(base=self.sha)
        self.assertEqual(result["standard_changed"], ["AGENTS.md", "CLAUDE.md", "rules/agent.rules.md", "rules/new.rules.md", "standard.toml"])

    def test_nothing_changed_flags_nothing_and_records_the_full_sha(self):
        result, _ = self.resolve(base=self.sha[:7])
        self.assertEqual(result["standard_changed"], [])
        self.assertEqual(result["base_commit"], self.sha)

    def test_the_output_has_no_base_keys_without_the_flag(self):
        result, _ = self.resolve()
        self.assertNotIn("base_commit", result)
        self.assertNotIn("standard_changed", result)

    def test_imports_are_read_at_the_commit(self):
        std = self.shared()
        git(self.project, "rm", "-q", "-r", "rules")
        self.put(self.project / "CLAUDE.md", "no import at the base\n")
        base = self.commit_all("no standard")
        self.put(self.project / "CLAUDE.md", f"@{std}\n")
        self.assertEqual(self.resolve()[0]["source"], "import")
        self.assertEqual(self.resolve(base=base)[0]["source"], "agentic")

    def test_a_missing_sha_is_refused_with_no_git_output(self):
        message = self.refused(self.resolve, base="deadbeef")
        self.assertEqual(message, "git rev-parse failed with exit code 128")
        for leaked in ("fatal", "deadbeef", "unknown revision", str(self.project)):
            self.assertNotIn(leaked, message)

    def test_a_non_hex_sha_is_refused_before_git_runs(self):
        with mock.patch.object(standard, "git", side_effect=AssertionError("git ran")) as run:
            for base in ("not-a-sha", "HEAD", "abc", "ABCDEF1", f"{self.sha}; id", "--version"):
                with self.subTest(base=base):
                    self.assertEqual(self.refused(self.resolve, base=base), "--base is not valid")
            run.assert_not_called()

    def test_symlink_and_submodule_entries_are_skipped(self):
        blob = git(self.project, "hash-object", "-w", "--stdin", data=b"target")
        git(self.project, "update-index", "--add", "--cacheinfo", f"120000,{blob},rules/linked.rules.md")
        git(self.project, "update-index", "--add", "--cacheinfo", f"160000,{self.sha},rules/sub.rules.md")
        git(self.project, "commit", "-q", "-m", "special entries")
        result, _ = self.resolve(base=git(self.project, "rev-parse", "HEAD"))
        self.assertNotIn("linked.rules.md", result["files"])
        self.assertNotIn("sub.rules.md", result["files"])
        self.assertIn("agent.rules.md", result["files"])

    def test_the_command_line_accepts_the_flag(self):
        done = self.cli("--slug", "smoke-run", "--base", self.sha[:7])
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(Path(done.stdout.strip()).read_text(encoding="utf-8"))
        self.assertEqual(data["base_commit"], self.sha)


class GitCommandTest(StandardFixture):
    def run_git(self, *args, **kwargs):
        return standard.git(*args, runner=self.runner, **kwargs)

    def setUp(self):
        super().setUp()
        found = mock.patch.object(standard, "find_program", return_value="/opt/bin/git")
        found.start()
        self.addCleanup(found.stop)
        self.runner = mock.Mock(return_value=mock.Mock(returncode=0, stdout=b"abc\n"))

    def test_git_runs_as_an_argument_list_in_the_folder_with_fsmonitor_and_optional_locks_off(self):
        self.assertEqual(self.run_git("status", "--short", cwd=self.project), "abc\n")
        args, kwargs = self.runner.call_args
        self.assertEqual(args[0], ["/opt/bin/git", "-c", "core.fsmonitor=false", "--no-optional-locks", "status", "--short"])
        self.assertEqual(kwargs["cwd"], self.project)
        self.assertFalse(kwargs.get("shell"))
        self.assertEqual(kwargs["timeout"], 20)

    def test_run_git_runs_git_in_the_repository_and_returns_text(self):
        with mock.patch.object(standard, "git", return_value="abc") as run:
            self.assertEqual(standard.run_git(self.project, "status"), "abc")
        run.assert_called_once_with("status", cwd=self.project)

    def test_the_output_keeps_every_byte_so_a_blob_encodes_back_to_what_was_hashed(self):
        blob = b"caf@xc3@xa9 @xff@xfe"
        self.runner.return_value = mock.Mock(returncode=0, stdout=blob)
        self.assertEqual(self.run_git("cat-file", "blob", "x").encode("utf-8", "surrogateescape"), blob)

    def test_a_timeout_is_an_error_naming_the_seconds(self):
        self.runner.side_effect = subprocess.TimeoutExpired("git", 20)
        self.assertEqual(self.refused(self.run_git, "status"), "git did not answer within 20 seconds")
        self.assertEqual(self.refused(self.run_git, "status", check=False), "git did not answer within 20 seconds")

    def test_a_git_that_cannot_start_is_an_error(self):
        self.runner.side_effect = FileNotFoundError(CANARY)
        message = self.refused(self.run_git, "status")
        self.assertEqual(message, "git could not be run")
        self.assertNotIn(CANARY, message)

    def test_a_failing_git_with_check_raises_a_fixed_message_without_its_output(self):
        self.runner.return_value = mock.Mock(returncode=128, stdout=b"", stderr=CANARY.encode())
        message = self.refused(self.run_git, "status")
        self.assertEqual(message, "git status failed with exit code 128")
        self.assertNotIn(CANARY, message)

    def test_a_failing_git_without_check_is_an_empty_answer(self):
        self.runner.return_value = mock.Mock(returncode=1, stdout=b"partial", stderr=b"")
        self.assertEqual(self.run_git("rev-parse", "x", check=False), "")

    def test_check_attribution_uses_the_one_runner(self):
        import check_attribution

        self.assertIs(check_attribution.git, standard.git)

    def test_the_source_never_uses_a_shell(self):
        text = (SCRIPTS / "standard.py").read_text(encoding="utf-8")
        self.assertNotIn("shell=True", text)
        self.assertNotIn("os.system", text)


@unittest.skipUnless(HAVE_GIT, "git is not installed")
class EngineReviewTest(StandardFixture):
    """A review of the engine at its base commit lists every later change to the standard, the floor files first."""

    TARGETS = ".agents/targets.toml"

    def setUp(self):
        super().setUp()
        git(self.engine, "init", "-q")
        self.put(self.engine / self.TARGETS, "[provenance]\n")
        git(self.engine, "add", "-A")
        git(self.engine, "commit", "-q", "-m", "base")
        self.sha = git(self.engine, "rev-parse", "HEAD")

    def review(self):
        return self.resolve(project=self.engine, base=self.sha)[0]

    def test_a_doctored_targets_file_in_the_working_tree_keeps_the_four_floor_files_and_the_engine_names(self):
        self.put(self.engine / self.TARGETS, '[standard]\nfloor = []\nengine = []\n')
        result = self.review()
        self.assertEqual(sorted(result["floor"]), FLOOR)
        self.assertEqual(sorted(result["engine"]), sorted(ENGINE_NAMES))
        self.assertEqual(result["warnings"], [])

    def test_the_targets_file_is_listed_as_changed_after_the_floor_files(self):
        self.put(self.engine / self.TARGETS, "[provenance]\n[x]\n")
        self.put(self.engine / "rules" / "secret.rules.md", "loosened\n")
        self.put(self.engine / "rules" / "zz.rules.md")
        self.assertEqual(self.review()["standard_changed"], ["rules/secret.rules.md", self.TARGETS, "rules/zz.rules.md"])


    def test_a_changed_security_folder_rule_is_listed_before_a_changed_ordinary_rule(self):
        self.put(self.engine / "security" / "xss.rules.md", "loosened\n")
        self.put(self.engine / "rules" / "aaa.rules.md")
        self.assertEqual(self.review()["standard_changed"], ["security/xss.rules.md", "rules/aaa.rules.md"])


class FindProgramTest(StandardFixture):
    def setUp(self):
        super().setUp()
        self.here = self.tmp / "here"
        self.bin = self.tmp / "bin"
        self.here.mkdir()
        self.previous = os.getcwd()
        os.chdir(self.here)
        self.addCleanup(os.chdir, self.previous)

    def test_a_program_in_the_current_folder_is_never_returned(self):
        plant(self.here, "mytool")
        for entries in (".", str(self.here), os.pathsep.join(["", ".", str(self.here)])):
            with self.subTest(path=entries):
                self.assertEqual(self.refused(standard.find_program, "mytool", path=entries), "mytool was not found on PATH")

    def test_a_program_on_an_absolute_folder_of_the_path_is_found(self):
        planted = plant(self.bin, "mytool")
        found = standard.find_program("mytool", path=os.pathsep.join([str(self.here), str(self.bin)]))
        self.assertEqual(os.path.normcase(found), os.path.normcase(str(planted)))

    def test_a_name_with_a_separator_is_refused(self):
        for name in ("../mytool", "a/b", "my tool", ""):
            with self.subTest(name=name):
                self.assertEqual(self.refused(standard.find_program, name), "a program name is not valid")

    @unittest.skipUnless(os.name == "nt", "the variable is Windows-only")
    def test_a_child_process_on_windows_never_searches_the_current_folder(self):
        self.assertEqual(standard.child_env({})[HOSTILE_NAME], "1")


if __name__ == "__main__":
    unittest.main()
