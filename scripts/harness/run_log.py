"""Record a run's results and decisions, and render the run report from the run-report template.

Free text comes from stdin (`-`) or a file, never from a command-line value:
  python scripts/harness/run_log.py start   --slug s-run --base SHA --request -
  python scripts/harness/run_log.py result  --slug s-run --task T-01 --json - [--commit SHA]
  python scripts/harness/run_log.py decide  --slug s-run --input - [--principle NAME]
  python scripts/harness/run_log.py render  --slug s-run --status Done --catch-up -
"""

import argparse
import json
import os
import re
import sys
import time
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_docs  # noqa: E402
from standard import (  # noqa: E402
    ENGINE,
    JSON_MAX,
    NAME,
    SHA,
    SLUG,
    TASK,
    StandardError,
    find_project,
    is_link,
    norm,
    read_file,
    report_folder,
    valid,
    write_atomic,
)

WIB = timezone(timedelta(hours=7))
STATUSES = {"Done": "green", "Pass": "green", "Fail": "red", "Blocked": "yellow", "Needs Decision": "yellow"}
PRINCIPLE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
REPORT_FILE = re.compile(r"(?:report|run)-[A-Za-z0-9._-]+\.(?:md|json)")
REPORT_FROM = re.compile(r"report-([a-z0-9-]+?)-to-")
PLACEHOLDER = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")
FINDING_CHECK = re.compile(r".*?:\d+: ([a-z-]+): ")
LINK_CLOSE = re.compile(r"\](?=[(\[:])")
WALKTHROUGH = re.compile(r"^## Walkthrough[ \t]*\n(.*?)(?=^## |\Z)", re.M | re.S)

LISTS = ("results", "decisions")
SECTIONS = ("tasks", "catch_up", "decisions", "walkthrough", "links")
TEMPLATE = "template/run-report.template.md"
TEMPLATE_MAX = 256 * 1024
STATE_MAX = 2 * 1024 * 1024
TEXT_MAX = 64 * 1024
MAX_ITEMS = 500
LOCK_WAIT = 10.0
LOCK_STALE = 30.0
CAPS = {"request": 300, "summary": 300, "what": 200, "why": 500, "evidence": 300, "result": 300}

# Private keys, cloud and token prefixes, a JWT, a password in a URL or an assignment, an email, a phone number, an ID number.
LEAKS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"xox[a-z]-[A-Za-z0-9-]{10,}"),
    re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    re.compile(r"://[^/\s:@]+:[^/\s@]+@"),
    re.compile(r"(?i)pass(?:word|wd)\s*="),
    re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"),
    re.compile(r"(?<![\w.-])(?:\+\d{1,3}[ .-]?)?\(?\d{2,4}\)?[ .-]\d{3,4}[ .-]\d{3,4}(?![\w-])"),
    re.compile(r"(?<![\w.-])(?:\+62|0)8\d{8,11}(?!\w)|(?<![\w.-])\+\d{9,15}(?!\w)"),
    re.compile(r"(?<![\w-])\d{13,19}(?![\w-])|\b\d{3}-\d{2}-\d{4}\b"),
]


def screen(fields):
    """Refuse when a field looks like a secret or personal data; name the field, never the value."""
    for name, value in fields.items():
        text = unicodedata.normalize("NFKC", value) if isinstance(value, str) else ""
        if any(pattern.search(text) for pattern in LEAKS):
            raise StandardError(f"{name} looks like a secret or personal data, so nothing was written")


def strings(value, name):
    """Yield (field name, text) for every string in a nested record."""
    if isinstance(value, str):
        yield name, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from strings(item, f"{name}.{key}")
    elif isinstance(value, list):
        for number, item in enumerate(value):
            yield from strings(item, f"{name}[{number}]")


def read_input(source, name, cap=TEXT_MAX):
    """Read UTF-8 text from stdin (`-`) or a regular file."""
    data = sys.stdin.buffer.read(cap + 1) if source == "-" else read_file(source, cap)
    if data is None:
        raise StandardError(f"{name}: not a readable regular file")
    if len(data) > cap:
        raise StandardError(f"{name} is longer than {cap} bytes")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise StandardError(f"{name} is not UTF-8 text") from None


