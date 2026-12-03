"""Tests for the run report that scripts/harness/run_log.py renders: the template, the output, escaping, the links, and the repeat renders.

Run: python -m unittest discover -s scripts/harness/tests -p "test_run_log_render.py" -v
"""

import contextlib
import io
import json
import shutil
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
REAL_TEMPLATE = SCRIPTS.parents[1] / "template" / "run-report.template.md"
sys.path.insert(0, str(SCRIPTS))

import check_docs  # noqa: E402
import run_log  # noqa: E402

from run_log_fixture import CANARY, NOW, SECRETS, TEMPLATE, Fixture, valid_report  # noqa: E402

class RenderTemplateTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def assert_no_report(self):
        self.assertEqual([p for p in self.folder.iterdir() if p.name.startswith("report-")], [])

    def test_a_missing_template_is_refused_and_nothing_is_written(self):
        (self.engine / "template" / "run-report.template.md").unlink()
        before = self.log_path().read_bytes()
        self.assertEqual(self.refused(self.render), "template/run-report.template.md is missing")
        self.assert_no_report()
        self.assertEqual(self.log_path().read_bytes(), before)

    def test_a_missing_template_is_refused_even_before_a_log_exists(self):
        (self.engine / "template" / "run-report.template.md").unlink()
        self.assertEqual(self.refused(self.render, slug="other-run"), "template/run-report.template.md is missing")

    def test_an_unknown_placeholder_is_refused_by_name(self):
        self.put(self.engine / "template" / "run-report.template.md", TEMPLATE + "\n{{bogus}} {{other_one}}\n")
        message = self.refused(self.render)
        self.assertIn("bogus", message)
        self.assertIn("other_one", message)
        self.assertIn("does not fill", message)
        self.assert_no_report()

    def test_a_missing_section_placeholder_is_refused_by_name(self):
        self.put(self.engine / "template" / "run-report.template.md", TEMPLATE.replace("{{links}}", ""))
        message = self.refused(self.render)
        self.assertIn("lacks the placeholders", message)
        self.assertIn("links", message)
        self.assert_no_report()

    def test_spaces_inside_the_braces_are_accepted(self):
        self.put(self.engine / "template" / "run-report.template.md", TEMPLATE.replace("{{slug}}", "{{ slug }}"))
        self.assertIn("# run-one: run report", self.rendered())

    def test_a_status_outside_the_five_is_refused(self):
        self.assertEqual(self.refused(self.render, status="Mostly done"), "status is not one of the five statuses")
        self.assert_no_report()



class RenderOutputTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def test_the_five_statuses_have_their_colors(self):
        colors = {"Done": "green", "Pass": "green", "Fail": "red", "Blocked": "yellow", "Needs Decision": "yellow"}
        for status, color in colors.items():
            with self.subTest(status):
                self.assertIn(f'<code style="color: {color}">{status}</code>', self.rendered(status=status))

    def test_the_date_line_and_file_name_are_in_wib(self):
        path = self.render()
        self.assertEqual(path, self.folder / "report-orchestrator-to-user-run-one-20261202-12_00_00.md")
        text = path.read_text(encoding="utf-8")
        self.assertIn("*2026-12-02 12:00:00 WIB - run report - source: `proj` at `abcdef1`*", text)
        other = datetime(2026, 12, 2, 23, 30, 5, tzinfo=timezone.utc)
        self.assertEqual(self.render(now=other).name, "report-orchestrator-to-user-run-one-20261203-06_30_05.md")

    def test_log_timestamps_are_wib(self):
        self.note(now=datetime(2026, 12, 2, 18, 0, 0, tzinfo=timezone.utc))
        self.assertEqual(self.state()["decisions"][0]["time"], "2026-12-03 01:00:00")

    def test_there_is_one_tasks_row_per_result_in_order(self):
        for number, frm in enumerate(("backend-engineer", "security-engineer", "qa-engineer"), 5):
            self.result(self.closing(frm=frm, status="Pass"), task=f"T-{number:02d}", commit="abcdef1" if number == 6 else None)
        tasks = self.section(self.rendered(), "Tasks").strip().splitlines()
        self.assertEqual(tasks[0], "| Task | Agent | Status | Commit | Report |")
        self.assertEqual(len(tasks), 2 + 3)
        rows = tasks[2:]
        self.assertTrue(rows[0].startswith("| T-05 | backend-engineer | Pass |  | [[report-backend-engineer-to-qa-engineer-"), rows[0])
        self.assertTrue(rows[1].startswith("| T-06 | security-engineer | Pass | abcdef1 | [[report-security-engineer-to-qa-engineer-"), rows[1])
        self.assertTrue(rows[2].startswith("| T-07 | qa-engineer | Pass |"), rows[2])
        self.assertTrue(all(row.endswith(".md]] |") for row in rows))

    def test_no_results_gives_a_header_only_table(self):
        self.assertEqual(len(self.section(self.rendered(), "Tasks").strip().splitlines()), 2)

    def test_a_decision_has_a_row(self):
        self.decide({"what": "Keep it", "why": "Simple", "evidence": "e", "result": "r"}, principle="no-quick-fix")
        self.assertIn("| 2026-12-02 12:00:00 | Keep it | Simple | no-quick-fix | e | r |", self.rendered())

    def test_a_tampered_report_name_is_refused_at_render(self):
        self.result()
        self.tamper(lambda s: s["results"][0].update(report=str(self.folder / "report-a|b-to-c.md")))
        message = self.refused(self.render)
        self.assertEqual(message, "a report name is not valid")
        self.assertEqual([p for p in self.folder.iterdir() if p.name.startswith("report-orchestrator")], [])

    def test_a_tampered_secret_in_the_log_is_refused_at_render(self):
        secret = SECRETS["AWS key id"]
        self.note()
        self.tamper(lambda s: s["decisions"][0].update(what=f"x {secret}"))
        message = self.refused(self.render)
        self.assertIn("log.decisions[0].what", message)
        self.assertNotIn(secret, message)
        self.assertEqual([p for p in self.folder.iterdir() if p.name.startswith("report-")], [])

    def test_a_secret_in_the_catch_up_is_refused_naming_catch_up(self):
        secret = SECRETS["github token"]
        message = self.refused(self.render, catch_up=f"leaked {secret}")
        self.assertEqual(message, "catch-up looks like a secret or personal data, so nothing was written")
        self.assertEqual([p for p in self.folder.iterdir() if p.name.startswith("report-")], [])

    def test_the_log_is_never_changed_by_a_render(self):
        self.result()
        before = self.log_path().read_bytes()
        self.render()
        self.assertEqual(self.log_path().read_bytes(), before)

    def test_the_rendered_report_passes_check_report(self):
        self.result(self.closing(frm="code-reviewer", status="Pass"))
        self.decide({"what": "Keep it | and <b>this</b>", "why": "Simple"}, principle="no-quick-fix")
        path = self.render(catch_up="# Big\n## Mid\n> quote\nsee [[x.md]] and <img src=x>")
        self.assertEqual(check_docs.check_report(path), [])

    def test_a_render_that_fails_check_report_is_refused_and_leaves_no_report(self):
        self.put(self.engine / "template" / "run-report.template.md", TEMPLATE.replace("## Related\n\n- [[report.rules.md]]\n", ""))
        message = self.refused(self.render)
        self.assertTrue(message.startswith("the saved report fails check_docs.check_report with"), message)
        self.assertIn("related", message)
        self.assertEqual([p for p in self.folder.iterdir() if p.name.startswith("report-")], [])



class EscapingTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def test_a_cell_is_one_escaped_line(self):
        value = "a | b <script>alert(1)</script> > c [[x.md]]"
        self.decide({"what": value, "why": "y"})
        text = self.rendered()
        row = next(line for line in text.splitlines() if "alert(1)" in line)
        self.assertIn(r"a \| b &lt;script&gt;alert(1)&lt;/script&gt; &gt; c \[\[x.md\]\]", row)
        self.assertNotIn("<script>", text)
        self.assertNotIn("[[x.md]]", text)

    def test_a_line_break_in_a_tampered_cell_still_renders_one_line(self):
        self.decide({"what": "x", "why": "y"})
        self.tamper(lambda s: s["decisions"][0].update(what="first line\nsecond line | pipe\r\nthird"))
        text = self.rendered()
        row = next(line for line in text.splitlines() if "first line" in line)
        self.assertIn(r"first line second line \| pipe third", row)

    def test_a_cell_helper_cases(self):
        self.assertEqual(run_log.cell("a|b"), r"a\|b")
        self.assertEqual(run_log.cell("<b>"), "&lt;b&gt;")
        self.assertEqual(run_log.cell("[[x.md]]"), r"\[\[x.md\]\]")
        self.assertEqual(run_log.cell("a\n b"), "a b")
        self.assertEqual(run_log.cell(5), "5")

    def test_the_catch_up_is_escaped_and_keeps_deep_headings_and_quotes(self):
        catch_up = "# Big\n## Mid\n### Small\n> quote <b>x</b>\n<img src=x onerror=alert(1)>\nsee [[x.md]]"
        body = self.section(self.rendered(catch_up=catch_up), "Catch-Up").strip().splitlines()
        self.assertEqual(
            body,
            [r"\# Big", r"\## Mid", "### Small", "> quote &lt;b&gt;x&lt;/b&gt;", "&lt;img src=x onerror=alert(1)&gt;", r"see \[\[x.md\]\]"],
        )

    def test_a_heading_cannot_open_a_new_top_level_section(self):
        text = self.rendered(catch_up="## Walkthrough\nfake\n")
        self.assertEqual(text.count("\n## Catch-Up\n"), 1)
        self.assertEqual(text.count("\n## Links\n"), 1)
        self.assertNotIn("\n## Walkthrough\nfake", text)

    def test_the_walkthrough_is_escaped(self):
        self.review_report("## Walkthrough\n\nSee <b>bold</b> and [[x.md]]\n\n## Other\n\nNOT INCLUDED\n")
        body = self.section(self.rendered(), "Walkthrough")
        self.assertIn(r"See &lt;b&gt;bold&lt;/b&gt; and \[\[x.md\]\]", body)
        self.assertNotIn("NOT INCLUDED", self.rendered())

    def test_a_secret_in_the_walkthrough_refuses_the_render_naming_walkthrough(self):
        secret = SECRETS["JWT"]
        self.review_report(f"## Walkthrough\n\nleaked {secret}\n")
        message = self.refused(self.render)
        self.assertEqual(message, "walkthrough looks like a secret or personal data, so nothing was written")
        self.assertEqual([p for p in self.folder.iterdir() if p.name.startswith("report-orchestrator")], [])

    def test_an_image_or_link_in_inlined_text_comes_out_inert(self):
        hostile = "![pic](http://evil.example/a.png) and [click](http://evil.example/b) and [ref]: http://evil.example/c"
        self.review_report(f"## Walkthrough\n\n{hostile}\n")
        self.decide({"what": hostile, "why": "y"})
        path = self.render(catch_up=hostile)
        text = path.read_text(encoding="utf-8")
        self.assertIn("evil.example", text)
        self.assertNotIn("](", text)
        self.assertNotIn("![", text)
        self.assertNotIn("]:", text)
        self.assertEqual(check_docs.check_report(path), [])



class WalkthroughTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def test_it_comes_from_the_latest_code_reviewer_result_up_to_the_next_heading(self):
        self.review_report("## Walkthrough\n\nOLD text\n\n## End\n", stamp="20261202-10_00_00")
        self.review_report("## Walkthrough\n\nNEW text\n\n### Detail\n\nmore\n\n## End\n\nafter\n", stamp="20261202-11_00_00", task="T-11")
        text = self.rendered()
        body = self.section(text, "Walkthrough")
        self.assertIn("NEW text", body)
        self.assertIn("### Detail", body)
        self.assertIn("more", body)
        self.assertNotIn("OLD text", text)
        self.assertNotIn("after", text)

    def test_a_newer_review_without_a_walkthrough_is_skipped_for_an_older_one_that_has_it(self):
        self.review_report("## Walkthrough\n\nOLDER walkthrough\n\n## End\n", stamp="20261202-10_00_00")
        self.review_report("## Verdict\n\nPass\n", stamp="20261202-11_00_00", task="T-11")
        self.review_report("## Walkthrough\n\n\n## End\n", stamp="20261202-11_30_00", task="T-12")
        body = self.section(self.rendered(), "Walkthrough")
        self.assertIn("OLDER walkthrough", body)

    def test_crlf_reports_are_read(self):
        name = self.report_name(frm="code-reviewer", to="orchestrator")
        self.result(self.closing(frm="code-reviewer", report=str(self.folder / name)))
        self.put(self.folder / name, data=b"# Review\r\n\r\n## Walkthrough\r\n\r\nCRLF body\r\n\r\n## End\r\n\r\nafter\r\n")
        text = self.rendered()
        self.assertIn("CRLF body", self.section(text, "Walkthrough"))
        self.assertNotIn("\r", text)

    def test_another_agents_report_is_never_inlined(self):
        name = self.report_name(frm="security-engineer", to="orchestrator")
        self.result(self.closing(frm="security-engineer", report=str(self.folder / name)))
        self.put(self.folder / name, "## Walkthrough\n\nNOT FROM A CODE REVIEWER\n")
        text = self.rendered()
        self.assertNotIn("NOT FROM A CODE REVIEWER", text)

    def test_no_walkthrough_removes_the_whole_block(self):
        text = self.rendered()
        self.assertNotIn("Walkthrough", text)
        self.assertIn("## Links", text)
        self.assertEqual(text.count("{{"), 0)

    def test_a_report_without_the_section_removes_the_block_too(self):
        self.review_report("## Findings\n\nnothing here\n")
        self.assertNotIn("Walkthrough", self.rendered())

    def test_a_missing_report_file_removes_the_block(self):
        name = self.report_name(frm="code-reviewer", to="orchestrator")
        self.result(self.closing(frm="code-reviewer", report=str(self.folder / name)))
        (self.folder / name).unlink()
        self.assertNotIn("Walkthrough", self.rendered())

    def test_a_tampered_walkthrough_path_outside_the_folder_is_refused(self):
        self.review_report("## Walkthrough\n\nbody\n")
        self.tamper(lambda s: s["results"][0].update(report=str(self.tmp / "report-code-reviewer-to-orchestrator-x.md")))
        self.assertEqual(self.refused(self.render), "report must be a saved report file inside the report folder")



class RenderRepeatTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def test_two_renders_make_two_files_and_leave_the_log(self):
        before = self.log_path().read_bytes()
        first = self.render(now=NOW)
        second = self.render(now=datetime(2026, 12, 2, 5, 0, 1, tzinfo=timezone.utc))
        self.assertNotEqual(first, second)
        self.assertTrue(first.exists() and second.exists())
        self.assertEqual(self.log_path().read_bytes(), before)

    def test_the_same_second_overwrites(self):
        first = self.render(catch_up="first")
        second = self.render(catch_up="second")
        self.assertEqual(first, second)
        self.assertIn("second", second.read_text(encoding="utf-8"))
        self.assertEqual(len([p for p in self.folder.iterdir() if p.name.startswith("report-")]), 1)



class LinksAndStandardTest(Fixture):
    def setUp(self):
        super().setUp()
        self.start()

    def links(self):
        return self.section(self.rendered(), "Links").strip().splitlines()

    def test_the_standard_json_is_linked_only_when_it_exists(self):
        self.assertEqual(self.links(), ["- [[run-run-one-log.json]]"])
        self.put(self.folder / "run-run-one-standard.json", '{"standard_root": "x", "source": "self"}')
        self.assertEqual(self.links(), ["- [[run-run-one-standard.json]]", "- [[run-run-one-log.json]]"])

    def test_each_distinct_report_is_linked_once(self):
        self.result(self.closing(), task="T-05")
        self.result(self.closing(), task="T-06")
        self.result(self.closing(frm="security-engineer"), task="T-07")
        links = self.links()
        self.assertEqual(len(links), 3)
        self.assertEqual(len(set(links)), 3)
        self.assertTrue(links[1].startswith("- [[report-backend-engineer-to-qa-engineer-"))
        self.assertTrue(links[2].startswith("- [[report-security-engineer-to-qa-engineer-"))

    def standard_line(self):
        return next(line for line in self.rendered().splitlines() if "**Standard:**" in line)

    def test_the_standard_line_names_the_standard_and_its_source(self):
        info = {"standard_root": "C:/work/docs-standard", "source": "self"}
        self.put(self.folder / "run-run-one-standard.json", json.dumps(info))
        self.assertIn("**Standard:** `docs-standard`, source self.", self.standard_line())

    def test_the_standard_line_says_not_resolved_only_when_the_file_is_absent(self):
        self.assertIn("**Standard:** not resolved for this run.", self.standard_line())

    def test_a_malformed_standard_file_is_refused_naming_the_file_and_never_its_content(self):
        for text in ("{bad", "[]", "{}", '{"standard_root": "x"}', "", "[" * 100_000, f'{{"standard_root": "{CANARY}"}}'):
            with self.subTest(text=text[:30]):
                self.put(self.folder / "run-run-one-standard.json", text)
                message = self.refused(self.render)
                self.assertEqual(message, "run-run-one-standard.json is not a resolved standard")
                self.assertNotIn(CANARY, message)

    def test_a_standard_name_is_escaped(self):
        info = {"standard_root": "C:/work/a<b>|c", "source": "self"}
        self.put(self.folder / "run-run-one-standard.json", json.dumps(info))
        line = self.standard_line()
        self.assertNotIn("<b>", line)
        self.assertIn(r"a&lt;b&gt;\|c", line)



