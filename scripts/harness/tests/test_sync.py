"""Tests for sync_agents.py: roles, stale deletion, shared copies, budgets, and provenance. The hooks have their own module, test_sync_hooks.py.

Every test runs against a fixture tree built in code. The user scope always gets `--home <temp>`, and the home variables of the
subprocess point at an empty temporary folder, so no run can reach the real ~/.claude, ~/.codex, or ~/.agents.
"""

import hashlib
import json
import os
import unittest
from pathlib import Path

import fixtures
from fixtures import Sandbox, jsonfile, make_link, write


SHARED_LINE = '"references/run.md" = { source = ".agents/shared/run.md", roles = "*" }'


def shared_entry(source=".agents/shared/run.md", roles='"*"', dest="references/run.md", extra=""):
    return f'"{dest}" = {{ source = "{source}", roles = {roles}{extra} }}'


class RoleTest(Sandbox):
    def test_a_valid_tree_passes(self):
        self.assert_clean()

    def test_no_role_or_another_key_is_rejected(self):
        self.edit(self.agent(), "role: code-reviewer\n", "")
        self.assert_rejected("frontmatter keys must be exactly name, description, tier, tools, role")
        self.edit(self.agent(), "tier: deep\n", "tier: deep\nrole: code-reviewer\nextra: x\n")
        self.assert_rejected("frontmatter keys must be exactly name, description, tier, tools, role")

    def test_a_role_that_is_not_one_kebab_case_name_is_rejected(self):
        for value in ("code-reviewer, qa-engineer", "", "Code_Reviewer", "code reviewer"):
            with self.subTest(role=value):
                self.edit(self.agent(), "role: code-reviewer", f"role: {value}")
                self.assert_rejected("role must name exactly one role, as one kebab-case name")
                self.edit(self.agent(), f"role: {value}", "role: code-reviewer")

    def test_a_role_with_no_folder_is_rejected(self):
        self.edit(self.agent(), "role: code-reviewer", "role: ghost")
        self.assert_rejected("role `ghost` has no folder .agents/skills/agentic-ghost/")

    def test_a_command_folder_no_agent_names_is_a_command_without_an_agent(self):
        self.assertEqual(fixtures.ROLES["verify"], [])
        self.assert_clean()
        self.assertTrue(self.path(".claude/skills/agentic-verify/SKILL.md").is_file())
        self.assertFalse(self.path(".claude/agents/verify.md").exists())

    def test_two_agents_naming_one_command_folder_are_rejected(self):
        self.edit(self.agent("qa-engineer"), "role: qa-engineer", "role: code-reviewer")
        result = self.assert_rejected("role `code-reviewer` is named by 2 agents; a command holds one agent")
        for name in ("code-reviewer", "qa-engineer"):
            self.assertIn(f".agents/agents/{name}.md: role `code-reviewer` is named by 2 agents", result.stderr)

    def test_a_skill_file_that_leaves_an_agent_out_is_rejected(self):
        for command in ("qa-engineer", "code-reviewer"):
            with self.subTest(command=command):
                path = f".agents/skills/agentic-{command}/SKILL.md"
                self.edit(path, f"`{command}`", "the agent")
                self.assert_rejected(f"never names `{command}`, so the role cannot launch it")
                self.edit(path, "the agent", f"`{command}`")

    def test_the_reviewers_are_refused_the_edit_tool_and_the_others_are_not(self):
        for name in ("code-reviewer", "security-engineer"):
            with self.subTest(agent=name):
                self.write(self.agent(name), fixtures.agent_text(name, name, "deep", "read, search, edit, run", "Judges a change."))
                self.assert_rejected(f".agents/agents/{name}.md: a reviewer never has the `edit` tool")
        self.assert_ok(self.check("--only", "qa-engineer"))

    def test_a_new_agent_named_for_a_reviewer_is_refused_the_edit_tool(self):
        self.write(self.agent("x-reviewer"), fixtures.agent_text("x-reviewer", "x-reviewer", "deep", "read, search, edit", "Judges a change."))
        self.assert_rejected(".agents/agents/x-reviewer.md: a reviewer never has the `edit` tool")

    def test_an_agent_holding_web_and_run_is_refused(self):
        self.edit(self.agent("qa-engineer"), "tools: read, search, edit, run", "tools: read, search, edit, run, web")
        self.assert_rejected(
            ".agents/agents/qa-engineer.md: qa-engineer holds `web` and `run`; a fetched page must never reach an agent that runs commands"
        )

    def test_an_agent_holding_web_and_no_run_passes(self):
        self.edit(self.agent("qa-engineer"), "tools: read, search, edit, run", "tools: read, search, edit, web")
        self.assert_clean()


