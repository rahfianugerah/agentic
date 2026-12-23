"""The test suite of the harness, run in parallel: python scripts/harness/test_harness.py

It also runs every test in scripts/harness/tests/, which hold the tests of the generator and its checks. Each sandbox is built in code
from the fixtures in tests/fixtures.py; only test_repository_is_in_sync reads the real tree.
"""

import io
import os
import sys
import time
import tomllib
import unittest
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TESTS = HERE / "tests"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(TESTS))

import check_attribution  # noqa: E402
import fixtures  # noqa: E402
from fixtures import Sandbox  # noqa: E402

BOT = "Clau" + "de"
TRAILER = "Co-Authored-" + f"By: {BOT} <noreply@example.com>"


class SyncTest(Sandbox):
    def test_repository_is_in_sync(self):
        result = fixtures.sync(ROOT, "--check")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_an_edit_drifts_until_synced(self):
        skill = ".agents/skills/agentic-qa-engineer/SKILL.md"
        self.write(skill, self.read(skill) + "\nOne more line.\n")
        self.assert_rejected("out of sync")
        self.assertEqual(self.sync().returncode, 0)
        self.assertEqual(self.check().returncode, 0)

    def test_a_skill_without_the_prefix_is_rejected(self):
        (self.root / ".agents/skills/agentic-qa-engineer").rename(self.root / ".agents/skills/qa-engineer")
        self.assert_rejected("must start with `agentic-`")

    def test_a_model_name_in_an_agent_is_rejected(self):
        self.write(self.agent(), self.read(self.agent()) + "\nRun this on son" + "net.\n")
        self.assert_rejected("names a model")

    def test_an_unknown_tier_is_rejected(self):
        self.edit(self.agent(), "tier: deep", "tier: huge")
        self.assert_rejected("tier must be one of")

    def test_a_tier_with_no_model_is_rejected(self):
        self.edit(".agents/targets.toml", 'fast = "gpt-6-luna"\n', "")
        self.assert_rejected("maps no model to the tier")

    def test_a_removed_agent_leaves_no_generated_file(self):
        self.path(self.agent("backend-engineer")).unlink()
        self.assertEqual(self.sync().returncode, 0)
        self.assertFalse((self.root / ".claude/agents/backend-engineer.md").exists())
        self.assertFalse((self.root / ".codex/agents/backend-engineer.toml").exists())

    def test_a_new_target_needs_only_a_table(self):
        table = '\n[targets.dummy]\nadapter = "claude"\nagents_dir = ".dummy/agents"\nskills_dir = ".dummy/skills"\n[targets.dummy.models]\ndeep = "d"\nbuild = "b"\nfast = "f"\n'
        self.write(".agents/targets.toml", self.read(".agents/targets.toml") + table)
        self.assertEqual(self.sync().returncode, 0)
        self.assertIn("model: d\n", (self.root / ".dummy/agents/code-reviewer.md").read_text(encoding="utf-8"))

    def test_generated_agents_resolve_a_model_and_parse(self):
        models = tomllib.loads(self.read(".agents/targets.toml"))["targets"]
        codex = list((self.root / ".codex/agents").glob("*.toml"))
        claude = list((self.root / ".claude/agents").glob("*.md"))
        self.assertEqual(len(codex), len(fixtures.AGENT_NAMES))
        self.assertEqual(len(claude), len(fixtures.AGENT_NAMES))
        for path in codex:
            agent = tomllib.loads(path.read_text(encoding="utf-8"))
            self.assertIn(agent["model"], models["codex"]["models"].values())
            self.assertTrue(agent["developer_instructions"].strip())
        for path in claude:
            model = next(line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("model: "))
            self.assertIn(model.removeprefix("model: "), models["claude"]["models"].values())

    def test_a_reviewer_with_the_edit_tool_is_rejected(self):
        self.edit(self.agent(), "tools: read, search, run", "tools: read, search, edit, run")
        self.assert_rejected("never has the `edit` tool")

    def test_a_description_that_is_not_plain_yaml_is_rejected(self):
        text = self.read(self.agent())
        line = next(line for line in text.splitlines() if line.startswith("description: "))
        self.write(self.agent(), text.replace(line, "description: Checks a change: runs everything.", 1))
        self.assert_rejected("must be one plain line")

    def test_an_agent_with_a_wrong_body_heading_is_rejected(self):
        self.edit(self.agent("backend-engineer"), "## Never", "## Notes")
        self.assert_rejected("body headings must be")

    def test_a_hand_written_file_in_a_generated_folder_is_rejected(self):
        self.write(".claude/agents/rogue.md", "---\nname: rogue\n---\n")
        self.assert_rejected("written by hand in a generated folder")

    def test_an_agent_the_handbook_never_names_is_rejected(self):
        self.edit("AGENTS.md", "`backend-engineer`", "the chore agent")
        self.assert_rejected("never names `backend-engineer`")

    def test_an_agent_with_no_row_or_no_citation_is_rejected(self):
        readme = ".agents/agents/README.md"
        text = self.read(readme)
        row = next(line for line in text.splitlines() if line.startswith("| `code-reviewer`"))
        self.write(readme, text.replace(row + "\n", "", 1))
        self.assert_rejected("has no row for `code-reviewer`")
        self.write(readme, text.replace("@misc{agent_code_reviewer,", "@misc{agent_someone_else,", 1))
        self.assert_rejected("has no citation keyed `agent_code_reviewer`")

    def test_an_unknown_hook_event_is_rejected(self):
        self.edit(".agents/hooks.toml", 'event = "after-edit"', 'event = "on-nap"')
        self.assert_rejected("unknown events")

    def test_a_taken_or_invalid_name_cannot_be_created(self):
        self.assertEqual(self.sync("--can-create", "code-reviewer").returncode, 1)
        self.assertEqual(self.sync("--can-create", "Not_Kebab").returncode, 1)
        self.assertEqual(self.sync("--can-create", "api-docs-writer").returncode, 0)


