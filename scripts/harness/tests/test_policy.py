"""Tests for check_attribution.py --policy trailer|none and the stdin forms of --message and --text.

Every repository is a temporary folder; the script is only read, never edited.

Run: python -m unittest discover -s scripts/harness/tests -p "test_policy.py" -v
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import check_attribution  # noqa: E402
from fixtures import git  # noqa: E402

TRAILER = check_attribution.AI_TRAILER
CLOSING_NONE = "No AI credit is allowed under this project's standard. Remove the rest and try again."
CLOSING_TRAILER = f"The only credit allowed is the trailer `{TRAILER}`. Remove the rest and try again."
HAVE_GIT = shutil.which("git") is not None
MESSAGE = f"feat: add the thing\n\n{TRAILER}\n"
COMMAND = f'git commit -m "feat: add the thing" -m "{TRAILER}"'
QUOTING_FILE = f"# Commit rules\n\nA commit an assistant helped make ends with:\n\n    {TRAILER}\n\nNothing else credits a tool.\n"


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="policy-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()

    def put(self, name, text, folder=None):
        path = (folder or self.tmp) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def run_script(self, *args, stdin=b"", cwd=None):
        done = subprocess.run(
            [sys.executable, str(SCRIPTS / "check_attribution.py"), *args], capture_output=True, input=stdin, cwd=cwd or self.tmp, env={**os.environ}
        )
        return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")

    def init_repo(self):
        if not HAVE_GIT:
            self.skipTest("git is not installed")
        git(self.repo, "init", "-q")


class ProblemsFunctionTest(unittest.TestCase):
    def test_the_default_is_the_trailer_policy(self):
        self.assertEqual(check_attribution.problems(MESSAGE, message=True), [])
        self.assertEqual(check_attribution.problems(MESSAGE, message=True, policy="trailer"), [])
        self.assertEqual(check_attribution.problems(COMMAND), [])
        self.assertEqual(check_attribution.problems(COMMAND, policy="trailer"), [])
        self.assertEqual(check_attribution.problems(QUOTING_FILE), [])
        self.assertEqual(check_attribution.problems(QUOTING_FILE, policy="trailer"), [])

    def test_the_trailer_policy_still_catches_a_copy_in_the_middle_of_a_message(self):
        message = f"feat: x\n\n{TRAILER}\n\nMore text after it.\n"
        self.assertTrue(check_attribution.problems(message, message=True))
        self.assertTrue(check_attribution.problems(message, message=True, policy="trailer"))

    def test_the_trailer_policy_allows_the_trailer_before_a_scissors_line(self):
        verbose = f"{MESSAGE}{check_attribution.SCISSORS}\n# Do not modify the line above.\ndiff --git a/x b/x\n+x\n"
        self.assertEqual(check_attribution.problems(verbose, message=True), [])

    def test_the_none_policy_fails_the_trailer_in_every_mode(self):
        for label, text, message in (("message", MESSAGE, True), ("command", COMMAND, False), ("file", QUOTING_FILE, False)):
            with self.subTest(label):
                found = check_attribution.problems(text, message=message, policy="none")
                self.assertTrue(found)
                self.assertEqual(check_attribution.problems(text, message=message, policy="trailer"), [])

    def test_the_none_policy_fails_a_trailer_before_a_scissors_line(self):
        verbose = f"{MESSAGE}{check_attribution.SCISSORS}\n# Do not modify the line above.\ndiff --git a/x b/x\n+x\n"
        self.assertTrue(check_attribution.problems(verbose, message=True, policy="none"))

    def test_the_none_policy_passes_plain_text(self):
        self.assertEqual(check_attribution.problems("fix: handle the empty case\n\nThe list was empty.\n", message=True, policy="none"), [])
        self.assertEqual(check_attribution.problems('git commit -m "fix: x"', policy="none"), [])
        self.assertEqual(check_attribution.problems("# Notes\n\nNothing to see.\n", policy="none"), [])

    def test_the_none_policy_keeps_every_other_check(self):
        self.assertTrue(check_attribution.problems("docs: add notes with Gemini", message=True, policy="none"))

    def test_check_files_and_check_commits_pass_the_policy_on(self):
        read = {"a.md": QUOTING_FILE, "b.md": "plain\n"}.get
        self.assertEqual(check_attribution.check_files(["a.md", "b.md"], read), [])
        found = check_attribution.check_files(["a.md", "b.md"], read, policy="none")
        self.assertTrue(found)
        self.assertTrue(all(line.startswith("a.md: ") for line in found))


class MessageCommandTest(Fixture):
    def test_the_default_and_the_trailer_policy_accept_the_closing_trailer(self):
        path = self.put("msg.txt", MESSAGE)
        for extra in ([], ["--policy", "trailer"]):
            with self.subTest(extra=extra):
                self.assertEqual(self.run_script(*extra, "--message", str(path)), (0, "", ""))
                code, _, err = self.run_script(*extra, "--text", COMMAND)
                self.assertEqual((code, err), (0, ""))

    def test_the_none_policy_rejects_the_trailer_in_a_message_file_with_the_closing_line(self):
        path = self.put("msg.txt", MESSAGE)
        code, out, err = self.run_script("--policy", "none", "--message", str(path))
        self.assertEqual((code, out), (1, ""))
        self.assertIn("commit message: a trailer credits a tool", err)
        self.assertEqual(err.strip().splitlines()[-1], CLOSING_NONE)
        self.assertNotIn("The only credit allowed", err)

    def test_the_none_policy_rejects_the_trailer_in_a_text_command(self):
        code, out, err = self.run_script("--policy", "none", "--text", COMMAND)
        self.assertEqual((code, out), (1, ""))
        self.assertTrue(err.startswith("command: "), err)
        self.assertEqual(err.strip().splitlines()[-1], CLOSING_NONE)

    def test_the_none_policy_passes_a_plain_message_and_a_plain_command(self):
        path = self.put("msg.txt", "fix: handle the empty list\n\nIt was empty.\n")
        self.assertEqual(self.run_script("--policy", "none", "--message", str(path)), (0, "", ""))
        self.assertEqual(self.run_script("--policy", "none", "--text", 'git commit -m "fix: x"'), (0, "", ""))

    def test_the_trailer_policy_closing_line_is_unchanged(self):
        path = self.put("msg.txt", "docs: add notes with Gemini\n")
        for extra in ([], ["--policy", "trailer"]):
            with self.subTest(extra=extra):
                code, _, err = self.run_script(*extra, "--message", str(path))
                self.assertEqual(code, 1)
                self.assertEqual(err.strip().splitlines()[-1], CLOSING_TRAILER)

    def test_a_policy_outside_the_enum_exits_2(self):
        path = self.put("msg.txt", MESSAGE)
        for value in ("other", "None", "", "trailer,none", "all"):
            with self.subTest(value=value):
                code, out, err = self.run_script("--policy", value, "--message", str(path))
                self.assertEqual((code, out), (2, ""))
                self.assertIn("--policy", err)

    def test_a_missing_policy_value_exits_2(self):
        self.assertEqual(self.run_script("--policy")[0], 2)


class StdinTest(Fixture):
    def test_message_dash_reads_stdin(self):
        self.assertEqual(self.run_script("--message", "-", stdin=MESSAGE.encode()), (0, "", ""))
        code, _, err = self.run_script("--policy", "none", "--message", "-", stdin=MESSAGE.encode())
        self.assertEqual(code, 1)
        self.assertEqual(err.strip().splitlines()[-1], CLOSING_NONE)
        self.assertEqual(self.run_script("--policy", "none", "--message", "-", stdin=b"fix: plain\n"), (0, "", ""))

    def test_text_dash_reads_stdin(self):
        self.assertEqual(self.run_script("--text", "-", stdin=COMMAND.encode()), (0, "", ""))
        code, _, err = self.run_script("--policy", "none", "--text", "-", stdin=COMMAND.encode())
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("command: "), err)
        self.assertEqual(err.strip().splitlines()[-1], CLOSING_NONE)

    def test_message_file_gives_the_same_result_as_stdin(self):
        path = self.put("msg.txt", "docs: add notes with Gemini\n")
        from_file = self.run_script("--message", str(path))
        from_stdin = self.run_script("--message", "-", stdin=b"docs: add notes with Gemini\n")
        self.assertEqual(from_file, from_stdin)
        self.assertEqual(from_file[0], 1)

    def test_a_shell_expression_is_read_as_text_and_never_evaluated(self):
        marker = self.tmp / "pwned"
        text = f"docs: note $(touch {marker}) and `touch {marker}`\n"
        self.assertEqual(self.run_script("--message", "-", stdin=text.encode()), (0, "", ""))
        self.assertEqual(self.run_script("--text", "-", stdin=text.encode()), (0, "", ""))
        self.assertEqual(self.run_script("--message", str(self.put("m.txt", text))), (0, "", ""))
        self.assertFalse(marker.exists())
        self.assertFalse((self.tmp / "pwned").exists())

    def test_stdin_that_is_not_utf8_does_not_crash(self):
        code, _, err = self.run_script("--message", "-", stdin=b"docs: \xff\xfe notes\n")
        self.assertIn(code, (0, 1))
        self.assertNotIn("Traceback", err)

    def test_empty_stdin_passes(self):
        self.assertEqual(self.run_script("--message", "-", stdin=b""), (0, "", ""))


class GitModesTest(Fixture):
    def test_a_staged_file_with_the_trailer(self):
        self.init_repo()
        self.put("note.md", QUOTING_FILE, folder=self.repo)
        git(self.repo, "add", "note.md")
        self.assertEqual(self.run_script("--staged", cwd=self.repo), (0, "", ""))
        self.assertEqual(self.run_script("--staged", "--policy", "trailer", cwd=self.repo), (0, "", ""))
        code, out, err = self.run_script("--staged", "--policy", "none", cwd=self.repo)
        self.assertEqual((code, out), (1, ""))
        self.assertIn("note.md: a trailer credits a tool", err)
        self.assertEqual(err.strip().splitlines()[-1], CLOSING_NONE)

    def test_a_tracked_file_under_all(self):
        self.init_repo()
        self.put("docs/note.md", QUOTING_FILE, folder=self.repo)
        self.put("plain.md", "nothing\n", folder=self.repo)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "docs: add notes")
        self.assertEqual(self.run_script("--all", cwd=self.repo)[0], 0)
        code, out, err = self.run_script("--all", "--policy", "none", cwd=self.repo)
        self.assertEqual((code, out), (1, ""))
        self.assertIn("docs/note.md: a trailer credits a tool", err)
        self.assertNotIn("plain.md", err)
        self.assertEqual(err.strip().splitlines()[-1], CLOSING_NONE)

    def test_a_commit_message_under_commits(self):
        self.init_repo()
        self.put("a.txt", "a\n", folder=self.repo)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "feat: add a", "-m", TRAILER)
        self.assertEqual(self.run_script("--commits", "HEAD", cwd=self.repo), (0, "", ""))
        self.assertEqual(self.run_script("--commits", "HEAD", "--policy", "trailer", cwd=self.repo), (0, "", ""))
        code, out, err = self.run_script("--commits", "HEAD", "--policy", "none", cwd=self.repo)
        self.assertEqual((code, out), (1, ""))
        self.assertRegex(err, r"commit [0-9a-f]{7}: a trailer credits a tool")
        self.assertEqual(err.strip().splitlines()[-1], CLOSING_NONE)

    def test_a_plain_commit_passes_under_none(self):
        self.init_repo()
        self.put("a.txt", "a\n", folder=self.repo)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "feat: add a")
        self.assertEqual(self.run_script("--commits", "HEAD", "--policy", "none", cwd=self.repo), (0, "", ""))
        self.assertEqual(self.run_script("--all", "--commits", "HEAD", "--policy", "none", cwd=self.repo)[0], 0)


if __name__ == "__main__":
    unittest.main()