def read_object(source, name):
    """Read a JSON object from stdin or a file."""
    try:
        value = json.loads(read_input(source, name))
    except (ValueError, RecursionError):
        raise StandardError(f"{name} is not valid JSON") from None
    if not isinstance(value, dict):
        raise StandardError(f"{name} must be a JSON object")
    return value


def one_line(value, name, cap, required=True):
    """Return text as one printable line within a cap."""
    if not isinstance(value, str):
        raise StandardError(f"{name} must be text")
    text = " ".join(value.split())
    if (required and not text) or len(text) > cap or not text.isprintable():
        raise StandardError(f"{name} must be {'one' if required else 'at most one'} printable line of at most {cap} characters")
    return text


def known_agents(engine):
    """The agent names, taken from the file names in .agents/agents."""
    names = sorted(p.stem for p in (Path(engine) / ".agents/agents").glob("*.md") if p.stem != "README" and not is_link(p))
    if not names:
        raise StandardError("no agent files were found")
    return names


def now_wib():
    """The current time in WIB."""
    return datetime.now(WIB)


def report_ref(value, folder):
    """Return a report path inside the project's report folder as an absolute path."""
    if not isinstance(value, str) or len(value) > 400:
        raise StandardError("report must be a saved report file inside the report folder")
    path = Path(os.path.normpath(os.path.expanduser(value)))
    if norm(path.parent) != norm(folder) or not REPORT_FILE.fullmatch(path.name) or is_link(path):
        raise StandardError("report must be a saved report file inside the report folder")
    return path.as_posix()


def closing(raw, folder, agents):
    """Keep only status, report, summary, and next from an agent's closing JSON, each checked."""
    status, following = raw.get("status"), raw.get("next")
    if not isinstance(status, str) or status not in STATUSES:
        raise StandardError("status is not one of the five statuses")
    if not isinstance(following, str) or following not in (*agents, "user", "none"):
        raise StandardError("next is not a known agent, user, or none")
    return {
        "status": status,
        "report": report_ref(raw.get("report"), folder),
        "summary": one_line(raw.get("summary"), "summary", CAPS["summary"]),
        "next": following,
    }


def open_run(slug, project_dir, home=None, report_root=None):
    """Return the project name, its report folder, and the path of the run's log."""
    valid(SLUG, slug, "the slug")
    _, project = find_project(project_dir, Path(home or Path.home()))
    folder = report_folder(project, report_root or ENGINE / "report")
    return project, folder, folder / f"run-{slug}-log.json"


def load_state(path, slug):
    """Read and shape-check a run's log."""
    data = read_file(path, STATE_MAX)
    if data is None:
        raise StandardError("there is no run log for this slug; run start first")
    try:
        state = json.loads(data)
    except (ValueError, RecursionError):
        raise StandardError("the run log is not valid JSON") from None
    if not isinstance(state, dict) or state.get("slug") != slug or not all(isinstance(state.get(k), list) for k in LISTS):
        raise StandardError("the run log has the wrong shape")
    return state


@contextmanager
def locked(path):
    """Hold an exclusive lock file beside a run log while one command reads, changes, and rewrites it."""
    lock = Path(f"{path}.lock")
    deadline = time.monotonic() + LOCK_WAIT
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):  # Windows answers PermissionError while the holder's unlink is pending
            try:
                if time.time() - os.lstat(lock).st_mtime > LOCK_STALE:
                    lock.unlink(missing_ok=True)
                    print("warning: removed a stale lock left by a command that did not finish", file=sys.stderr)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() > deadline:
                raise StandardError("another command is writing this run log; run the command again") from None
            time.sleep(0.02)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def save_state(path, state):
    """Screen every field, then write the log atomically."""
    screen(dict(strings(state, "log")))
    if any(len(state[key]) > MAX_ITEMS for key in LISTS):
        raise StandardError(f"a run log holds at most {MAX_ITEMS} entries per list; render the report, then start a new run with a new slug")
    text = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    if len(text.encode("utf-8")) > STATE_MAX:
        raise StandardError("the run log is too large")
    write_atomic(path, text)


