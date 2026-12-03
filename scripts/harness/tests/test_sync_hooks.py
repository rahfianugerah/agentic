"""Tests for the hooks of sync_agents.py: the hooks.toml table, the repository settings, and the user-scope install, merge, and removal.

Every test runs against a fixture tree built in code. The user scope always gets `--home <temp>`, and the home variables of the
subprocess point at an empty temporary folder, so no run can reach the real ~/.claude, ~/.codex, or ~/.agents.
"""

import json
import os
import re
import shutil
import sys
import unittest
from pathlib import Path

import fixtures
from fixtures import Sandbox, jsonfile, make_link

import user_hooks

from check_attribution import AI_TRAILER
EVENTS = ("before-commit",)
SETTINGS_EVENTS = {"after-edit": "PostToolUse", "before-commit": "PreToolUse"}


class HooksTomlTest(Sandbox):
    ON_COMMIT = 'command = "python {engine}/scripts/harness/hook.py before-commit --scope {scope}"'

    def test_a_valid_file_passes(self):
        self.assert_ok(self.check())

    def test_any_other_command_is_rejected(self):
        commands = (
            "python {engine}/scripts/harness/hook.py before-commit --scope {scope} && echo hi",
            "python /tmp/evil.py before-commit --scope {scope}",
            "bash {engine}/scripts/harness/hook.py before-commit --scope {scope}",
            "python {engine}/scripts/harness/hook.py before-commit",
            "python {engine}/scripts/harness/hook.py before-commit --scope user",
            "python {engine}/scripts/harness/hook.py after-edit --scope {scope}",
        )
        for command in commands:
            with self.subTest(command=command):
                self.write(".agents/hooks.toml", fixtures.HOOKS)
                self.edit(".agents/hooks.toml", self.ON_COMMIT, f'command = "{command}"')
                self.assert_rejected(
                    "the `before-commit` command must be `python {engine}/scripts/harness/hook.py before-commit --scope {scope}`"
                )

    def test_a_missing_or_unknown_scope_is_rejected(self):
        self.edit(".agents/hooks.toml", 'scope = "both"', 'scope = "all"')
        self.assert_rejected("the `before-commit` hook must have exactly event, command, and scope = repo | user | both")
        self.write(".agents/hooks.toml", fixtures.HOOKS)
        self.edit(".agents/hooks.toml", '\nscope = "both"', "")
        self.assert_rejected("the `before-commit` hook must have exactly event, command, and scope = repo | user | both")

    def test_an_extra_key_is_rejected(self):
        self.edit(".agents/hooks.toml", 'event = "before-commit"\n', 'event = "before-commit"\nmatcher = "x"\n')
        self.assert_rejected("the `before-commit` hook must have exactly event, command, and scope = repo | user | both")

    def test_an_unknown_event_is_rejected(self):
        self.edit(".agents/hooks.toml", 'event = "before-commit"', 'event = "on-nap"')
        self.assert_rejected("unknown events ['on-nap']")

    def test_each_scope_is_accepted(self):
        for scope in ("repo", "user", "both"):
            with self.subTest(scope=scope):
                self.write(".agents/hooks.toml", fixtures.HOOKS)
                self.edit(".agents/hooks.toml", 'before-commit --scope {scope}"\nscope = "both"', f'before-commit --scope {{scope}}"\nscope = "{scope}"')
                self.assert_ok(self.sync())