class NoPerAgentCommandTest(Sandbox):
    def test_only_the_role_folders_are_generated(self):
        skills = {path.name for path in (self.root / ".claude/skills").iterdir()}
        self.assertEqual(skills, {f"agentic-{role}" for role in fixtures.ROLES})
        for name in set(fixtures.AGENT_NAMES) - set(fixtures.ROLES):
            self.assertFalse((self.root / ".claude/skills" / f"agentic-{name}").exists(), name)
            self.assertFalse((self.root / ".agents/skills" / f"agentic-{name}").exists(), name)
        for role in fixtures.ROLES:
            self.assertTrue((self.root / ".claude/skills" / f"agentic-{role}" / "SKILL.md").is_file(), role)

    def test_a_role_folder_reaches_the_user_scope_for_both_tools(self):
        self.assert_ok(self.user())
        for base in (".claude/skills", ".agents/skills"):
            for role in fixtures.ROLES:
                self.assertTrue((self.home / base / f"agentic-{role}" / "SKILL.md").is_file(), (base, role))
        self.assertEqual({p.name for p in (self.home / ".claude/agents").iterdir()}, {f"{n}.md" for n in fixtures.AGENT_NAMES})
        self.assertEqual({p.name for p in (self.home / ".codex/agents").iterdir()}, {f"{n}.toml" for n in fixtures.AGENT_NAMES})


class StalePruneTest(Sandbox):
    OLD = (
        ".claude/skills/agentic-retired/SKILL.md",
        ".claude/skills/agentic-retired/references/x.md",
        ".claude/skills/agentic-former/references/roster.md",
        ".claude/skills/agentic-qa-engineer/references/old.md",
        ".claude/agents/old-agent.md",
        ".codex/agents/old-agent.toml",
    )

    def plant(self, manifest, entries, make):
        listed = json.loads(manifest.read_text(encoding="utf-8"))
        for entry in entries:
            path = make(entry)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("old\n", encoding="utf-8")
        manifest.write_text(json.dumps(sorted(listed + list(entries)), indent=2) + "\n", encoding="utf-8")

    def test_an_old_file_and_the_folders_it_empties_are_deleted_in_the_repository_scope(self):
        self.plant(self.path("harness/generated.json"), self.OLD, lambda rel: self.root / rel)
        self.assert_ok(self.sync())
        for rel in self.OLD:
            self.assertFalse(self.path(rel).exists(), rel)
        self.assertFalse(self.path(".claude/skills/agentic-retired").exists())
        self.assertFalse(self.path(".claude/skills/agentic-former").exists())
        self.assertTrue(self.path(".claude/skills/agentic-qa-engineer/references").is_dir(), "a folder that still holds generated files stays")
        self.assertTrue(self.path(".claude/agents").is_dir())
        self.assertNotIn("old-agent", self.read("harness/generated.json"))
        self.assert_ok(self.check())

    def test_an_old_file_and_the_folders_it_empties_are_deleted_in_the_user_scope(self):
        self.assert_ok(self.user())
        entries = [str(self.home / ".claude" / rel.removeprefix(".claude/")).replace("\\", "/") for rel in self.OLD if rel.startswith(".claude/")]
        entries += [str(self.home / ".codex/agents/old-agent.toml").replace("\\", "/")]
        self.plant(self.home / ".agents/agentic-generated.json", entries, Path)
        self.assert_ok(self.user())
        for entry in entries:
            self.assertFalse(Path(entry).exists(), entry)
        self.assertFalse((self.home / ".claude/skills/agentic-retired").exists())
        self.assertTrue((self.home / ".claude/skills/agentic-qa-engineer/references").is_dir())
        self.assertTrue((self.home / ".claude/agents").is_dir())
        self.assertTrue((self.home / ".codex/agents").is_dir())

    def test_pruning_stops_at_the_target_folder(self):
        tiny = self.root.parent / "tiny"
        write(tiny, ".agents/targets.toml", fixtures.TARGETS.split("[targets.codex]")[0] + "[provenance]\n")
        write(tiny, ".agents/hooks.toml", fixtures.HOOKS)
        write(tiny, "AGENTS.md", "# Handbook\n")
        write(tiny, "harness/generated.json", json.dumps([".claude/skills/agentic-old/references/x.md"]))
        write(tiny, ".claude/skills/agentic-old/references/x.md", "old\n")
        for rel in (".agents/agents", ".agents/skills"):
            (tiny / rel).mkdir(parents=True)
        done = fixtures.sync(tiny, decoy=self.decoy)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertFalse((tiny / ".claude/skills/agentic-old").exists())
        self.assertTrue((tiny / ".claude/skills").is_dir(), "the target folder itself is never removed")


