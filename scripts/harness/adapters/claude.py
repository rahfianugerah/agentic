"""Claude Code: Markdown agents, copied skills, hooks and attribution in settings.json."""

import json
import re

from check_attribution import AI_TRAILER
from hook import HOOK_BUDGET

TOOLS = {
    "read": ["Read"],
    "search": ["Grep", "Glob"],
    "edit": ["Edit", "Write"],
    "run": ["Bash"],
    "web": ["WebFetch", "WebSearch"],
    "delegate": ["Agent"],
}
EVENTS = {
    "after-edit": ("PostToolUse", {"matcher": "Edit|Write|NotebookEdit"}, {}),
    "before-commit": ("PreToolUse", {"matcher": "Bash"}, {"if": "Bash(git commit *)"}),
}
ROOT = '"$CLAUDE_PROJECT_DIR"'
# The hook's own budget, so Claude Code never kills a check that is still inside its timeout.
REPO_TIMEOUT = HOOK_BUDGET
USER_HOOKS_FILE = ".claude/settings.json"
# The user-scope sync also sets attribution.commit to "", so the resolved standard decides the trailer.
OWNS_ATTRIBUTION = True
PLAIN_YAML = re.compile(r"[A-Za-z0-9][^:#\"']*\Z")


def scalar(text):
    return text if PLAIN_YAML.match(text) else json.dumps(text)


def render(agents, skills, target):
    out = {}
    for agent in agents:
        tools = ", ".join(tool for name in agent["tools"] for tool in TOOLS.get(name, []))
        out[("agents", f"{agent['name']}.md")] = (
            f"---\nname: {agent['name']}\ndescription: {scalar(agent['description'])}\n"
            f"tools: {tools}\nmodel: {target['models'].get(agent['tier'], '')}\n---\n{agent['body']}"
        )
    for skill in skills:
        for rel, content in skill["files"].items():
            out[("skills", f"{skill['name']}/{rel}")] = content
    return out


def render_hooks(hooks, existing):
    settings = dict(existing)
    settings["attribution"] = {"commit": AI_TRAILER, "pr": "", "sessionUrl": False}
    settings["hooks"] = {}
    for hook in hooks:
        event, group, handler = EVENTS[hook["event"]]
        command = hook["command"].replace("{engine}", ROOT).replace("{scope}", "repo")
        settings["hooks"].setdefault(event, []).append(
            {**group, "hooks": [{"type": "command", "command": command, **handler, "timeout": REPO_TIMEOUT}]}
        )
    return settings


def user_group(key, command, timeout):
    """The (event, settings group) of one owned user-scope hook, whose command the sync has already checked."""
    event, group, handler = EVENTS[key]
    return event, {**group, "hooks": [{"type": "command", "command": command, **handler, "timeout": timeout}]}


def warnings(agents, hooks):
    return []
