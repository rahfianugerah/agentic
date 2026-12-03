"""Run the check behind one hook event: the checks after an edit, or the attribution check before a commit. Exit 2 is for a finding.

python scripts/harness/hook.py after-edit|before-commit --scope repo|user
"""

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePath
from typing import IO, Any, NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from check_attribution import check_staged, closing_line, problems  # noqa: E402
from standard import (  # noqa: E402
    DiskTree,
    StandardError,
    child_env,
    choose_root,
    declared,
    index,
    nearest_repo,
    norm,
    strictly_within,
)

BLOCK = 2
PAYLOAD_MAX = 1024 * 1024
OUTPUT_MAX = 6000
CHECK_TIMEOUT = 60
# The most checks any one event runs in a row: the document check and the sync check.
CHECKS_PER_EVENT = 2
# What a hook may take: its checks at their timeouts, and ten seconds for the interpreter start.
HOOK_BUDGET = CHECKS_PER_EVENT * CHECK_TIMEOUT + 10

EVENT_NAMES = ("after-edit", "before-commit")
SCOPES = ("repo", "user")
USAGE = f"usage: hook.py {' | '.join(EVENT_NAMES)} --scope {' | '.join(SCOPES)}"

UNRESOLVED = "unresolved"
UNRESOLVED_CLOSING = "This project's standard sets no AI-credit policy, so only a credit naming a tool or a model is refused. Remove it and try again."

ARGUMENT = r"""(?:"[^"]*"|'[^']*'|\S+)"""
COMMIT = re.compile(rf"(?:^|[\s;&|(`/\\])git(?:\s+(?:-[Cc]\s+{ARGUMENT}|--[\w-]+(?:=\S+)?|-[pP]))*\s+commit(?![\w-])")


class Result(NamedTuple):
    """What one hook run returns: the exit code, and the text for stdout and stderr."""

    code: int
    out: str = ""
    err: str = ""


OK = Result(0)


@dataclass(frozen=True)
class Ctx:
    """The folders and process runner one hook run works with, so a test can replace each of them."""

    engine: Path
    home: Path
    runner: Callable[..., Any]
    event: str = ""

    def line(self, what: str) -> str:
        """One fixed line naming the hook and what happened; it never carries project or payload text."""
        return f"hook.py {self.event}: {what}"


def parse_payload(data: bytes) -> dict:
    """Read the hook payload: an object of at most 1 MB, else raise, so the run fails open with a line."""
    if len(data) > PAYLOAD_MAX:
        raise ValueError("payload too large")
    if not data.strip():
        return {}
    payload = json.loads(data.decode("utf-8"))
    if not isinstance(payload, dict):
        raise TypeError("payload is not an object")
    return payload


def field(data: dict, key: str, kind: type, default: Any) -> Any:
    """One payload field of the expected type, the default when it is absent, and TypeError when it has another type."""
    value = data.get(key)
    if value is None:
        return default
    if not isinstance(value, kind):
        raise TypeError(f"{key} has the wrong type")
    return value


def find_project(cwd: Any, home: Path) -> Path | None:
    """The nearest folder with a .git above an absolute, existing cwd; never the home folder, one of its ancestors, or a drive root."""
    if not isinstance(cwd, str) or not cwd or not PurePath(cwd).is_absolute() or not os.path.isdir(cwd):
        return None
    return nearest_repo(cwd, home)


def same_path(first: Any, second: Any) -> bool:
    """True when two folders are the same place, after links and case."""
    return norm(os.path.realpath(first)) == norm(os.path.realpath(second))


def run_check(ctx: Ctx, script: str, *args: str) -> str:
    """Run one of agentic's own checks through the runner: its output on a finding, empty when it passed.

    A check that times out, cannot start, or exits with anything but 0 or 1 is itself a finding of one line, never a pass.
    """
    command = [sys.executable, str(ctx.engine / "scripts" / "harness" / script), *args]
    try:
        done = ctx.runner(
            command, cwd=str(ctx.engine), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=CHECK_TIMEOUT, env=child_env()
        )
    except (subprocess.TimeoutExpired, OSError) as error:
        return ctx.line(f"{script} failed: {type(error).__name__}")
    if done.returncode == 0:
        return ""
    if done.returncode != 1:
        return ctx.line(f"{script} failed: exit code {done.returncode}")
    return ((done.stdout or "") + (done.stderr or "")).strip()[:OUTPUT_MAX] or f"{script} found a problem"


def changed_checks(ctx: Ctx) -> list[str]:
    """Repository scope: the document check on every changed file, then the sync check, as their findings."""
    found = []
    if (ctx.engine / "rules/docs.rules.md").exists():
        found.append(run_check(ctx, "check_docs.py", "--changed"))
    found.append(run_check(ctx, "sync_agents.py", "--check"))
    return [text for text in found if text]


def edit_checks(ctx: Ctx, cwd: str, path: str) -> list[str]:
    """Repository scope: the checks for one edited file, or for every change when a patch names no single file.

    A file whose real path lies outside the engine, whatever `..`, a link, or a junction says, is skipped.
    """
    if not path:
        return changed_checks(ctx)
    full = os.path.realpath(path if os.path.isabs(path) else os.path.join(cwd, path))
    engine = os.path.realpath(ctx.engine)
    if not strictly_within(full, engine):
        return []
    rel = Path(os.path.relpath(full, engine)).as_posix()
    found = []
    if rel.endswith(".md") and (ctx.engine / "rules/docs.rules.md").exists():
        found.append(run_check(ctx, "check_docs.py", full))
    if rel.startswith(".agents/"):
        found.append(run_check(ctx, "sync_agents.py", "--check"))
    return [text for text in found if text]


