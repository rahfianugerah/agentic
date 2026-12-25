"""Tests for the content and citation checks of sync_agents.py, citations.py, and user_hooks.py (T-04, T-37) and the self-test of check_docs.py (T-02).

Every case runs `sync_agents.py --check` against a fixture tree built in code; a passing fixture and a failing one for each rule.
"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import citations  # noqa: E402
import fixtures  # noqa: E402
from fixtures import CHECK_DOCS, Sandbox, bib, fence  # noqa: E402

ADAPTED = "Adapted for this repository by rahfianugerah"
PLUGIN_FILE = "https://github.com/cursor/plugins/blob/main/pstack/agents/some-agent.md"
SHARED = '"references/run.md" = { source = ".agents/shared/run.md", roles = "*" }'
QA = ".agents/skills/agentic-qa-engineer"
ENG = ".agents/skills/agentic-backend-engineer"
STACK_WORDS = (
    "fastapi pydantic sqlalchemy alembic postgresql postgres heroui tanstack tailwind vitest vite playwright pytest ruff mypy locust lighthouse "
    "testcontainers axios uvicorn gcloud asia-southeast1"
).split() + ["cloud run", "cloud build", "cloud sql", "artifact registry"]


def third(key, **fields):
    """A third-party entry that is complete and correct, unless a field is overridden."""
    return bib(key, **{"author": "Lauren Tan", "note": ADAPTED, "url": PLUGIN_FILE, **fields})


class Checks(Sandbox):
    """A fixture tree with a few standard files, and helpers that add a line, a reference, or a citation file."""

    def setUp(self):
        super().setUp()
        self.write("rules/codes.rules.md", "# Codes\n")
        self.write("component/backend/testing.backend.md", "# Testing\n")
        self.write("template/x.template.md", "# Template\n")

    def add(self, rel, text):
        """Append to a file, after a blank line."""
        return self.write(rel, self.read(rel) + "\n" + text)

    def add_to_agent(self, text, name="code-reviewer"):
        return self.add(self.agent(name), text)

    def cite(self, role, *entries):
        self.write(f".agents/skills/agentic-{role}/references/citations.md", "# Citations\n\n" + fence(*entries))

    def reference(self, role, name, text, carried=True):
        """A hand-written file in a role folder, carried by the role's citation file unless told otherwise."""
        self.write(f".agents/skills/agentic-{role}/{name}", text)
        if carried:
            self.cite(role, bib("cite_" + role.replace("-", "_"), carried=f"SKILL.md, {name}"))

    def assert_finding(self, expected, *args):
        lines = self.findings(*args)
        self.assertTrue(any(expected in line for line in lines), f"no finding with {expected!r} in {lines}")
        self.assertEqual(self.check(*args).returncode, 1)
        return lines

    def assert_no_findings(self):
        self.assertEqual(self.findings(), [])

    def line_of(self, rel, needle):
        return next(i for i, line in enumerate(self.read(rel).splitlines(), 1) if needle in line)


class StandardReferenceTest(Checks):
    def test_a_standard_file_named_by_its_file_name_passes(self):
        self.add_to_agent("Read `codes.rules.md`, `testing.backend.md`, and `x.template.md`.")
        self.assert_no_findings()

    def test_a_standard_path_in_backticks_fails(self):
        spans = ("rules/codes.rules.md", "rules/", "template/x.template.md", "ai/x.md", "component/backend/testing.backend.md", "cloud/gcp/deploy.md")
        self.add_to_agent("\n".join(f"Read `{span}`." for span in spans))
        lines = self.findings()
        for span in spans:
            self.assertTrue(any(f"names `{span}` by its path; name a standard file by its file name only" in line for line in lines), (span, lines))

    def test_a_standard_path_in_a_fence_outside_an_examples_file_fails(self):
        self.add_to_agent("```text\ncat rules/x.md\ncat template/y.template.md\n```")
        lines = self.findings()
        self.assertEqual(sum("names a standard path in a fence" in line for line in lines), 2, lines)

    def test_a_path_that_only_ends_in_a_standard_folder_name_passes_in_a_fence(self):
        self.add_to_agent("```text\ncat app/rules/x.md\ncp src/ai/y out\nls ~/rules/z\n```")
        self.assert_no_findings()

    def test_a_path_into_the_security_folder_fails_and_the_bare_folder_name_passes(self):
        self.add_to_agent("Read `security/web.rules.md`.\n```text\ncat security/web.rules.md\n```")
        lines = self.findings()
        self.assertTrue(any("names `security/web.rules.md` by its path" in line for line in lines), lines)
        self.assertTrue(any("names a standard path in a fence" in line for line in lines), lines)

    def test_the_bare_security_folder_name_in_a_code_span_passes(self):
        self.add_to_agent("Read every rule file of the `security/` folder.")
        self.assert_no_findings()

    def test_a_bare_path_in_prose_is_not_matched(self):
        self.add_to_agent("Choose and/or merge, and see rules/conventions or ai/notes in prose.")
        self.assert_no_findings()

    def test_a_standard_file_name_must_exist_or_be_an_alias_or_an_engine_name(self):
        self.add_to_agent("Read `codes.rules.md`, `auth.rules.md`, and `report.rules.md`.")
        self.assert_no_findings()
        names = ("nope.rules.md", "sso.rules.md", "nope.template.md", "nope.backend.md")
        self.add_to_agent("\n".join(f"Read `{name}`." for name in names))
        lines = self.findings()
        for name in names:
            self.assertTrue(any(f"names `{name}`, which is not in this repository's standard and is not an alias" in line for line in lines), (name, lines))

    def test_a_placeholder_or_a_glob_is_not_a_file_name(self):
        self.add_to_agent("Read `<name>.rules.md`, `*.rules.md`, and `<topic>.template.md`.")
        self.assert_no_findings()

    def test_a_rule_file_that_is_added_becomes_a_known_name(self):
        self.add_to_agent("Read `data.rules.md`.")
        self.assertTrue(any("`data.rules.md`" in line for line in self.findings()))
        self.write("rules/data.rules.md", "# Data\n")
        self.assert_no_findings()


