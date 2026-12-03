"""Tests for hook.py: the after-edit checks and the before-commit attribution check.

Every run uses a temporary engine and home, a fake environment, and a fake process runner, so nothing here starts a check or reads the
real home. The one exception is a test that runs the real `git` and the real hook in a temporary repository, to prove a hostile
`.git/config` and planted project files never run a program.

Run: python -m unittest discover -s scripts/harness/tests -p "test_hook.py" -v
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import check_attribution  # noqa: E402
import hook  # noqa: E402
import standard  # noqa: E402
from fixtures import git, make_link  # noqa: E402

CANARY = "CANARY-9c41e7d2"
TRAILER = check_attribution.AI_TRAILER
PAYLOAD_MAX = 1024 * 1024
CHECKS = ("check_docs.py", "sync_agents.py")


class Runner:
    """Stands in for subprocess.run: records each call and answers from a script, never starting a process."""

    def __init__(self):
        self.calls = []
        self.scripts = {}
        self.staged = {}
        self.raises = None
        self.git_code = 0

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if self.raises is not None:
            raise self.raises
        if Path(command[0]).stem == "git":
            verb = next(part for part in command if part in ("diff", "show"))
            out = "\n".join(self.staged) if verb == "diff" else self.staged.get(command[command.index("show") + 1].lstrip(":"), "")
            return subprocess.CompletedProcess(command, self.git_code, out.encode("utf-8"), b"")
        code, out, err = self.scripts.get(Path(command[1]).name, (0, "", ""))
        return subprocess.CompletedProcess(command, code, out, err)

    def script_names(self):
        return [Path(c[1]).name for c, _ in self.calls if c[0] == sys.executable]

    def git_calls(self):
        return [c for c, _ in self.calls if Path(c[0]).stem == "git"]


class HookCase(unittest.TestCase):
    """A temporary home with an engine and one project, a fake environment and runner, and helpers to fire events."""

    fake_git = True

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="hook-test-")).resolve()
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.home = self.base / "home"
        self.engine = self.home / "agentic"
        (self.engine / ".git").mkdir(parents=True)
        (self.engine / "rules").mkdir()
        for name in ("commit.rules.md", "docs.rules.md"):
            (self.engine / "rules" / name).write_text("# Rule\n", encoding="utf-8")
        self.proj = self.project("proj")
        self.runner = Runner()
        if self.fake_git:
            patch = mock.patch.object(standard, "find_program", return_value="git")
            patch.start()
            self.addCleanup(patch.stop)

    def project(self, name="proj"):
        folder = self.home / "work" / name
        (folder / ".git").mkdir(parents=True)
        return folder

    def services(self, **over):
        services = dict(engine=self.engine, home=self.home, runner=self.runner)
        services.update({key: value for key, value in over.items() if value is not None})
        return services

    def fire(self, event, scope="user", **fields):
        fields.setdefault("cwd", self.proj)
        body = {key: (str(value) if isinstance(value, Path) else value) for key, value in fields.items()}
        return hook.handle(event, scope, json.dumps(body).encode(), **self.services())

    def fire_raw(self, event, raw, scope="user"):
        return hook.handle(event, scope, raw, **self.services())

    def edit(self, file, scope="repo", **fields):
        fields.setdefault("cwd", self.engine)
        fields["tool_input"] = {"file_path": str(file)} if file else {}
        return self.fire("after-edit", scope, **fields)

    def commit(self, command, scope="user", **fields):
        fields["tool_input"] = {"command": command}
        return self.fire("before-commit", scope, **fields)

    def run_main(self, argv, stdin=b"", **over):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = hook.main(argv, stdin=io.BytesIO(stdin), **self.services(**over))
        return code, out.getvalue(), err.getvalue()

    def snapshot(self, folder):
        return {p.relative_to(folder).as_posix(): (p.read_bytes() if p.is_file() else None) for p in sorted(Path(folder).rglob("*"))}

    def assert_quiet(self, result):
        self.assertEqual(tuple(result), (0, "", ""), result)

    def forbid_trailer(self):
        """The engine's standard allows no AI credit, so the allowed trailer is the text a commit check refuses."""
        (self.engine / "standard.toml").write_text('ai_attribution = "none"\n', encoding="utf-8")