def stamp(now):
    """A time as the log records it."""
    return now.astimezone(WIB).strftime("%Y-%m-%d %H:%M:%S")


def start(slug, project_dir, base, request, now=None, **where):
    """Create the run's log; refuse to overwrite one."""
    project, _, path = open_run(slug, project_dir, **where)
    with locked(path):
        if path.exists():
            raise StandardError("this run already has a log")
        state = {
            "slug": slug,
            "project": project,
            "base_commit": valid(SHA, base, "--base"),
            "request": one_line(request, "request", CAPS["request"]),
            "started": stamp(now or now_wib()),
            "results": [],
            "decisions": [],
        }
        save_state(path, state)
    return path


def add(slug, project_dir, key, make, now=None, **where):
    """Append one record, built by `make(report_folder)`, to a list in the run's log."""
    _, folder, path = open_run(slug, project_dir, **where)
    with locked(path):
        state = load_state(path, slug)
        state[key].append({"time": stamp(now or now_wib()), **make(folder)})
        save_state(path, state)
    return path


def passes_check_report(path, vault=None):
    """Refuse a saved report that fails check_docs.check_report, naming the check names and the count and never the report's text."""
    findings = check_docs.check_report(path, vault)
    if findings:
        names = sorted({found.group(1) if (found := FINDING_CHECK.match(line)) else "report" for line in findings})
        raise StandardError(f"the saved report fails check_docs.check_report with {len(findings)} finding(s) in: {', '.join(names)}; fix the report and run again")


def result_record(raw, task, commit, folder, engine=ENGINE):
    """The record of one task's closing JSON; the saved report it names must pass check_docs.check_report."""
    agents = known_agents(engine)
    record = closing(raw, folder, agents)
    passes_check_report(record["report"])
    match = REPORT_FROM.match(Path(record["report"]).name)
    name = match.group(1) if match else None
    if name not in agents:
        raise StandardError("the agent is not known from the report name")
    return {"task": valid(TASK, task, "the task"), "agent": name, **record, "commit": valid(SHA, commit, "--commit") if commit else None}


def decision_record(raw, principle):
    """The record of one decision, from a JSON object with what, why, evidence, and result."""
    if set(raw) - {"what", "why", "evidence", "result"} or not {"what", "why"} <= set(raw):
        raise StandardError("the decision needs what and why, and may add evidence and result")
    record = {key: one_line(raw.get(key, ""), key, CAPS[key], required=key in ("what", "why")) for key in ("what", "why", "evidence", "result")}
    return {**record, "principle": valid(PRINCIPLE, principle, "--principle") if principle else ""}


def inert_links(text):
    """Break Markdown links, images, and reference definitions with entities, which a backslash in the text cannot undo."""
    return LINK_CLOSE.sub("&#93;", text.replace("![", "!&#91;"))


def cell(value):
    """Escape one untrusted value for a table cell: one line, no pipe, no HTML, no wikilink, no link or image."""
    text = " ".join(str(value).split())
    for old, new in (("|", "\\|"), ("<", "&lt;"), (">", "&gt;"), ("[[", "\\[\\["), ("]]", "\\]\\]")):
        text = text.replace(old, new)
    return inert_links(text)


def markdown(text):
    """Escape untrusted Markdown: no HTML, no wikilink, no link or image, and no heading above level 3."""
    lines = []
    for line in text.splitlines():
        body = line[1:] if line.startswith(">") else line
        body = inert_links(body.replace("<", "&lt;").replace(">", "&gt;").replace("[[", "\\[\\[").replace("]]", "\\]\\]"))
        line = (">" if line.startswith(">") else "") + body
        lines.append(re.sub(r"^(#{1,2})(?=\s)", lambda found: "\\" + found.group(1), line))
    return "\n".join(lines).strip()


def table(headers, rows, safe=None):
    """A Markdown table whose cells are escaped, except the column `safe`, which the caller built."""
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(":-" for _ in headers) + " |"]
    return "\n".join(lines + ["| " + " | ".join(c if i == safe else cell(c) for i, c in enumerate(row)) + " |" for row in rows])


