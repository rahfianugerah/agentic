"""Tests for scripts/harness/standard.py: The index of standard files, the aliases, the floor, and the engine files. Every folder is temporary; nothing reads or writes the real home or report folder.

Run: python -m unittest test_standard_index
"""

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import standard  # noqa: E402
from fixtures import CANARY, StandardFixture  # noqa: E402

FLOOR = ["data.rules.md", "env.rules.md", "secret.rules.md", "security.rules.md"]
ENGINE_NAMES = ["report.rules.md", "report.template.md", "run-report.template.md", "harness/README.md"]


class IndexTest(StandardFixture):
    def index(self, root=None):
        return standard.index(standard.DiskTree(root or self.project))

    def test_only_standard_suffixes_and_templates_are_indexed(self):
        for rel in ("a.rules.md", "b.component.md", "c.cloud.md", "d.backend.md", "e.frontend.md", "f.automation.md", "g.template.md", "eslint.config.template.js"):
            self.put(self.project / rel)
        for rel in ("notes.md", "README.md", "script.py", "x.rules.txt"):
            self.put(self.project / rel)
        chosen, shadowed = self.index()
        self.assertEqual(sorted(chosen), ["a.rules.md", "b.component.md", "c.cloud.md", "d.backend.md", "e.frontend.md", "eslint.config.template.js", "f.automation.md", "g.template.md"])
        self.assertEqual(shadowed, [])

    def test_a_design_file_is_a_standard_file(self):
        self.put(self.project / "rules" / "ui.design.md")
        self.assertEqual(self.index()[0], {"ui.design.md": "rules/ui.design.md"})
        self.assertTrue(standard.is_standard_name("ui.design.md"))

    def test_is_standard_name_follows_the_suffix_table_and_the_template_mark(self):
        for name in ("a.rules.md", "b.component.md", "c.cloud.md", "d.backend.md", "e.frontend.md", "f.automation.md", "g.design.md", "x.template.md", "eslint.config.template.js"):
            with self.subTest(name=name):
                self.assertTrue(standard.is_standard_name(name))
        for name in ("notes.md", "README.md", "script.py", "x.rules.txt", "rules.md", "a.design.txt"):
            with self.subTest(name=name):
                self.assertFalse(standard.is_standard_name(name))

    def test_an_unreadable_folder_is_an_error_naming_it(self):
        self.put(self.project / "rules" / "a.rules.md")
        genuine = os.scandir

        def fake(path):
            if Path(path).name == "rules":
                raise PermissionError("denied")
            return genuine(path)

        with mock.patch.object(standard.os, "scandir", fake):
            message = self.refused(self.index)
        self.assertEqual(message, "a folder of the standard could not be read: rules")

    def test_an_unreadable_nested_folder_is_named_from_the_root_and_the_root_by_its_name(self):
        self.put(self.project / "docs" / "deep" / "a.rules.md")
        genuine = os.scandir

        def blocking(name):
            def fake(path):
                if Path(path).name == name:
                    raise PermissionError("denied")
                return genuine(path)

            return fake

        with mock.patch.object(standard.os, "scandir", blocking("deep")):
            message = self.refused(self.index)
        self.assertEqual(message, "a folder of the standard could not be read: docs/deep")
        with mock.patch.object(standard.os, "scandir", blocking(self.project.name)):
            message = self.refused(self.index)
        self.assertEqual(message, f"a folder of the standard could not be read: {self.project.name}")
        self.assertNotIn(str(self.tmp), message)

    def test_rules_folder_beats_shallower_then_shallower_beats_deeper(self):
        self.put(self.project / "a.rules.md")
        self.put(self.project / "rules" / "a.rules.md")
        self.put(self.project / "x" / "b.rules.md")
        self.put(self.project / "x" / "y" / "b.rules.md")
        self.put(self.project / "rules" / "c.rules.md")
        self.put(self.project / "docs" / "rules" / "c.rules.md")
        chosen, shadowed = self.index()
        self.assertEqual(chosen["a.rules.md"], "rules/a.rules.md")
        self.assertEqual(chosen["b.rules.md"], "x/b.rules.md")
        self.assertEqual(chosen["c.rules.md"], "rules/c.rules.md")
        self.assertEqual(shadowed, ["a.rules.md", "docs/rules/c.rules.md", "x/y/b.rules.md"])

    def test_the_loser_is_reported_in_shadowed(self):
        self.own_standard(a="x\n")
        self.put(self.project / "old" / "a.rules.md")
        result, _ = self.resolve()
        self.assertEqual(result["shadowed"], [(self.project / "old" / "a.rules.md").as_posix()])
        self.assertEqual(result["files"]["a.rules.md"], (self.project / "rules" / "a.rules.md").as_posix())

    def test_skipped_folders_are_not_indexed(self):
        for folder in standard.SKIP_DIRS:
            self.put(self.project / folder / "hidden.rules.md")
        self.put(self.project / "rules" / "seen.rules.md")
        self.assertEqual(sorted(self.index()[0]), ["seen.rules.md"])

    def test_a_link_inside_the_standard_is_never_indexed(self):
        outside = self.tmp / "outside"
        self.put(outside / "evil.rules.md")
        self.put(self.project / "rules" / "real.rules.md")
        self.link(self.project / "rules" / "linked", outside)
        self.assertEqual(sorted(self.index()[0]), ["real.rules.md"])

    def test_a_file_link_inside_the_standard_is_never_indexed(self):
        target = self.put(self.tmp / "outside.rules.md")
        self.put(self.project / "rules" / "real.rules.md")
        self.link(self.project / "rules" / "flink.rules.md", target)
        self.assertEqual(sorted(self.index()[0]), ["real.rules.md"])

    def test_a_file_whose_realpath_is_outside_the_root_is_skipped(self):
        self.put(self.project / "rules" / "leak.rules.md")
        self.put(self.project / "rules" / "real.rules.md")
        genuine = os.path.realpath

        def fake(path, *args, **kwargs):
            return str(self.tmp / "elsewhere" / "leak.rules.md") if str(path).endswith("leak.rules.md") else genuine(path, *args, **kwargs)

        with mock.patch.object(standard.os.path, "realpath", fake):
            self.assertEqual(sorted(self.index()[0]), ["real.rules.md"])

    def test_nesting_deeper_than_8_folders_raises_without_file_content(self):
        deep = self.project.joinpath(*"abcdefgh")
        self.put(deep / "ok.rules.md", CANARY)
        self.assertEqual(sorted(self.index()[0]), ["ok.rules.md"])
        self.put(deep / "i" / "too-deep.rules.md", CANARY)
        message = self.refused(self.index)
        self.assertIn("nested deeper than 8 folders", message)
        self.assertNotIn(CANARY, message)

    def test_more_than_5000_entries_raise_without_file_content(self):
        many = self.project / "many"
        many.mkdir()
        for number in range(4999):
            (many / f"f{number}.txt").touch()
        self.put(many / "last.rules.md", CANARY)
        # One folder at the root plus 5,000 files inside it: 5,001 entries.
        message = self.refused(self.index)
        self.assertIn("more than 5000 entries", message)
        self.assertNotIn(CANARY, message)

    def test_exactly_5000_entries_are_allowed(self):
        many = self.project / "many"
        many.mkdir()
        for number in range(4999):
            (many / f"f{number}.txt").touch()
        self.assertEqual(self.index()[0], {})