class StaleConfinementTest(Sandbox):
    """NFR-SEC-13: the manifest names what a sync deletes, so a tampered entry deletes nothing outside a generated folder.

    A sync rewrites the manifest, so each test runs the check first, while the planted entries are still listed.
    """

    REFUSED = "listed in the manifest but not in a generated folder, so it is never deleted"
    KEPT = "listed in the manifest but not in a generated folder, so it was not deleted"

    def plant(self, manifest, entries, files):
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        listed = json.loads(manifest.read_text(encoding="utf-8"))
        manifest.write_text(json.dumps(listed + entries, indent=2) + "\n", encoding="utf-8")

    def assert_reported(self, lines, message, names):
        for name in names:
            self.assertTrue(any(message in line and name in line for line in lines.splitlines()), (name, lines))

    def test_entries_outside_the_generated_folders_are_reported_not_deleted_in_the_repository_scope(self):
        files = {
            self.root / "mine/notes.md": "mine\n",
            self.root / ".claude/skills/notmine/x.md": "not under an agentic folder\n",
            self.root / ".claude/agents/sub/x.md": "nested in an agents folder\n",
        }
        names = ["mine/notes.md", ".claude/skills/notmine/x.md", ".claude/agents/sub/x.md", "AGENTS.md"]
        handbook = self.path("AGENTS.md").read_bytes()
        self.plant(self.path("harness/generated.json"), names, files)
        checked = self.check()
        self.assertEqual(checked.returncode, 1, checked.stdout)
        self.assert_reported(checked.stderr, self.REFUSED, names)
        self.assertNotIn("Traceback", checked.stderr)
        done = self.sync()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assert_reported(done.stderr, self.KEPT, names)
        for path, text in files.items():
            self.assertEqual(path.read_text(encoding="utf-8"), text, path)
        self.assertEqual(self.path("AGENTS.md").read_bytes(), handbook)

    def test_a_path_that_climbs_out_of_the_repository_is_reported_not_deleted(self):
        outside = self.root.parent / "escape.txt"
        outside.write_text("outside the repository\n", encoding="utf-8")
        self.plant(self.path("harness/generated.json"), ["../escape.txt"], {})
        checked = self.check()
        self.assertNotIn("Traceback", checked.stderr)
        self.assertEqual(checked.returncode, 1)
        self.assert_reported(checked.stderr, self.REFUSED, ["escape.txt"])
        done = self.sync()
        self.assertNotIn("Traceback", done.stderr)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assert_reported(done.stderr, self.KEPT, ["escape.txt"])
        self.assertEqual(outside.read_text(encoding="utf-8"), "outside the repository\n")

    def test_entries_outside_the_generated_folders_are_reported_not_deleted_in_the_user_scope(self):
        self.assert_ok(self.user())
        settings = jsonfile(self.home / ".claude/settings.json", {"permissions": {"deny": ["Read(./.env)"]}})
        outside = self.home.parent / "escape.txt"
        files = {
            self.home / "secret.txt": "keep\n",
            self.home / "escape.txt": "keep\n",
            self.home / ".claude/skills/notmine/x.md": "keep\n",
            self.home / ".claude/agents/sub/x.md": "keep\n",
            outside: "keep\n",
        }
        entries = [
            (self.home / "secret.txt").as_posix(),
            settings.as_posix(),
            (self.home / ".claude/skills/../../escape.txt").as_posix(),
            (self.home / ".claude/skills/notmine/x.md").as_posix(),
            (self.home / ".claude/agents/sub/x.md").as_posix(),
            (self.home / "../escape.txt").as_posix(),
        ]
        names = ["secret.txt", "settings.json", "escape.txt", "notmine/x.md", "sub/x.md"]
        before = settings.read_bytes()
        self.plant(self.home / ".agents/agentic-generated.json", entries, files)
        checked = self.user("--check")
        self.assertNotIn("Traceback", checked.stderr)
        self.assertEqual(checked.returncode, 1, checked.stdout + checked.stderr)
        self.assert_reported(checked.stderr, self.REFUSED, names)
        done = self.user()
        self.assertNotIn("Traceback", done.stderr)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assert_reported(done.stderr, self.KEPT, names)
        for path, text in files.items():
            self.assertEqual(path.read_text(encoding="utf-8"), text, path)
        self.assertEqual(settings.read_bytes(), before)

    def test_an_entry_reached_through_a_junction_is_not_deleted(self):
        for scope in ("repo", "user"):
            with self.subTest(scope=scope):
                outside = self.root.parent / f"outside-{scope}"
                outside.mkdir()
                (outside / "secret.txt").write_text("outside\n", encoding="utf-8")
                if scope == "user":
                    self.assert_ok(self.user())
                    link, entry = self.home / ".claude/skills/agentic-evil", (self.home / ".claude/skills/agentic-evil/secret.txt").as_posix()
                    manifest, args = self.home / ".agents/agentic-generated.json", ("--scope", "user", "--home", str(self.home))
                else:
                    link, entry = self.root / ".claude/skills/agentic-evil", ".claude/skills/agentic-evil/secret.txt"
                    manifest, args = self.path("harness/generated.json"), ()
                if not make_link(link, outside):
                    self.skipTest("this platform will not create a junction or a symlink here")
                self.plant(manifest, [entry], {})
                checked = self.sync("--check", *args)
                self.assertNotIn("Traceback", checked.stderr)
                self.assertEqual(checked.returncode, 1, checked.stdout + checked.stderr)
                self.assert_reported(checked.stderr, self.REFUSED, ["agentic-evil/secret.txt"])
                done = self.sync(*args)
                self.assertNotIn("Traceback", done.stderr)
                self.assert_reported(done.stderr, self.KEPT, ["agentic-evil/secret.txt"])
                self.assertEqual((outside / "secret.txt").read_text(encoding="utf-8"), "outside\n", "the file behind the junction survives")
                os.rmdir(link) if os.name == "nt" else link.unlink()


