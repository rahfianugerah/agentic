"""Tests for the Codex written limits: each tool an agent lacks becomes one sentence at the top of its instructions, and an agent without
`run` also gets its shell tool switched off.

Every sync runs in a fixture sandbox whose home variables point at an empty temporary folder, so no run can reach the real ~/.claude,
~/.codex, or ~/.agents. The sentences below are written out in full on purpose: a test that imported them from the adapter would pass
whatever the adapter said.
"""

import re
import tomllib
import unittest

import fixtures
from fixtures import Sandbox

from adapters import codex

EDIT = "You change no source file in this role. A report is the only file you write."
RUN = "You never run a shell command, a script, a test, or any other program; ask the session instead."
WEB = "You never fetch a web page or search the web yourself; a command the brief's `verify` names may still reach the network."
SENTENCES = {"edit": EDIT, "run": RUN, "web": WEB}

# The tools each fixture agent holds in the matrix, and the tools it therefore lacks. The counts differ (edit 2, run 1, web 3), so a
# warning that counted the wrong tool would show.
MATRIX = {
    "orchestrator": ("read, search, run, delegate", {"edit", "web"}),
    "code-reviewer": ("read, search, run", {"edit", "web"}),
    "qa-engineer": ("read, search, edit, run", {"web"}),
    "backend-engineer": ("read, search, edit, web", {"run"}),
}
TARGET = {"models": {"deep": "m-deep", "build": "m-build", "fast": "m-fast"}}


def agent(name, tools, body="## Job\n\nDo the job.\n"):
    return {"name": name, "description": "A role.", "tier": "build", "tools": tools, "body": body}


def render_one(tools, body="## Job\n\nDo the job.\n"):
    """The text of one generated Codex agent, built in process from an agent that holds exactly `tools`."""
    out = codex.render([agent("solo", tools, body)], [], TARGET)
    return out[("agents", "solo.toml")]


class CodexLimitsInProcess(unittest.TestCase):
    def test_an_agent_without_run_gets_the_shell_sentence_and_the_shell_switch(self):
        text = render_one(["read", "search", "edit", "web"])
        parsed = tomllib.loads(text)
        self.assertIn(RUN, parsed["developer_instructions"])
        self.assertEqual(parsed["features"], {"shell_tool": False})

    def test_an_agent_without_web_gets_the_web_sentence(self):
        parsed = tomllib.loads(render_one(["read", "search", "edit", "run"]))
        self.assertIn(WEB, parsed["developer_instructions"])

    def test_an_agent_without_edit_gets_the_read_only_line(self):
        parsed = tomllib.loads(render_one(["read", "search", "run"]))
        self.assertIn(EDIT, parsed["developer_instructions"])

    def test_an_agent_that_lacks_nothing_gets_no_sentence_and_no_features_table(self):
        body = "## Job\n\nDo the job.\n"
        parsed = tomllib.loads(render_one(["read", "search", "edit", "run", "web", "delegate"], body))
        self.assertEqual(parsed["developer_instructions"], body)
        self.assertNotIn("features", parsed)

    def test_an_agent_that_holds_run_gets_neither_the_shell_sentence_nor_a_features_table(self):
        text = render_one(["read", "run"])
        parsed = tomllib.loads(text)
        self.assertNotIn(RUN, parsed["developer_instructions"])
        self.assertNotIn("features", parsed)
        self.assertNotIn("shell_tool", text)

    def test_an_agent_that_holds_web_gets_no_web_sentence(self):
        parsed = tomllib.loads(render_one(["read", "web"]))
        self.assertNotIn(WEB, parsed["developer_instructions"])

    def test_an_agent_that_holds_edit_gets_no_read_only_line(self):
        parsed = tomllib.loads(render_one(["read", "edit"]))
        self.assertNotIn(EDIT, parsed["developer_instructions"])

    def test_the_limits_come_first_in_the_order_edit_run_web_and_the_body_follows(self):
        body = "## Job\n\nDo the job.\n"
        instructions = tomllib.loads(render_one(["read", "search"], body))["developer_instructions"]
        self.assertTrue(instructions.startswith(EDIT), instructions)
        self.assertLess(instructions.index(EDIT), instructions.index(RUN))
        self.assertLess(instructions.index(RUN), instructions.index(WEB))
        self.assertLess(instructions.index(WEB), instructions.index(body))
        self.assertTrue(instructions.endswith(body), instructions)

    def test_a_body_with_triple_quotes_still_parses_and_keeps_its_limits_and_switch(self):
        body = "## Job\n\nSay '''quoted''' text.\n"
        parsed = tomllib.loads(render_one(["read", "search"], body))
        instructions = parsed["developer_instructions"]
        self.assertTrue(instructions.startswith(EDIT), instructions)
        self.assertTrue(instructions.endswith(body), instructions)
        self.assertEqual(parsed["features"], {"shell_tool": False})

    def test_the_warnings_name_one_line_per_limit_with_the_count_of_agents_it_reaches(self):
        agents = [
            agent("a", ["read", "run"]),  # lacks edit, web
            agent("b", ["read", "run"]),  # lacks edit, web
            agent("c", ["read", "run"]),  # lacks edit, web
            agent("d", ["read", "edit", "web"]),  # lacks run
            agent("e", ["read", "edit", "run"]),  # lacks web
        ]
        lines = codex.warnings(agents, [])
        for tool, expected in (("edit", 3), ("run", 1), ("web", 4)):
            with self.subTest(tool=tool):
                found = [line for line in lines if re.search(rf"\b\d+ agents without {tool}\b", line)]
                self.assertEqual(len(found), 1, lines)
                self.assertEqual(int(re.search(r"(\d+) agents without", found[0]).group(1)), expected, found[0])
        run_line = next(line for line in lines if "without run" in line)
        self.assertIn("shell tool is also switched off", run_line)
        for line in lines:
            if "without run" not in line:
                self.assertNotIn("shell tool", line)