class AliasAndMissingTest(StandardFixture):
    def test_auth_maps_to_sso_when_only_sso_exists(self):
        self.own_standard(sso="x\n")
        result, _ = self.resolve()
        self.assertEqual(result["aliases"], {"auth.rules.md": "sso.rules.md"})
        self.assertEqual(result["files"]["auth.rules.md"], result["files"]["sso.rules.md"])
        self.assertNotIn("auth.rules.md", result["missing"])

    def test_both_present_gives_no_alias(self):
        self.own_standard(sso="x\n", auth="y\n")
        result, _ = self.resolve()
        self.assertEqual(result["aliases"], {})
        self.assertTrue(result["files"]["auth.rules.md"].endswith("rules/auth.rules.md"))

    def test_an_alias_names_only_what_the_engine_has(self):
        (self.engine / "rules" / "auth.rules.md").unlink()
        self.own_standard(sso="x\n")
        result, _ = self.resolve()
        self.assertEqual(result["aliases"], {})
        self.assertNotIn("auth.rules.md", result["files"])

    def test_missing_lists_engine_names_the_standard_lacks(self):
        self.own_standard(agent="x\n")
        result, _ = self.resolve()
        self.assertEqual(result["missing"], ["auth.rules.md", "commit.rules.md", "docs.rules.md"])

    def test_missing_leaves_out_the_floor_aliased_names_and_engine_files(self):
        self.own_standard(sso="x\n")
        missing = self.resolve()[0]["missing"]
        for name in ("security.rules.md", "env.rules.md", "secret.rules.md", "data.rules.md", "auth.rules.md", "report.rules.md", "report.template.md", "run-report.template.md", "README.md"):
            self.assertNotIn(name, missing)