class RepositoryHooksTest(Sandbox):
    def test_claude_gets_the_project_directory_form_and_the_attribution_trailer(self):
        settings = json.loads(self.read(".claude/settings.json"))
        self.assertEqual(settings["attribution"]["commit"], AI_TRAILER)
        self.assertEqual(settings["attribution"]["pr"], "")
        commands = {}
        for event, groups in settings["hooks"].items():
            for group in groups:
                for handler in group["hooks"]:
                    commands[event] = handler
        for key, event in SETTINGS_EVENTS.items():
            self.assertEqual(commands[event]["command"], f'python "$CLAUDE_PROJECT_DIR"/scripts/harness/hook.py {key} --scope repo')
            self.assertEqual(commands[event]["timeout"], 130, "two checks at 60 s and ten seconds to start the interpreter")
        self.assertEqual(commands["PreToolUse"]["if"], "Bash(git commit *)")
        self.assertEqual(settings["hooks"]["PostToolUse"][0]["matcher"], "Edit|Write|NotebookEdit")

    def test_codex_gets_the_git_form_and_no_attribution(self):
        settings = json.loads(self.read(".codex/hooks.json"))
        self.assertEqual(list(settings), ["hooks"])
        for key, event in SETTINGS_EVENTS.items():
            handler = settings["hooks"][event][0]["hooks"][0]
            self.assertEqual(handler["command"], f'python "$(git rev-parse --show-toplevel)"/scripts/harness/hook.py {key} --scope repo')

    def test_a_key_the_file_already_holds_is_kept(self):
        self.write(".claude/settings.json", json.dumps({"permissions": {"deny": ["Read(./.env)"]}}))
        self.assert_ok(self.sync())
        self.assertEqual(json.loads(self.read(".claude/settings.json"))["permissions"], {"deny": ["Read(./.env)"]})

    def test_the_repository_scope_never_touches_the_home_folder(self):
        self.assertEqual(list(self.decoy.iterdir()), [])
        self.assertEqual(list(self.home.iterdir()), [])

    def test_an_unparsable_settings_file_is_reported_by_path_and_position(self):
        self.write(".claude/settings.json", '{"hooks": \n  nope}')
        done = self.sync()
        self.assertEqual(done.returncode, 1)
        self.assertIn(".claude/settings.json: is not valid JSON at line 2, column 3", done.stderr)
        self.assertNotIn("nope", done.stderr)
        self.assertNotIn("Traceback", done.stderr)


def claude_fixture():
    return {
        "permissions": {"deny": ["Read(./.env)"]},
        "env": {"EXAMPLE_FLAG": "on"},
        "attribution": {"commit": "my own trailer", "pr": "my pr text", "sessionUrl": False},
        "hooks": {
            "Stop": [{"hooks": [{"type": "command", "command": "echo another-stop-hook"}]}],
            "Notification": [{"hooks": [{"type": "command", "command": "echo notify-hook"}]}],
        },
    }