class AttributionTest(unittest.TestCase):
    def test_a_credit_is_rejected(self):
        for text in (f"fix: x\n\n{TRAILER}", "Generated " + f"with {BOT} Code", "see https://clau" + "de.ai/code/session_1"):
            self.assertTrue(check_attribution.problems(text), text)

    def test_a_commit_message_names_no_tool(self):
        self.assertTrue(check_attribution.problems(f"docs: describe the {BOT} adapter", message=True))

    def test_the_ways_a_credit_once_slipped_through_are_rejected(self):
        for text in (
            "fix: x\n\nCo-authored-" + "by: Fab" + "le <fable@example.com>",
            "fix: x\n\nAssisted-" + "by: Op" + "us 5.5",
            f"fix: apply the cleanup suggested by {BOT}.",
            "fix: written with G" + "PT-6",
            "refactor: A" + "I-assisted cleanup",
            "fix: pair-programmed with an L" + "LM",
            f"fix: as suggested by {BOT.lower()}/op" + "us",
            "fix: written with G" + "PT",
            "fix: x\n\nAssisted-" + "by: o3",
            "fix: written with the help of an A" + "I",
            "fix: x\n\nCo-authored-" + "by: someone <someone@example.com>",
            "fix: tuned with Qw" + "en3",
            "refactor: A" + "I" + chr(0x2013) + "assisted cleanup",
            "fix: suggested by Cl" + chr(0x0430) + "ude",
        ):
            self.assertTrue(check_attribution.problems(text, message=True), text)

    def test_ordinary_words_and_subjects_pass(self):
        for text in (
            "docs: add a haiku and a fable to the examples",
            "fix(table): keep the cursor on the selected row",
            "feat(api): paginate by cursor",
            "docs(ai): tighten the rules for AI projects",
            "docs: update CLAUDE.md and .codex/hooks.json",
        ):
            self.assertEqual(check_attribution.problems(text, message=True), [], text)

    def test_a_path_or_a_plain_message_passes(self):
        for text in ("docs(harness): add the sync script\n\n- Generate .claude/agents from .agents/", "docs: update CLAUDE.md"):
            self.assertEqual(check_attribution.problems(text, message=True), [], text)

    def test_a_generic_credit_fails_in_a_message_and_passes_as_a_documented_example(self):
        line = "Generated " + "with an AI coding tool"
        self.assertTrue(check_attribution.problems(line, message=True))
        self.assertEqual(check_attribution.problems(line), [])

    def test_the_ai_co_author_trailer_passes_and_only_that_trailer(self):
        allowed = "Co-Authored-" + f"By: {BOT} <noreply@" + "anthropic.com>"
        self.assertEqual(allowed, check_attribution.AI_TRAILER)
        message = f"fix(api): reject an expired token\n\n- Reject an expired token\n\n{allowed}\n"
        self.assertEqual(check_attribution.problems(message, message=True), [])
        editor = message.replace("\n", "\r\n") + "# Please enter the commit message\n"
        self.assertEqual(check_attribution.problems(editor, message=True), [])
        verbose = f"{message}{check_attribution.SCISSORS}\n# Do not modify the line above.\ndiff --git a/x b/x\n+x\n"
        self.assertEqual(check_attribution.problems(verbose, message=True), [])
        self.assertEqual(check_attribution.problems(f'git commit -m "fix: x" -m "{allowed}"'), [])
        for variant in (
            allowed.replace(BOT, BOT + " Op" + "us"),
            allowed.replace("anthropic.com", "example.com"),
            f"fix: x\n\n{allowed}\nAssisted-" + "by: o3",
            f"fix: x, written by {BOT}\n\n{allowed}",
            f"fix: x\n\n{allowed}\n{allowed}",
            f"fix: x\n\n{allowed}\n\n- Fix x",
            f"fix: x {allowed}",
            f"fix: x\n\n{allowed} Op" + "us",
        ):
            self.assertTrue(check_attribution.problems(variant, message=True), variant)

    def test_prose_about_the_rule_passes(self):
        self.assertEqual(check_attribution.problems("- No co-author trailer and no generated-with line."), [])