class FloorAndEngineTest(StandardFixture):
    def targets(self, text):
        self.put(self.engine / ".agents" / "targets.toml", text)

    def test_the_floor_comes_from_the_engine_even_when_the_project_has_its_own_file(self):
        self.own_standard(security="project\n")
        result, _ = self.resolve()
        self.assertEqual(sorted(result["floor"]), FLOOR)
        self.assertEqual(result["floor"]["security.rules.md"], (self.engine / "rules" / "security.rules.md").as_posix())
        self.assertEqual(result["files"]["security.rules.md"], (self.project / "rules" / "security.rules.md").as_posix())
        for name in FLOOR:
            self.assertNotIn(name, result["missing"])

    def test_every_rule_file_in_the_engine_security_folder_is_in_the_floor_from_the_engine(self):
        for name in ("xss", "sqli"):
            self.put(self.engine / "security" / f"{name}.rules.md")
        self.put(self.engine / "security" / "README.md")
        self.put(self.engine / "security" / "notes.component.md")
        other = self.home / "other"
        self.put(other / "rules" / "agent.rules.md")
        self.put(other / "rules" / "xss.rules.md", "loosened\n")
        self.own_standard(agent="x\n", xss="project\n")
        for result in (self.resolve()[0], self.resolve(standard=other)[0]):
            self.assertEqual(sorted(result["floor"]), sorted(FLOOR + ["sqli.rules.md", "xss.rules.md"]))
            for name in ("xss", "sqli"):
                self.assertEqual(result["floor"][f"{name}.rules.md"], (self.engine / "security" / f"{name}.rules.md").as_posix())
                self.assertNotIn(f"{name}.rules.md", result["missing"])
            for name in ("README.md", "notes.component.md"):
                self.assertNotIn(name, result["floor"])
        self.assertEqual(self.resolve()[0]["files"]["xss.rules.md"], (self.project / "rules" / "xss.rules.md").as_posix())

    def test_a_security_rule_sharing_a_name_with_another_engine_file_is_refused_naming_both_paths(self):
        for other, name in (("rules", "xss.rules.md"), ("component", "xss.rules.md"), ("rules", "env.rules.md")):
            with self.subTest(other=other, name=name):
                self.put(self.engine / "security" / name)
                self.put(self.engine / other / name)
                message = self.refused(self.resolve)
                self.assertIn(f"security/{name}", message)
                self.assertIn(f"{other}/{name}", message)
                (self.engine / "security" / name).unlink()
                if name != "env.rules.md":
                    (self.engine / other / name).unlink()
        self.assertEqual(sorted(self.resolve()[0]["floor"]), FLOOR)

    def test_an_engine_without_a_security_folder_has_the_four_floor_names_only(self):
        result, _ = self.resolve()
        self.assertFalse((self.engine / "security").exists())
        self.assertEqual(sorted(result["floor"]), FLOOR)

    def test_a_missing_floor_file_is_an_error_naming_it(self):
        for name in FLOOR:
            with self.subTest(name=name):
                (self.engine / "rules" / name).rename(self.engine / "rules" / "moved.txt")
                self.assertEqual(self.refused(self.resolve), f"floor file not found in the engine: {name}")
                (self.engine / "rules" / "moved.txt").rename(self.engine / "rules" / name)
        self.assertEqual(sorted(self.resolve()[0]["floor"]), FLOOR)

    def test_the_floor_is_the_engines_even_under_the_standard_flag(self):
        other = self.home / "other"
        self.put(other / "rules" / "agent.rules.md")
        self.put(other / "rules" / "security.rules.md", "loosened\n")
        result, _ = self.resolve(standard=other)
        self.assertEqual(result["source"], "flag")
        self.assertEqual(result["floor"]["security.rules.md"], (self.engine / "rules" / "security.rules.md").as_posix())
        (self.engine / "rules" / "env.rules.md").unlink()
        self.put(other / "rules" / "env.rules.md")
        self.assertEqual(self.refused(self.resolve, standard=other), "floor file not found in the engine: env.rules.md")

    def test_the_fixed_lists_hold_the_engine_names_and_the_one_alias(self):
        self.assertEqual(list(standard.ENGINE_NAMES), ENGINE_NAMES)
        self.assertEqual(standard.ALIASES, {"auth.rules.md": ("sso.rules.md",)})
        self.assertEqual(sorted(standard.FLOOR_NAMES), FLOOR)

    def test_a_targets_file_cannot_change_the_engine_names_or_the_aliases(self):
        self.targets('[standard]\nengine = ["extra.template.md"]\n[standard.aliases]\n"x.rules.md" = ["y.rules.md"]\n')
        self.own_standard(sso="x\n", y="y\n")
        result, _ = self.resolve()
        self.assertEqual(sorted(result["engine"]), sorted(ENGINE_NAMES))
        self.assertEqual(result["aliases"], {"auth.rules.md": "sso.rules.md"})

    def test_a_malformed_targets_file_does_not_stop_a_resolve(self):
        self.targets("[standard\n")
        self.assertEqual(sorted(self.resolve()[0]["floor"]), FLOOR)

    def test_the_engine_files_are_resolved_through_the_index_and_by_path(self):
        engine = self.resolve()[0]["engine"]
        self.assertEqual(sorted(engine), sorted(ENGINE_NAMES))
        self.assertEqual(engine["report.rules.md"], (self.engine / "rules" / "report.rules.md").as_posix())
        self.assertEqual(engine["harness/README.md"], (self.engine / "harness" / "README.md").as_posix())

    def test_a_missing_engine_file_warns(self):
        (self.engine / "template" / "run-report.template.md").unlink()
        (self.engine / "harness" / "README.md").unlink()
        result, _ = self.resolve()
        self.assertIn("engine file not found: run-report.template.md", result["warnings"])
        self.assertIn("engine file not found: harness/README.md", result["warnings"])
        self.assertNotIn("run-report.template.md", result["engine"])

    def test_a_project_that_is_the_engine_resolves_itself(self):
        (self.engine / ".git").mkdir()
        result, _ = self.resolve(project=self.engine)
        self.assertEqual(result["source"], "self")
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["engine"]["harness/README.md"], (self.engine / "harness" / "README.md").as_posix())

    def test_memory_index_is_the_file_or_null(self):
        self.own_standard(a="x\n")
        self.assertIsNone(self.resolve()[0]["memory_index"])
        self.put(self.project / "memory" / "README.md")
        self.assertEqual(self.resolve()[0]["memory_index"], (self.project / "memory" / "README.md").as_posix())


if __name__ == "__main__":
    unittest.main()