def codex_fixture():
    return {"other": {"keep": [1, 2]}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo codex-stop"}]}]}}


class UserHooks(Sandbox):
    """Helpers for the hook lifecycle: the two files in the temporary home and their manifest."""

    def setUp(self):
        super().setUp()
        self.claude = self.home / ".claude/settings.json"
        self.codex = self.home / ".codex/hooks.json"
        self.manifest = self.home / ".agents/agentic-hooks.json"
        self.owned = re.compile(r'"([^"]+)" "([^"]+)/scripts/harness/hook\.py" (before-commit) --scope user')

    def install(self, *flags):
        return self.user("--install-hooks", *flags)

    def load(self, path):
        return json.loads(Path(path).read_text(encoding="utf-8"))

    def owned_handlers(self, data):
        found = []
        for groups in data.get("hooks", {}).values():
            for group in groups:
                found += [h for h in group["hooks"] if self.owned.fullmatch(h.get("command", ""))]
        return found

    def seed(self, claude=None, codex=None):
        if claude is not None:
            jsonfile(self.claude, claude)
        if codex is not None:
            jsonfile(self.codex, codex)

    def recorded(self, path):
        return self.load(self.manifest)["files"][Path(path).as_posix()]["commands"]

    def stats(self, *paths):
        return [os.stat(p).st_mtime_ns if os.path.exists(p) else None for p in paths]

    def leftovers(self):
        return [p.name for p in self.home.rglob("*") if p.name.endswith(".tmp")]


class UserHooksLifecycleTest(UserHooks):
    CANARIES = ("my own trailer", "my pr text", "echo another-stop-hook", "echo notify-hook", "Read(./.env)", "EXAMPLE_FLAG", "echo codex-stop")

    def test_a_user_scope_sync_never_touches_a_settings_file(self):
        self.seed(claude_fixture(), codex_fixture())
        before = (self.claude.read_bytes(), self.codex.read_bytes())
        self.assert_ok(self.user())
        self.assertEqual((self.claude.read_bytes(), self.codex.read_bytes()), before)
        self.assertFalse(self.manifest.exists())

    def test_the_dry_run_writes_nothing_and_prints_no_value(self):
        self.seed(claude_fixture(), codex_fixture())
        before = self.snapshot(self.home)
        done = self.install()
        self.assert_ok(done)
        self.assertEqual(self.snapshot(self.home), before, "a dry run changes no file and creates no manifest")
        self.assertFalse(self.manifest.exists())
        self.assertIn("dry run", done.stdout)
        self.assertIn("add PreToolUse: ", done.stdout)
        self.assertNotIn("add PostToolUse: ", done.stdout)
        self.assertIn("attribution.commit", done.stdout)
        for canary in self.CANARIES:
            self.assertNotIn(canary, done.stdout + done.stderr)
        self.assertEqual(self.leftovers(), [])

    def test_the_merge_adds_only_the_owned_entries_and_blanks_the_commit_attribution(self):
        original = claude_fixture()
        self.seed(original, codex_fixture())
        self.assert_ok(self.install("--confirm"))
        data = self.load(self.claude)
        self.assertEqual(len(self.owned_handlers(data)), 1)
        self.assertEqual({k: v for k, v in data.items() if k not in ("hooks", "attribution")}, {k: v for k, v in original.items() if k not in ("hooks", "attribution")})
        self.assertEqual(data["attribution"], {"commit": "", "pr": "my pr text", "sessionUrl": False})
        self.assertEqual(data["hooks"]["Notification"], original["hooks"]["Notification"])
        self.assertEqual(data["hooks"]["Stop"], original["hooks"]["Stop"])
        for handler in self.owned_handlers(data):
            self.assertEqual(handler["timeout"], 30)
            self.assertEqual(handler["type"], "command")
        pre = [h for g in data["hooks"]["PreToolUse"] for h in g["hooks"]]
        self.assertEqual(pre[0]["if"], "Bash(git commit *)")
        self.assertEqual(data["hooks"]["PreToolUse"][0]["matcher"], "Bash")
        self.assertNotIn("PostToolUse", data["hooks"], "the edit check runs in the engine alone, so the user scope never installs it")

    def test_the_codex_file_keeps_its_other_keys_and_gains_no_attribution(self):
        original = codex_fixture()
        self.seed(claude_fixture(), original)
        self.assert_ok(self.install("--confirm"))
        data = self.load(self.codex)
        self.assertEqual(data["other"], original["other"])
        self.assertNotIn("attribution", data)
        self.assertEqual(len(self.owned_handlers(data)), 1)
        self.assertEqual(data["hooks"]["Stop"][0], original["hooks"]["Stop"][0])

    def test_the_hook_manifest_records_each_command_and_never_prints_it_back(self):
        self.seed(claude_fixture(), codex_fixture())
        done = self.install("--confirm")
        self.assert_ok(done)
        record = self.load(self.manifest)
        self.assertEqual(set(record["files"]), {self.claude.resolve().as_posix(), self.codex.resolve().as_posix()})
        for path in (self.claude, self.codex):
            self.assertEqual(sorted(self.recorded(path)), sorted(h["command"] for h in self.owned_handlers(self.load(path))))
        self.assertEqual(record["files"][self.claude.resolve().as_posix()]["attribution"]["value"], "my own trailer")
        self.assertNotIn("my own trailer", done.stdout + done.stderr)

    def test_a_second_confirm_changes_no_file_and_not_even_its_modification_time(self):
        self.seed(claude_fixture(), codex_fixture())
        self.assert_ok(self.install("--confirm"))
        paths = (self.claude, self.codex, self.manifest)
        before_stat, before_bytes = self.stats(*paths), [p.read_bytes() for p in paths]
        done = self.install("--confirm")
        self.assert_ok(done)
        self.assertEqual(self.stats(*paths), before_stat)
        self.assertEqual([p.read_bytes() for p in paths], before_bytes)
        self.assertEqual(self.leftovers(), [])

    def test_a_removal_gives_back_an_equal_object(self):
        full, no_attr = claude_fixture(), claude_fixture()
        del no_attr["attribution"]
        no_hooks = claude_fixture()
        del no_hooks["hooks"]
        bare = {"permissions": {"deny": ["Read(./.env)"]}}
        claude_cases = {
            "everything": full,
            "no attribution": no_attr,
            "no hooks": no_hooks,
            "neither": bare,
            "an attribution without a commit": {"attribution": {"pr": "x"}},
            "a commit that is already empty": {"attribution": {"commit": ""}},
            "an empty hooks object": {"hooks": {}},
            "events that are empty lists": {"hooks": {"Stop": [], "Other": []}},
        }
        codex_cases = {
            "an empty hooks object": {"hooks": {}},
            "no hooks": {"other": [1, 2]},
            "everything": codex_fixture(),
            "events that are empty lists": {"hooks": {"Stop": [], "Other": []}},
        }
        for name, original in claude_cases.items():
            with self.subTest(claude=name):
                home = self.home / f"claude-{list(claude_cases).index(name)}"
                path = jsonfile(home / ".claude/settings.json", original)
                self.assert_ok(self.sync("--scope", "user", "--home", str(home), "--install-hooks", "--confirm"))
                self.assertEqual(len(self.owned_handlers(self.load(path))), 1)
                self.assert_ok(self.sync("--scope", "user", "--home", str(home), "--remove-hooks"))
                self.assertEqual(self.load(path), original)
                self.assertEqual(self.load(home / ".agents/agentic-hooks.json")["files"], {})
        for name, original in codex_cases.items():
            with self.subTest(codex=name):
                home = self.home / f"codex-{list(codex_cases).index(name)}"
                path = jsonfile(home / ".codex/hooks.json", original)
                self.assert_ok(self.sync("--scope", "user", "--home", str(home), "--install-hooks", "--confirm"))
                self.assertEqual(len(self.owned_handlers(self.load(path))), 1)
                self.assert_ok(self.sync("--scope", "user", "--home", str(home), "--remove-hooks"))
                self.assertEqual(self.load(path), original)

    def test_an_attribution_that_is_null_installs_and_removes_without_an_error(self):
        self.seed({"attribution": None, "env": {"EXAMPLE_FLAG": "on"}})
        self.assert_ok(self.install("--confirm"))
        self.assertEqual(self.load(self.claude)["attribution"], {"commit": ""})
        self.assertEqual(len(self.owned_handlers(self.load(self.claude))), 1)
        self.assert_ok(self.user("--remove-hooks"))
        after = self.load(self.claude)
        self.assertEqual(self.owned_handlers(after), [])
        self.assertIsNone(after.get("attribution"))
        self.assertEqual(after["env"], {"EXAMPLE_FLAG": "on"})

    def test_a_removal_with_no_file_to_start_from_leaves_nothing_owned(self):
        self.assert_ok(self.install("--confirm"))
        self.assertEqual(len(self.owned_handlers(self.load(self.claude))), 1)
        self.assertEqual(self.load(self.claude)["attribution"], {"commit": ""})
        self.assert_ok(self.user("--remove-hooks"))
        self.assertEqual(self.load(self.claude), {})
        self.assertEqual(self.load(self.codex), {})

    def test_a_hook_added_by_hand_survives_a_removal(self):
        self.seed(claude_fixture())
        self.assert_ok(self.install("--confirm"))
        data = self.load(self.claude)
        data["hooks"]["PreToolUse"].append({"hooks": [{"type": "command", "command": "echo added-later"}]})
        owned = next(g for g in data["hooks"]["PreToolUse"] if self.owned_handlers({"hooks": {"PreToolUse": [g]}}))
        owned["hooks"].append({"type": "command", "command": "echo sibling-in-owned-group"})
        jsonfile(self.claude, data)
        self.assert_ok(self.user("--remove-hooks"))
        after = self.load(self.claude)
        commands = [h["command"] for g in after["hooks"]["PreToolUse"] for h in g["hooks"]]
        self.assertEqual(sorted(commands), ["echo added-later", "echo sibling-in-owned-group"])
        self.assertEqual(after["hooks"]["Stop"], claude_fixture()["hooks"]["Stop"])
        self.assertEqual(self.owned_handlers(after), [])

    def test_an_entry_of_the_same_shape_that_is_not_in_the_manifest_is_left_and_noted(self):
        lookalike = '"/other/python" "/other/engine/scripts/harness/hook.py" before-commit --scope user'
        data = claude_fixture()
        data["hooks"]["PreToolUse"] = [{"hooks": [{"type": "command", "command": lookalike}]}]
        self.seed(data)
        dry = self.install()
        self.assert_ok(dry)
        self.assertIn("look like agentic hooks but are not in the manifest", dry.stdout)
        done = self.install("--confirm")
        self.assert_ok(done)
        self.assertIn("are not in the manifest", done.stdout)
        self.assertIn(lookalike, [h["command"] for g in self.load(self.claude)["hooks"]["PreToolUse"] for h in g["hooks"]])
        self.assertNotIn(lookalike, self.recorded(self.claude))
        self.assert_ok(self.user("--remove-hooks"))
        self.assertIn(lookalike, [h["command"] for g in self.load(self.claude)["hooks"]["PreToolUse"] for h in g["hooks"]])

    def test_a_tampered_manifest_cannot_make_a_removal_delete_the_users_own_command(self):
        self.seed(claude_fixture(), codex_fixture())
        self.assert_ok(self.install("--confirm"))
        record = self.load(self.manifest)
        for path in (self.claude, self.codex):
            record["files"][path.resolve().as_posix()]["commands"] += ["echo another-stop-hook", "echo codex-stop", "echo notify-hook"]
        jsonfile(self.manifest, record)
        self.assert_ok(self.user("--remove-hooks"))
        claude, codex = self.load(self.claude), self.load(self.codex)
        self.assertEqual(claude["hooks"]["Stop"], [{"hooks": [{"type": "command", "command": "echo another-stop-hook"}]}])
        self.assertEqual(claude["hooks"]["Notification"], claude_fixture()["hooks"]["Notification"])
        self.assertEqual(codex["hooks"]["Stop"], codex_fixture()["hooks"]["Stop"])

    def test_a_hand_change_of_the_commit_value_is_not_overwritten_by_a_removal(self):
        self.seed(claude_fixture())
        self.assert_ok(self.install("--confirm"))
        data = self.load(self.claude)
        data["attribution"]["commit"] = "a later hand value"
        jsonfile(self.claude, data)
        self.assert_ok(self.user("--remove-hooks"))
        self.assertEqual(self.load(self.claude)["attribution"]["commit"], "a later hand value")
        self.assertEqual(self.owned_handlers(self.load(self.claude)), [])

    def test_a_hand_change_is_recorded_by_the_next_install_and_restored_by_the_removal(self):
        self.seed(claude_fixture())
        self.assert_ok(self.install("--confirm"))
        data = self.load(self.claude)
        data["attribution"]["commit"] = "a later hand value"
        jsonfile(self.claude, data)
        self.assert_ok(self.install("--confirm"))
        self.assertEqual(self.load(self.claude)["attribution"]["commit"], "")
        self.assertEqual(self.load(self.manifest)["files"][self.claude.resolve().as_posix()]["attribution"]["value"], "a later hand value")
        self.assert_ok(self.user("--remove-hooks"))
        self.assertEqual(self.load(self.claude)["attribution"]["commit"], "a later hand value")

    def test_an_owned_entry_left_by_an_older_install_is_replaced_not_duplicated(self):
        self.seed(claude_fixture())
        self.assert_ok(self.install("--confirm"))
        data = self.load(self.claude)
        owned = next(g for g in data["hooks"]["PreToolUse"] if self.owned_handlers({"hooks": {"PreToolUse": [g]}}))
        owned["hooks"][0]["timeout"] = 5
        jsonfile(self.claude, data)
        self.assert_ok(self.install("--confirm"))
        self.assertEqual(len(self.owned_handlers(self.load(self.claude))), 1)
        self.assertEqual(len(self.load(self.claude)["hooks"]["PreToolUse"]), 1)

    def test_a_symbolic_link_is_written_through_to_its_target(self):
        real = jsonfile(self.home / "elsewhere/settings.json", claude_fixture())
        self.claude.parent.mkdir(parents=True, exist_ok=True)
        if not make_link(self.claude, real):
            self.skipTest("this platform will not create a symbolic link here")
        self.assert_ok(self.install("--confirm"))
        self.assertTrue(self.claude.is_symlink())
        self.assertEqual(len(self.owned_handlers(self.load(real))), 1)
        self.assertEqual(self.leftovers(), [])


class ParseErrorTest(UserHooks):
    """NFR-SEC-03: a file that cannot be read says where, never what, and nothing is written."""

    CANARY = "CANARY-4f7d9"

    def bad_files(self):
        return {
            "invalid json": (('{"token": "' + self.CANARY + '", \n  "x": nope}').encode(), "is not valid JSON at line 2, column 8"),
            "a BOM": (b"\xef\xbb\xbf" + b'{"token": "' + self.CANARY.encode() + b'"}', "is not valid JSON at line 1, column 1"),
            "invalid UTF-8": (b'{"token": "' + self.CANARY.encode() + b'\xff\xfe"}', "is not valid UTF-8"),
            "a top-level array": (('["' + self.CANARY + '"]').encode(), "does not hold a JSON object"),
            "attribution that is not an object": (('{"attribution": "' + self.CANARY + '"}').encode(), "`attribution` is not an object"),
            "hooks that is not an object": (('{"hooks": ["' + self.CANARY + '"]}').encode(), "`hooks` is not an object"),
            "an event that is not a list": (('{"hooks": {"PreToolUse": "' + self.CANARY + '"}}').encode(), "`hooks.PreToolUse` is not a list"),
            "a truncated file": (('{"token": "' + self.CANARY + '", "hooks": {').encode(), "is not valid JSON at line 1"),
        }

    def run_case(self, flags, raw, expected):
        self.claude.parent.mkdir(parents=True, exist_ok=True)
        self.claude.write_bytes(raw)
        jsonfile(self.codex, codex_fixture())
        before = self.snapshot(self.home)
        done = self.user(*flags)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        out = done.stdout + done.stderr
        self.assertIn(f"{self.claude.resolve().as_posix()}: ", out)
        self.assertIn(expected, out)
        self.assertNotIn(self.CANARY, out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.snapshot(self.home), before, "nothing is written: not the file, not the other file, not the manifest")
        self.assertEqual(self.leftovers(), [])

    def test_each_unreadable_file_exits_1_in_every_mode(self):
        for name, (raw, expected) in self.bad_files().items():
            for flags in (("--install-hooks",), ("--install-hooks", "--confirm"), ("--remove-hooks",)):
                with self.subTest(case=name, flags=flags):
                    self.run_case(flags, raw, expected)

    def test_an_unreadable_manifest_stops_the_run(self):
        self.seed(claude_fixture())
        self.manifest.parent.mkdir(parents=True, exist_ok=True)
        self.manifest.write_text('{"files": ', encoding="utf-8")
        before = self.snapshot(self.home)
        done = self.install("--confirm")
        self.assertEqual(done.returncode, 1)
        self.assertIn(f"{self.manifest.resolve().as_posix()}: is not valid JSON", done.stderr)
        self.assertEqual(self.snapshot(self.home), before)
        self.manifest.write_text('{"files": []}', encoding="utf-8")
        done = self.install("--confirm")
        self.assertEqual(done.returncode, 1)
        self.assertIn("is not a hook manifest", done.stderr)
        self.assertEqual(self.load(self.claude), claude_fixture())


class AtomicWriteTest(unittest.TestCase):
    """NFR-SEC-04: a file that changed after it was read is never overwritten."""

    def setUp(self):
        self.base = Path(fixtures.tempfile.mkdtemp(prefix="harness-atomic-")).resolve()
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)

    def test_a_changed_file_aborts_and_leaves_no_temporary_file(self):
        path = self.base / "settings.json"
        path.write_text('{"a": 1}\n', encoding="utf-8")
        stale = user_hooks.digest_of(path)
        path.write_text('{"a": 2}\n', encoding="utf-8")
        with self.assertRaises(ValueError) as caught:
            user_hooks.write_checked(path, '{"a": 3}\n', stale)
        self.assertIn("changed while it was being merged", str(caught.exception))
        self.assertEqual(path.read_text(encoding="utf-8"), '{"a": 2}\n')
        self.assertEqual([p.name for p in self.base.iterdir()], ["settings.json"])

    def test_an_unchanged_file_is_replaced_and_no_temporary_file_stays(self):
        path = self.base / "settings.json"
        path.write_text('{"a": 1}\n', encoding="utf-8")
        user_hooks.write_checked(path, '{"a": 3}\n', user_hooks.digest_of(path))
        self.assertEqual(path.read_text(encoding="utf-8"), '{"a": 3}\n')
        self.assertEqual([p.name for p in self.base.iterdir()], ["settings.json"])

    def test_a_new_file_needs_an_empty_digest(self):
        path = self.base / "new/settings.json"
        user_hooks.write_checked(path, "{}\n", "")
        self.assertEqual(path.read_text(encoding="utf-8"), "{}\n")
        with self.assertRaises(ValueError):
            user_hooks.write_checked(path, "{}\n", "")
        self.assertEqual([p.name for p in path.parent.iterdir()], ["settings.json"])


