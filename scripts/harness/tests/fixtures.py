"""Fixture sandboxes shared by the harness tests.

Every tree is built in code under a temporary folder. Nothing here copies the real `.agents/`, and no helper reads or writes the real
`~/.claude`, `~/.codex`, or `~/.agents`: a script under test always runs with the home variables pointed at an empty temporary folder.
"""

import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
SYNC = SCRIPTS / "sync_agents.py"
CHECK_DOCS = SCRIPTS / "check_docs.py"
sys.path.insert(0, str(SCRIPTS))

import standard  # noqa: E402

HAVE_GIT = shutil.which("git") is not None
CANARY = "CANARY-5c1e-never-printed"

# Git exports an absolute GIT_DIR and GIT_INDEX_FILE to a pre-commit hook run from a linked worktree, and a sandbox git command would then act
# on the real repository. Drop every variable `git rev-parse --local-env-vars` lists, here so every test module is covered. The hook keeps them, since `check_attribution.py --staged` reads `GIT_INDEX_FILE`.
for _name in (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT", "GIT_OBJECT_DIRECTORY", "GIT_DIR",
    "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE", "GIT_INDEX_FILE", "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE",
    "GIT_PREFIX", "GIT_SHALLOW_FILE", "GIT_COMMON_DIR",
):
    os.environ.pop(_name, None)

# command -> [(agent, tier, tools, description)]; a command holds at most one agent, and `verify` holds none
ROLES = {
    "orchestrate": [("orchestrator", "deep", "read, search, run, delegate", "Splits a request into tasks and launches the agents.")],
    "code-reviewer": [("code-reviewer", "deep", "read, search, run", "Checks a change against its requirements and returns Pass or Fail.")],
    "qa-engineer": [("qa-engineer", "build", "read, search, edit, run", "Writes the tests that prove a change meets its requirements.")],
    "backend-engineer": [("backend-engineer", "build", "read, search, edit, run", "Builds one backend task | and nothing else.")],
    "verify": [],
}
AGENT_NAMES = [agent[0] for agents in ROLES.values() for agent in agents]
MODELS = {"claude": {"deep": "claude-opus-5-5", "build": "claude-sonnet-5-5", "fast": "claude-haiku-5-5"}}

TARGETS = """[budget]
agents_md_max_lines = 150
agents_md_max_chars = 10000
agent_max_lines = 120
skill_max_lines = 150
agent_description_max_chars = 400
skill_description_max_chars = 650

[targets.claude]
adapter = "claude"
agents_dir = ".claude/agents"
skills_dir = ".claude/skills"
hooks_file = ".claude/settings.json"
user_agents_dir = "~/.claude/agents"
user_hooks_file = "~/.claude/settings.json"
user_skills_dir = "~/.claude/skills"

[targets.claude.models]
deep = "claude-opus-5-5"
build = "claude-sonnet-5-5"
fast = "claude-haiku-5-5"

[targets.codex]
adapter = "codex"
agents_dir = ".codex/agents"
skills_dir = ""
hooks_file = ".codex/hooks.json"
user_agents_dir = "~/.codex/agents"
user_hooks_file = "~/.codex/hooks.json"
user_skills_dir = "~/.agents/skills"

[targets.codex.models]
deep = "gpt-6.2-astra"
build = "gpt-6.2-sol"
fast = "gpt-6-luna"

[shared]
"references/run.md" = { source = ".agents/shared/run.md", roles = "*" }

[provenance]
"""

HOOKS = "".join(
    f'[[hook]]\nevent = "{event}"\ncommand = "python {{engine}}/scripts/harness/hook.py {event} --scope {{scope}}"\nscope = "{scope}"\n\n'
    for event, scope in (("after-edit", "repo"), ("before-commit", "both"))
).rstrip("\n") + "\n"

SHARED_RUN = """# Run

The steps every role follows.

## Citations

```bibtex
@misc{shared_run,
  title={a shared run},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/agents/some-agent.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/run.md}
}
```
"""


def bib(key, *, title="a title", author="rahfianugerah", year="2026", url="https://github.com/rahfianugerah/agentic", note="Original work", carried="SKILL.md"):
    """One BibTeX entry; a field given as None is left out."""
    fields = {"title": title, "author": author, "year": year, "url": url, "note": note, "carried": carried}
    body = ",\n".join(f"  {name}={{{value}}}" for name, value in fields.items() if value is not None)
    return f"@misc{{{key},\n{body}\n}}"


def fence(*entries):
    return "```bibtex\n" + "\n\n".join(entries) + "\n```\n"