class RosterTest(Sandbox):
    EXPECTED = (
        "> Up: [[../SKILL.md]]\n\n# Roster\n\n"
        "| Command | Agent | Tier | Launch it to |\n| :- | :- | :- | :- |\n"
        "| `/agentic-code-reviewer` | `code-reviewer` | deep | Checks a change against its requirements and returns Pass or Fail. |\n"
        "| `/agentic-orchestrate` | `orchestrator` | deep | Splits a request into tasks and launches the agents. |\n"
        "| `/agentic-backend-engineer` | `backend-engineer` | build | Builds one backend task \\| and nothing else. |\n"
        "| `/agentic-qa-engineer` | `qa-engineer` | build | Writes the tests that prove a change meets its requirements. |\n"
        "| `/agentic-verify` | none | - | Launch the verify command. |\n"
    )

    def test_the_roster_sits_in_the_orchestrate_command_in_every_place(self):
        for rel in (
            ".agents/skills/agentic-orchestrate/references/roster.md",
            ".claude/skills/agentic-orchestrate/references/roster.md",
        ):
            self.assertEqual(self.read(rel), self.EXPECTED, rel)

    def test_the_roster_in_the_user_scope_reaches_both_tools(self):
        self.assert_ok(self.user())
        for base in (".claude/skills", ".agents/skills"):
            self.assertEqual((self.home / base / "agentic-orchestrate/references/roster.md").read_text(encoding="utf-8"), self.EXPECTED)

    def test_the_roster_option_prints_the_same_text(self):
        done = self.sync("--roster")
        self.assert_ok(done)
        self.assertEqual(done.stdout.replace("\r\n", "\n"), self.EXPECTED)

    def test_the_roster_is_not_written_in_the_old_folder_and_a_hand_edit_drifts(self):
        self.assertFalse(self.path(".claude/skills/agentic-former").exists())
        path = ".claude/skills/agentic-orchestrate/references/roster.md"
        self.write(path, self.EXPECTED + "| extra |\n")
        self.assert_rejected("out of sync")
        self.assert_ok(self.sync())
        self.assertEqual(self.read(path), self.EXPECTED)


