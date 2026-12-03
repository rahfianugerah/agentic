"""Tests for scripts/harness/run_log.py: start, result, decide, the command line, and the log's limits. Every folder is temporary; nothing reads or writes the real home or report folder.

Run: python -m unittest discover -s scripts/harness/tests -p "test_run_log.py" -v
"""

import inspect
import json
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import run_log  # noqa: E402

from run_log_fixture import CANARY, HARMLESS, SECRETS, Fixture, valid_report  # noqa: E402

class StartTest(Fixture):
    def test_start_creates_the_log(self):
        path = self.start()
        self.assertEqual(path, self.log_path())
        state = self.state()
        self.assertEqual(
            state,
            {
                "slug": "run-one",
                "project": "proj",
                "base_commit": "abcdef1",
                "request": "Add the feature",
                "started": "2026-12-02 12:00:00",
                "results": [],
                "decisions": [],
            },
        )

    def test_a_second_start_for_the_slug_is_refused_and_leaves_the_log(self):
        self.start()
        before = self.log_path().read_bytes()
        self.assertEqual(self.refused(self.start, request="Another"), "this run already has a log")
        self.assertEqual(self.log_path().read_bytes(), before)

    def test_request_rules(self):
        cases = {"empty": "", "blank": "   \n ", "over 300": "x" * 301, "control character": "a\x07b", "null byte": "a\x00b", "not text": 5}
        for label, value in cases.items():
            with self.subTest(label):
                self.refused(self.start, request=value)
                self.assertFalse(self.log_path().exists())
        self.start(request="x" * 300)

    def test_a_multi_line_request_collapses_to_one_line(self):
        self.start(request="line one\nline  two\r\n\tline three")
        self.assertEqual(self.state()["request"], "line one line two line three")

    def test_a_shell_expression_is_stored_as_text_and_never_evaluated(self):
        marker = self.tmp / "pwned"
        text = f"$(touch {marker}) `touch {marker}` ; touch {marker}"
        self.start(request=text)
        self.assertEqual(self.state()["request"], text)
        self.assertFalse(marker.exists())

    def test_base_must_be_a_hex_sha(self):
        for base in ("main", "ABCDEF1", "abcde", "a" * 41, "abcdef1; id", "$(id)", "", "--version"):
            with self.subTest(base=base):
                self.assertEqual(self.refused(self.start, base=base), "--base is not valid")
        self.start(slug="run-two", base="a" * 40)
        self.start(slug="run-three", base="abcdef1")

    def test_a_refused_start_writes_nothing(self):
        self.refused(self.start, base="nope")
        self.assertEqual(list(self.reports.rglob("*.json")), [])



