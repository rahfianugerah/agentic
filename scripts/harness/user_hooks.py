"""Merge agentic's hook entries into the user-scope settings files, or take them out, with a manifest of what was added."""

import copy
import hashlib
import importlib
import json
import os
import re
import stat
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

import standard

HOOK_EVENTS = ("after-edit", "before-commit")
HOOK_SCOPES = ("repo", "user", "both")
HOOK_TIMEOUT = 30
# The one command shape hooks.toml may hold; {engine} and {scope} are filled in per scope.
HOOK_TEMPLATE = re.compile(r"python \{engine\}/scripts/harness/hook\.py (?P<event>[a-z-]+) --scope \{scope\}\Z")
# An absolute path with none of the characters a shell expands inside double quotes.
HOOK_PATH = r"(?:[A-Za-z]:)?/[\w .+@()=,~-]+(?:/[\w .+@()=,~-]+)*"
USER_COMMAND = re.compile(rf'"{HOOK_PATH}" "{HOOK_PATH}/scripts/harness/hook\.py" ({"|".join(HOOK_EVENTS)}) --scope user\Z')
MISSING = object()


@dataclass
class HookFile:
    """One user-scope file the hook merge may write, with the adapter that shapes its entries."""

    name: str
    adapter: object
    path: Path


@dataclass
class Plan:
    """The result of merging into one file: its new text, the digest it was read at, and the manifest record after it."""

    file: HookFile
    text: str
    digest: str
    changes: list
    record: dict
    changed: bool


def load_hooks(root, errors):
    """The hooks of hooks.toml. Each has an event, a scope, and the one command shape the sync accepts, or it is an error."""
    table = tomllib.loads((root / ".agents/hooks.toml").read_text(encoding="utf-8")).get("hook", [])
    unknown = sorted({str(hook.get("event")) for hook in table} - set(HOOK_EVENTS))
    if unknown:
        errors.append(f".agents/hooks.toml: unknown events {unknown}; the events are {', '.join(HOOK_EVENTS)}")
    hooks = []
    for hook in table:
        if hook.get("event") not in HOOK_EVENTS:
            continue
        match = HOOK_TEMPLATE.fullmatch(hook["command"]) if isinstance(hook.get("command"), str) else None
        if set(hook) != {"event", "command", "scope"} or hook["scope"] not in HOOK_SCOPES:
            errors.append(f".agents/hooks.toml: the `{hook['event']}` hook must have exactly event, command, and scope = {' | '.join(HOOK_SCOPES)}")
        elif not match or match["event"] != hook["event"]:
            errors.append(
                f".agents/hooks.toml: the `{hook['event']}` command must be `python {{engine}}/scripts/harness/hook.py {hook['event']} --scope {{scope}}`"
            )
        else:
            hooks.append(hook)
    return hooks


def user_path(text, home):
    """A target folder written `~/...`, placed under `home`; None for any other form, so a path never leaves the home folder."""
    if not text.startswith("~/") or ".." in Path(text).parts or Path(text[2:]).is_absolute():
        return None
    return home / text[2:]


def read_settings(path):
    """The JSON object in a file and the sha256 of its bytes, or ({}, "") when it is absent. Errors name a line and a column, never content."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {}, ""
    except OSError as error:
        raise ValueError(f"cannot be read ({type(error).__name__})") from None
    try:
        data = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise ValueError("is not valid UTF-8") from None
    except json.JSONDecodeError as error:
        raise ValueError(f"is not valid JSON at line {error.lineno}, column {error.colno}") from None
    except RecursionError:
        raise ValueError("is nested too deeply") from None
    if not isinstance(data, dict):
        raise ValueError("does not hold a JSON object")
    return data, hashlib.sha256(raw).hexdigest()


def digest_of(path):
    """The sha256 of a file's bytes, or "" when it is absent."""
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ""


def write_checked(path, text, digest):
    """Replace a file with `text` only if its bytes still hash to `digest`; the replace is `standard.write_atomic`, and the file keeps its mode."""
    target = Path(os.path.realpath(path))
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if digest_of(target) != digest:
            raise ValueError("changed while it was being merged; nothing was written, run the command again")
        mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else None
        standard.write_atomic(target, text)
        if mode is not None:
            os.chmod(target, mode)
    except OSError as error:
        raise ValueError(f"could not be written ({type(error).__name__})") from None