class SharedCopyTest(Sandbox):
    def set_shared(self, entry):
        self.edit(".agents/targets.toml", SHARED_LINE, entry)

    def test_a_copy_is_written_into_every_listed_role_in_every_place_and_scope(self):
        source = self.read(".agents/shared/run.md")
        for role in fixtures.ROLES:
            for base in (".agents/skills", ".claude/skills"):
                self.assertEqual(self.read(f"{base}/agentic-{role}/references/run.md"), source, (role, base))
        self.assert_ok(self.user())
        for role in fixtures.ROLES:
            for base in (".claude/skills", ".agents/skills"):
                self.assertEqual((self.home / base / f"agentic-{role}/references/run.md").read_text(encoding="utf-8"), source)
        listed = json.loads(self.read("harness/generated.json"))
        self.assertIn(".claude/skills/agentic-qa-engineer/references/run.md", listed)
        self.assertIn(".agents/skills/agentic-qa-engineer/references/run.md", listed)
        manifest = json.loads((self.home / ".agents/agentic-generated.json").read_text(encoding="utf-8"))
        self.assertIn((self.home / ".claude/skills/agentic-qa-engineer/references/run.md").as_posix(), manifest)

    def test_a_copy_is_written_with_unix_line_endings(self):
        text = self.read(".agents/shared/run.md").replace("\n", "\r\n")
        self.path(".agents/shared/run.md").write_bytes(text.encode("utf-8"))
        self.assert_ok(self.sync())
        for rel in (".agents/skills/agentic-qa-engineer/references/run.md", ".claude/skills/agentic-qa-engineer/references/run.md"):
            self.assertNotIn(b"\r", self.path(rel).read_bytes(), rel)

    def test_only_the_listed_roles_get_a_copy(self):
        self.set_shared(shared_entry(roles='["qa-engineer", "backend-engineer"]'))
        self.assert_clean()
        self.assertTrue(self.path(".claude/skills/agentic-qa-engineer/references/run.md").exists())
        self.assertTrue(self.path(".claude/skills/agentic-backend-engineer/references/run.md").exists())
        self.assertFalse(self.path(".claude/skills/agentic-orchestrate/references/run.md").exists(), "a role not listed gets no copy, and a stale one is deleted")
        self.assertFalse(self.path(".agents/skills/agentic-orchestrate/references/run.md").exists())

    def test_a_command_without_an_agent_receives_the_copies_for_every_role(self):
        source = self.read(".agents/shared/run.md")
        for base in (".agents/skills", ".claude/skills"):
            self.assertEqual(self.read(f"{base}/agentic-verify/references/run.md"), source, base)
        self.assert_ok(self.user())
        self.assertEqual((self.home / ".claude/skills/agentic-verify/references/run.md").read_text(encoding="utf-8"), source)
        self.set_shared(shared_entry(roles='["qa-engineer", "verify"]'))
        self.assert_clean()
        self.assertTrue(self.path(".claude/skills/agentic-verify/references/run.md").exists())
        self.assertFalse(self.path(".claude/skills/agentic-code-reviewer/references/run.md").exists())

    def test_a_hand_edit_of_a_copy_fails_the_check_and_a_sync_restores_it(self):
        rel = ".claude/skills/agentic-qa-engineer/references/run.md"
        original = self.read(rel)
        self.write(rel, original + "\nA hand edit.\n")
        self.assert_rejected(f"{rel}: out of sync")
        self.assert_ok(self.sync())
        self.assertEqual(self.read(rel), original)
        self.assert_ok(self.check())

    def test_a_hand_edit_of_the_source_reaches_every_copy(self):
        self.edit(".agents/shared/run.md", "The steps every role follows.", "The steps every role follows, changed.")
        self.assert_rejected("out of sync")
        self.assert_ok(self.sync())
        for role in fixtures.ROLES:
            self.assertIn("changed", self.read(f".claude/skills/agentic-{role}/references/run.md"))

    def test_a_removed_entry_deletes_its_copies(self):
        self.edit(".agents/targets.toml", SHARED_LINE + "\n", "")
        self.assert_ok(self.sync())
        for role in fixtures.ROLES:
            for base in (".agents/skills", ".claude/skills"):
                self.assertFalse(self.path(f"{base}/agentic-{role}/references/run.md").exists(), (role, base))
        self.assertTrue(self.path(".claude/skills/agentic-qa-engineer/SKILL.md").exists())

    def test_an_invalid_entry_is_reported_by_name_and_nothing_is_written(self):
        cases = {
            "an unknown role": (shared_entry(roles='["qa-engineer", "ghost"]'), "unknown roles ['ghost']"),
            "a missing source": (shared_entry(source=".agents/shared/nope.md"), "is not a file here"),
            "fewer than two roles": (shared_entry(roles='["qa-engineer"]'), "a shared file serves at least two roles"),
            "no role at all": (shared_entry(roles="[]"), "a shared file serves at least two roles"),
            "roles that are not names": (shared_entry(roles="[1, 2]"), '`roles` must be "*" or a list of role names'),
            "a destination outside references": (shared_entry(dest="scripts/run.md"), "the destination must be references/<name> or assets/<name>"),
            "a destination that climbs": (shared_entry(dest="references/../run.md"), "the destination must be references/<name> or assets/<name>"),
            "the roster destination": (shared_entry(dest="references/roster.md"), "never references/roster.md"),
            "a source that climbs": (shared_entry(source="../run.md"), "`source` must be .agents/shared/<name>.md or a .md file at the repository root"),
            "a source in another folder": (shared_entry(source="docs/run.md"), "`source` must be .agents/shared/<name>.md or a .md file at the repository root"),
            "a source that is not Markdown": (shared_entry(source=".agents/shared/run.txt"), "`source` must be .agents/shared/<name>.md or a .md file at the repository root"),
            "an extra key": (shared_entry(extra=', extra = "x"'), "must be a table with exactly `source` and `roles`"),
        }
        for name, (entry, expected) in cases.items():
            with self.subTest(name):
                self.set_shared(entry)
                before = self.snapshot()
                done = self.sync()
                self.assertEqual(done.returncode, 1, done.stdout)
                self.assertIn(".agents/targets.toml: [shared] `", done.stderr)
                self.assertIn(expected, done.stderr)
                self.assertNotIn("Traceback", done.stderr)
                self.assertEqual({k: v for k, v in self.snapshot().items() if k != ".agents/targets.toml"}, {k: v for k, v in before.items() if k != ".agents/targets.toml"}, "a failed sync writes nothing")
                self.write(".agents/targets.toml", fixtures.TARGETS)

    def test_a_missing_source_makes_no_copy(self):
        self.path(".agents/shared/run.md").unlink()
        self.assert_rejected("[shared] `references/run.md`: the source `.agents/shared/run.md` is not a file here")

    def test_a_symbolic_link_is_not_a_source(self):
        self.edit(".agents/targets.toml", SHARED_LINE, shared_entry(source=".agents/shared/link.md"))
        if not make_link(self.path(".agents/shared/link.md"), self.path(".agents/shared/run.md")):
            self.skipTest("this platform will not create a symbolic link here")
        self.assert_rejected("is not a file here")

    def test_a_root_file_may_be_a_source(self):
        self.write("NOTICES.md", "# Notices\n\nText.\n")
        self.edit(".agents/targets.toml", SHARED_LINE, SHARED_LINE + "\n" + shared_entry(source="NOTICES.md", dest="assets/notices.md"))
        self.assert_clean()
        self.assertEqual(self.read(".claude/skills/agentic-qa-engineer/assets/notices.md"), "# Notices\n\nText.\n")