class CodexLimitsGenerated(Sandbox):
    """The files the sync writes for the matrix of agents."""

    def setUp(self):
        super().setUp()
        for name, (tools, _) in MATRIX.items():
            original = next(row[2] for rows in fixtures.ROLES.values() for row in rows if row[0] == name)
            self.edit(self.agent(name), f"tools: {original}\n", f"tools: {tools}\n")
        self.result = self.sync()
        self.assert_ok(self.result)

    def codex_agent(self, name):
        text = self.read(f".codex/agents/{name}.toml")
        return text, tomllib.loads(text)

    def test_every_generated_codex_file_parses_with_tomllib(self):
        files = sorted(self.path(".codex/agents").glob("*.toml"))
        self.assertEqual({p.stem for p in files}, set(MATRIX))
        for path in files:
            with self.subTest(agent=path.stem):
                parsed = tomllib.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(parsed["name"], path.stem)
                self.assertTrue(parsed["developer_instructions"])

    def test_each_agent_holds_the_sentence_of_exactly_the_tools_it_lacks(self):
        for name, (_, lacking) in MATRIX.items():
            _, parsed = self.codex_agent(name)
            instructions = parsed["developer_instructions"]
            for tool, sentence in SENTENCES.items():
                with self.subTest(agent=name, tool=tool):
                    self.assertEqual(sentence in instructions, tool in lacking, instructions)

    def test_the_shell_switch_is_off_only_for_an_agent_without_run(self):
        for name, (_, lacking) in MATRIX.items():
            text, parsed = self.codex_agent(name)
            with self.subTest(agent=name):
                if "run" in lacking:
                    self.assertEqual(parsed["features"], {"shell_tool": False})
                else:
                    self.assertNotIn("features", parsed)
                    self.assertNotIn("[features]", text)

    def test_the_limits_come_first_in_the_order_edit_run_web_ahead_of_the_body(self):
        for name, (_, lacking) in MATRIX.items():
            _, parsed = self.codex_agent(name)
            instructions = parsed["developer_instructions"]
            present = [SENTENCES[tool] for tool in ("edit", "run", "web") if tool in lacking]
            with self.subTest(agent=name):
                self.assertTrue(instructions.startswith(present[0]), instructions)
                positions = [instructions.index(sentence) for sentence in present]
                self.assertEqual(positions, sorted(positions))
                self.assertLess(positions[-1], instructions.index(f"Do the job of {name}."))

    def test_an_agent_without_edit_still_gets_the_read_only_line(self):
        _, parsed = self.codex_agent("code-reviewer")
        self.assertIn(EDIT, parsed["developer_instructions"])
        _, parsed = self.codex_agent("qa-engineer")
        self.assertNotIn(EDIT, parsed["developer_instructions"])

    def test_an_agent_that_lacks_all_three_tools_gets_all_three_sentences_in_order(self):
        self.edit(self.agent("backend-engineer"), "tools: read, search, edit, web\n", "tools: read, search\n")
        self.assert_ok(self.sync())
        _, parsed = self.codex_agent("backend-engineer")
        instructions = parsed["developer_instructions"]
        self.assertTrue(instructions.startswith(EDIT), instructions)
        self.assertLess(instructions.index(EDIT), instructions.index(RUN))
        self.assertLess(instructions.index(RUN), instructions.index(WEB))
        self.assertEqual(parsed["features"], {"shell_tool": False})

    def test_the_generated_claude_agents_carry_none_of_the_sentences(self):
        files = sorted(self.path(".claude/agents").glob("*.md"))
        self.assertEqual({p.stem for p in files}, set(MATRIX))
        for path in files:
            text = path.read_text(encoding="utf-8")
            for tool, sentence in SENTENCES.items():
                with self.subTest(agent=path.stem, tool=tool):
                    self.assertNotIn(sentence, text)
            with self.subTest(agent=path.stem, what="shell switch"):
                self.assertNotIn("shell_tool", text)

    def test_the_sync_warns_once_per_limit_with_its_count_and_says_the_shell_tool_is_off(self):
        lines = [line for line in self.result.stderr.splitlines() if line.startswith("warning: codex:")]
        for tool, expected in (("edit", 2), ("run", 1), ("web", 3)):
            with self.subTest(tool=tool):
                found = [line for line in lines if re.search(rf"\b\d+ agents without {tool}\b", line)]
                self.assertEqual(len(found), 1, lines)
                self.assertEqual(int(re.search(r"(\d+) agents without", found[0]).group(1)), expected, found[0])
        run_line = next(line for line in lines if "without run" in line)
        self.assertIn("shell tool is also switched off", run_line)
        for line in lines:
            if "without run" not in line:
                self.assertNotIn("shell tool", line)

    def test_the_generated_files_check_clean(self):
        self.assert_ok(self.check())


if __name__ == "__main__":
    unittest.main()