def load_tests(loader, tests, pattern):
    """Run the tests of scripts/harness/tests/ with the ones above."""
    tests.addTests(loader.discover(str(TESTS), pattern="test_*.py", top_level_dir=str(TESTS)))
    return tests


def names(suite):
    """The dotted name of every test in a suite."""
    return [name for part in suite for name in (names(part) if isinstance(part, unittest.TestSuite) else [part.id()])]


def run_one(name):
    """Run one test by name in a worker: whether it passed, whether it was skipped, and its output."""
    out = io.StringIO()
    result = unittest.TextTestRunner(out).run(unittest.defaultTestLoader.loadTestsFromName(name))
    return result.wasSuccessful() and result.testsRun == 1, bool(result.skipped), out.getvalue()


def main():
    """Run every test, one per task on half the cores, since nearly all the time goes to starting Python and git."""
    start = time.monotonic()
    loader = unittest.TestLoader()
    tests = names(loader.loadTestsFromName("test_harness"))
    if loader.errors:
        print("\n".join(loader.errors), file=sys.stderr)
        return 1
    # A spawned worker imports from the current folder first, which may be any project's.
    os.chdir(HERE)
    # A forked worker skips atexit, which removes the fixture template.
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 1) // 2), mp_context=get_context("spawn")) as pool:
        failed = skipped = 0
        for passed, skip, out in pool.map(run_one, tests):
            print("." if passed else f"\n{out}", end="", file=sys.stderr, flush=True)
            failed, skipped = failed + (not passed), skipped + skip
    print(f"\nRan {len(tests)} tests in {time.monotonic() - start:.0f}s: {failed} failed, {skipped} skipped", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    # With a test name or a flag, the plain unittest runner takes over.
    unittest.main() if sys.argv[1:] else sys.exit(main())