class StackWordTest(Checks):
    def test_each_stack_word_fails_in_any_case_and_with_any_spacing(self):
        lines = [f"Run {word.upper() if i % 2 else word.title()} here." for i, word in enumerate(STACK_WORDS)]
        lines[STACK_WORDS.index("cloud run")] = "Deploy to Cloud  Run now."
        self.add_to_agent("\n".join(lines))
        rel = self.agent()
        found = self.findings()
        self.assertEqual(len(STACK_WORDS), 26)
        for i, text in enumerate(lines):
            number = self.line_of(rel, text)
            self.assertTrue(any(line.startswith(f"{rel}:{number}: names the stack word `") for line in found), (STACK_WORDS[i], found))

    def test_the_exact_case_of_the_text_is_reported(self):
        self.add_to_agent("Run PyTest and Vite.")
        found = self.findings()
        self.assertTrue(any("names the stack word `PyTest`" in line for line in found), found)

    def test_a_word_that_only_contains_a_stack_word_passes(self):
        self.add_to_agent("An invite, a suite, vitesse, ruffle, locusts, and a vitest-free note in a sentence.".replace("vitest-free", "tooling"))
        self.assert_no_findings()

    def test_a_stack_word_fails_in_a_description_a_fence_and_a_heading(self):
        rel = self.agent("qa-engineer")
        self.edit(rel, "description: Writes the tests", "description: Writes ruff tests")
        self.add_to_agent("```text\nuse pytest\n```\n\n### Vite notes", "qa-engineer")
        found = self.findings()
        for number in (self.line_of(rel, "description:"), self.line_of(rel, "use pytest"), self.line_of(rel, "### Vite")):
            self.assertTrue(any(line.startswith(f"{rel}:{number}: names the stack word") for line in found), (number, found))

    def test_a_stack_word_in_a_role_skill_file_fails(self):
        self.add(f"{QA}/SKILL.md", "Run pytest.")
        self.assert_finding(f"{QA}/SKILL.md:")


class ExamplesFileTest(Checks):
    BODY = "Use `rules/x.md` with pytest.\n\n```text\ncat rules/x.md\ncloud run\n```\n"

    def test_an_examples_file_may_hold_a_stack_word_and_a_standard_path(self):
        self.reference("qa-engineer", "references/tools.examples.md", "# Examples\n\n" + self.BODY)
        self.assert_no_findings()

    def test_the_same_text_in_another_file_fails(self):
        self.reference("qa-engineer", "references/tools.md", "# Tools\n\n" + self.BODY)
        found = self.findings()
        rel = f"{QA}/references/tools.md"
        self.assertTrue(any(line.startswith(f"{rel}:") and "names the stack word `pytest`" in line for line in found), found)
        self.assertTrue(any(line.startswith(f"{rel}:") and "names `rules/x.md` by its path" in line for line in found), found)
        self.assertTrue(any(line.startswith(f"{rel}:") and "names a standard path in a fence" in line for line in found), found)

    def test_an_unknown_standard_file_name_fails_even_in_an_examples_file(self):
        self.reference("qa-engineer", "references/tools.examples.md", "# Examples\n\nSee `nope.rules.md`.\n")
        self.assert_finding("names `nope.rules.md`, which is not in this repository's standard")


class FilesScannedTest(Checks):
    def test_the_two_readmes_hold_no_stack_word_finding(self):
        self.add(".agents/agents/README.md", "Mentions pytest and `rules/x.md` in prose.")
        self.add(".agents/skills/README.md", "Mentions vite in prose.")
        self.assertEqual([line for line in self.findings() if "stack word" in line or "by its path" in line], [])

    def test_a_generated_copy_and_a_generated_folder_are_not_scanned(self):
        self.add(f"{QA}/references/run.md", "Mentions pytest.")
        self.add(".claude/agents/code-reviewer.md", "Mentions pytest.")
        self.add(".claude/skills/agentic-qa-engineer/SKILL.md", "Mentions pytest.")
        self.assertEqual([line for line in self.findings() if "stack word" in line], [])

    def test_an_agent_a_role_reference_a_skill_file_and_a_shared_source_are_scanned(self):
        self.add_to_agent("Mentions pytest.")
        self.add(f"{QA}/SKILL.md", "Mentions pytest.")
        self.reference("backend-engineer", "references/notes.md", "# Notes\n\nMentions pytest.\n")
        self.add(".agents/shared/run.md", "Mentions pytest.")
        found = self.findings()
        for rel in (self.agent(), f"{QA}/SKILL.md", f"{ENG}/references/notes.md", ".agents/shared/run.md"):
            self.assertTrue(any(line.startswith(f"{rel}:") and "stack word" in line for line in found), (rel, found))