class SinglePassTest(Fixture):
    def test_a_value_holding_a_placeholder_is_not_expanded_again(self):
        self.start(request="Use {{slug}} and {{tasks}} here")
        text = self.rendered(catch_up="and {{status}} and {{links}}")
        self.assertIn("Use {{slug}} and {{tasks}} here", text)
        self.assertIn("and {{status}} and {{links}}", text)
        self.assertEqual(text.count("# run-one: run report"), 1)



class SupersedesTest(Fixture):
    """L-2: a later render of a run names the earlier renders of the same run."""

    def setUp(self):
        super().setUp()
        self.start()

    def at(self, second):
        return datetime(2026, 12, 2, 5, 0, second, tzinfo=timezone.utc)

    def name(self, slug="run-one", stamp="20261202-12_00_00"):
        return f"report-orchestrator-to-user-{slug}-{stamp}.md"

    def supersedes(self, text):
        return [line for line in text.splitlines() if line.startswith("- Supersedes:")]

    def test_the_first_render_has_no_supersedes_line(self):
        self.assertEqual(self.supersedes(self.rendered(now=self.at(0))), [])
        self.assertNotIn("Supersedes", self.rendered(now=self.at(0)))

    def test_a_second_later_render_has_exactly_one_line_naming_the_first(self):
        self.render(now=self.at(0))
        text = self.rendered(now=self.at(5))
        self.assertEqual(self.supersedes(text), [f"- Supersedes: [[{self.name(stamp='20261202-12_00_00')}]]"])

    def test_a_third_render_lists_the_first_two_oldest_first(self):
        self.render(now=self.at(5))
        self.render(now=self.at(0))
        text = self.rendered(now=self.at(9))
        self.assertEqual(
            self.supersedes(text), [f"- Supersedes: [[{self.name(stamp='20261202-12_00_00')}]]", f"- Supersedes: [[{self.name(stamp='20261202-12_00_05')}]]"]
        )

    def test_the_lines_come_after_the_run_files_and_reports(self):
        self.result()
        self.render(now=self.at(0))
        links = self.section(self.rendered(now=self.at(5)), "Links").strip().splitlines()
        self.assertTrue(links[-1].startswith("- Supersedes:"))
        self.assertTrue(all(not line.startswith("- Supersedes:") for line in links[:-1]))

    def test_a_same_second_overwrite_does_not_list_itself(self):
        self.render(now=self.at(0))
        self.assertEqual(self.supersedes(self.rendered(now=self.at(0))), [])
        self.assertEqual(len([p for p in self.folder.iterdir() if p.name.startswith("report-")]), 1)

    def test_a_render_older_than_an_existing_one_does_not_list_the_newer(self):
        self.render(now=self.at(30))
        self.assertEqual(self.supersedes(self.rendered(now=self.at(5))), [])

    def test_other_slugs_and_odd_names_are_not_listed(self):
        self.start(slug="run-one-more")
        self.start(slug="run-two")
        self.render(slug="run-one-more", now=self.at(0))
        self.render(slug="run-two", now=self.at(0))
        for odd in (
            "report-orchestrator-to-user-run-one-notes.md",
            "report-orchestrator-to-user-run-one-20261202-12_00_00.md.bak",
            "report-orchestrator-to-user-run-one-20261202-12_00_00.json",
            "report-security-engineer-to-user-run-one-20261202-12_00_00.md",
            "report-orchestrator-to-user-run-one-2026120-12_00_00.md",
            "xreport-orchestrator-to-user-run-one-20261202-12_00_01.md",
        ):
            self.put(self.folder / odd, "x")
        self.assertEqual(self.supersedes(self.rendered(now=self.at(9))), [])

    def test_the_names_are_valid_wikilinks_only(self):
        self.render(now=self.at(0))
        text = self.rendered(now=self.at(5))
        self.assertNotIn("[[[", text)
        self.assertEqual(text.count("Supersedes"), 1)