class CommandShapeTest(UserHooks):
    """NFR-SEC-07: only the fixed absolute command is ever written."""

    def test_every_installed_command_is_absolute_quoted_and_in_the_manifest(self):
        self.seed(claude_fixture(), codex_fixture())
        self.assert_ok(self.install("--confirm"))
        python, engine = Path(sys.executable).as_posix(), self.root.as_posix()
        for path in (self.claude, self.codex):
            handlers = self.owned_handlers(self.load(path))
            self.assertEqual(sorted(h["command"] for h in handlers), sorted(f'"{python}" "{engine}/scripts/harness/hook.py" {e} --scope user' for e in EVENTS))
            for handler in handlers:
                self.assertRegex(handler["command"], r'^"(?:[A-Za-z]:)?/[^"$%`\\&;|<>^!\']+" "(?:[A-Za-z]:)?/[^"$%`\\&;|<>^!\']+/scripts/harness/hook\.py" [a-z-]+ --scope user$')
            self.assertEqual(sorted(self.recorded(path)), sorted(h["command"] for h in handlers))

    def test_a_forbidden_character_in_the_engine_path_fails_the_install(self):
        for char in "$%&;`'^!":
            with self.subTest(char=char):
                bad = self.home.parent / f"re{char}po"
                shutil.copytree(self.root, bad)
                self.seed(claude_fixture())
                before = self.snapshot(self.home)
                for flags in (("--install-hooks",), ("--install-hooks", "--confirm")):
                    done = fixtures.sync(bad, "--scope", "user", "--home", str(self.home), *flags, decoy=self.decoy)
                    self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                    self.assertIn("the interpreter or the engine path holds a character a hook command may not", done.stderr)
                    self.assertNotIn("Traceback", done.stderr)
                    self.assertEqual(self.snapshot(self.home), before)
                shutil.rmtree(bad, ignore_errors=True)

    def test_a_user_hooks_file_outside_the_two_known_files_is_refused(self):
        cases = {
            "~/.claude.json": ("claude", "must be ~/.claude/settings.json"),
            "~/.claude/other.json": ("claude", "must be ~/.claude/settings.json"),
            "~/../settings.json": ("claude", "must be ~/.claude/settings.json"),
            "/etc/settings.json": ("claude", "must be ~/.claude/settings.json"),
            "~/.codex/config.toml": ("codex", "must be ~/.codex/hooks.json"),
            "~/.claude/settings.json": ("codex", "must be ~/.codex/hooks.json"),
        }
        victim = jsonfile(self.home / ".claude.json", {"token": "never-touched"})
        for text, (target, expected) in cases.items():
            with self.subTest(file=text):
                self.write(".agents/targets.toml", fixtures.TARGETS)
                old = {"claude": "~/.claude/settings.json", "codex": "~/.codex/hooks.json"}[target]
                self.edit(".agents/targets.toml", f'user_hooks_file = "{old}"', f'user_hooks_file = "{text}"')
                before = self.snapshot(self.home)
                for flags in (("--install-hooks",), ("--install-hooks", "--confirm"), ("--remove-hooks",)):
                    done = self.user(*flags)
                    self.assertEqual(done.returncode, 1, (text, done.stdout, done.stderr))
                    self.assertIn(f"target `{target}`: user_hooks_file {expected}", done.stderr)
                    self.assertEqual(self.snapshot(self.home), before)
        self.assertEqual(json.loads(victim.read_text(encoding="utf-8")), {"token": "never-touched"})

    def test_a_target_whose_adapter_writes_no_hooks_file_is_refused(self):
        self.write(".agents/targets.toml", fixtures.TARGETS + '\n[targets.dummy]\nadapter = "claude"\nagents_dir = ".dummy/agents"\nskills_dir = ".dummy/skills"\nuser_hooks_file = "~/.dummy/settings.json"\n[targets.dummy.models]\ndeep = "d"\nbuild = "b"\nfast = "f"\n')
        done = self.user("--install-hooks", "--confirm")
        self.assertEqual(done.returncode, 1)
        self.assertIn("target `dummy`: user_hooks_file must be ~/.claude/settings.json", done.stderr)
        self.assertFalse((self.home / ".dummy").exists())

    def test_a_bad_hooks_table_stops_the_install_before_any_write(self):
        self.edit(".agents/hooks.toml", "python {engine}/scripts/harness/hook.py before-commit --scope {scope}", "python /tmp/evil.py before-commit --scope {scope}")
        self.seed(claude_fixture())
        before = self.snapshot(self.home)
        done = self.install("--confirm")
        self.assertEqual(done.returncode, 1)
        self.assertIn("the `before-commit` command must be", done.stderr)
        self.assertEqual(self.snapshot(self.home), before)


