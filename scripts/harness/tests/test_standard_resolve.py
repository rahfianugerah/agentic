"""Tests for scripts/harness/standard.py: Where a run's standard comes from: the slug, the project, the source, the imports, and the smoke runs. Every folder is temporary; nothing reads or writes the real home or report folder.

Run: python -m unittest test_standard_resolve
"""

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import standard  # noqa: E402
from fixtures import StandardFixture  # noqa: E402


class ValidationTest(StandardFixture):
    def test_valid_slugs(self):
        for slug in ("a-b", "a-b-c-d-e-f", "ab-12", "request-slug"):
            with self.subTest(slug=slug):
                self.assertEqual(standard.valid(standard.SLUG, slug, "the slug"), slug)

    def test_invalid_slugs(self):
        for slug in ("smoke", "a-b-c-d-e-f-g", "Ab-cd", "a--b", "../x", "a b", "", "-a-b", "a-b-", "a_b"):
            with self.subTest(slug=slug):
                self.assertEqual(self.refused(self.resolve, slug=slug), "the slug is not valid")

    def test_the_slug_is_refused_on_the_command_line_with_nothing_written(self):
        done = self.cli("--slug", "smoke")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: the slug is not valid"), done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertFalse((self.engine / "report").exists())

    def test_project_patterns(self):
        for name in (".", "..", "", "x" * 101, "a b", "a/b", "a$b"):
            with self.subTest(name=name):
                self.assertEqual(self.refused(standard.valid, standard.PROJECT, name, "the project folder name"), "the project folder name is not valid")
        self.assertEqual(standard.valid(standard.PROJECT, "x" * 100, "p"), "x" * 100)

    def test_a_project_folder_with_a_space_or_101_characters_is_refused(self):
        for name in ("my proj", "x" * 101):
            folder = self.home / "work" / name
            folder.mkdir()
            with self.subTest(name=name):
                self.assertEqual(self.refused(self.resolve, project=folder), "the project folder name is not valid")

    def test_a_drive_root_has_no_valid_project_name(self):
        self.assertEqual(self.refused(standard.find_project, Path(self.tmp.anchor), self.home), "the project folder name is not valid")

    def test_the_root_base_name_is_the_project(self):
        sub = self.project / "src" / "deep"
        sub.mkdir(parents=True)
        (self.project / ".git").mkdir()
        result, folder = self.resolve(project=sub)
        self.assertEqual(result["project"], "proj")
        self.assertEqual(result["project_root"], self.project.as_posix())
        self.assertEqual(folder, self.reports / "proj")

    def test_the_walk_up_never_picks_the_home_folder_or_an_ancestor(self):
        (self.home / ".git").mkdir()
        (self.tmp / ".git").mkdir()
        result, _ = self.resolve()
        self.assertEqual(result["project_root"], self.project.as_posix())
        self.assertEqual(result["project"], "proj")

    def test_the_nearest_git_folder_wins(self):
        (self.home / "work" / ".git").mkdir()
        (self.project / ".git").mkdir()
        sub = self.project / "a"
        sub.mkdir()
        self.assertEqual(self.resolve(project=sub)[0]["project_root"], self.project.as_posix())

    def test_nearest_repo_returns_the_nearest_git_folder_below_home(self):
        (self.home / "work" / ".git").mkdir()
        sub = self.project / "a" / "b"
        sub.mkdir(parents=True)
        self.assertEqual(standard.nearest_repo(sub, self.home), self.home / "work")
        (self.project / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
        self.assertEqual(standard.nearest_repo(sub, self.home), self.project)

    def test_nearest_repo_is_none_without_a_git_folder_below_home(self):
        sub = self.project / "a"
        sub.mkdir()
        self.assertIsNone(standard.nearest_repo(sub, self.home))
        (self.home / ".git").mkdir()
        self.assertIsNone(standard.nearest_repo(sub, self.home), "the home folder is never a project")
        self.assertIsNone(standard.nearest_repo(self.home, self.home))


class SourceTest(StandardFixture):
    def test_the_flag_beats_self_beats_imports_beats_agentic(self):
        other = self.home / "other"
        self.put(other / "rules" / "agent.rules.md")
        std = self.shared()
        self.put(self.project / "standard.toml", "")
        self.claude(f"@{std}")
        result, _ = self.resolve(standard=other)
        self.assertEqual((result["source"], result["standard_root"]), ("flag", other.as_posix()))
        result, _ = self.resolve()
        self.assertEqual(result["source"], "self")
        (self.project / "standard.toml").unlink()
        result, _ = self.resolve()
        self.assertEqual((result["source"], result["standard_root"]), ("import", std.as_posix()))
        (self.project / "CLAUDE.md").unlink()
        result, _ = self.resolve()
        self.assertEqual((result["source"], result["standard_root"]), ("agentic", self.engine.as_posix()))

    def test_the_standard_flag_at_a_file_is_refused(self):
        target = self.put(self.home / "afile")
        self.assertEqual(self.refused(self.resolve, standard=target), "--standard is not a folder")
        self.assertEqual(self.refused(self.resolve, standard=self.home / "missing"), "--standard is not a folder")

    def test_the_standard_flag_at_a_link_is_refused(self):
        real = self.shared()
        self.link(self.home / "alias", real)
        self.assertEqual(self.refused(self.resolve, standard=self.home / "alias"), "--standard is not a folder")

    def test_self_with_standard_toml_alone(self):
        self.put(self.project / "standard.toml", 'reply_language = "English"\n')
        result, _ = self.resolve()
        self.assertEqual(result["source"], "self")
        self.assertEqual(result["standard_root"], self.project.as_posix())

    def test_self_with_one_rule_file_alone(self):
        self.own_standard(x="x\n")
        self.assertEqual(self.resolve()[0]["source"], "self")

    def test_an_empty_rules_folder_is_not_a_standard(self):
        (self.project / "rules").mkdir()
        self.put(self.project / "rules" / "notes.md")
        self.assertEqual(self.resolve()[0]["source"], "agentic")

    def test_an_empty_project_falls_back_to_agentic(self):
        result, _ = self.resolve()
        self.assertEqual((result["source"], result["via"]), ("agentic", None))
        self.assertEqual(result["standard_root"], self.engine.as_posix())


class ImportTest(StandardFixture):
    def test_an_import_walks_up_from_a_file_to_the_standard(self):
        std = self.shared()
        self.claude(f"@{std / 'rules' / 'agent.rules.md'}")
        result, _ = self.resolve()
        self.assertEqual((result["source"], result["standard_root"]), ("import", std.as_posix()))
        self.assertTrue(result["via"].startswith("CLAUDE.md:1 @"), result["via"])

    def test_a_relative_bullet_import_with_trailing_punctuation(self):
        std = self.shared()
        self.claude("# Title", "", "- @../../shared/std.")
        result, _ = self.resolve()
        self.assertEqual((result["source"], result["standard_root"]), ("import", std.as_posix()))
        self.assertTrue(result["via"].startswith("CLAUDE.md:3 @"), result["via"])

    def test_claude_md_is_read_before_agents_md(self):
        first, second = self.shared("first"), self.shared("second")
        self.claude(f"@{first}")
        self.claude(f"@{second}", name="AGENTS.md")
        self.assertEqual(self.resolve()[0]["standard_root"], first.as_posix())

    def test_agents_md_is_used_when_claude_md_names_nothing_usable(self):
        std = self.shared()
        self.claude("@nowhere/at/all")
        self.claude(f"@{std}", name="AGENTS.md")
        result, _ = self.resolve()
        self.assertEqual((result["source"], result["via"].split(":")[0]), ("import", "AGENTS.md"))

    def test_an_at_line_inside_a_fence_is_ignored(self):
        std = self.shared()
        for fence in ("```", "~~~~"):
            with self.subTest(fence=fence):
                self.claude(fence, f"@{std}", fence)
                self.assertEqual(self.resolve()[0]["source"], "agentic")
        self.claude("```", "code", "```", f"@{std}")
        self.assertEqual(self.resolve()[0]["source"], "import")

    def test_a_line_over_512_characters_is_ignored(self):
        std = self.shared()
        self.claude(f"@{std}" + " " * 600)
        self.assertEqual(self.resolve()[0]["source"], "agentic")
        self.claude(f"@{std}" + " " * 10)
        self.assertEqual(self.resolve()[0]["source"], "import")

    def test_a_file_over_256_kb_warns_and_gives_no_imports(self):
        std = self.shared()
        self.claude(f"@{std}", "x" * (256 * 1024 + 10))
        result, _ = self.resolve()
        self.assertEqual(result["source"], "agentic")
        self.assertIn("CLAUDE.md is over 256 KB, so its imports were not read", result["warnings"])

    def test_a_missing_target_is_ignored(self):
        self.claude(f"@{self.home / 'shared' / 'absent'}", "@missing/relative")
        self.assertEqual(self.resolve()[0]["source"], "agentic")

    def test_a_tilde_path_is_expanded(self):
        std = self.shared()
        self.claude("@~/shared/std")
        with mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)}):
            result, _ = self.resolve()
        self.assertEqual((result["source"], result["standard_root"]), ("import", std.as_posix()))

    def test_an_import_outside_home_is_ignored(self):
        outside = self.tmp / "outside" / "std"
        self.put(outside / "rules" / "agent.rules.md")
        self.claude(f"@{outside}")
        self.assertEqual(self.resolve()[0]["source"], "agentic")

    def test_a_dotdot_that_escapes_home_is_ignored(self):
        outside = self.tmp / "outside" / "std"
        self.put(outside / "rules" / "agent.rules.md")
        self.claude("@../../../outside/std")
        self.assertEqual(self.resolve()[0]["source"], "agentic")

    def test_the_walk_up_never_returns_the_home_folder(self):
        self.put(self.home / "standard.toml", "")
        self.put(self.home / "rules" / "x.rules.md")
        self.put(self.home / "work" / "notes.md")
        self.claude(f"@{self.home / 'work' / 'notes.md'}", f"@{self.home}")
        self.assertEqual(self.resolve()[0]["source"], "agentic")

    def test_a_link_in_an_import_path_is_ignored(self):
        std = self.shared()
        self.link(self.home / "alias", std)
        self.claude(f"@{self.home / 'alias'}")
        self.assertEqual(self.resolve()[0]["source"], "agentic")
        self.claude(f"@{self.home / 'alias' / 'rules' / 'agent.rules.md'}")
        self.assertEqual(self.resolve()[0]["source"], "agentic")