def serialize(data):
    """A settings object as the text written to disk."""
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def drop_commands(hooks, commands):
    """Remove the handlers whose command is in `commands`, then the groups and events that leaves empty. Returns (event, command) pairs removed."""
    removed = []
    for event in list(hooks):
        groups = hooks[event]
        if not isinstance(groups, list):
            raise ValueError(f"`hooks.{event}` is not a list")
        kept = []
        for group in groups:
            handlers = group.get("hooks") if isinstance(group, dict) else None
            gone = (
                [h["command"] for h in handlers if isinstance(h, dict) and isinstance(h.get("command"), str) and h["command"] in commands]
                if isinstance(handlers, list)
                else []
            )
            removed += [(event, command) for command in gone]
            if not gone:
                kept.append(group)
            elif len(gone) < len(handlers):
                kept.append({**group, "hooks": [h for h in handlers if not (isinstance(h, dict) and h.get("command") in gone)]})
        if kept:
            hooks[event] = kept
        elif groups:
            del hooks[event]
    return removed


def restore_empty_events(hooks, record, emptied):
    """Give back an event list that was `[]` before the sync first added to it, if the sync has just emptied it. The manifest is not trusted beyond that."""
    was_empty = record.get("empty_events")
    for event in was_empty if isinstance(was_empty, list) else []:
        if isinstance(event, str) and event in emptied and event not in hooks:
            hooks[event] = []


def lookalikes(hooks, known):
    """How many handlers have the shape of an agentic hook command but are not in `known`."""
    found = 0
    for groups in hooks.values():
        for group in groups if isinstance(groups, list) else []:
            for handler in group.get("hooks", []) if isinstance(group, dict) and isinstance(group.get("hooks"), list) else []:
                command = handler.get("command") if isinstance(handler, dict) else None
                found += isinstance(command, str) and bool(USER_COMMAND.fullmatch(command)) and command not in known
    return found


def user_groups(hooks, adapter, engine):
    """(event name, settings group) for every user-scope hook, each with the one fixed absolute command."""
    python = Path(sys.executable).as_posix()
    groups = []
    for hook in hooks:
        if hook["scope"] == "repo":
            continue
        command = f'"{python}" "{engine.as_posix()}/scripts/harness/hook.py" {hook["event"]} --scope user'
        if not USER_COMMAND.fullmatch(command):
            raise ValueError(
                "the interpreter or the engine path holds a character a hook command may not; use a path without quotes, $, %, backslashes, or shell symbols"
            )
        groups.append(adapter.user_group(hook["event"], command, HOOK_TIMEOUT))
    return groups


def read_attribution(data):
    """(attribution, commit) of a settings object, the commit MISSING when absent. A shape the sync cannot read is a ValueError, in every mode."""
    attribution = data.get("attribution")
    if attribution is not None and not isinstance(attribution, dict):
        raise ValueError("`attribution` is not an object; fix it by hand first")
    current = attribution.get("commit", MISSING) if attribution else MISSING
    if current is not MISSING and not isinstance(current, str):
        raise ValueError("`attribution.commit` is not a string; fix it by hand first")
    return attribution, current


def set_attribution(data, record):
    """Make attribution.commit "" and record the value it had, once. Returns the change line, or None when it is already ""."""
    attribution, current = read_attribution(data)
    if current == "":
        record.setdefault("attribution", {"created": False, "existed": True, "value": ""})
        return None
    record["attribution"] = {"created": attribution is None, "existed": current is not MISSING, "value": "" if current is MISSING else current}
    if attribution is None:
        # `"attribution": null` is no object, so `setdefault` would hand back the stored None.
        data["attribution"] = attribution = {}
    attribution["commit"] = ""
    return f'set attribution.commit to "" (it was {"absent" if current is MISSING else "set"}; the old value is kept in the manifest)'


def restore_attribution(data, record):
    """Put attribution.commit back as the manifest recorded it, unless something else has changed it since."""
    attribution, _ = read_attribution(data)
    saved = record.get("attribution")
    valid = isinstance(saved, dict) and isinstance(saved.get("created"), bool) and isinstance(saved.get("existed"), bool)
    valid = valid and isinstance(saved.get("value"), str) and len(saved["value"]) <= 1000
    if not valid or not isinstance(attribution, dict) or attribution.get("commit") != "" or (saved["existed"] and saved["value"] == ""):
        return None
    if saved["existed"]:
        attribution["commit"] = saved["value"]
    else:
        del attribution["commit"]
    if saved["created"] and not attribution:
        del data["attribution"]
    return "restore attribution.commit to what it was before"


def user_hook_files(config, home, errors):
    """The files hooks may be merged into: only <home>/.claude/settings.json and <home>/.codex/hooks.json, whatever targets.toml says."""
    found = []
    for name, target in config["targets"].items():
        if not target.get("user_hooks_file"):
            continue
        adapter = importlib.import_module(f"adapters.{target.get('adapter', name)}")
        allowed, path = adapter.USER_HOOKS_FILE, user_path(target["user_hooks_file"], home)
        if path != home / allowed:
            errors.append(f".agents/targets.toml: target `{name}`: user_hooks_file must be ~/{allowed}")
            continue
        found.append(HookFile(name, adapter, path))
    return found