def event_after_edit(ctx: Ctx, payload: dict, root: Path, scope: str) -> Result:
    """In repository scope, run the document and sync checks for the edited file."""
    path = field(field(payload, "tool_input", dict, {}), "file_path", str, "")
    found = edit_checks(ctx, payload.get("cwd", ""), path) if scope == "repo" else []
    return Result(BLOCK, "", "\n".join(found)) if found else OK


def commit_policy(ctx: Ctx, root: Path) -> tuple[str | None, str]:
    """The attribution policy the project's standard sets, None where it applies no commit check, and a line when it cannot be resolved.

    A commit rule with no `ai_attribution` in standard.toml, or a standard that cannot be read, gives UNRESOLVED, never a guess.
    """
    try:
        picked = choose_root(DiskTree(root), root, None, ctx.home, [])
        tree = picked[0] if picked else DiskTree(ctx.engine)
        table, _ = declared(tree)
        if "ai_attribution" in table:
            return table["ai_attribution"], ""
        if tree.has("rules/commit.rules.md") or "commit.rules.md" in index(tree)[0]:
            return UNRESOLVED, ""
        return None, ""
    except StandardError:
        return UNRESOLVED, ctx.line("the standard could not be resolved, so only a credit naming a tool or a model is refused")


def event_before_commit(ctx: Ctx, payload: dict, root: Path, scope: str) -> Result:
    """Check a `git commit` command and the files staged in the payload's folder, under the project's own attribution policy.

    A git call that fails or times out is one line: it blocks the commit in repository scope and lets it through in user scope.
    """
    command = field(field(payload, "tool_input", dict, {}), "command", str, "")
    if not COMMIT.search(command):
        return OK
    policy, note = commit_policy(ctx, root)
    if policy is None:
        return OK
    # Outside a message, the "trailer" policy strips the one trailer and flags every other credit, which is all an unresolved policy may check.
    checked = "trailer" if policy == UNRESOLVED else policy
    try:
        found = [f"command: {reason}" for reason in problems(command, policy=checked)]
        found += check_staged(payload["cwd"], checked, ctx.runner)
    except StandardError as error:
        return Result(BLOCK if scope == "repo" else 0, "", ctx.line(str(error)))
    if not found:
        return Result(0, "", note)
    closing = UNRESOLVED_CLOSING if policy == UNRESOLVED else closing_line(policy)
    return Result(BLOCK, "", "\n".join([*found, closing]))


DISPATCH = {"after-edit": event_after_edit, "before-commit": event_before_commit}


def handle(
    event: str,
    scope: str,
    payload: bytes,
    *,
    engine: Path,
    home: Path,
    runner: Callable[..., Any] | None = None,
) -> Result:
    """Run one hook event: payload, project, scope, then the event.

    In repository scope a finding, and a check that times out, cannot start, or exits with a code other than 0 or 1, exits 2 with one line.
    In user scope any failure other than a finding exits 0 with one line.
    """
    ctx = Ctx(engine, home, runner or subprocess.run, event)
    try:
        data = parse_payload(payload)
        root = find_project(data.get("cwd"), ctx.home)
        # User scope in agentic does nothing, and repo scope anywhere else does nothing.
        if root is None or same_path(root, ctx.engine) != (scope == "repo"):
            return OK
        return DISPATCH[event](ctx, data, root, scope)
    except Exception as error:  # noqa: BLE001
        return Result(0, "", ctx.line(type(error).__name__))


def parse_args(argv: list[str]) -> tuple[str, str] | None:
    """(event, scope) from the command line, None when it is not valid. A missing --scope is repo."""
    if argv[:1] and argv[0] in EVENT_NAMES:
        rest = argv[1:]
        if not rest:
            return argv[0], "repo"
        if len(rest) == 2 and rest[0] == "--scope" and rest[1] in SCOPES:
            return argv[0], rest[1]
    return None


def read_stdin(stream: IO[Any]) -> bytes:
    """Up to one byte more than the payload limit from stdin; nothing when it is a terminal."""
    if stream.isatty():
        return b""
    return getattr(stream, "buffer", stream).read(PAYLOAD_MAX + 1)


def main(
    argv: list[str] | None = None,
    *,
    stdin: IO[Any] | None = None,
    engine: Path | None = None,
    home: Path | None = None,
    runner: Callable[..., Any] | None = None,
) -> int:
    """Run the command line; the keyword parameters replace the real stdin, folders, and process runner in a test."""
    parsed = parse_args(sys.argv[1:] if argv is None else list(argv))
    if parsed is None:
        print(USAGE, file=sys.stderr)
        return 1
    result = handle(*parsed, read_stdin(stdin or sys.stdin), engine=engine or ROOT, home=home or Path.home(), runner=runner)
    if result.out:
        print(result.out)
    if result.err:
        print(result.err, file=sys.stderr)
    return result.code


if __name__ == "__main__":
    sys.exit(main())
