"""The shared sandbox of the run_log tests: a temporary home, engine, and report folder, and helpers that call run_log in process or as a command.

Nothing here reads or writes the real home or report folder.
"""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from fixtures import SandboxFiles, git

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import run_log  # noqa: E402

AGENTS = ["backend-engineer", "frontend-engineer", "code-reviewer", "security-engineer", "qa-engineer", "orchestrator", "analyst"]
NOW = datetime(2026, 12, 2, 5, 0, 0, tzinfo=timezone.utc)  # 12:00:00 WIB
CANARY = "CANARY-9d2f-never-stored"


TEMPLATE = """> Up: [[report.rules.md]]

# {{slug}}: run report

*{{date}} - run report - source: `{{project}}` at `{{base_commit}}`*

> [!info]
> **From** `orchestrator` **to** `user`. **Request:** `{{slug}}`, {{request}}. **Standard:** {{standard}}. **Status:** {{status}}

## Tasks

{{tasks}}

## Catch-Up

{{catch_up}}

## Decision Log

{{decisions}}

## Walkthrough

{{walkthrough}}

## Links

{{links}}

## Related

- [[report.rules.md]]
"""

# Built from pieces so that no secret-shaped literal sits in this file.
SECRETS = {
    "private key header": "-----BEGIN RSA PRIVATE KEY-----",
    "AWS key id": "AKIA" + "ABCDEFGH12345678",
    "github token": "ghp_" + "a1" * 18,
    "github fine-grained token": "github_pat_" + "a1b2" * 6,
    "sk key": "sk-" + "a1b2c3d4e5" * 2,
    "slack token": "xoxb-" + "1234567890ab",
    "JWT": "eyJ" + "abcdefgh" + "." + "abcdefgh" + "." + "abcdefgh",
    "password in a URL": "https://user:pass" + "@example.com/x",
    "password assignment": "password" + "=hunter2",
    "email": "person" + "@example.com",
    "Indonesian international phone": "+62 812-3456-7890",
    "Indonesian local phone": "0812" + "34567890",
    "US phone": "+1 202 555 0147",
    "16-digit id": "4111" * 4,
    "SSN shape": "123-45-6789",
}
HARMLESS = {
    "a git sha": "7031364a1b2c3d4e5f60718293a4b5c6d7e8f901",
    "a timestamp": "2026-12-02 12:35:41",
    "a report timestamp": "20261202-12_35_41",
    "a report name": "report-security-engineer-to-orchestrator-role-harness-universal-20261202-12_35_41.md",
    "a task code": "T-05",
}


def valid_report(body="Built it."):
    """A report with its Up line and its Related section, the least check_docs.check_report accepts."""
    return f"> Up: [[report.rules.md]]\n\n# Report\n\n{body}\n\n## Related\n\n- [[report.rules.md]]\n"


class Fixture(SandboxFiles, unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="runlog-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = self.tmp / "home"
        self.engine = self.tmp / "engine"
        self.reports = self.tmp / "reports"
        self.project = self.home / "work" / "proj"
        self.project.mkdir(parents=True)
        self.reports.mkdir()
        for name in AGENTS:
            self.put(self.engine / ".agents" / "agents" / f"{name}.md", "---\nname: x\n---\n")
        self.put(self.engine / ".agents" / "agents" / "README.md", "readme\n")
        self.put(self.engine / "template" / "run-report.template.md", TEMPLATE)
        self.where = {"home": self.home, "report_root": self.reports}
        self.folder = self.reports / "proj"

    def start(self, slug="run-one", request="Add the feature", base="abcdef1", now=NOW):
        return run_log.start(slug, self.project, base, request, now=now, **self.where)

    def log_path(self, slug="run-one"):
        return self.folder / f"run-{slug}-log.json"

    def state(self, slug="run-one"):
        return json.loads(self.log_path(slug).read_text(encoding="utf-8"))

    def tamper(self, change, slug="run-one"):
        state = self.state(slug)
        change(state)
        self.log_path(slug).write_text(json.dumps(state, indent=2), encoding="utf-8")

    def report_name(self, frm="backend-engineer", to="qa-engineer", stamp="20261202-12_43_55", slug="run-one"):
        return f"report-{frm}-to-{to}-{slug}-{stamp}.md"

    def closing(self, frm="backend-engineer", **over):
        name = self.report_name(frm)
        return {"status": "Done", "report": str(self.folder / name), "summary": "Built it.", "next": "security-engineer", **over}

    def saved(self, report, body="Built it."):
        """Save the report a closing JSON names, as one that passes check_docs.check_report, which `result` demands."""
        path = Path(report) if isinstance(report, str) else None
        if path and path.parent == self.folder and path.name.startswith("report-") and path.suffix == ".md" and len(path.name) < 100 and not path.exists():
            self.put(path, valid_report(body))

    def result(self, raw=None, task="T-05", commit=None, slug="run-one", now=NOW, engine=None):
        raw = self.closing() if raw is None else raw
        self.saved(raw.get("report"))
        engine = engine or self.engine
        return run_log.add(slug, self.project, "results", lambda folder: run_log.result_record(raw, task, commit, folder, engine=engine), now=now, **self.where)

    def decide(self, raw, principle="", slug="run-one", now=NOW):
        return run_log.add(slug, self.project, "decisions", lambda folder: run_log.decision_record(raw, principle), now=now, **self.where)

    def note(self, slug="run-one", now=NOW):
        """Any second kind of write, for the tests of the log's limits and its lock."""
        return self.decide({"what": "x", "why": "y"}, slug=slug, now=now)

    def render(self, slug="run-one", status="Done", catch_up="Caught up.", now=NOW, engine=None):
        return run_log.render(slug, self.project, status, catch_up, now=now, engine=engine or self.engine, **self.where)

    def rendered(self, **kwargs):
        return self.render(**kwargs).read_text(encoding="utf-8")

    def review_report(self, body, frm="code-reviewer", stamp="20261202-12_43_55", task="T-10"):
        name = self.report_name(frm=frm, to="orchestrator", stamp=stamp)
        self.result(self.closing(frm=frm, report=str(self.folder / name)), task=task)
        # The text changes after the result was accepted: render must escape whatever the report holds now.
        self.put(self.folder / name, "# Review\n\n" + body)
        return name

    def refused_unchanged(self, call, *args, slug="run-one", **kwargs):
        before = self.log_path(slug).read_bytes()
        message = self.refused(call, *args, **kwargs)
        self.assertEqual(self.log_path(slug).read_bytes(), before)
        return message

    def section(self, text, heading):
        """The body under one `## ` heading."""
        head = f"## {heading}\n"
        self.assertIn(head, text)
        return text.split(head, 1)[1].split("\n## ", 1)[0]

    def with_stdin(self, data):
        return mock.patch.object(sys, "stdin", types.SimpleNamespace(buffer=io.BytesIO(data)))

    def cli(self, *args, stdin=b""):
        """Run a copy of the scripts whose engine is the temporary one, so nothing real is touched."""
        scripts = self.engine / "scripts" / "harness"
        if not scripts.exists():
            shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("tests", "test_*", "__pycache__"))
            # check_docs builds its vault from the engine's git file list.
            self.put(self.engine / "rules" / "report.rules.md", "> Up: [[README.md]]\n")
            git(self.engine, "init", "-q")
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)}
        done = subprocess.run([sys.executable, str(scripts / "run_log.py"), *args], capture_output=True, input=stdin, cwd=self.project, env=env)
        return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")

    @property
    def cli_folder(self):
        return self.engine / "report" / "proj"