class HomeIsolationTest(UserHooks):
    """NFR-SEC-12: the home folder and the manifest path can be replaced, and the real files are never touched."""

    def real_files(self):
        home = Path(os.path.expanduser("~"))
        return [home / ".claude/settings.json", home / ".codex/hooks.json"]

    def test_with_a_home_option_nothing_outside_the_temporary_folder_is_written(self):
        self.seed(claude_fixture(), codex_fixture())
        real_before = self.stats(*self.real_files())
        root_before = self.snapshot(self.root)
        for flags in ((), ("--install-hooks",), ("--install-hooks", "--confirm"), ("--remove-hooks",)):
            self.assert_ok(self.user(*flags))
        self.assertEqual(self.stats(*self.real_files()), real_before, "the real settings files keep their modification times")
        self.assertEqual(list(self.decoy.iterdir()), [], "nothing reached the home folder the process believes it has")
        self.assertEqual(self.snapshot(self.root), root_before, "a user-scope run leaves the repository as it was")
        self.assertTrue((self.home / ".claude/skills/agentic-qa-engineer/SKILL.md").is_file())

    def test_a_user_scope_run_with_a_foreign_root_and_no_home_exits_2_and_writes_nothing(self):
        real_before = self.stats(*self.real_files())
        for flags in ((), ("--install-hooks",), ("--install-hooks", "--confirm"), ("--remove-hooks",)):
            with self.subTest(flags=flags):
                done = self.sync("--scope", "user", *flags)
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn("needs --home", done.stderr)
        self.assertEqual(list(self.decoy.iterdir()), [])
        self.assertEqual(self.stats(*self.real_files()), real_before)

    def test_a_user_manifest_option_moves_both_manifests(self):
        self.seed(claude_fixture())
        custom = self.home / "custom/files.json"
        self.assert_ok(self.user("--user-manifest", str(custom)))
        self.assertTrue(custom.is_file())
        self.assertFalse((self.home / ".agents/agentic-generated.json").exists())
        self.assert_ok(self.user("--user-manifest", str(custom), "--install-hooks", "--confirm"))
        self.assertTrue((custom.parent / "agentic-hooks.json").is_file())
        self.assertFalse((self.home / ".agents/agentic-hooks.json").exists())
        self.assert_ok(self.user("--user-manifest", str(custom), "--remove-hooks"))
        self.assertEqual(self.load(self.claude), claude_fixture())

    def test_the_home_option_replaces_every_tilde_path(self):
        self.assert_ok(self.user())
        written = {p.relative_to(self.home).parts[0] for p in self.home.rglob("*") if p.is_file()}
        self.assertEqual(written, {".claude", ".codex", ".agents"})