class DeadCommandTest(Checks):
    def test_a_command_with_a_folder_and_the_ways_a_path_names_one_pass(self):
        self.add(
            "AGENTS.md",
            "Run `/agentic-qa-engineer`, see `.agents/skills/agentic-<role>/` and `/agentic-<x>`, `skills/agentic-foo`, `~/.claude/skills/agentic-foo`.",
        )
        self.assert_no_findings()

    def test_a_command_that_is_no_role_fails(self):
        self.add("AGENTS.md", "Run `/agentic-ghost` and `/agentic-qa-engineers`.")
        found = self.findings()
        self.assertTrue(any("AGENTS.md:" in line and "names `/agentic-ghost`, which is no role" in line for line in found), found)
        self.assertTrue(any("names `/agentic-qa-engineers`, which is no role" in line for line in found), found)

    def test_a_command_in_a_fence_fails_too(self):
        self.add("AGENTS.md", "```text\n/agentic-ghost\n```")
        self.assert_finding("names `/agentic-ghost`, which is no role")

    def test_every_scanned_document_is_checked(self):
        for rel in ("AGENTS.md", "CLAUDE.md", "README.md", "harness/README.md", ".agents/agents/README.md", ".agents/skills/README.md"):
            with self.subTest(rel=rel):
                if rel not in ("AGENTS.md", ".agents/agents/README.md", ".agents/skills/README.md"):
                    self.write(rel, "# Title\n")
                self.add(rel, "Run `/agentic-ghost`.")
                found = self.findings()
                self.assertTrue(any(line.startswith(f"{rel}:") and "names `/agentic-ghost`, which is no role" in line for line in found), (rel, found))

    def test_a_command_in_an_agent_or_a_role_file_fails(self):
        self.add_to_agent("Run `/agentic-ghost`.")
        self.add(f"{QA}/SKILL.md", "Run `/agentic-ghost` too.")
        found = self.findings()
        self.assertTrue(any(line.startswith(f"{self.agent()}:") for line in found), found)
        self.assertTrue(any(line.startswith(f"{QA}/SKILL.md:") for line in found), found)