def plan_file(file, hooks, engine, record, remove):
    """Merge the owned hook entries into one settings file in memory, or take them out. A ValueError says why it cannot."""
    original, digest = read_settings(file.path)
    data, record = copy.deepcopy(original), copy.deepcopy(record)
    owned = {command for command in record.get("commands", []) if isinstance(command, str) and USER_COMMAND.fullmatch(command)}
    groups = [] if remove else user_groups(hooks, file.adapter, engine)
    wanted = {group["hooks"][0]["command"] for _, group in groups}
    live = data.get("hooks", {})
    if not isinstance(live, dict):
        raise ValueError("`hooks` is not an object")
    dropped = drop_commands(live, owned - wanted)
    changes = [f"remove {event}: {command}" for event, command in dropped]
    for event, group in groups:
        if group in live.get(event, []):
            continue
        again = drop_commands(live, {group["hooks"][0]["command"]})
        dropped += again
        changes += [f"remove {e}: {c}" for e, c in again]
        if event in live and not live[event]:
            kept = record["empty_events"] if isinstance(record.get("empty_events"), list) else []
            record["empty_events"] = kept if event in kept else [*kept, event]
        live.setdefault(event, []).append(group)
        changes.append(f"add {event}: {group['hooks'][0]['command']}")
    restore_empty_events(live, record, {event for event, _ in dropped})
    if live:
        data["hooks"] = live
    elif remove and record.get("hooks_created"):
        data.pop("hooks", None)
    if not remove and "hooks" not in original:
        record.setdefault("hooks_created", True)
    if file.adapter.OWNS_ATTRIBUTION:
        line = restore_attribution(data, record) if remove else set_attribution(data, record)
        changes += [line] if line else []
    unlisted = lookalikes(live, owned | wanted)
    record = {} if remove else {**record, "commands": sorted(wanted)}
    if unlisted:
        changes.append(f"note: {unlisted} existing entries look like agentic hooks but are not in the manifest; they are left in place")
    return Plan(file, serialize(data), digest, changes, record, data != original)


def read_records(store):
    """The hook manifest as ({file: record}, digest of its bytes)."""
    data, digest = read_settings(store)
    files = data.get("files", {})
    if not isinstance(files, dict) or not all(isinstance(record, dict) for record in files.values()):
        raise ValueError("is not a hook manifest")
    return files, digest


def write_records(store, records, digest):
    """Save the hook manifest; with no records left, it holds an empty table."""
    write_checked(store, serialize({"version": 1, "files": records}), digest)


def describe(plan):
    """One file's planned changes as printable lines: only owned entries and the attribution change, never file content."""
    path = plan.file.path.as_posix()
    if not plan.changes:
        return f"{path}: no change"
    return "\n".join([f"{path}:"] + [f"  {change}" for change in plan.changes])


def manage_user_hooks(root, args, home, store):
    """Merge agentic's hook entries into the user-scope files (a dry run unless --confirm), or take them out. Prints no file content."""
    errors = []
    config = tomllib.loads((root / ".agents/targets.toml").read_text(encoding="utf-8"))
    hooks = load_hooks(root, errors)
    files = user_hook_files(config, home, errors)
    plans, records, store_digest = [], {}, ""
    if not errors:
        try:
            records, store_digest = read_records(store)
        except ValueError as error:
            errors.append(f"{store.as_posix()}: {error}")
    for file in files if not errors else []:
        try:
            plans.append(plan_file(file, hooks, root, records.get(file.path.as_posix(), {}), args.remove_hooks))
        except ValueError as error:
            errors.append(f"{file.path.as_posix()}: {error}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    live = args.remove_hooks or args.confirm
    print("user-scope hooks" + ("" if live else ": dry run, nothing is written; add --confirm to apply"))
    print("\n".join(describe(plan) for plan in plans))
    return apply_plans(plans, records, store, store_digest, args.remove_hooks) if live else 0


def apply_plans(plans, records, store, store_digest, remove):
    """Write the plans. An install saves the manifest first and a removal last, so a failed write never loses track of an entry."""
    written = {plan.file.path.as_posix() for plan in plans}
    after = {key: record for key, record in records.items() if key not in written}
    after.update({plan.file.path.as_posix(): plan.record for plan in plans if plan.record})
    failed = []
    if after != records and not remove:
        try:
            write_records(store, after, store_digest)
        except ValueError as error:
            print(f"{store.as_posix()}: {error}", file=sys.stderr)
            return 1
    for plan in plans:
        try:
            if plan.changed:
                write_checked(plan.file.path, plan.text, plan.digest)
        except ValueError as error:
            failed.append(f"{plan.file.path.as_posix()}: {error}")
    if after != records and remove and not failed:
        try:
            write_records(store, after, store_digest)
        except ValueError as error:
            failed.append(f"{store.as_posix()}: {error}")
    for line in failed:
        print(line, file=sys.stderr)
    return 1 if failed else 0