class SmokeTest(StandardFixture):
    def test_a_docs_standard_shaped_project_resolves_to_itself_with_the_alias(self):
        docs = self.home / "work" / "docs-standard"
        self.put(docs / "standard.toml", 'reply_language = "English"\nai_attribution = "trailer"\n')
        self.put(docs / "rules" / "sso.rules.md")
        self.put(docs / "rules" / "docs.rules.md")
        self.put(docs / "memory" / "README.md")
        result, folder = self.resolve(project=docs)
        self.assertEqual((result["source"], result["project"]), ("self", "docs-standard"))
        self.assertEqual(result["aliases"], {"auth.rules.md": "sso.rules.md"})
        self.assertEqual(sorted(result["floor"]), ["data.rules.md", "env.rules.md", "secret.rules.md", "security.rules.md"])
        self.assertEqual(result["reply_language"]["value"], "English")
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["memory_index"], (docs / "memory" / "README.md").as_posix())
        self.assertEqual(folder, self.reports / "docs-standard")

    def test_an_empty_folder_resolves_to_agentic(self):
        empty = self.home / "work" / "empty"
        empty.mkdir()
        result, _ = self.resolve(project=empty)
        self.assertEqual((result["source"], result["standard_root"]), ("agentic", self.engine.as_posix()))
        self.assertEqual(result["warnings"], [])


if __name__ == "__main__":
    unittest.main()
