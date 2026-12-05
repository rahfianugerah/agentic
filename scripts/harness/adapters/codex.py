"""Codex: TOML agents and hooks.json. It reads .agents/skills in place, so skills are copied only for the user scope."""

import json

EVENTS = {
    "after-edit": ("PostToolUse", {"matcher": "apply_patch|Edit|Write"}),
    "before-commit": ("PreToolUse", {"matcher": "Bash"}),
}
ROOT = '"$(git rev-parse --show-toplevel)"'
USER_HOOKS_FILE = ".codex/hooks.json"
OWNS_ATTRIBUTION = False
# Each row is (tool, label, sentence, shell_off). A tool an agent lacks becomes its sentence at the top of the agent's
# instructions; a row with shell_off also writes features.shell_tool = false for an agent that lacks the tool.
LIMITS = (
    (
        "edit",
        "they are read-only",
        "You change no source file in this role. A report is the only file you write.",
        False,
    ),
    (
        "run",
        "never to run a shell command",
        "You never run a shell command, a script, a test, or any other program; ask the session instead.",
        True,
    ),
    (
        "web",
        "never to browse the web",
        "You never fetch a web page or search the web yourself; a command the brief's `verify` names may still reach the network.",
        False,
    ),
)


def multiline(text):
    return f"'''\n{text}'''" if "'''" not in text else json.dumps(text)


def render(agents, skills, target):
    out = {}
    for agent in agents:
        missing = [row for row in LIMITS if row[0] not in agent["tools"]]
        lacking = [sentence for _, _, sentence, _ in missing]
        body = "\n".join(lacking) + "\n\n" + agent["body"] if lacking else agent["body"]
        features = "\n[features]\nshell_tool = false\n" if any(row[3] for row in missing) else ""
        out[("agents", f"{agent['name']}.toml")] = (
            f"name = {json.dumps(agent['name'])}\n"
            f"description = {json.dumps(agent['description'])}\n"
            f"model = {json.dumps(target['models'].get(agent['tier'], ''))}\n"
            f"developer_instructions = {multiline(body)}\n"
            f"{features}"
        )
    for skill in skills:
        for rel, content in skill["files"].items():
            out[("skills", f"{skill['name']}/{rel}")] = content
    return out


def render_hooks(hooks, existing):
    events = {}
    for hook in hooks:
        event, group = EVENTS[hook["event"]]
        command = hook["command"].replace("{engine}", ROOT).replace("{scope}", "repo")
        events.setdefault(event, []).append({**group, "hooks": [{"type": "command", "command": command}]})
    return {"hooks": events}


def user_group(key, command, timeout):
    """The (event, settings group) of one owned user-scope hook, whose command the sync has already checked."""
    event, group = EVENTS[key]
    return event, {**group, "hooks": [{"type": "command", "command": command, "timeout": timeout}]}


def warnings(agents, hooks):
    found = [
        "commit attribution has no file setting here; the commit-msg git hook enforces it",
        "it reads skills from .agents/skills in place; the role commands reach it in other projects through --scope user",
    ]
    for tool, label, _, shell_off in LIMITS:
        count = sum(1 for agent in agents if tool not in agent["tools"])
        if count:
            extra = "; their shell tool is also switched off" if shell_off else ""
            found.append(f"no per-agent tool list; {count} agents without {tool} are told {label} in their instructions instead{extra}")
    return found