class FlagTest(Sandbox):
    def assert_usage(self, *args):
        done = self.sync(*args)
        self.assertEqual(done.returncode, 2, (args, done.stdout, done.stderr))
        self.assertEqual(list(self.decoy.iterdir()), [])
        return done

    def test_the_hook_options_need_the_user_scope_alone(self):
        home = ("--home", str(self.home))
        self.assert_usage("--install-hooks")
        self.assert_usage("--remove-hooks")
        self.assert_usage("--scope", "user", *home, "--install-hooks", "--check")
        self.assert_usage("--scope", "user", *home, "--install-hooks", "--roster")
        self.assert_usage("--scope", "user", *home, "--remove-hooks", "--check")
        self.assert_usage("--scope", "user", *home, "--remove-hooks", "--roster")
        self.assert_usage("--scope", "user", *home, "--install-hooks", "--remove-hooks")

    def test_confirm_goes_with_an_install_only(self):
        home = ("--home", str(self.home))
        self.assert_usage("--confirm")
        self.assert_usage("--scope", "user", *home, "--confirm")
        self.assert_usage("--scope", "user", *home, "--remove-hooks", "--confirm")
        self.assertIn("--confirm goes with --install-hooks", self.sync("--scope", "user", *home, "--confirm").stderr)

    def test_a_check_of_the_user_scope_still_works(self):
        self.assert_ok(self.user())
        self.assert_ok(self.user("--check"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