class SkillReferenceTest(Sandbox):
    def test_a_reference_passes_only_when_it_is_generated(self):
        self.write(".agents/skills/agentic-qa-engineer/SKILL.md", fixtures.skill_text("qa-engineer", "\nRead `references/run.md` first.\n"))
        self.assert_clean()

    def test_a_reference_to_a_file_no_entry_generates_is_rejected(self):
        self.edit(".agents/targets.toml", SHARED_LINE, shared_entry(roles='["qa-engineer", "backend-engineer"]'))
        self.write(".agents/skills/agentic-orchestrate/SKILL.md", fixtures.skill_text("orchestrate", "\nRead `references/run.md` first.\n"))
        self.assert_rejected("agentic-orchestrate/SKILL.md: names `references/run.md`, which is not in the skill folder")

    def test_a_reference_to_a_missing_file_is_rejected(self):
        self.write(".agents/skills/agentic-qa-engineer/SKILL.md", fixtures.skill_text("qa-engineer", "\nRead `references/missing.md`.\n"))
        self.assert_rejected("agentic-qa-engineer/SKILL.md: names `references/missing.md`, which is not in the skill folder")

    def test_the_roster_is_a_reference_the_orchestrate_command_may_name(self):
        self.write(".agents/skills/agentic-orchestrate/SKILL.md", fixtures.skill_text("orchestrate", "\nSee `references/roster.md`.\n"))
        self.assert_clean()