def agent_text(name, role, tier, tools, description):
    return (
        f"---\nname: {name}\ndescription: {description}\ntier: {tier}\nrole: {role}\ntools: {tools}\n---\n"
        f"## Job\n\nDo the job of {name}.\n\n## Read first\n\n- The brief.\n\n## Do\n\n1. Work.\n\n## Never\n\n- Guess.\n\n## Output\n\nA report.\n"
    )


def skill_text(role, body=None):
    names = ", ".join(f"`{agent[0]}`" for agent in ROLES[role]) or "no agent"
    return f"---\nname: agentic-{role}\ndescription: Launch the {role} command.\n---\n# {role}\n\nLaunch {names}.\n" + (body or "")


def key(text):
    return text.replace("-", "_")


def write(root, rel, text):
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def build_tree(root):
    """The smallest repository the generator accepts: five commands, four agents, one shared file, a handbook, and both READMEs."""
    root = Path(root)
    write(root, ".agents/targets.toml", TARGETS)
    write(root, ".agents/hooks.toml", HOOKS)
    write(root, ".agents/shared/run.md", SHARED_RUN)
    for role, agents in ROLES.items():
        for agent in agents:
            write(root, f".agents/agents/{agent[0]}.md", agent_text(agent[0], role, *agent[1:]))
        write(root, f".agents/skills/agentic-{role}/SKILL.md", skill_text(role))
        write(root, f".agents/skills/agentic-{role}/references/citations.md", f"# Citations\n\n{fence(bib('cite_' + key(role)))}")
    rows = "".join(f"| `{name}` | a row |\n" for name in AGENT_NAMES)
    write(root, ".agents/agents/README.md", f"# Agents\n\n| Agent | Note |\n| :- | :- |\n{rows}\n{fence(*[bib('agent_' + key(n), carried=None, note=None) for n in AGENT_NAMES])}")
    rows = "".join(f"| `agentic-{role}` | a row |\n" for role in ROLES)
    write(root, ".agents/skills/README.md", f"# Skills\n\n| Skill | Note |\n| :- | :- |\n{rows}\n{fence(*[bib('skill_agentic_' + key(r), carried=None, note=None) for r in ROLES])}")
    commands = ", ".join(f"`/agentic-{role}`" for role in ROLES)
    names = ", ".join(f"`{name}`" for name in AGENT_NAMES)
    write(root, "AGENTS.md", f"# Handbook\n\nThe commands are {commands}. The agents are {names}.\n")


_template = None


def template():
    """One synced fixture tree, built once; each test copies it."""
    global _template
    if _template is None:
        path = Path(tempfile.mkdtemp(prefix="harness-template-"))
        atexit.register(shutil.rmtree, path, ignore_errors=True)
        build_tree(path)
        result = sync(path)
        if result.returncode != 0:
            raise RuntimeError(f"the fixture tree does not sync:\n{result.stderr}")
        _template = path
    return _template


def sync(root, *args, decoy=None):
    """Run sync_agents.py. The home variables point at an empty temporary folder, so no run can reach the real home folder."""
    own = None
    if decoy is None:
        own = decoy = tempfile.mkdtemp(prefix="harness-decoy-home-")
    env = {**os.environ, "USERPROFILE": str(decoy), "HOME": str(decoy)}
    env.pop("HOMEPATH", None)
    try:
        return subprocess.run([sys.executable, str(SYNC), "--root", str(root), *args], capture_output=True, text=True, env=env, encoding="utf-8")
    finally:
        if own:
            shutil.rmtree(own, ignore_errors=True)


def drift_free(lines):
    """The findings of a check, without the lines that only say a file is not yet regenerated."""
    return [line for line in lines if not line.endswith("run sync_agents.py") and not line.startswith("warning:")]