class CommandLine(HookCase):
    def test_the_two_events_take_a_scope_or_none(self):
        for event in hook.EVENT_NAMES:
            for argv in ([event, "--scope", "repo"], [event, "--scope", "user"], [event]):
                with self.subTest(argv=argv):
                    self.assertEqual(self.run_main(argv, stdin=b"{}"), (0, "", ""))


    def test_main_runs_a_commit_check_end_to_end(self):
        self.forbid_trailer()
        body = json.dumps({"cwd": str(self.proj), "tool_input": {"command": f'git commit -m "{TRAILER}"'}}).encode()
        code, out, err = self.run_main(["before-commit", "--scope", "user"], stdin=body)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("command:", err)

    def test_an_unknown_event_or_a_bad_scope_exits_1_with_the_usage_line(self):
        bad = [[], ["bogus"], ["after-edit", "--scope", "global"], ["before-commit", "--scope", "both"]]
        bad += [["after-edit", "--scope"], ["before-commit", "--scope", "user", "extra"], ["after-edit", "user"]]
        for argv in bad:
            with self.subTest(argv=argv):
                code, out, err = self.run_main(argv)
                self.assertEqual((code, out), (1, ""))
                self.assertIn("usage", err.lower())

    def test_oversized_stdin_fails_open_with_one_line(self):
        code, out, err = self.run_main(["after-edit", "--scope", "repo"], stdin=b" " * (PAYLOAD_MAX + 10))
        self.assertEqual((code, out, err.strip()), (0, "", "hook.py after-edit: ValueError"))


class Guards(HookCase):
    def test_odd_payloads_fail_open_with_one_line_and_none_of_the_payload(self):
        cases = [
            (b"{not json " + CANARY.encode(), "JSONDecodeError"),
            (b"[]", "TypeError"),
            (b'"' + CANARY.encode() + b'"', "TypeError"),
            (b'{"cwd": ' + b" " * PAYLOAD_MAX + b"1}", "ValueError"),
        ]
        for event in hook.EVENT_NAMES:
            for raw, name in cases:
                with self.subTest(event=event, name=name):
                    res = self.fire_raw(event, raw)
                    self.assertEqual((res.code, res.out), (0, ""))
                    self.assertEqual(res.err.splitlines(), [f"hook.py {event}: {name}"])
            res = self.fire_raw(event, b"\xff\xfe{}")
            self.assertRegex(res.err, rf"^hook\.py {event}: \w+$")

    def test_a_payload_of_exactly_one_megabyte_is_read(self):
        head, tail = b'{"cwd": 5, "pad": "', b'"}'
        exact = head + b"x" * (PAYLOAD_MAX - len(head) - len(tail)) + tail
        self.assert_quiet(self.fire_raw("before-commit", exact))
        self.assertEqual(self.fire_raw("before-commit", exact + b" ").err.strip(), "hook.py before-commit: ValueError")

    def test_a_field_of_the_wrong_type_fails_open(self):
        for event, fields in (
            ("after-edit", {"tool_input": "a string"}),
            ("after-edit", {"tool_input": {"file_path": 5}}),
            ("before-commit", {"tool_input": {"command": ["git", "commit"]}}),
        ):
            with self.subTest(event=event, fields=fields):
                res = self.fire(event, "repo" if event == "after-edit" else "user", cwd=self.engine if event == "after-edit" else self.proj, **fields)
                self.assertEqual((res.code, res.out, res.err.splitlines()), (0, "", [f"hook.py {event}: TypeError"]))


    def test_the_project_is_the_nearest_git_folder_and_home_is_never_one(self):
        self.forbid_trailer()
        deep = self.proj / "src" / "pkg"
        deep.mkdir(parents=True)
        self.assertEqual(self.commit(f'git commit -m "{TRAILER}"', cwd=deep).code, 2)
        (self.home / ".git").mkdir()
        (self.base / ".git").mkdir()
        (self.home / "plain").mkdir()
        inert = [self.home, self.base, Path(self.base.anchor), self.proj / "missing", "work/proj", ".", "", None, 5, self.home / "plain"]
        for cwd in inert:
            with self.subTest(cwd=cwd):
                self.assert_quiet(self.commit(f'git commit -m "{TRAILER}"', cwd=cwd))

    def test_user_scope_in_the_engine_and_repo_scope_elsewhere_are_inert(self):
        self.forbid_trailer()
        self.runner.scripts = {name: (1, "FAILED", "") for name in CHECKS}
        doc = self.engine / "docs" / "x.md"
        self.assert_quiet(self.fire("after-edit", "user", cwd=self.engine, tool_input={"file_path": str(doc)}))
        self.assert_quiet(self.commit(f'git commit -m "{TRAILER}"', "user", cwd=self.engine))
        self.assert_quiet(self.fire("after-edit", "repo", cwd=self.proj, tool_input={"file_path": str(self.proj / "a.md")}))
        self.assert_quiet(self.commit(f'git commit -m "{TRAILER}"', "repo", cwd=self.proj))
        self.assert_quiet(self.fire("after-edit", "user", cwd=self.proj, tool_input={"file_path": str(self.proj / "a.md")}))
        self.assertEqual(self.runner.calls, [])

    def test_no_event_writes_inside_the_project_or_the_engine(self):
        self.forbid_trailer()
        before = (self.snapshot(self.proj), self.snapshot(self.engine))
        self.edit(self.engine / "docs" / "x.md")
        self.edit(None)
        self.commit(f'git commit -m "{TRAILER}"')
        self.commit("git commit -m x", "repo", cwd=self.engine)
        self.assertEqual((self.snapshot(self.proj), self.snapshot(self.engine)), before)