class SecurityFolderTest(Sandbox):
    ROW = "| `awareness.rules.md` | a row |\n"

    def readme(self, rows, *entries):
        self.write("security/README.md", f"# Security\n\n| Rule | Note |\n| :- | :- |\n{rows}\n{fixtures.fence(*entries)}")

    def test_a_rule_in_the_security_folder_is_a_known_standard_name(self):
        self.edit(self.agent(), "- The brief.", "- The brief and `awareness.rules.md`.")
        self.assert_rejected("names `awareness.rules.md`, which is not in this repository's standard and is not an alias")
        self.write("security/awareness.rules.md", "# Awareness\n")
        self.readme(self.ROW, fixtures.bib("security_awareness_rules", carried=None, note=None))
        self.assert_clean()

    def test_a_security_rule_with_no_row_or_citation_is_rejected(self):
        self.write("security/awareness.rules.md", "# Awareness\n")
        self.readme("")
        result = self.assert_rejected("security/README.md: has no row for `awareness.rules.md`")
        self.assertIn("security/README.md: has no citation keyed `security_awareness_rules`", result.stderr)


class BudgetTest(Sandbox):
    def handbook(self, length):
        text = self.read("AGENTS.md")
        return text + "x" * (length - len(text) - 1) + "\n"

    def test_the_handbook_at_the_character_budget_passes(self):
        self.write("AGENTS.md", self.handbook(10000))
        self.assertEqual(len(self.read("AGENTS.md")), 10000)
        self.assert_ok(self.check())

    def test_a_handbook_over_the_character_budget_fails(self):
        self.write("AGENTS.md", self.handbook(10001))
        self.assert_rejected("AGENTS.md: 10001 characters, over the budget of 10000")

    def test_a_claude_file_over_the_character_budget_fails(self):
        self.write("CLAUDE.md", "x" * 10001)
        self.assert_rejected("CLAUDE.md: 10001 characters, over the budget of 10000")

    def test_a_handbook_over_the_line_budget_fails(self):
        self.write("AGENTS.md", self.read("AGENTS.md") + "a\n" * 150)
        self.assert_rejected("AGENTS.md: ")
        self.assertIn("over the budget of 150", self.check().stderr)