class BibtexReaderTest(unittest.TestCase):
    def read(self, body):
        return citations.read_bibtex(f"Text.\n\n```bibtex\n{body}\n```\n\nMore text with @misc{{ignored, title={{x}}}}.\n")

    def test_braced_quoted_and_bare_values_and_nested_braces_and_spaces_are_read(self):
        entries, problems = self.read('@misc{k1,\n  title = {A {nested} title},\n  author = "Quoted Author",\n  year = 2026,\n  URL={https://example.org/a}\n}')
        self.assertEqual(problems, [])
        self.assertEqual(
            entries,
            [{"key": "k1", "fields": {"title": "A {nested} title", "author": "Quoted Author", "year": "2026", "url": "https://example.org/a"}}],
        )

    def test_several_entries_and_a_trailing_comma_are_read(self):
        entries, problems = self.read("@misc{a,\n  title={x},\n}\n\n@article{b,\n  title={y}\n}")
        self.assertEqual(problems, [])
        self.assertEqual([entry["key"] for entry in entries], ["a", "b"])

    def test_text_outside_a_bibtex_fence_is_ignored(self):
        self.assertEqual(citations.read_bibtex("@misc{k, title={x}}\n\n```text\n@misc{j, title={y}}\n```\n"), ([], []))

    def test_an_unclosed_value_is_malformed(self):
        entries, problems = self.read("@misc{k,\n  title={never closed\n")
        self.assertEqual(entries, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("the entry `k` is malformed", problems[0])

    def test_a_field_that_is_not_a_name_and_a_value_is_malformed(self):
        entries, problems = self.read("@misc{k,\n  title {x},\n  year={2026}\n}")
        self.assertEqual(entries, [])
        self.assertIn("the entry `k` is malformed", problems[0])

class MalformedBibtexTest(Checks):
    def test_a_malformed_entry_fails_the_check_with_its_path(self):
        self.write(f"{QA}/references/citations.md", "# Citations\n\n```bibtex\n@misc{cite_qa,\n  title={never closed\n```\n")
        self.assert_finding(f"{QA}/references/citations.md: the entry `cite_qa` is malformed")


class RoleCitationFileTest(Checks):
    def test_a_complete_file_passes(self):
        self.assert_no_findings()

    def test_a_missing_file_fails(self):
        self.path(f"{QA}/references/citations.md").unlink()
        self.assert_finding(f"{QA}/references/citations.md: missing; a role keeps one BibTeX entry for each item it adapts")

    def test_a_file_with_no_bibtex_fence_or_no_entry_fails(self):
        for text in ("# Citations\n\nNothing yet.\n", "# Citations\n\n```bibtex\nnot an entry\n```\n", "# Citations\n\n```text\n@misc{a, title={x}}\n```\n"):
            with self.subTest(text=text):
                self.write(f"{QA}/references/citations.md", text)
                self.assert_finding(f"{QA}/references/citations.md: holds no entry in a ```bibtex block")


class CitationFieldTest(Checks):
    def test_a_missing_field_fails_by_name(self):
        for name in ("title", "author", "year", "url", "note", "carried"):
            with self.subTest(field=name):
                self.cite("qa-engineer", bib("cite_qa", **{name: None}))
                self.assert_finding(f"the entry `cite_qa` has no `{name}`")

    def test_an_empty_field_counts_as_missing(self):
        self.cite("qa-engineer", bib("cite_qa", title=" "))
        self.assert_finding("the entry `cite_qa` has no `title`")

    def test_a_year_must_be_four_digits(self):
        for year in ("26", "20266", "year", "2026a"):
            with self.subTest(year=year):
                self.cite("qa-engineer", bib("cite_qa", year=year))
                self.assert_finding("the entry `cite_qa` has a `year` that is not four digits")
        self.cite("qa-engineer", bib("cite_qa", year="1999"))
        self.assert_no_findings()


class NoteRuleTest(Checks):
    def test_a_third_party_entry_with_the_exact_note_passes(self):
        self.cite("qa-engineer", third("cite_qa"))
        self.assert_no_findings()

    def test_a_third_party_entry_with_another_note_fails(self):
        for note in ("Adapted", "Adapted for this repository by someone", "Original work", ADAPTED + "."):
            with self.subTest(note=note):
                self.cite("qa-engineer", third("cite_qa", note=note))
                self.assert_finding(f"the entry `cite_qa` is third-party, so its note must be `{ADAPTED}`")

    def test_an_owner_entry_with_any_note_passes_and_without_one_fails(self):
        self.cite("qa-engineer", bib("cite_qa", note="Whatever I like"))
        self.assert_no_findings()
        self.cite("qa-engineer", bib("cite_qa", note=None))
        self.assert_finding("the entry `cite_qa` has no `note`")


class CarriedTargetTest(Checks):
    def setUp(self):
        super().setUp()
        self.write("scripts/harness/hook.py", "# a script\n")
        self.write("scripts/other/x.py", "# a script outside scripts/harness\n")
        self.write(f"{QA}/references/a.md", "# A\n")
        self.write(f"{QA}/assets/b", "binary\n")
        self.write(f"{ENG}/references/only-here.md", "# Here\n")
        self.cite("backend-engineer", bib("cite_engineering", carried="SKILL.md, references/only-here.md"))

    def carry(self, *targets, extra=""):
        entries = [bib("cite_qa", carried=", ".join(targets))]
        if extra:
            entries.append(bib("cite_qa_more", carried=extra))
        self.cite("qa-engineer", *entries)

    def test_every_kind_of_carried_target_passes(self):
        self.carry("SKILL.md", "references/a.md", "assets/b", "agent:qa-engineer", "script:scripts/harness/hook.py", "hook:after-edit")
        self.assert_no_findings()

    def test_each_hook_event_passes_and_a_list_may_span_entries(self):
        self.carry("SKILL.md", "references/a.md", "hook:after-edit", "hook:before-commit", extra="assets/b")
        self.assert_no_findings()

    def test_a_target_that_names_nothing_real_fails(self):
        self.carry(
            "SKILL.md",
            "references/a.md",
            "assets/b",
            "references/missing.md",
            "references/only-here.md",
            "agent:backend-engineer",
            "script:scripts/harness/nope.py",
            "script:scripts/other/x.py",
            "script:../x.py",
            "hook:later",
            "somethingelse",
        )
        found = "\n".join(self.findings())
        wanted = {
            "references/missing.md": "is not a file of this role",
            "references/only-here.md": "is not a file of this role",
            "agent:backend-engineer": "is not an agent of this role",
            "script:scripts/harness/nope.py": "is not a script of scripts/harness/",
            "script:scripts/other/x.py": "is not a script of scripts/harness/",
            "script:../x.py": "is not a script of scripts/harness/",
            "hook:later": "is not a hook event; the events are after-edit, before-commit",
            "somethingelse": "must be SKILL.md, a file of references/ or assets/, agent:<name>, script:scripts/harness/<name>.py, or hook:<event>",
        }
        for target, why in wanted.items():
            self.assertIn(f"the entry `cite_qa` carries `{target}`: {why}", found)
        self.assertEqual(self.check().returncode, 1)


class CarriedCoverageTest(Checks):
    def test_a_hand_written_file_nothing_carries_fails(self):
        self.write(f"{QA}/references/z.md", "# Z\n")
        self.assert_finding(f"{QA}/references/z.md: is carried by no entry in references/citations.md")

    def test_a_nested_and_an_asset_file_nothing_carries_fail(self):
        self.write(f"{QA}/references/x/y.md", "# Y\n")
        self.write(f"{QA}/assets/data.json", "{}\n")
        found = self.findings()
        self.assertTrue(any(f"{QA}/references/x/y.md: is carried by no entry" in line for line in found), found)
        self.assertTrue(any(f"{QA}/assets/data.json: is carried by no entry" in line for line in found), found)

    def test_a_carried_nested_file_passes(self):
        self.reference("qa-engineer", "references/x/y.md", "# Y\n")
        self.assert_no_findings()

    def test_a_generated_copy_and_the_citation_file_need_no_entry(self):
        self.assertTrue(self.path(f"{QA}/references/run.md").is_file())
        self.assert_no_findings()


class PluginFolderUrlTest(Checks):
    def test_an_exact_file_passes(self):
        for url in (
            "https://github.com/cursor/plugins/blob/main/pstack/agents/x.md",
            "https://github.com/cursor/plugins/blob/main/pstack/skills/tdd/SKILL.md",
        ):
            with self.subTest(url=url):
                self.cite("qa-engineer", third("cite_qa", url=url))
                self.assert_no_findings()

    def test_a_tree_folder_url_is_refused_and_names_the_exact_file(self):
        for url in (
            "https://github.com/cursor/plugins/tree/main/pstack/skills/tdd",
            "https://github.com/o/r/tree/main/x",
            "https://github.com/o/r/tree/v1.2/a/b/c",
        ):
            with self.subTest(url=url):
                self.cite("qa-engineer", third("cite_qa", url=url))
                lines = self.assert_finding("the entry `cite_qa` has a url that points at a folder (`/tree/`)")
                self.assertTrue(any("/blob/<ref>/<path>/SKILL.md" in line for line in lines), lines)

    def test_a_tree_folder_url_is_refused_in_a_shared_source_and_a_readme(self):
        url = "https://github.com/o/r/tree/main/x"
        self.write(".agents/shared/run.md", "# Run\n\n## Citations\n\n" + fence(third("shared_run", url=url, carried="references/run.md")))
        self.write("harness/README.md", "# Harness\n\n" + fence(third("harness_a", url=url, carried=None)))
        lines = self.findings()
        for rel in (".agents/shared/run.md", "harness/README.md"):
            self.assertTrue(any(line.startswith(f"{rel}: the entry ") and "(`/tree/`)" in line for line in lines), (rel, lines))

    def test_the_owner_may_cite_a_tree_folder_of_its_own_repository(self):
        self.cite("qa-engineer", bib("cite_qa", url="https://github.com/rahfianugerah/agentic/tree/main/rules"))
        self.assert_no_findings()

    def test_a_plugin_folder_or_a_repository_root_fails(self):
        urls = (
            "https://github.com/cursor/plugins/tree/main/pstack",
            "https://github.com/cursor/plugins/tree/main/pstack/",
            "https://github.com/cursor/plugins/tree/main/agents",
            "https://github.com/cursor/plugins",
            "https://github.com/cursor/plugins/",
            "https://github.com/cursor/plugins/tree/main",
        )
        for url in urls:
            with self.subTest(url=url):
                self.cite("qa-engineer", third("cite_qa", url=url))
                self.assert_finding("the entry `cite_qa` has a url that stops at a plugin folder or a repository root")

    def test_a_plugin_folder_fails_for_the_owner_too(self):
        self.cite("qa-engineer", bib("cite_qa", url="https://github.com/cursor/plugins/tree/main/pstack"))
        self.assert_finding("has a url that stops at a plugin folder or a repository root")


class RepositoryRootUrlTest(Checks):
    def test_the_owner_may_cite_the_repository_root(self):
        self.cite("qa-engineer", bib("cite_qa", url="https://github.com/rahfianugerah/agentic"))
        self.assert_no_findings()

    def test_a_third_party_entry_may_cite_a_file_inside_a_repository(self):
        self.cite("qa-engineer", third("cite_qa", url="https://github.com/o/r/blob/main/x/SKILL.md"))
        self.assert_no_findings()

    def test_a_third_party_entry_may_not_stop_at_a_repository_root(self):
        for url in ("https://github.com/o/r", "https://github.com/o/r/", "http://github.com/o/r"):
            with self.subTest(url=url):
                self.cite("qa-engineer", third("cite_qa", url=url))
                self.assert_finding("has a url that stops at a plugin folder or a repository root")


class DuplicateKeyTest(Checks):
    def test_distinct_keys_across_roles_pass(self):
        self.assert_no_findings()

    def test_the_same_key_in_two_role_files_fails(self):
        self.cite("qa-engineer", bib("cite_dup"))
        self.cite("backend-engineer", bib("cite_dup"))
        self.assert_finding("citation key `cite_dup` is used 2 times: ")
        self.assertTrue(any(QA in line and ENG in line for line in self.findings() if "cite_dup" in line))

    def test_the_same_key_in_a_role_file_and_a_readme_fails(self):
        self.cite("qa-engineer", bib("agent_code_reviewer"))
        self.assert_finding("citation key `agent_code_reviewer` is used 2 times: ")

    def test_the_same_key_twice_in_one_file_fails(self):
        self.cite("qa-engineer", bib("cite_dup"), bib("cite_dup"))
        self.assert_finding(f"citation key `cite_dup` is used 2 times: {QA}/references/citations.md, {QA}/references/citations.md")


class ReadmeCitationTest(Checks):
    def rules_readme(self, *entries):
        """A rules/README.md that lists the one rule file, plus the given entries."""
        rows = "| Rule | Note |\n| :- | :- |\n| `codes.rules.md` | a row |\n\n"
        self.write("rules/README.md", "# Rules\n\n" + rows + fence(bib("rule_codes_rules", carried=None, note=None), *entries))

    def test_an_entry_with_no_carried_field_passes_in_a_readme(self):
        self.write("harness/README.md", "# Harness\n\n" + fence(bib("harness_a", carried=None, note=None)))
        self.rules_readme(bib("rule_a", carried=None, note=None))
        self.assert_no_findings()

    def test_a_plugin_folder_url_fails_in_each_readme(self):
        url = "https://github.com/cursor/plugins/tree/main/pstack"
        self.write("harness/README.md", "# Harness\n\n" + fence(bib("harness_a", url=url, carried=None, note=None)))
        self.rules_readme(bib("rule_a", url=url, carried=None, note=None))
        self.edit(".agents/agents/README.md", "https://github.com/rahfianugerah/agentic", url)
        found = self.findings()
        for rel, key in (("harness/README.md", "harness_a"), ("rules/README.md", "rule_a"), (".agents/agents/README.md", "agent_orchestrator")):
            self.assertTrue(any(line.startswith(f"{rel}: the entry `{key}` has a url that stops at a plugin folder") for line in found), (rel, found))


class SharedSourceCitationTest(Checks):
    def test_an_entry_carried_to_a_destination_of_its_source_passes(self):
        self.assert_no_findings()

    def test_a_source_with_no_citations_section_fails(self):
        self.write(".agents/shared/run.md", "# Run\n\nNo citations.\n")
        self.assert_finding(".agents/shared/run.md: has no `## Citations` section")

    def test_a_heading_with_no_entry_fails(self):
        self.write(".agents/shared/run.md", "# Run\n\n## Citations\n\nNone yet.\n")
        self.assert_finding(".agents/shared/run.md: its Citations section holds no entry in a ```bibtex block")

    def test_an_entry_carried_to_a_file_that_is_not_its_copy_fails(self):
        self.write(".agents/shared/run.md", "# Run\n\n## Citations\n\n" + fence(third("shared_run", carried="references/other.md")))
        self.assert_finding(
            ".agents/shared/run.md: the entry `shared_run` carries `references/other.md`: is not a copy; its copies are ['references/run.md']"
        )

    def test_a_shared_entry_is_checked_for_its_fields(self):
        self.write(".agents/shared/run.md", "# Run\n\n## Citations\n\n" + fence(third("shared_run", year="26", carried="references/run.md")))
        self.assert_finding("the entry `shared_run` has a `year` that is not four digits")

    def test_the_notices_file_needs_no_citations_section(self):
        self.write("THIRD_PARTY_NOTICES.md", "# Third party notices\n\nLicense texts only.\n")
        self.edit(".agents/targets.toml", "\n[provenance]", '"references/notices.md" = { source = "THIRD_PARTY_NOTICES.md", roles = "*" }\n\n[provenance]')
        self.assert_no_findings()


class OnlyTest(Checks):
    """`--check --only <role>` runs one role folder and its agents, and nothing else."""

    def break_engineering(self):
        self.add_to_agent("Run pytest. Read `rules/x.md`.", "backend-engineer")
        self.write(f"{ENG}/SKILL.md", "---\nname: agentic-backend-engineer\ndescription: Launch the backend command.\n---\n# backend\n\nLaunch nobody.\n")

    def break_globals(self):
        self.write("AGENTS.md", self.read("AGENTS.md") + "x" * 10000)
        self.edit(".agents/hooks.toml", 'event = "after-edit"', 'event = "on-nap"')
        self.write("README.md", "Run `/agentic-ghost`.\n")

    def test_a_clean_role_passes_while_another_is_broken(self):
        self.break_engineering()
        done = self.check("--only", "qa-engineer")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("role qa-engineer: no findings", done.stdout)
        self.assertEqual(done.stderr, "")

    def test_a_broken_role_reports_exactly_its_own_findings(self):
        self.break_engineering()
        self.break_globals()
        before = self.snapshot()
        done = self.check("--only", "backend-engineer")
        self.assertEqual(done.returncode, 1)
        lines = done.stderr.splitlines()
        self.assertEqual(len(lines), 3, lines)
        self.assertTrue(any("backend-engineer.md" in line and "names the stack word `pytest`" in line for line in lines), lines)
        self.assertTrue(any("backend-engineer.md" in line and "names `rules/x.md` by its path" in line for line in lines), lines)
        self.assertTrue(any("agentic-backend-engineer/SKILL.md: never names `backend-engineer`" in line for line in lines), lines)
        for line in lines:
            for other in ("AGENTS.md", "hooks.toml", "README.md", "agentic-qa-engineer", "agentic-orchestrate", "out of sync"):
                self.assertNotIn(other, line)
        self.assertEqual(self.snapshot(), before, "nothing is written")

    def test_the_full_check_reports_what_the_role_check_leaves_out(self):
        self.break_engineering()
        self.break_globals()
        full = "\n".join(self.findings())
        for expected in ("AGENTS.md: ", ".agents/hooks.toml: unknown events", "README.md:", "agentic-backend-engineer/SKILL.md", "pytest"):
            self.assertIn(expected, full)

    def test_an_agent_with_no_valid_role_is_reported_by_the_full_check_only(self):
        broken = {
            "no role": (lambda t: t.replace("role: backend-engineer\n", ""), "frontmatter keys must be exactly"),
            "two roles": (lambda t: t.replace("role: backend-engineer", "role: a, b"), "role must name exactly one role"),
            "no frontmatter": (lambda t: t.split("---\n", 2)[2], "has no frontmatter"),
            "an unclosed frontmatter": (lambda t: t.replace("\n---\n", "\n", 1), "frontmatter is not closed"),
        }
        original = self.read(self.agent("backend-engineer"))
        for name, (change, expected) in broken.items():
            self.write(self.agent("backend-engineer"), change(original))
            with self.subTest(case=name):
                self.assert_finding(expected)
                for role in ("qa-engineer", "orchestrate"):
                    done = self.check("--only", role)
                    self.assertNotIn("Traceback", done.stderr)
                    self.assertNotIn(expected, done.stderr, "a role check cannot place an agent whose role is unknown")

    def test_a_duplicate_citation_key_is_left_to_the_full_check(self):
        self.cite("qa-engineer", bib("cite_dup"))
        self.cite("backend-engineer", bib("cite_dup"))
        self.assert_finding("citation key `cite_dup` is used 2 times: ")
        done = self.check("--only", "qa-engineer")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("cite_dup", done.stderr)

    def test_a_citation_finding_of_one_role_shows_under_that_role_only(self):
        self.cite("backend-engineer", third("cite_eng", year="26"))
        done = self.check("--only", "backend-engineer")
        self.assertEqual(done.returncode, 1)
        self.assertIn(f"{ENG}/references/citations.md: the entry `cite_eng` has a `year` that is not four digits", done.stderr)
        self.assertEqual(self.check("--only", "qa-engineer").returncode, 0)

    def test_an_agent_file_belongs_to_the_role_it_names(self):
        self.add_to_agent("Run pytest.", "code-reviewer")
        lines = self.check("--only", "code-reviewer").stderr.splitlines()
        self.assertEqual(len(lines), 1, lines)
        self.assertTrue(lines[0].startswith(".agents/agents/code-reviewer.md:"), lines)
        self.assertEqual(self.check("--only", "qa-engineer").returncode, 0)

    def test_a_bad_shared_table_fails_the_full_check_only(self):
        self.edit(".agents/targets.toml", SHARED, '"references/run.md" = { source = ".agents/shared/run.md", roles = ["qa-engineer", "ghost"] }')
        self.assertEqual(self.check("--only", "qa-engineer").returncode, 0)
        self.assert_finding("[shared] `references/run.md`: unknown roles ['ghost']")

    def test_a_role_check_without_the_check_option_or_with_another_mode_is_a_usage_error(self):
        home = ("--home", str(self.home))
        cases = (
            ("--only", "qa-engineer"),
            ("--check", "--only", "qa-engineer", "--scope", "user", *home),
            ("--check", "--only", "qa-engineer", "--roster"),
            ("--only", "qa-engineer", "--scope", "user", *home, "--install-hooks"),
            ("--only", "qa-engineer", "--scope", "user", *home, "--remove-hooks"),
            ("--check", "--only", "Bad_Name"),
            ("--check", "--only", "two words"),
        )
        for args in cases:
            with self.subTest(args=args):
                done = self.sync(*args)
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertEqual(list(self.decoy.iterdir()), [])

    def test_an_unknown_role_exits_1(self):
        done = self.check("--only", "ghost")
        self.assertEqual(done.returncode, 1)
        self.assertIn("`ghost` is not a role: it has no folder .agents/skills/agentic-ghost/ and no agent names it", done.stderr)

    def test_a_complete_role_passes_for_every_role(self):
        for role in fixtures.ROLES:
            with self.subTest(role=role):
                done = self.check("--only", role)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn(f"role {role}: no findings", done.stdout)

    def test_the_structure_of_one_role_is_checked(self):
        self.edit(f"{QA}/SKILL.md", "`qa-engineer`", "the test designer")
        done = self.check("--only", "qa-engineer")
        self.assertEqual(done.returncode, 1)
        self.assertIn(f"{QA}/SKILL.md: never names `qa-engineer`, so the role cannot launch it", done.stderr)

    def test_a_role_with_no_folder_fails_its_role_check(self):
        shutil.rmtree(self.path(ENG))
        done = self.check("--only", "backend-engineer")
        self.assertEqual(done.returncode, 1)
        self.assertIn("role `backend-engineer` has no folder .agents/skills/agentic-backend-engineer/", done.stderr)
        self.assertEqual(self.check("--only", "qa-engineer").returncode, 0)

    def test_a_command_folder_no_agent_names_passes_its_role_check(self):
        done = self.check("--only", "verify")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("role verify: no findings", done.stdout)


class FullCheckTest(Checks):
    def test_a_clean_tree_exits_0(self):
        done = self.check()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertRegex(done.stdout, r"in sync: \d+ generated files")
        self.assertEqual(drift := [line for line in done.stderr.splitlines() if not line.startswith("warning:")], [], drift)

    def test_each_content_check_is_part_of_the_full_check(self):
        cases = {
            "a standard path": (lambda: self.add_to_agent("Read `rules/x.md`."), "by its path"),
            "a stack word": (lambda: self.add_to_agent("Run ruff."), "stack word"),
            "a dead command": (lambda: self.add("AGENTS.md", "Run `/agentic-ghost`."), "which is no role"),
            "a missing citation file": (lambda: self.path(f"{QA}/references/citations.md").unlink(), "citations.md: missing"),
        }
        for name, (change, expected) in cases.items():
            with self.subTest(name):
                change()
                self.assert_finding(expected)
                self.write(".agents/targets.toml", fixtures.TARGETS)


class DocsSelfTest(unittest.TestCase):
    """The document checks of T-02 (linked, up-link, engine-link, and the tie rule) keep their self-test inside check_docs.py."""

    def test_the_document_check_tests_itself(self):
        self.assertTrue(CHECK_DOCS.is_file(), "check_docs.py is missing")
        result = subprocess.run([sys.executable, str(CHECK_DOCS), "--self-test"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(" 0 failures", result.stdout)

    def test_the_self_test_names_the_checks_of_t_02(self):
        sys.path.insert(0, str(fixtures.SCRIPTS))
        import check_docs

        for name in ("linked", "up-link", "engine-link"):
            self.assertIn(name, check_docs.CHECKS)
            self.assertIn(name, check_docs.SELF_TEST, f"{name} has no self-test sample")


class LengthTest(unittest.TestCase):
    """check_docs.py: the word limits of a project document."""

    def setUp(self):
        sys.path.insert(0, str(fixtures.SCRIPTS))
        import check_docs

        self.check_docs = check_docs

    def lines(self, rel, text):
        return [n for n, _ in self.check_docs.check_length(self.check_docs.parse(rel, text), None)]

    def test_a_block_may_hold_60_words_and_not_61(self):
        for form in ("{}", "- {}", "1. {}", "> {}", "| a | {} |", '<p align="justify">{}</p>'):
            with self.subTest(form=form):
                self.assertEqual(self.lines("README.md", form.format("word " * 60)), [])
                self.assertEqual(self.lines("README.md", form.format("word " * 61)), [1])

    def test_a_table_row_is_measured_cell_by_cell(self):
        self.assertEqual(self.lines("README.md", f"| {'word ' * 60} | {'word ' * 60} |"), [])
        self.assertEqual(self.lines("README.md", f"> | {'word ' * 60} | {'word ' * 60} |"), [])

    def test_an_escaped_pipe_stays_inside_its_cell(self):
        self.assertEqual(self.lines("README.md", f"| {'word ' * 31}\\| {'word ' * 31} |"), [1])

    def test_an_html_comment_holds_no_words(self):
        self.assertEqual(self.lines("README.md", f"<!-- {'word ' * 61} -->"), [])

    def test_a_total_counts_neither_code_nor_tables(self):
        prose = "\n\n".join(["word " * 50] * 40)
        extra = f"\n\n```text\n{'word ' * 90}\n```\n\n| {'word ' * 50} |\n"
        self.assertEqual(self.lines("README.md", prose + extra), [])
        self.assertEqual(self.lines("README.md", prose + "\n\nword"), [1])

    def test_a_document_that_grows_with_the_requirements_has_no_total(self):
        text = "\n\n".join(["word " * 50] * 41)
        self.assertEqual(self.lines("C:/work/app/docs/PRD.md", text), [1])
        for name in ("SRS.md", "PLAN.md"):
            self.assertEqual(self.lines(f"C:/work/app/docs/{name}", text), [])

    def test_a_vault_document_is_left_to_a_reviewer(self):
        self.assertEqual(self.lines("rules/x.md", f"---\ntags:\n  - kind/rule\n---\n\n{'word ' * 90}"), [])


class CodeLinkTest(unittest.TestCase):
    """check_docs.py: which files named in code need a wikilink."""

    def setUp(self):
        sys.path.insert(0, str(fixtures.SCRIPTS))
        import check_docs

        self.check_docs = check_docs
        paths = ["README.md", "scripts/harness/hook.py", "src/app.py", "src/ignored.py"]
        self.vault = check_docs.make_vault(paths, {}, tracked=["README.md", "scripts/harness/hook.py", "src/app.py"])

    def named(self, rel, text):
        doc = self.check_docs.parse(rel, text)
        return [path for _, path in self.check_docs.unlinked_code_files(doc, self.vault)]

    def test_a_file_git_ignores_is_never_asked_for_a_link(self):
        self.assertEqual(self.named("rules/x.md", "Run `src/app.py` and `src/ignored.py`.\n"), ["src/app.py"])

    def test_an_agent_prompt_needs_a_link_for_an_engine_file_alone(self):
        text = "Run `scripts/harness/hook.py` and `src/app.py`.\n"
        self.assertEqual(self.named(".agents/agents/x.md", text), ["scripts/harness/hook.py"])
        self.assertEqual(self.named("rules/x.md", text), ["scripts/harness/hook.py", "src/app.py"])


class ReportCheckTest(unittest.TestCase):
    """check_docs.check_report: a saved report has its Up line and its Related section."""

    GOOD = "> Up: [[report.rules.md]]\n\n# T\n\nBody.\n\n## Related\n\n- [[report.rules.md]]\n"

    def setUp(self):
        sys.path.insert(0, str(fixtures.SCRIPTS))
        import check_docs

        self.check_docs = check_docs
        self.folder = Path(tempfile.mkdtemp(prefix="report-check-")).resolve()
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.vault = check_docs.make_vault(["report.rules.md"], {})

    def findings(self, text):
        path = self.folder / "report-a-to-b-x-20261202-10_00_00.md"
        path.write_text(text, encoding="utf-8")
        return self.check_docs.check_report(path, self.vault)

    def test_a_report_with_both_passes(self):
        self.assertEqual(self.findings(self.GOOD), [])

    def test_a_report_without_its_up_line_fails(self):
        found = self.findings(self.GOOD.replace("> Up: [[report.rules.md]]\n\n", ""))
        self.assertEqual([line.split(": ")[1] for line in found], ["up-link"])

    def test_a_report_without_its_related_section_fails(self):
        found = self.findings(self.GOOD.split("## Related")[0])
        self.assertEqual([line.split(": ")[1] for line in found], ["related"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