class InputTest(Fixture):
    def test_dash_reads_stdin_and_a_path_reads_the_file(self):
        with self.with_stdin("from stdin é".encode()):
            self.assertEqual(run_log.read_input("-", "request"), "from stdin é")
        path = self.put(self.tmp / "in.txt", "from file")
        self.assertEqual(run_log.read_input(str(path), "request"), "from file")

    def test_unreadable_sources_are_refused(self):
        folder = self.tmp / "adir"
        folder.mkdir()
        for source in (self.tmp / "missing.txt", folder):
            with self.subTest(source=source.name):
                self.assertEqual(self.refused(run_log.read_input, str(source), "request"), "request: not a readable regular file")

    def test_a_link_is_refused(self):
        target = self.put(self.tmp / "real.txt", "x")
        self.link(self.tmp / "alias.txt", target)
        self.assertEqual(self.refused(run_log.read_input, str(self.tmp / "alias.txt"), "request"), "request: not a readable regular file")

    def test_over_64_kb_is_refused_from_a_file_and_from_stdin(self):
        path = self.put(self.tmp / "big.txt", "x" * (64 * 1024 + 1))
        self.assertIn("larger than 64 KB", self.refused(run_log.read_input, str(path), "request"))
        with self.with_stdin(b"x" * (64 * 1024 + 1)):
            self.assertIn("longer than", self.refused(run_log.read_input, "-", "request"))
        self.put(self.tmp / "edge.txt", "x" * (64 * 1024))
        self.assertEqual(len(run_log.read_input(str(self.tmp / "edge.txt"), "request")), 64 * 1024)

    def test_non_utf8_is_refused(self):
        path = self.put(self.tmp / "bad.bin", data=b"\xff\xfe\x00bad")
        self.assertEqual(self.refused(run_log.read_input, str(path), "request"), "request is not UTF-8 text")
        with self.with_stdin(b"\xff\xfe"):
            self.assertEqual(self.refused(run_log.read_input, "-", "request"), "request is not UTF-8 text")

    def test_read_object_needs_a_json_object(self):
        for text, message in (("{bad", "x is not valid JSON"), ("[1]", "x must be a JSON object"), ("5", "x must be a JSON object")):
            with self.subTest(text=text):
                self.put(self.tmp / "o.json", text)
                self.assertEqual(self.refused(run_log.read_object, str(self.tmp / "o.json"), "x"), message)

    def test_free_text_is_never_taken_from_the_command_line(self):
        code, out, err = self.cli("start", "--slug", "run-one", "--base", "abcdef1", "--request", "some free text")
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("error: request: not a readable regular file"), err)
        self.assertFalse((self.cli_folder / "run-run-one-log.json").exists())
        code, out, err = self.cli("result", "--slug", "run-one", "--task", "T-05", "--json", '{"status": "Done"}')
        self.assertEqual((code, out), (2, ""))
        help_text = "".join(self.cli(command, "--help")[1] for command in ("start", "result", "decide", "render"))
        for option in ("--agent", "--text", "--what", "--why", "--summary", "--evidence"):
            self.assertNotIn(option, help_text)



class ResultTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def test_only_the_four_closing_keys_are_kept(self):
        raw = self.closing(agent="evil", extra=CANARY, token=CANARY)
        self.result(raw, commit="abcdef1")
        record = self.state()["results"][0]
        self.assertEqual(
            record,
            {
                "time": "2026-12-02 12:00:00",
                "task": "T-05",
                "agent": "backend-engineer",
                "status": "Done",
                "report": (self.folder / self.report_name()).as_posix(),
                "summary": "Built it.",
                "next": "security-engineer",
                "commit": "abcdef1",
            },
        )
        self.assertNotIn(CANARY, self.log_path().read_text(encoding="utf-8"))

    def test_there_is_no_agent_argument(self):
        self.assertEqual(list(inspect.signature(run_log.result_record).parameters), ["raw", "task", "commit", "folder", "engine"])
        code, out, err = self.cli("result", "--slug", "run-one", "--task", "T-05", "--json", "-", "--agent", "security-engineer", stdin=b"{}")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--agent", err)

    def test_the_status_must_be_one_of_the_five(self):
        for status in ("Passed", "done", "", None, 5, ["Done"], {"a": 1}):
            with self.subTest(status=status):
                self.assertEqual(self.refused_unchanged(self.result, self.closing(status=status)), "status is not one of the five statuses")
        for status in ("Done", "Pass", "Fail", "Blocked", "Needs Decision"):
            self.result(self.closing(status=status))
        self.assertEqual(len(self.state()["results"]), 5)

    def test_inline_is_refused(self):
        message = self.refused_unchanged(self.result, self.closing(report="inline"))
        self.assertEqual(message, "report must be a saved report file inside the report folder")

    def test_a_report_outside_the_report_folder_is_refused(self):
        name = self.report_name()
        sub = self.folder / "sub"
        cases = {
            "another folder": str(self.tmp / name),
            "dotdot": str(self.folder / ".." / "other" / name),
            "a subfolder": str(sub / name),
            "wrong extension": str(self.folder / name.replace(".md", ".txt")),
            "not a report name": str(self.folder / "notes.md"),
            "a space in the name": str(self.folder / "report-a b-to-c.md"),
            "over 400 characters": str(self.folder / ("report-" + "a" * 400 + ".md")),
            "not text": 5,
            "none": None,
            "empty": "",
        }
        for label, value in cases.items():
            with self.subTest(label):
                message = self.refused_unchanged(self.result, self.closing(report=value))
                self.assertEqual(message, "report must be a saved report file inside the report folder")

    def test_a_linked_report_file_is_refused(self):
        target = self.put(self.tmp / "elsewhere.md", "x")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.link(self.folder / self.report_name(), target)
        message = self.refused_unchanged(self.result)
        self.assertEqual(message, "report must be a saved report file inside the report folder")

    def test_report_ref_accepts_report_and_run_files_in_the_folder(self):
        for name in ("report-a-b.md", "report-a-b.json", "run-x-log.json", "run-x-standard.json"):
            with self.subTest(name=name):
                self.assertEqual(run_log.report_ref(str(self.folder / name), self.folder), (self.folder / name).as_posix())
        forward = self.folder.as_posix() + "/report-a-b.md"
        self.assertEqual(run_log.report_ref(forward, self.folder), forward)

    def test_the_agent_comes_from_the_report_name(self):
        for frm in ("code-reviewer", "security-engineer", "qa-engineer"):
            self.result(self.closing(frm=frm))
        self.assertEqual([r["agent"] for r in self.state()["results"]], ["code-reviewer", "security-engineer", "qa-engineer"])

    def test_an_agent_that_is_not_known_from_the_name_is_refused(self):
        cases = {
            "an unknown agent": str(self.folder / "report-intruder-to-user-x-20261202-12_00_00.md"),
            "a name that is not a report": str(self.folder / "report-nofrom.md"),
            "README is not an agent": str(self.folder / "report-README-to-user-x.md"),
        }
        for label, report in cases.items():
            with self.subTest(label):
                message = self.refused_unchanged(self.result, self.closing(report=report))
                self.assertEqual(message, "the agent is not known from the report name")

    def test_next_must_be_an_agent_user_or_none(self):
        for value in ("security-engineer", "user", "none", "code-reviewer"):
            self.result(self.closing(next=value))
        for value in ("intruder", "README", "", None, 5, "User"):
            with self.subTest(value=value):
                self.assertEqual(self.refused_unchanged(self.result, self.closing(next=value)), "next is not a known agent, user, or none")

    def test_task_codes(self):
        for task in ("T-05", "T-105", "T-99"):
            self.result(task=task)
        for task in ("T-5", "T-1234", "t-05", "T-05 ", "T05", "", "$(id)"):
            with self.subTest(task=task):
                self.assertEqual(self.refused_unchanged(self.result, task=task), "the task is not valid")

    def test_commit_is_hex_only(self):
        self.result(commit="a" * 40)
        self.result(commit=None)
        self.assertEqual([r["commit"] for r in self.state()["results"]], ["a" * 40, None])
        for commit in ("xyz1234", "abcde", "ABCDEF1", "a" * 41, "abcdef1; id"):
            with self.subTest(commit=commit):
                self.assertEqual(self.refused_unchanged(self.result, commit=commit), "--commit is not valid")

    def test_summary_rules(self):
        self.result(self.closing(summary="x" * 300))
        self.result(self.closing(summary="one\ntwo   three"))
        self.assertEqual(self.state()["results"][1]["summary"], "one two three")
        for summary in ("x" * 301, "", "  ", "bell\x07", None, 5, ["a"]):
            with self.subTest(summary=summary):
                self.refused_unchanged(self.result, self.closing(summary=summary))

    def test_a_secret_in_a_summary_is_refused_naming_the_field(self):
        secret = SECRETS["github token"]
        message = self.refused_unchanged(self.result, self.closing(summary=f"token {secret} here"))
        self.assertIn("results[0].summary", message)
        self.assertNotIn(secret, message)

    def test_a_saved_report_without_its_up_line_or_related_section_is_refused_and_the_log_is_unchanged(self):
        report = self.folder / self.report_name()
        for label, text in (("neither", "# Report\n\nBuilt it.\n"), ("no related", "> Up: [[report.rules.md]]\n\n# Report\n\nBuilt it.\n")):
            with self.subTest(label):
                self.put(report, text)
                message = self.refused_unchanged(self.result, self.closing())
                self.assertTrue(message.startswith("the saved report fails check_docs.check_report with"), message)
                self.assertIn("related", message)
                self.assertNotIn("Built it.", message)
        self.put(report, "# Report\n\n## Related\n\n- [[report.rules.md]]\n")
        self.assertIn("up-link", self.refused_unchanged(self.result, self.closing()))
        report.unlink()
        self.assertIn("report", self.refused_unchanged(lambda: run_log.add("run-one", self.project, "results", lambda f: run_log.result_record(self.closing(), "T-05", None, f, engine=self.engine), **self.where)))
        self.put(report, valid_report())
        self.result()
        self.assertEqual(len(self.state()["results"]), 1)

    def test_no_agent_files_is_an_error(self):
        for path in (self.engine / ".agents" / "agents").glob("*.md"):
            path.unlink()
        self.assertEqual(self.refused(self.result), "no agent files were found")

    def test_a_linked_agent_file_is_not_an_agent(self):
        target = self.put(self.tmp / "ghost.md", "x")
        self.link(self.engine / ".agents" / "agents" / "ghost.md", target)
        self.assertNotIn("ghost", run_log.known_agents(self.engine))



class DecideTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def test_what_and_why_are_required_and_evidence_and_result_optional(self):
        self.decide({"what": "Keep it", "why": "It is simple"})
        self.decide({"what": "Keep it", "why": "Simple", "evidence": "see T-05", "result": "kept"}, principle="no-quick-fix")
        first, second = self.state()["decisions"]
        self.assertEqual(
            first, {"time": "2026-12-02 12:00:00", "what": "Keep it", "why": "It is simple", "evidence": "", "result": "", "principle": ""}
        )
        self.assertEqual((second["evidence"], second["result"], second["principle"]), ("see T-05", "kept", "no-quick-fix"))
        message = "the decision needs what and why, and may add evidence and result"
        for raw in ({"what": "x"}, {"why": "y"}, {}, {"what": "x", "why": "y", "extra": "z"}, {"what": "x", "why": "y", "agent": "z"}):
            with self.subTest(raw=raw):
                self.assertEqual(self.refused_unchanged(self.decide, raw), message)

    def test_values_must_be_text(self):
        for value in (5, None, ["a"], {"a": 1}):
            with self.subTest(value=value):
                self.refused_unchanged(self.decide, {"what": value, "why": "y"})

    def test_empty_required_fields_are_refused(self):
        for key in ("what", "why"):
            self.refused_unchanged(self.decide, {"what": "x", "why": "y", key: "  "})

    def test_caps(self):
        for key, cap in (("what", 200), ("why", 500), ("evidence", 300), ("result", 300)):
            with self.subTest(key=key):
                good = {"what": "x", "why": "y", key: "a" * cap}
                self.decide(good)
                bad = {"what": "x", "why": "y", key: "a" * (cap + 1)}
                self.assertIn(f"at most {cap} characters", self.refused_unchanged(self.decide, bad))

    def test_multi_line_text_collapses_to_one_line(self):
        self.decide({"what": "a\nb\tc", "why": "one\r\ntwo"})
        record = self.state()["decisions"][0]
        self.assertEqual((record["what"], record["why"]), ("a b c", "one two"))

    def test_principle_is_kebab_case(self):
        self.decide({"what": "x", "why": "y"}, principle="no-quick-fix")
        self.decide({"what": "x", "why": "y"}, principle="a1")
        for principle in ("Bad_Name", "a b", "../x", "-a", "a-", "a--b", "UP"):
            with self.subTest(principle=principle):
                self.assertEqual(self.refused_unchanged(self.decide, {"what": "x", "why": "y"}, principle=principle), "--principle is not valid")

    def test_every_secret_shape_is_refused_naming_only_the_field(self):
        for label, secret in SECRETS.items():
            with self.subTest(label):
                message = self.refused_unchanged(self.decide, {"what": "ok", "why": f"because {secret} appears"})
                self.assertIn("looks like a secret or personal data", message)
                self.assertIn("decisions[0].why", message)
                self.assertNotIn(secret, message)
                for fragment in (secret[:8], secret[-8:]):
                    self.assertNotIn(fragment, message)

    def test_a_secret_is_refused_in_each_field(self):
        secret = SECRETS["AWS key id"]
        for key in ("what", "why", "evidence", "result"):
            with self.subTest(key=key):
                raw = {"what": "x", "why": "y", key: secret}
                message = self.refused_unchanged(self.decide, raw)
                self.assertIn(f"decisions[0].{key}", message)
                self.assertNotIn(secret, message)

    def test_a_fullwidth_lookalike_is_refused(self):
        secret = SECRETS["github token"]
        wide = "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in secret)
        self.assertNotEqual(wide, secret)
        message = self.refused_unchanged(self.decide, {"what": "x", "why": wide})
        self.assertIn("decisions[0].why", message)

    def test_harmless_values_are_not_refused(self):
        for label, value in HARMLESS.items():
            with self.subTest(label):
                self.decide({"what": f"See {value}", "why": "y"})
        self.assertEqual(len(self.state()["decisions"]), len(HARMLESS))

    def test_the_screen_stays_fast_on_a_long_single_token(self):
        # A catch-up may be 64 KB; a regex that rescans a long run from every start makes it take seconds.
        began = time.monotonic()
        run_log.screen({"catch-up": "a" * (64 * 1024)})
        run_log.screen({"catch-up": "1" * (64 * 1024)})
        self.assertLess(time.monotonic() - began, 2.0)

    def test_the_screen_names_each_field(self):
        message = self.refused(run_log.screen, {"first": "fine", "second": SECRETS["email"]})
        self.assertEqual(message, "second looks like a secret or personal data, so nothing was written")
        run_log.screen({"x": "nothing to see", "n": 5})