class Sandbox(unittest.TestCase):
    """A copy of the fixture tree that a test may break, and an empty home folder for the user scope."""

    def setUp(self):
        base = Path(tempfile.mkdtemp(prefix="harness-sandbox-")).resolve()
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        self.root = base / "repo"
        self.home = base / "home"
        self.decoy = base / "decoy"
        self.home.mkdir()
        self.decoy.mkdir()
        shutil.copytree(template(), self.root)

    def sync(self, *args):
        return sync(self.root, *args, decoy=self.decoy)

    def user(self, *args):
        """A user-scope run in the temporary home folder."""
        return self.sync("--scope", "user", "--home", str(self.home), *args)

    def check(self, *args):
        return self.sync("--check", *args)

    def path(self, rel):
        return self.root / rel

    def read(self, rel):
        return self.path(rel).read_text(encoding="utf-8")

    def write(self, rel, text):
        return write(self.root, rel, text)

    def edit(self, rel, old, new):
        text = self.read(rel)
        self.assertIn(old, text, f"the fixture no longer holds {old!r} in {rel}")
        return self.write(rel, text.replace(old, new, 1))

    def agent(self, name="code-reviewer"):
        return f".agents/agents/{name}.md"

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def assert_rejected(self, expected, *args):
        result = self.check(*args)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(expected, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def assert_clean(self):
        """The tree syncs and then checks clean."""
        self.assert_ok(self.sync())
        self.assert_ok(self.check())

    def findings(self, *args):
        return drift_free(self.check(*args).stderr.splitlines())

    def snapshot(self, base=None):
        """{relative path: bytes} of every file under `base`, to prove a run left a tree untouched."""
        base = Path(base or self.root)
        return {p.relative_to(base).as_posix(): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file()}


def make_link(link, target):
    """Make a symbolic link, or on Windows a directory junction when the account may not make symlinks; False where neither can be made."""
    link, target = Path(link), Path(target)
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(target, link, target_is_directory=target.is_dir())
    except (OSError, NotImplementedError):
        if os.name != "nt" or not target.is_dir():
            return False
        done = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        return done.returncode == 0 and link.exists()
    return True


def remove_link(link):
    """Remove a link and never what it points at."""
    for remove in (os.rmdir, os.unlink):
        try:
            remove(link)
            return
        except OSError:
            continue  # rmdir fails on a file link and unlink on a junction; both fail when the test already removed it


def jsonfile(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def git(root, *args, data=None, env=None):
    """Run git in a folder under a fixed identity and return its stripped output; a failing call raises CalledProcessError."""
    command = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-C", str(root), *args]
    return subprocess.run(command, capture_output=True, input=data, check=True, env=env).stdout.decode().strip()


ENGINE_FILES = [
    "rules/security.rules.md",
    "rules/env.rules.md",
    "rules/secret.rules.md",
    "rules/data.rules.md",
    "rules/report.rules.md",
    "rules/auth.rules.md",
    "rules/agent.rules.md",
    "rules/docs.rules.md",
    "rules/commit.rules.md",
    "template/report.template.md",
    "template/run-report.template.md",
    "harness/README.md",
]


class FakeOs:
    """The os module as standard.py sees it, with only `name` and `replace` replaced, so no real platform check is disturbed."""

    def __init__(self, name, replace=None):
        self.name, self.replace = name, replace

    def __getattr__(self, attribute):
        return getattr(os, attribute)


class SandboxFiles:
    """The helpers every temporary-folder test class shares: write a file, make a link, and read a refusal. Mix it in before TestCase."""

    def put(self, path, text="x\n", data=None):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if data is not None:
            path.write_bytes(data)
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def link(self, link, target):
        """Make a link and remove it afterwards; skip the test when the platform or account cannot make one."""
        if not make_link(link, target):
            self.skipTest("this platform or account cannot create a link")
        self.addCleanup(remove_link, link)

    def refused(self, call, *args, **kwargs):
        """The message of the StandardError a call raises."""
        with self.assertRaises(standard.StandardError) as caught:
            call(*args, **kwargs)
        return str(caught.exception)


class StandardFixture(SandboxFiles, unittest.TestCase):
    """A temporary home, engine, report root, and project for standard.py; every test passes them in."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="std-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = self.tmp / "home"
        self.engine = self.tmp / "engine"
        self.reports = self.tmp / "reports"
        self.project = self.home / "work" / "proj"
        self.project.mkdir(parents=True)
        self.reports.mkdir()
        for rel in ENGINE_FILES:
            self.put(self.engine / rel, f"engine {rel}\n")

    def resolve(self, project=None, slug="smoke-run", **kwargs):
        kwargs.setdefault("home", self.home)
        kwargs.setdefault("engine", self.engine)
        kwargs.setdefault("report_root", self.reports)
        return standard.resolve(slug, project or self.project, **kwargs)

    def own_standard(self, **files):
        """Give the project its own standard: rules/<name>.rules.md files with their text."""
        for name, text in files.items():
            self.put(self.project / "rules" / f"{name}.rules.md", text)

    def shared(self, name="std"):
        folder = self.home / "shared" / name
        self.put(folder / "rules" / "agent.rules.md", "agent\n")
        return folder

    def claude(self, *lines, name="CLAUDE.md"):
        self.put(self.project / name, "\n".join(lines) + "\n")

    def cli(self, *args, cwd=None):
        """Run a copy of the scripts whose engine is the temporary one, so nothing real is touched."""
        scripts = self.engine / "scripts" / "harness"
        if not scripts.exists():
            shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("tests", "test_*", "__pycache__"))
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)}
        return subprocess.run(
            [sys.executable, str(scripts / "standard.py"), *args], capture_output=True, text=True, encoding="utf-8", cwd=cwd or self.project, env=env
        )

    def commit_all(self, message="base"):
        git(self.project, "add", "-A")
        git(self.project, "commit", "-q", "-m", message)
        return git(self.project, "rev-parse", "HEAD")