def wikilink(name):
    """A wikilink to a file in the report folder, its name checked."""
    return f"[[{valid(REPORT_FILE, name, 'a report name')}]]"


def lines_of(data):
    """Decode bytes as text with every line ending turned into a line feed."""
    return "\n".join(data.decode("utf-8", "replace").splitlines()) + "\n"


def walkthrough(state, folder):
    """The escaped `## Walkthrough` section of the newest code-reviewer report that has one, or empty."""
    for result in reversed(state["results"]):
        if result.get("agent") != "code-reviewer":
            continue
        data = read_file(report_ref(result["report"], folder), TEMPLATE_MAX)
        found = WALKTHROUGH.search(lines_of(data)) if data else None
        text = found.group(1).strip() if found else ""
        if not text:
            continue
        screen({"walkthrough": text})
        return markdown(text)
    return ""


def earlier_renders(folder, slug, target):
    """The names of this run's rendered reports older than the one about to be written, oldest first."""
    pattern = re.compile(rf"report-orchestrator-to-user-{re.escape(slug)}-\d{{8}}-\d{{2}}_\d{{2}}_\d{{2}}\.md")
    return sorted(p.name for p in folder.iterdir() if pattern.fullmatch(p.name) and p.name < target.name and not is_link(p))


def evidence_files(folder, report):
    """The files saved beside a report, `<report base name>-<suffix>.<ext>`, that are not Markdown, by name."""
    base = Path(report).stem + "-"
    return sorted(p.name for p in folder.iterdir() if p.name.startswith(base) and p.suffix not in ("", ".md") and p.is_file() and not is_link(p))


def evidence_link(name):
    """A wikilink to a file of the vault or the report folder; a path outside the vault is linked by its file name."""
    name = Path(name).name if Path(name).is_absolute() else name
    return f"[[{valid(NAME, name, 'a file name')}]]"


def links(state, slug, folder, target, extra=()):
    """The two run files, every agent report with the evidence saved beside it, and `extra` vault files, as wikilinks; then the earlier renders this one supersedes."""
    names = [f"run-{slug}-standard.json", f"run-{slug}-log.json"]
    names = [name for name in names if (folder / name).is_file()]
    lines = [f"- {wikilink(name)}" for name in names]
    for name in dict.fromkeys(Path(r["report"]).name for r in state["results"]):
        lines += [f"- {wikilink(name)}", *(f"- {evidence_link(found)}" for found in evidence_files(folder, name))]
    lines += [f"- {evidence_link(name)}" for name in extra]
    lines = list(dict.fromkeys(lines))
    return "\n".join(lines + [f"- Supersedes: {wikilink(name)}" for name in earlier_renders(folder, slug, target)])


def standard_line(folder, slug):
    """Name the standard the run used, from the file standard.py wrote."""
    name = f"run-{slug}-standard.json"
    data = read_file(folder / name, JSON_MAX)
    if data is None:
        return "not resolved for this run"
    try:
        info = json.loads(data)
        return f"`{cell(str(info['standard_root']).rsplit('/', 1)[-1])}`, source {cell(info['source'])}"
    except (ValueError, RecursionError, KeyError, TypeError):
        raise StandardError(f"{name} is not a resolved standard") from None


def fill(template, values):
    """Fill a template's placeholders in one pass; refuse a template that does not match the run report's shape."""
    found = set(PLACEHOLDER.findall(template))
    if found - set(values):
        raise StandardError("the run-report template has a placeholder render does not fill: " + ", ".join(sorted(found - set(values))))
    if set(SECTIONS) - found:
        raise StandardError("the run-report template lacks the placeholders: " + ", ".join(sorted(set(SECTIONS) - found)))
    if not values["walkthrough"]:
        template = re.sub(r"^## Walkthrough\b.*?(?=^## |\Z)", "", template, flags=re.M | re.S)
    return PLACEHOLDER.sub(lambda match: values[match.group(1)], template)