class ResultWarningTest(Fixture):
    """L-6: a Done or Pass report warns when the latest result of a task is Fail; it still renders."""

    def setUp(self):
        super().setUp()
        self.start()

    def warned(self, status, **kwargs):
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            path = self.render(status=status, **kwargs)
        self.assertTrue(path.exists())
        return [line for line in error.getvalue().splitlines() if line.strip()]

    def test_done_and_pass_warn_once_when_a_task_ended_in_fail(self):
        self.result(self.closing(status="Fail"), task="T-05")
        for status in ("Done", "Pass"):
            with self.subTest(status):
                lines = self.warned(status)
                self.assertEqual(len(lines), 1, lines)
                self.assertTrue(lines[0].startswith("warning:"), lines[0])
                self.assertIn("Fail", lines[0])

    def test_a_later_pass_for_the_task_removes_the_warning(self):
        self.result(self.closing(status="Fail"), task="T-05")
        self.result(self.closing(status="Pass"), task="T-05")
        self.assertEqual(self.warned("Done"), [])
        self.assertEqual(self.warned("Pass"), [])

    def test_a_later_fail_after_a_pass_warns(self):
        self.result(self.closing(status="Pass"), task="T-05")
        self.result(self.closing(status="Fail"), task="T-05")
        self.assertEqual(len(self.warned("Done")), 1)

    def test_another_tasks_pass_does_not_clear_a_fail(self):
        self.result(self.closing(status="Fail"), task="T-05")
        self.result(self.closing(status="Pass"), task="T-06")
        self.assertEqual(len(self.warned("Done")), 1)

    def test_fail_and_blocked_and_needs_decision_reports_do_not_warn(self):
        self.result(self.closing(status="Fail"), task="T-05")
        for status in ("Fail", "Blocked", "Needs Decision"):
            with self.subTest(status):
                self.assertEqual(self.warned(status), [])

    def test_no_failed_result_means_no_warning(self):
        self.result(self.closing(status="Pass"), task="T-05")
        self.assertEqual(self.warned("Done"), [])

    def test_the_command_line_warns_on_stderr_exits_0_and_writes_the_file(self):
        code, _, err = self.cli("start", "--slug", "run-one", "--base", "abcdef1", "--request", "-", stdin=b"Add it")
        self.assertEqual(code, 0, err)
        self.put(self.cli_folder / self.report_name(), valid_report())
        raw = {"status": "Fail", "report": str(self.cli_folder / self.report_name()), "summary": "broke", "next": "user"}
        code, _, err = self.cli("result", "--slug", "run-one", "--task", "T-05", "--json", "-", stdin=json.dumps(raw).encode())
        self.assertEqual((code, err), (0, ""))
        code, out, err = self.cli("render", "--slug", "run-one", "--status", "Done", "--catch-up", "-", stdin=b"All good.")
        self.assertEqual(code, 0, err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertTrue(err.startswith("warning:"), err)
        self.assertTrue(Path(out.strip()).is_file())



class RealTemplateTest(Fixture):
    def test_the_real_template_renders_a_full_run(self):
        shutil.copy(REAL_TEMPLATE, self.engine / "template" / "run-report.template.md")
        self.start()
        self.result(self.closing(frm="code-reviewer", status="Pass"))
        self.decide({"what": "Keep it", "why": "Simple"})
        text = self.rendered(status="Pass")
        self.assertNotIn("{{", text)
        self.assertNotIn("}}", text.replace("]]", ""))
        self.assertIn("| T-05 | code-reviewer | Pass |", text)
        self.assertIn('<code style="color: green">Pass</code>', text)
        for heading in ("Tasks", "Catch-Up", "Decision Log", "Links", "Related"):
            self.assertIn(f"\n## {heading}\n", text)


if __name__ == "__main__":
    unittest.main()