class AfterEdit(HookCase):
    def setUp(self):
        super().setUp()
        self.outside = self.base / "outside"
        self.outside.mkdir()
        (self.outside / "x.md").write_text("# X\n", encoding="utf-8")

    def test_a_file_inside_the_engine_runs_the_checks_it_needs(self):
        self.assert_quiet(self.edit(self.engine / "docs" / "x.md"))
        self.assertEqual(self.runner.script_names(), ["check_docs.py"])
        self.assertIn(str(self.engine / "docs" / "x.md"), self.runner.calls[0][0])

        self.runner.calls.clear()
        self.edit(self.engine / ".agents" / "agents" / "a.md")
        self.assertEqual(sorted(self.runner.script_names()), list(CHECKS))

        self.runner.calls.clear()
        self.edit(self.engine / "scripts" / "tool.py")
        self.assertEqual(self.runner.script_names(), [])

        self.runner.calls.clear()
        self.edit(None)
        self.assertEqual(sorted(self.runner.script_names()), list(CHECKS))

    def test_a_relative_path_is_read_from_the_payload_folder(self):
        self.edit("docs/x.md")
        self.assertEqual(self.runner.script_names(), ["check_docs.py"])

    def test_a_file_outside_the_engine_runs_no_check(self):
        self.runner.scripts = {name: (1, "FAILED", "") for name in CHECKS}
        self.assert_quiet(self.edit(self.outside / "x.md"))
        self.assert_quiet(self.edit(self.engine / ".." / "outside" / "x.md"))
        self.assert_quiet(self.edit("../../../outside/x.md"))
        self.assertEqual(self.runner.calls, [])

    def test_a_link_out_of_the_engine_runs_no_check(self):
        self.runner.scripts = {name: (1, "FAILED", "") for name in CHECKS}
        link = self.engine / "docs"
        if not make_link(link, self.outside):
            self.skipTest("neither a symlink nor a junction could be made")
        self.assert_quiet(self.edit(link / "x.md"))
        self.assertEqual(self.runner.calls, [])

    def test_a_finding_exits_2_with_its_text_and_a_crash_is_one_line_never_a_pass(self):
        self.runner.scripts["check_docs.py"] = (1, "docs: bad heading\n", "")
        res = self.edit(self.engine / "docs" / "x.md")
        self.assertEqual((res.code, res.out), (2, ""))
        self.assertIn("docs: bad heading", res.err)
        for code in (2, 126, -9):
            with self.subTest(code=code):
                self.runner.scripts["check_docs.py"] = (code, "Traceback", CANARY)
                res = self.edit(self.engine / "docs" / "x.md")
                self.assertEqual((res.code, res.err.splitlines()), (2, [f"hook.py after-edit: check_docs.py failed: exit code {code}"]))

    def test_every_check_has_a_timeout_and_a_timeout_is_one_line(self):
        self.edit(self.engine / ".agents" / "a.md")
        self.assertEqual(len(self.runner.calls), 2)
        for command, kwargs in self.runner.calls:
            self.assertGreater(kwargs["timeout"], 0)
            self.assertFalse(kwargs.get("shell"))
        self.runner.raises = subprocess.TimeoutExpired(["x"], 1)
        res = self.edit(self.engine / "docs" / "x.md")
        self.assertEqual((res.code, res.err.splitlines()), (2, ["hook.py after-edit: check_docs.py failed: TimeoutExpired"]))

    def test_a_dashed_file_name_is_never_a_checker_option(self):
        self.edit("--help.md")
        for command, _ in self.runner.calls:
            self.assertNotIn("--help.md", command)