class CommandLineTest(Fixture):
    def test_the_whole_flow_through_the_command_line(self):
        code, out, err = self.cli("start", "--slug", "run-one", "--base", "abcdef1", "--request", "-", stdin=b"Add the feature\n")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(Path(out.strip()).resolve(), (self.cli_folder / "run-run-one-log.json").resolve())
        name = self.report_name()
        self.put(self.cli_folder / name, valid_report())
        raw = {"status": "Done", "report": str(self.cli_folder / name), "summary": "Built it.", "next": "security-engineer", "agent": "evil"}
        code, out, err = self.cli("result", "--slug", "run-one", "--task", "T-05", "--commit", "abcdef1", "--json", "-", stdin=json.dumps(raw).encode())
        self.assertEqual((code, err), (0, ""))
        decision = json.dumps({"what": "Keep", "why": "Simple"}).encode()
        self.assertEqual(self.cli("decide", "--slug", "run-one", "--input", "-", "--principle", "no-quick-fix", stdin=decision)[0], 0)
        code, out, err = self.cli("render", "--slug", "run-one", "--status", "Done", "--catch-up", "-", stdin=b"All good.\n")
        self.assertEqual((code, err), (0, ""))
        report = Path(out.strip())
        self.assertTrue(report.name.startswith("report-orchestrator-to-user-run-one-"), report.name)
        text = report.read_text(encoding="utf-8")
        self.assertIn("T-05", text)
        self.assertIn("All good.", text)
        state = json.loads((self.cli_folder / "run-run-one-log.json").read_text(encoding="utf-8"))
        self.assertEqual([len(state[key]) for key in ("results", "decisions")], [1, 1])
        self.assertEqual(state["results"][0]["agent"], "backend-engineer")

    def test_a_shell_expression_on_stdin_is_stored_not_evaluated(self):
        marker = self.tmp / "pwned"
        text = f"$(touch {marker}) and `touch {marker}`"
        code, out, err = self.cli("start", "--slug", "run-one", "--base", "abcdef1", "--request", "-", stdin=text.encode())
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads((self.cli_folder / "run-run-one-log.json").read_text(encoding="utf-8"))["request"], text)
        self.assertFalse(marker.exists())
        self.assertFalse((self.project / "pwned").exists())

    def start_cli(self):
        code, _, err = self.cli("start", "--slug", "run-one", "--base", "abcdef1", "--request", "-", stdin=b"Add it")
        self.assertEqual(code, 0, err)

    def test_a_refusal_is_one_error_line_with_exit_2_and_no_stdout(self):
        self.start_cli()
        secret = SECRETS["github token"]
        raw = json.dumps({"what": "x", "why": secret}).encode()
        code, out, err = self.cli("decide", "--slug", "run-one", "--input", "-", stdin=raw)
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("error: "), err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertNotIn(secret, err)

    def test_a_ghp_token_in_a_field_is_refused_naming_only_the_field(self):
        self.start_cli()
        secret = "ghp_" + "A" * 36
        raw = json.dumps({"what": "x", "why": "y", "evidence": secret}).encode()
        before = (self.cli_folder / "run-run-one-log.json").read_bytes()
        code, out, err = self.cli("decide", "--slug", "run-one", "--input", "-", stdin=raw)
        self.assertEqual(code, 2)
        self.assertIn("decisions[0].evidence", err)
        self.assertNotIn(secret, err + out)
        self.assertEqual((self.cli_folder / "run-run-one-log.json").read_bytes(), before)

    def test_a_closing_status_that_is_a_list_is_a_refusal_not_a_crash(self):
        self.start_cli()
        report = self.cli_folder / self.report_name()
        for status in ('["Done"]', '{"a": 1}'):
            with self.subTest(status=status):
                raw = f'{{"status": {status}, "report": {json.dumps(str(report))}, "summary": "s", "next": "user"}}'
                code, out, err = self.cli("result", "--slug", "run-one", "--task", "T-05", "--json", "-", stdin=raw.encode())
                self.assertEqual((code, out), (2, ""))
                self.assertEqual(err.strip(), "error: status is not one of the five statuses")

    def test_an_os_error_prints_only_the_exception_type(self):
        (self.engine / "report").write_text("a file where the folder should be", encoding="utf-8")
        code, out, err = self.cli("start", "--slug", "run-one", "--base", "abcdef1", "--request", "-", stdin=b"x")
        self.assertEqual((code, out), (2, ""))
        self.assertRegex(err, r"^error: a file could not be read or written \(\w+\)\r?\n$")
        self.assertNotIn(str(self.tmp), err)

    def test_a_missing_log_is_refused_with_a_hint(self):
        code, out, err = self.cli("decide", "--slug", "run-one", "--input", "-", stdin=b'{"what": "x", "why": "y"}')
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.strip(), "error: there is no run log for this slug; run start first")