def render(slug, project_dir, status, catch_up, now=None, engine=ENGINE, **where):
    """Render the run report into the project's report folder and return its path."""
    if status not in STATUSES:
        raise StandardError("status is not one of the five statuses")
    template = read_file(Path(engine) / TEMPLATE, TEMPLATE_MAX)
    if template is None:
        raise StandardError(f"{TEMPLATE} is missing")
    project, folder, path = open_run(slug, project_dir, **where)
    state = load_state(path, slug)
    now = (now or now_wib()).astimezone(WIB)
    target = folder / f"report-orchestrator-to-user-{slug}-{now:%Y%m%d-%H_%M_%S}.md"
    screen({**dict(strings(state, "log")), "catch-up": catch_up})
    latest = {r.get("task"): r.get("status") for r in state["results"]}
    if status in ("Done", "Pass") and "Fail" in latest.values():
        print(f"warning: the report says {status}, but the latest result of {list(latest.values()).count('Fail')} task(s) is Fail", file=sys.stderr)
    values = {
        "slug": slug,
        "project": project,
        "request": cell(state["request"]),
        "status": f'<code style="color: {STATUSES[status]}">{status}</code>',
        "date": now.strftime("%Y-%m-%d %H:%M:%S") + " WIB",
        "base_commit": cell(state["base_commit"]),
        "standard": standard_line(folder, slug),
        "tasks": table(
            ["Task", "Agent", "Status", "Commit", "Report"],
            [[r["task"], r["agent"], r["status"], r["commit"] or "", wikilink(Path(r["report"]).name)] for r in state["results"]],
            safe=4,
        ),
        "catch_up": markdown(catch_up),
        "decisions": table(
            ["Time", "Decision", "Why", "Principle", "Evidence", "Result"],
            [[d[k] for k in ("time", "what", "why", "principle", "evidence", "result")] for d in state["decisions"]],
        ),
        "walkthrough": walkthrough(state, folder),
        "links": links(state, slug, folder, target),
    }
    template = lines_of(template)
    # The text above names files the writer of the catch-up could not link, since markdown() escapes wikilinks; link them here.
    vault = check_docs.build_vault()
    values["links"] = links(state, slug, folder, target, check_docs.unlinked_files(target, fill(template, values), vault))
    write_atomic(target, fill(template, values))
    try:
        passes_check_report(target, vault)
    except StandardError:
        target.unlink(missing_ok=True)
        raise
    return target


def main():
    """Run one run_log command and print the path it wrote."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("start", "result", "decide", "render"):
        command = sub.add_parser(name)
        command.add_argument("--slug", required=True)
        command.add_argument("--project", default=".", help="the project folder; the working folder by default")
    sub.choices["start"].add_argument("--base", required=True, help="the base commit")
    sub.choices["start"].add_argument("--request", required=True, metavar="FILE|-", help="the request, one line, from a file or stdin")
    sub.choices["result"].add_argument("--task", required=True)
    sub.choices["result"].add_argument("--json", required=True, metavar="FILE|-", help="the closing JSON, from a file or stdin")
    sub.choices["result"].add_argument("--commit")
    sub.choices["decide"].add_argument("--input", required=True, metavar="FILE|-", help="a JSON object: what, why, evidence, result")
    sub.choices["decide"].add_argument("--principle")
    sub.choices["render"].add_argument("--status", required=True, choices=list(STATUSES))
    sub.choices["render"].add_argument("--catch-up", required=True, metavar="FILE|-", help="the catch-up Markdown, from a file or stdin")
    args = parser.parse_args()
    try:
        if args.command == "start":
            path = start(args.slug, args.project, args.base, read_input(args.request, "request"))
        elif args.command == "result":
            raw = read_object(args.json, "result")
            path = add(args.slug, args.project, "results", lambda folder: result_record(raw, args.task, args.commit, folder))
        elif args.command == "decide":
            raw = read_object(args.input, "decision")
            path = add(args.slug, args.project, "decisions", lambda folder: decision_record(raw, args.principle))
        else:
            path = render(args.slug, args.project, args.status, read_input(args.catch_up, "catch-up"))
    except StandardError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"error: a file could not be read or written ({type(error).__name__})", file=sys.stderr)
        return 2
    print(Path(path).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