class ProvenanceTest(Sandbox):
    LICENSE = "Permission is granted.\nNo warranty.\n"

    def digest(self, text):
        return hashlib.sha256((text.rstrip("\n") + "\n").encode("utf-8")).hexdigest()

    def notices(self, *sections):
        body = "".join(f"## {title}\n\n{text}\n" for title, text in sections)
        self.write("THIRD_PARTY_NOTICES.md", f"# Third party\n\n{body}")

    def pin(self, **pins):
        lines = "".join(f'"{title}" = "{value}"\n' for title, value in pins.items())
        self.edit(".agents/targets.toml", "[provenance]\n", "[provenance]\n" + lines)

    def block(self, text=None):
        return f"```text\n{self.LICENSE if text is None else text}```\n"

    def test_a_matching_block_passes(self):
        self.pin(Lib=self.digest(self.LICENSE))
        self.notices(("Lib", self.block()))
        self.assert_ok(self.check())

    def test_the_pin_ignores_the_line_endings_of_the_file(self):
        self.pin(Lib=self.digest(self.LICENSE))
        self.write("THIRD_PARTY_NOTICES.md", f"# Third party\n\n## Lib\n\n{self.block()}".replace("\n", "\r\n"))
        self.assert_ok(self.check())

    def test_one_changed_byte_fails(self):
        self.pin(Lib=self.digest(self.LICENSE))
        self.notices(("Lib", self.block(self.LICENSE.replace("granted", "grantee"))))
        self.assert_rejected("THIRD_PARTY_NOTICES.md: the license block of `Lib` does not match its pinned hash")

    def test_a_block_with_no_pin_fails(self):
        self.notices(("Lib", self.block()))
        self.assert_rejected("THIRD_PARTY_NOTICES.md: the section `Lib` holds a license block with no pin in [provenance]")

    def test_a_pin_with_no_section_fails(self):
        self.pin(Lib=self.digest(self.LICENSE))
        self.notices(("Other", "Text only.\n"))
        self.assert_rejected("THIRD_PARTY_NOTICES.md: has no section `Lib`, which [provenance] pins")

    def test_two_blocks_fail(self):
        self.pin(Lib=self.digest(self.LICENSE))
        self.notices(("Lib", self.block() + "\n" + self.block()))
        self.assert_rejected("the section `Lib` must hold exactly one fenced license block")

    def test_no_block_fails(self):
        self.pin(Lib=self.digest(self.LICENSE))
        self.notices(("Lib", "Just text.\n"))
        self.assert_rejected("the section `Lib` must hold exactly one fenced license block")

    def test_a_malformed_pin_fails(self):
        for value in ("not-a-digest", self.digest(self.LICENSE).upper(), self.digest(self.LICENSE)[:-1]):
            with self.subTest(value=value):
                self.write(".agents/targets.toml", fixtures.TARGETS)
                self.pin(Lib=value)
                self.notices(("Lib", self.block()))
                self.assert_rejected(".agents/targets.toml: [provenance] `Lib`: must be a lowercase sha256 hex digest")


if __name__ == "__main__":
    unittest.main(verbosity=1)