class CapsAndShapeTest(Fixture):
    def craft(self, decisions, pad=0, slug="run-one"):
        record = {"time": "2026-12-02 12:00:00", "what": "x", "why": "y", "evidence": "", "result": "", "principle": ""}
        state = {
            "slug": slug,
            "project": "proj",
            "base_commit": "abcdef1",
            "request": "r",
            "started": "2026-12-02 12:00:00",
            "results": [],
            "decisions": [dict(record) for _ in range(decisions)],
        }
        if pad:
            state["decisions"][0]["pad"] = ""
            size = len((json.dumps(state, indent=2, ensure_ascii=False) + "\n").encode())
            # Spaced words keep every token short, so the secret screen stays fast on this padding.
            state["decisions"][0]["pad"] = ("x " * run_log.STATE_MAX)[: run_log.STATE_MAX - 10 - size]
        self.log_path(slug).write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    def test_over_500_entries_in_a_list_are_refused(self):
        self.start()
        self.craft(499)
        self.note()
        self.assertEqual(len(self.state()["decisions"]), 500)
        message = self.refused_unchanged(self.note)
        self.assertTrue(message.startswith("a run log holds at most 500 entries per list"), message)
        self.assertIn("start a new run with a new slug", message)

    def test_a_log_over_2_mb_is_refused(self):
        self.start()
        self.craft(1, pad=1)
        self.assertLessEqual(self.log_path().stat().st_size, run_log.STATE_MAX)
        self.assertEqual(self.refused_unchanged(self.note), "the run log is too large")

    def test_a_log_file_over_2_mb_cannot_be_loaded(self):
        self.start()
        self.log_path().write_text(" " * (run_log.STATE_MAX + 1), encoding="utf-8")
        self.assertIn("larger than 2048 KB", self.refused(self.note))

    def test_a_damaged_log_is_refused(self):
        self.start()
        cases = {
            "not JSON": ("{bad", "the run log is not valid JSON"),
            "not an object": ("[]", "the run log has the wrong shape"),
            "another slug": (json.dumps({"slug": "other-run", "results": [], "decisions": []}), "the run log has the wrong shape"),
            "a list missing": (json.dumps({"slug": "run-one", "results": []}), "the run log has the wrong shape"),
        }
        for label, (text, message) in cases.items():
            with self.subTest(label):
                self.log_path().write_text(text, encoding="utf-8")
                self.assertEqual(self.refused(self.note), message)

    def test_a_linked_log_is_treated_as_missing(self):
        target = self.put(self.tmp / "real-log.json", "{}")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.link(self.log_path(), target)
        self.assertEqual(self.refused(self.note), "there is no run log for this slug; run start first")