class Commit(HookCase):
    def add_standard(self, folder, toml=None, rules=()):
        (folder / "rules").mkdir(parents=True, exist_ok=True)
        for name in ("security.rules.md", *rules):
            (folder / "rules" / name).write_text("# Rule\n", encoding="utf-8")
        if toml is not None:
            (folder / "standard.toml").write_text(toml, encoding="utf-8")

    def message(self, trailer=True):
        return f'git commit -m "feat: add" -m "{TRAILER}"' if trailer else 'git commit -m "feat: add"'

    def test_the_policy_comes_from_the_standard_the_project_names(self):
        self.add_standard(self.proj, 'ai_attribution = "trailer"\n', rules=("commit.rules.md",))
        self.assert_quiet(self.commit(self.message()))
        self.runner.staged = {"notes.md": f"# Note\n\n{TRAILER}\n"}
        self.assert_quiet(self.commit(self.message(trailer=False)))
        other = self.project("other")
        self.add_standard(other, 'ai_attribution = "none"\n', rules=("commit.rules.md",))
        res = self.commit(self.message(), cwd=other)
        self.assertEqual(res.code, 2)
        self.assertIn(check_attribution.closing_line("none"), res.err)
        self.runner.staged = {}
        # A project that names no standard uses the engine's.
        (self.engine / "standard.toml").write_text('ai_attribution = "none"\n', encoding="utf-8")
        bare = self.project("bare")
        for scope, cwd in (("user", bare), ("repo", self.engine)):
            self.assertEqual(self.commit(self.message(), scope, cwd=cwd).code, 2, scope)

    def test_an_unresolved_policy_does_not_flag_the_trailer(self):
        (self.proj / "standard.toml").write_text("ai_attribution = ", encoding="utf-8")
        res = self.commit(self.message())
        self.assertEqual((res.code, res.out), (0, ""))
        self.assertEqual(len(res.err.splitlines()), 1)
        self.assertTrue(res.err.startswith("hook.py before-commit: "), res.err)
        # A commit rule that sets no policy is unresolved too, without a note.
        (self.proj / "standard.toml").unlink()
        self.add_standard(self.proj, rules=("commit.rules.md",))
        self.runner.staged = {"notes.md": f"{TRAILER}\n"}
        self.assert_quiet(self.commit(self.message()))


    def test_a_standard_with_no_commit_rule_is_not_checked(self):
        self.add_standard(self.proj)
        self.runner.staged = {"notes.md": TRAILER}
        self.assert_quiet(self.commit(f'git commit -m "{TRAILER}"'))
        self.assertEqual(self.runner.calls, [])

    def test_git_that_fails_or_times_out_blocks_in_repo_scope_and_fails_open_in_user_scope(self):
        failures = {
            "a timeout": lambda: setattr(self.runner, "raises", subprocess.TimeoutExpired(["git"], 20)),
            "git cannot start": lambda: setattr(self.runner, "raises", FileNotFoundError(CANARY)),
            "git exits 128": lambda: setattr(self.runner, "git_code", 128),
        }
        for name, fail in failures.items():
            for scope, cwd, code in (("user", self.proj, 0), ("repo", self.engine, 2)):
                with self.subTest(name=name, scope=scope):
                    self.runner.raises, self.runner.git_code = None, 0
                    fail()
                    res = self.commit('git commit -m "fix: tidy"', scope, cwd=cwd)
                    self.assertEqual((res.code, res.out), (code, ""))
                    self.assertEqual(len(res.err.splitlines()), 1)
                    self.assertTrue(res.err.startswith("hook.py before-commit: "), res.err)
                    self.assertNotIn(CANARY, res.err)

    def test_any_other_error_exits_0_with_the_exception_type_only(self):
        with mock.patch.object(hook, "problems", side_effect=RuntimeError(CANARY)):
            res = self.commit('git commit -m "fix: tidy"', "repo", cwd=self.engine)
        self.assertEqual((res.code, res.err.splitlines()), (0, ["hook.py before-commit: RuntimeError"]))




    def test_a_commit_is_matched_after_options_and_in_a_chain_and_other_commands_are_not(self):
        self.forbid_trailer()
        matched = [
            "git commit -m x", "git  commit -m x", "git -C repo commit -m x", 'git -C "my repo" commit -m x', "git -c user.name=x commit -m x",
            "git --no-pager commit -m x", "cd x && git commit -m x", "git add . ; git commit -m x", "(git commit -m x)", "/usr/bin/git commit -m x",
            "FOO=1 git commit -m x", "git -p commit -m x",
        ]
        for command in matched:
            with self.subTest(matched=command):
                self.assertEqual(self.commit(f"{command} {TRAILER}").code, 2)
        for command in ("git status", "git commit-tree abc", "echo git committee", "digit commit -m x", "git log --grep commit", "git -C repo status"):
            with self.subTest(unmatched=command):
                self.assert_quiet(self.commit(f"{command} {TRAILER}"))

    def test_a_long_command_is_checked_in_process_and_never_travels_as_an_argument(self):
        self.forbid_trailer()
        res = self.commit('git commit -m "' + "word " * 50_000 + f'" {TRAILER}')
        self.assertEqual(res.code, 2)
        for command, _ in self.runner.calls:
            self.assertTrue(all(len(str(part)) < 4096 for part in command))

    def test_git_is_found_on_path_and_runs_as_an_argument_list_in_the_payload_folder(self):
        self.forbid_trailer()
        sub = self.proj / "src"
        sub.mkdir()
        self.runner.staged = {"a.md": TRAILER}
        with mock.patch.object(standard, "find_program", return_value="/opt/bin/git") as found:
            res = self.commit('git -C elsewhere commit -m "fix: tidy"', cwd=sub)
        found.assert_called_with("git")
        self.assertEqual(res.code, 2)
        self.assertIn("a.md", res.err)
        for command, kwargs in self.runner.calls:
            self.assertEqual(command[:4], ["/opt/bin/git", "-c", "core.fsmonitor=false", "--no-optional-locks"])
            self.assertEqual(kwargs["cwd"], str(sub))
            self.assertGreater(kwargs["timeout"], 0)
            self.assertFalse(kwargs.get("shell"))


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class RealGit(HookCase):
    fake_git = False

    def test_a_hostile_git_config_and_planted_project_files_never_run_a_program(self):
        marker = self.base / "RAN"
        project = self.home / "work" / "hostile"
        project.mkdir(parents=True)
        for name in ("json.py", "sitecustomize.py", "usercustomize.py", "hook.py", "check_attribution.py", "standard.py"):
            (project / name).write_text(f"open({str(marker)!r}, 'a').write({name!r})\n", encoding="utf-8")
        env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "LOCALAPPDATA") if key in os.environ}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        for args in (("init", "-q"), ("add", "notes.md")):
            (project / "notes.md").write_text(TRAILER + "\n", encoding="utf-8")
            git(project, *args, env=env)
        fsmonitor = self.base / "fsmonitor.sh"
        fsmonitor.write_text(f"#!/bin/sh\necho fsmonitor >> '{marker.as_posix()}'\nexit 1\n", encoding="utf-8")
        git(project, "config", "core.fsmonitor", fsmonitor.as_posix(), env=env)
        git(project, "diff", "--cached", "--name-only", env=env)
        self.assertTrue(marker.exists(), "the hostile fsmonitor did not run for plain git, so this test proves nothing")
        marker.unlink()

        copy = self.base / "engine-copy"
        (copy / "scripts" / "harness").mkdir(parents=True)
        (copy / "rules").mkdir()
        (copy / "rules" / "commit.rules.md").write_text("# Commit\n", encoding="utf-8")
        (copy / "standard.toml").write_text('ai_attribution = "none"\n', encoding="utf-8")
        for name in ("hook.py", "check_attribution.py", "standard.py"):
            shutil.copy2(SCRIPTS / name, copy / "scripts" / "harness" / name)
        body = json.dumps({"cwd": str(project), "tool_input": {"command": 'git commit -m "fix: tidy"'}}).encode()
        done = subprocess.run(
            [sys.executable, str(copy / "scripts" / "harness" / "hook.py"), "before-commit", "--scope", "user"],
            cwd=project, input=body, capture_output=True, env=env, timeout=120, check=False,
        )
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn(b"notes.md", done.stderr)
        self.assertFalse(marker.exists(), f"project code ran: {marker.read_text() if marker.exists() else ''}")


if __name__ == "__main__":
    unittest.main()