class ConfinementTest(Fixture):
    def test_an_escaping_slug_is_refused_before_anything_is_written(self):
        for slug in ("../x", "a/b-c", "..\\x-y", "A-b", "smoke", "a b", ""):
            with self.subTest(slug=slug):
                self.assertEqual(self.refused(self.start, slug=slug), "the slug is not valid")
        self.assertEqual(list(self.reports.iterdir()), [])
        self.assertEqual(list(self.tmp.glob("x*")), [])

    def test_a_project_name_outside_the_pattern_is_refused(self):
        for name in ("my proj", "x" * 101):
            folder = self.home / "work" / name
            folder.mkdir()
            with self.subTest(name=name):
                message = self.refused(run_log.start, "run-one", folder, "abcdef1", "r", **self.where)
                self.assertEqual(message, "the project folder name is not valid")
        self.assertEqual(list(self.reports.iterdir()), [])

    def test_writes_are_atomic_and_stay_inside_the_project_report_folder(self):
        self.start()
        self.result()
        self.decide({"what": "x", "why": "y"})
        self.render()
        self.assertEqual(list(self.reports.iterdir()), [self.folder])
        self.assertEqual([p for p in self.folder.iterdir() if p.name.startswith(".part-")], [])
        self.assertEqual({p.name.split("-")[0] for p in self.folder.iterdir()}, {"report", "run"})

    def test_a_failed_write_leaves_no_temporary_file_and_the_old_log(self):
        self.start()
        before = self.log_path().read_bytes()
        with mock.patch.object(sys.modules["standard"].os, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.note()
        self.assertEqual(self.log_path().read_bytes(), before)
        self.assertEqual([p.name for p in self.folder.iterdir()], [self.log_path().name])

    def test_nothing_is_written_into_the_project(self):
        self.put(self.project / "keep.txt")
        before = sorted(p.relative_to(self.project).as_posix() for p in self.project.rglob("*"))
        self.start()
        self.result()
        self.render()
        self.assertEqual(sorted(p.relative_to(self.project).as_posix() for p in self.project.rglob("*")), before)

    def test_a_linked_report_folder_is_refused(self):
        real = self.tmp / "elsewhere"
        real.mkdir()
        self.link(self.folder, real)
        self.assertEqual(self.refused(self.start), "the report folder is a link")
        self.assertEqual(list(real.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
