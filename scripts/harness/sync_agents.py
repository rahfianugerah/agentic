"""Generate every tool's agent files from .agents/, or check that they are in sync."""

import argparse
import hashlib
import importlib
import json
import os
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_docs
import standard
from citations import CITATION_READMES, check_citation_files, check_role_citations, check_shared_citations, read_citations, shared_sources
from user_hooks import load_hooks, manage_user_hooks, read_settings, user_path

ENGINE_ROOT = Path(__file__).resolve().parents[2]
TIERS = ("deep", "build", "fast")
TOOLS = ("read", "search", "edit", "run", "web", "delegate")
HEADINGS = ["## Job", "## Read first", "## Do", "## Never", "## Output"]
AGENT_KEYS = {"name", "description", "tier", "tools", "role"}
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\Z")
MODEL_WORD = re.compile(r"\b(opus|sonnet|haiku|fable|grok|gemini|llama|mistral|deepseek|gpt[- ]?\d|claude-[a-z]+-\d)", re.I)
SKILL_KEYS = {"name", "description"}
# Other tools read this frontmatter as real YAML, where these would start a mapping, a comment, or a quoted scalar.
UNSAFE_YAML = re.compile(r": | #|:$|^[\"'\[\]{}>|*&!%@`]")
STANDARD_DIRS = ("rules", "component", "cloud", "template", "ai")
STANDARD_PATH = re.compile(r"(?:rules|component|cloud|template|ai)/")
FENCED_PATH = re.compile(r"(?<![\w./~-])(?:rules|component|cloud|template|ai)/[\w.*-]")
# One file name, with no path, glob, or placeholder in it; the code span of a rule that names a standard file is this.
FILE_NAME = re.compile(r"[\w-][\w.-]*\Z")
CODE_SPAN = re.compile(r"(`+)(.+?)\1")
STACK_WORD = re.compile(
    r"\b(?:fastapi|pydantic|sqlalchemy|alembic|postgresql|postgres|heroui|tanstack|tailwind|vitest|vite|playwright|pytest|ruff|mypy|locust|lighthouse"
    r"|testcontainers|axios|uvicorn|cloud\s+run|cloud\s+build|cloud\s+sql|artifact\s+registry|gcloud|asia-southeast1)\b",
    re.I,
)
# A command is `/agentic-<role>`; the lookbehind skips a path such as `skills/agentic-x` and a placeholder such as `/agentic-<role>`.
COMMAND = re.compile(r"(?<![\w/.~<>-])/agentic-([a-z0-9]+(?:-[a-z0-9]+)*)")
COMMAND_FILES = ("AGENTS.md", "CLAUDE.md", "README.md", "harness/README.md")
OTHER_SKILL = re.compile(r"\.\./[\w-]+/(SKILL\.md|references/|assets/|scripts/)")
SKILL_PREFIX = "agentic-"
SKILLS_DIR = ".agents/skills"
# `scripts/harness/...` names a script of the harness itself, not a file of the skill.
SKILL_FILE_REF = re.compile(r"`((?:references|assets|scripts)/(?!harness/)[^`\s]+)`")
ROSTER_ROLE = "orchestrate"
READ_ONLY_AGENTS = ("code-reviewer", "security-engineer")
ROSTER_DEST = "references/roster.md"
SHARED_DEST = re.compile(r"(references|assets)/(?!\.)[\w.-]+\Z")
SHARED_SOURCE = re.compile(r"(\.agents/shared/(?!\.)[\w.-]+\.md|(?!\.)[\w.-]+\.md)\Z")
AGENT_FILE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\.(md|toml)\Z")
LICENSE_FENCE = re.compile(r"^```[^\n]*\n(.*?\n)```[ \t]*$", re.M | re.S)
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


@dataclass
class Built:
    """What one build produced: every generated file, the problems met, and the folders a sync may touch."""

    files: dict = field(default_factory=dict)
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    owned: set = field(default_factory=set)
    skill_bases: list = field(default_factory=list)
    agent_bases: list = field(default_factory=list)
    roster: str = ""


def parse(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("has no frontmatter")
    head, sep, body = text[4:].partition("\n---\n")
    if not sep:
        raise ValueError("frontmatter is not closed")
    meta = {}
    for line in head.splitlines():
        key, colon, value = line.partition(":")
        if not colon or not key or key != key.strip():
            raise ValueError(f"frontmatter line is not `key: value`: {line!r}")
        meta[key] = value.strip()
    return meta, body.lstrip("\n")


def load_agents(root, budget, errors):
    """Every agent file, checked."""
    agents = []
    for path in sorted((root / ".agents/agents").glob("*.md")):
        if path.name == "README.md":
            continue
        rel = path.relative_to(root).as_posix()
        try:
            meta, body = parse(path)
        except ValueError as error:
            errors.append(f"{rel}: {error}")
            continue
        if set(meta) != AGENT_KEYS:
            errors.append(f"{rel}: frontmatter keys must be exactly name, description, tier, tools, role")
            continue
        if not NAME.match(meta["role"]):
            errors.append(f"{rel}: role must name exactly one role, as one kebab-case name")
            continue
        tools = [tool.strip() for tool in meta["tools"].split(",")]
        if meta["name"] != path.stem or not NAME.match(meta["name"]):
            errors.append(f"{rel}: name must be kebab-case and equal the file name")
        if meta["tier"] not in TIERS:
            errors.append(f"{rel}: tier must be one of {', '.join(TIERS)}")
        if not meta["description"] or UNSAFE_YAML.search(meta["description"]):
            errors.append(f"{rel}: description must be one plain line, with no `: `, no ` #`, and no leading quote or bracket")
        if len(meta["description"]) > budget["agent_description_max_chars"]:
            errors.append(f"{rel}: description is {len(meta['description'])} characters, over the budget of {budget['agent_description_max_chars']}")
        if (meta["name"] in READ_ONLY_AGENTS or meta["name"].endswith("-reviewer")) and "edit" in tools:
            errors.append(f"{rel}: a reviewer never has the `edit` tool")
        if "web" in tools and "run" in tools:
            errors.append(f"{rel}: {meta['name']} holds `web` and `run`; a fetched page must never reach an agent that runs commands")
        if "delegate" in tools and meta["name"] != "orchestrator":
            errors.append(f"{rel}: only the orchestrator has the `delegate` tool")
        unknown = [tool for tool in tools if tool not in TOOLS]
        if unknown:
            errors.append(f"{rel}: unknown tools {unknown}; the vocabulary is {', '.join(TOOLS)}")
        text = path.read_text(encoding="utf-8")
        if MODEL_WORD.search(text):
            errors.append(f"{rel}: names a model ({MODEL_WORD.search(text).group(0)}); name a tier instead")
        found = [line for line in body.splitlines() if line.startswith("## ")]
        if found != HEADINGS:
            errors.append(f"{rel}: body headings must be {', '.join(HEADINGS)}, in that order")
        lines = len(text.splitlines())
        if lines > budget["agent_max_lines"]:
            errors.append(f"{rel}: {lines} lines, over the budget of {budget['agent_max_lines']}")
        agents.append({**meta, "tools": tools, "body": body})
    return agents


def command_names(root):
    """The command folders under .agents/skills, as names without the `agentic-` prefix."""
    base = root / SKILLS_DIR
    return {path.name.removeprefix(SKILL_PREFIX) for path in base.iterdir() if path.is_dir() and path.name.startswith(SKILL_PREFIX)}


def check_roles(root, agents, errors):
    """Every agent is in one role with a folder, a folder holds at most one agent, and its SKILL.md names that agent. A folder may hold none."""
    folders = command_names(root)
    by_role = {}
    for agent in agents:
        by_role.setdefault(agent["role"], []).append(agent["name"])
    for role, names in sorted(by_role.items()):
        folder = f"{SKILLS_DIR}/{SKILL_PREFIX}{role}"
        if role not in folders:
            errors += [f".agents/agents/{name}.md: role `{role}` has no folder {folder}/" for name in names]
            continue
        if len(names) > 1:
            errors += [f".agents/agents/{name}.md: role `{role}` is named by {len(names)} agents; a command holds one agent" for name in names]
        skill = root / folder / "SKILL.md"
        if skill.is_file():
            text = skill.read_text(encoding="utf-8")
            errors += [f"{folder}/SKILL.md: never names `{name}`, so the role cannot launch it" for name in names if f"`{name}`" not in text]


def read_shared(root, dest, entry, roles):
    """The roles and the text of one [shared] entry; a ValueError says why the entry is not valid."""
    if not SHARED_DEST.fullmatch(dest) or dest == ROSTER_DEST:
        raise ValueError(f"the destination must be references/<name> or assets/<name>, and never {ROSTER_DEST}")
    if not isinstance(entry, dict) or set(entry) != {"source", "roles"}:
        raise ValueError("must be a table with exactly `source` and `roles`")
    source = entry["source"]
    if not isinstance(source, str) or not SHARED_SOURCE.fullmatch(source):
        raise ValueError("`source` must be .agents/shared/<name>.md or a .md file at the repository root")
    path = root / source
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"the source `{source}` is not a file here")
    wanted = roles if entry["roles"] == "*" else entry["roles"]
    if not isinstance(wanted, list) or not all(isinstance(role, str) for role in wanted):
        raise ValueError('`roles` must be "*" or a list of role names')
    if sorted(set(wanted) - set(roles)):
        raise ValueError(f"unknown roles {sorted(set(wanted) - set(roles))}")
    if len(set(wanted)) < 2:
        raise ValueError("a shared file serves at least two roles; a file for one role stays in that role")
    return sorted(set(wanted)), path.read_bytes().replace(b"\r\n", b"\n")


def load_shared(root, table, roles, errors):
    """The [shared] copies as {role: {destination: bytes}}; an invalid entry is an error and makes no copy."""
    copies = {}
    for dest, entry in table.items():
        try:
            serves, content = read_shared(root, dest, entry, roles)
        except ValueError as error:
            errors.append(f".agents/targets.toml: [shared] `{dest}`: {error}")
            continue
        for role in serves:
            copies.setdefault(role, {})[dest] = content
    return copies


def load_skills(root, budget, generated, previous, errors, members, cites):
    """The skill folders, each with its files: the hand-written ones, then the generated copies on top."""
    skills = []
    base = root / SKILLS_DIR
    for folder in sorted(path for path in base.iterdir() if path.is_dir()):
        rel = folder.relative_to(root).as_posix()
        if not folder.name.startswith(SKILL_PREFIX):
            errors.append(f"{rel}: a skill folder must start with `{SKILL_PREFIX}`")
            continue
        try:
            meta, _ = parse(folder / "SKILL.md")
        except (ValueError, FileNotFoundError) as error:
            errors.append(f"{rel}/SKILL.md: {error}")
            continue
        if set(meta) != SKILL_KEYS:
            errors.append(f"{rel}/SKILL.md: frontmatter keys must be exactly name and description")
        if UNSAFE_YAML.search(meta.get("description", "")):
            errors.append(f"{rel}/SKILL.md: description must be one plain line, with no `: `, no ` #`, and no leading quote or bracket")
        if meta.get("name") != folder.name or not NAME.match(folder.name) or len(folder.name) > 64:
            errors.append(f"{rel}/SKILL.md: name must equal the folder name, kebab-case, 64 characters at most")
        if not 1 <= len(meta.get("description", "")) <= budget["skill_description_max_chars"]:
            errors.append(f"{rel}/SKILL.md: description must be 1 to {budget['skill_description_max_chars']} characters")
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        lines = len(text.splitlines())
        if lines > budget["skill_max_lines"]:
            errors.append(f"{rel}/SKILL.md: {lines} lines, over the budget of {budget['skill_max_lines']}")
        role = folder.name.removeprefix(SKILL_PREFIX)
        made = generated.get(role, {})
        # A file the last sync wrote is not hand-written, so a copy that is no longer generated is not carried on.
        files = {
            path.relative_to(folder).as_posix(): path.read_bytes()
            for path in sorted(folder.rglob("*"))
            if path.is_file() and path.relative_to(root).as_posix() not in previous
        }
        files.update(made)
        for ref in sorted(set(SKILL_FILE_REF.findall(text))):
            if ref not in files:
                errors.append(f"{rel}/SKILL.md: names `{ref}`, which is not in the skill folder")
        for name, content in files.items():
            if name.endswith(".md") and name not in made and OTHER_SKILL.search(content.decode("utf-8", errors="replace")):
                errors.append(f"{rel}/{name}: reaches into another skill's folder; a skill is self-contained")
        check_role_citations(root, rel, files, made, members.get(role, []), cites, errors)
        skills.append({"name": folder.name, "description": meta.get("description", ""), "files": files})
    return skills


def standard_names(root):
    """The standard file names this repository has, the alias keys, and the engine names, the last two as standard.py defines them."""
    names = set()
    for folder in STANDARD_DIRS:
        if (root / folder).is_dir():
            names |= {path.name for path in (root / folder).rglob("*") if path.is_file() and standard.is_standard_name(path.name)}
    return names | set(standard.ALIASES) | set(standard.ENGINE_NAMES)


def check_content(rel, text, known, errors):
    """No standard path, no unknown standard file name, and no stack word. A *.examples.md file may hold stack words and paths."""
    examples = rel.endswith(".examples.md")
    doc = check_docs.parse(rel, text)
    for number, (line, fenced) in enumerate(zip(doc["lines"], doc["code"]), 1):
        stack = None if examples else STACK_WORD.search(line)
        if stack:
            errors.append(f"{rel}:{number}: names the stack word `{stack.group(0)}`; a stack tool belongs in a *.examples.md file")
        if fenced:
            if not examples and FENCED_PATH.search(line):
                errors.append(f"{rel}:{number}: names a standard path in a fence; name a standard file by its file name only")
            continue
        for match in CODE_SPAN.finditer(line):
            span = match.group(2).strip()
            if STANDARD_PATH.match(span) and not examples:
                errors.append(f"{rel}:{number}: names `{span}` by its path; name a standard file by its file name only")
            elif FILE_NAME.fullmatch(span) and standard.is_standard_name(span) and span not in known:
                errors.append(f"{rel}:{number}: names `{span}`, which is not in this repository's standard and is not an alias")


def check_commands(rel, text, roles, errors):
    """Every `/agentic-<x>` names a role folder."""
    for number, line in enumerate(text.splitlines(), 1):
        errors += [
            f"{rel}:{number}: names `/{SKILL_PREFIX}{match.group(1)}`, which is no role"
            for match in COMMAND.finditer(line)
            if match.group(1) not in roles
        ]


def engine_files(root, skip):
    """(files that hold prompts, files that only name commands) as relative paths. `skip` holds generated copies."""
    agents = [path.relative_to(root).as_posix() for path in sorted((root / ".agents/agents").glob("*.md")) if path.name != "README.md"]
    folders = [path for path in sorted((root / SKILLS_DIR).glob(f"{SKILL_PREFIX}*")) if path.is_dir()]
    roles = [path.relative_to(root).as_posix() for folder in folders for path in sorted(folder.rglob("*.md"))]
    shared = [path.relative_to(root).as_posix() for path in sorted((root / ".agents/shared").glob("*.md"))]
    prompts = [rel for rel in agents + roles + shared if rel not in skip]
    named = [rel for rel in (*COMMAND_FILES, *CITATION_READMES[:2]) if (root / rel).is_file()]
    return prompts, [rel for rel in named if rel not in prompts and rel not in skip]


def check_prompts(root, skip, known, roles, errors):
    """Run the content checks over every hand-written engine file."""
    prompts, named = engine_files(root, skip)
    for rel in prompts + named:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        if rel in prompts:
            check_content(rel, text, known, errors)
        check_commands(rel, text, roles, errors)


def check_listed(root, index, names, key_prefix, errors):
    """Every name has a row in its folder's README, and a BibTeX entry keyed after it."""
    path = root / index
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    for name in names:
        key = key_prefix + re.sub(r"[.-]", "_", name.removesuffix(".md"))
        # The name as a whole word in the first cell of a table row: `analyst` is not found in `data-analyst`.
        if not re.search(r"^\|[^|\n]*(?<![\w.-])" + re.escape(name) + r"(?![\w.-])[^|\n]*\|", text, re.M):
            errors.append(f"{index}: has no row for `{name}`")
        if not re.search(r"@\w+\{" + re.escape(key) + ",", text):
            errors.append(f"{index}: has no citation keyed `{key}`")


def check_handbook(root, agents, skills, budget, errors):
    for name in ("AGENTS.md", "CLAUDE.md"):
        path = root / name
        if path.exists():
            text = path.read_text(encoding="utf-8")
            if len(text.splitlines()) > budget["agents_md_max_lines"]:
                errors.append(f"{name}: {len(text.splitlines())} lines, over the budget of {budget['agents_md_max_lines']}")
            if len(text) > budget["agents_md_max_chars"]:
                errors.append(f"{name}: {len(text)} characters, over the budget of {budget['agents_md_max_chars']}")
    if not (root / "AGENTS.md").exists():
        errors.append("AGENTS.md: missing")
        return
    text = (root / "AGENTS.md").read_text(encoding="utf-8")
    for skill in skills:
        if f"/{skill['name']}`" not in text:
            errors.append(f"AGENTS.md: never names `/{skill['name']}`, so nothing triggers that skill")
    for agent in agents:
        if agent["name"] != "orchestrator" and f"`{agent['name']}`" not in text:
            errors.append(f"AGENTS.md: never names `{agent['name']}`, so nothing routes to that agent")
    check_listed(root, ".agents/agents/README.md", [agent["name"] for agent in agents], "agent_", errors)
    check_listed(root, ".agents/skills/README.md", [skill["name"] for skill in skills], "skill_", errors)
    if (root / "rules").is_dir():
        rules = [path.name for path in sorted((root / "rules").glob("*.md")) if path.name != "README.md"]
        check_listed(root, "rules/README.md", rules, "rule_", errors)


def check_provenance(root, pins, errors):
    """Each license block in THIRD_PARTY_NOTICES.md still hashes to the sha256 pinned in [provenance]."""
    path = root / "THIRD_PARTY_NOTICES.md"
    where = ".agents/targets.toml: [provenance]"
    for title, pin in pins.items():
        if not isinstance(pin, str) or not SHA256.fullmatch(pin):
            errors.append(f"{where} `{title}`: must be a lowercase sha256 hex digest")
    if not path.is_file():
        return  # [shared] reports the missing file once.
    seen = set()
    for section in re.split(r"^## ", path.read_text(encoding="utf-8").replace("\r\n", "\n"), flags=re.M)[1:]:
        title, _, body = section.partition("\n")
        title, blocks = title.strip(), LICENSE_FENCE.findall(body)
        seen.add(title)
        if title not in pins:
            if blocks:
                errors.append(f"THIRD_PARTY_NOTICES.md: the section `{title}` holds a license block with no pin in [provenance]")
            continue
        if len(blocks) != 1:
            errors.append(f"THIRD_PARTY_NOTICES.md: the section `{title}` must hold exactly one fenced license block")
        elif hashlib.sha256((blocks[0].rstrip("\n") + "\n").encode("utf-8")).hexdigest() != pins[title]:
            errors.append(f"THIRD_PARTY_NOTICES.md: the license block of `{title}` does not match its pinned hash")
    errors += [f"THIRD_PARTY_NOTICES.md: has no section `{title}`, which [provenance] pins" for title in pins if title not in seen]


def command_description(root, command):
    """The description of a command's SKILL.md, or empty where the file cannot be read; load_skills reports that."""
    try:
        return parse(root / SKILLS_DIR / f"{SKILL_PREFIX}{command}" / "SKILL.md")[0].get("description", "")
    except (ValueError, OSError):
        return ""


def roster(root, agents):
    """Every command with its one agent, or `none`, sorted by tier and then by command."""
    by_role = {agent["role"]: agent for agent in agents}
    rows = []
    for command in sorted(command_names(root)):
        agent = by_role.get(command)
        rows.append((TIERS.index(agent["tier"]) if agent and agent["tier"] in TIERS else 9, command, agent))
    lines = ["> Up: [[../SKILL.md]]", "", "# Roster", "", "| Command | Agent | Tier | Launch it to |", "| :- | :- | :- | :- |"]
    for _, command, agent in sorted(rows, key=lambda row: row[:2]):
        who = f"`{agent['name']}`" if agent else "none"
        text = (agent["description"] if agent else command_description(root, command)).replace("|", chr(92) + "|")
        lines.append(f"| `/{SKILL_PREFIX}{command}` | {who} | {agent['tier'] if agent else '-'} | {text} |")
    return "\n".join(lines) + "\n"


def target_path(text, root, scope, home):
    """A target folder or file for the scope, or None where the path is absolute, climbs out, or is not under `~/`."""
    if scope == "user":
        return user_path(text, home)
    return None if Path(text).is_absolute() or ".." in Path(text).parts else root / text


def render_targets(root, scope, home, config, agents, skills, hooks, built):
    """Run every target's adapter, and put its files, folders, and repository hooks file into `built`."""
    repo_hooks = [hook for hook in hooks if hook["scope"] in ("repo", "both")]
    keys = {"agents": "agents_dir", "skills": "skills_dir"} if scope == "repo" else {"agents": "user_agents_dir", "skills": "user_skills_dir"}
    for name, target in config["targets"].items():
        missing = [tier for tier in TIERS if tier not in target.get("models", {})]
        if missing:
            built.errors.append(f".agents/targets.toml: target `{name}` maps no model to the tier {missing}")
            continue
        adapter = importlib.import_module(f"adapters.{target.get('adapter', name)}")
        folders = {kind: target_path(target[key], root, scope, home) for kind, key in keys.items() if target.get(key)}
        bad = [key for kind, key in keys.items() if kind in folders and folders[kind] is None]
        if bad:
            built.errors.append(
                f".agents/targets.toml: target `{name}`: {', '.join(bad)} must stay inside {'the repository' if scope == 'repo' else 'the home folder, as ~/...'}"
            )
            continue
        for (kind, rel), content in adapter.render(agents, skills, target).items():
            if kind in folders:
                built.files[folders[kind] / rel] = content if isinstance(content, bytes) else content.encode("utf-8")
        built.skill_bases += [folders["skills"]] if "skills" in folders else []
        built.agent_bases += [folders["agents"]] if "agents" in folders else []
        if scope == "repo":
            built.owned.update(folders.values())
            render_repo_hooks(root, name, target, adapter, repo_hooks, built)
        built.warnings += [f"{name}: {warning}" for warning in adapter.warnings(agents, hooks)]


def render_repo_hooks(root, name, target, adapter, hooks, built):
    """Write a target's repository hooks file, keeping the keys it holds that agentic does not own."""
    if not target.get("hooks_file"):
        return
    path = target_path(target["hooks_file"], root, "repo", None)
    if path is None:
        built.errors.append(f".agents/targets.toml: target `{name}`: hooks_file must stay inside the repository")
        return
    try:
        existing, _ = read_settings(path)
    except ValueError as error:
        built.errors.append(f"{path.relative_to(root).as_posix()}: {error}")
        return
    built.files[path] = (json.dumps(adapter.render_hooks(hooks, existing), indent=2) + "\n").encode("utf-8")


def load_tree(root, config, built):
    """Load and check the agents, the role folders, and their content. Returns (agents, skills, generated copies)."""
    errors, budget = built.errors, config["budget"]
    agents = load_agents(root, budget, errors)
    check_roles(root, agents, errors)
    members = {}
    for agent in agents:
        members.setdefault(agent["role"], []).append(agent["name"])
    table = config.get("shared", {})
    shared = load_shared(root, table, sorted(command_names(root)), errors)
    built.roster = roster(root, agents)
    generated = {**shared, ROSTER_ROLE: {**shared.get(ROSTER_ROLE, {}), ROSTER_DEST: built.roster.encode("utf-8")}}
    previous = set(read_manifest(root / "harness/generated.json", []))
    folders = sorted(path for path in (root / SKILLS_DIR).iterdir() if path.is_dir() and path.name.startswith(SKILL_PREFIX))
    cites = read_citations(root, [path.relative_to(root).as_posix() for path in folders], shared_sources(table))
    skills = load_skills(root, budget, generated, previous, errors, members, cites)
    copies = {f"{SKILLS_DIR}/{SKILL_PREFIX}{role}/{dest}" for role, dests in generated.items() for dest in dests}
    roles = {path.name.removeprefix(SKILL_PREFIX) for path in folders}
    known = standard_names(root)
    check_prompts(root, previous | copies, known, roles, errors)
    check_shared_citations(root, table, cites, errors)
    check_citation_files(cites, errors)
    return agents, skills, generated


def build(root, scope, home):
    """Every generated file as {absolute path: bytes}, with the errors and warnings met on the way."""
    built = Built()
    config = tomllib.loads((root / ".agents/targets.toml").read_text(encoding="utf-8"))
    hooks = load_hooks(root, built.errors)
    agents, skills, generated = load_tree(root, config, built)
    check_handbook(root, agents, skills, config["budget"], built.errors)
    check_provenance(root, config.get("provenance", {}), built.errors)
    if scope == "repo":
        for skill in skills:
            for dest, content in generated.get(skill["name"].removeprefix(SKILL_PREFIX), {}).items():
                built.files[root / SKILLS_DIR / skill["name"] / dest] = content
        built.skill_bases.append(root / SKILLS_DIR)
    render_targets(root, scope, home, config, agents, skills, hooks, built)
    return built


def role_errors(root, agents, errors, role):
    """The errors of a full check that belong to one role: those in its skill folder or its agent files, and the one line when it is no role."""
    folder = f"{SKILLS_DIR}/{SKILL_PREFIX}{role}"
    names = {f".agents/agents/{agent['name']}.md" for agent in agents if agent["role"] == role}
    kept = []
    for error in errors:
        path = re.match(r"`?([^:`]+)", error)
        if path and (path.group(1).startswith(f"{folder}/") or path.group(1) in names):
            kept.append(error)
    if not (root / folder).is_dir() and not names:
        kept.append(f"`{role}` is not a role: it has no folder {folder}/ and no agent names it")
    return kept


def check_role(root, role):
    """The per-role checks for one role folder and its agents. No drift or handbook check, and nothing is written."""
    built = Built()
    config = tomllib.loads((root / ".agents/targets.toml").read_text(encoding="utf-8"))
    agents, _, _ = load_tree(root, config, built)
    errors = role_errors(root, agents, built.errors, role)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"role {role}: no findings")
    return 0


def manifest_path(root, scope, home, override=None):
    if override:
        return override
    return root / "harness/generated.json" if scope == "repo" else home / ".agents/agentic-generated.json"


def read_manifest(path, errors):
    """The paths a manifest lists. A file that is not a JSON list of strings is an error, and lists nothing."""
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        errors.append(f"{path.as_posix()}: is not valid JSON")
        return []
    if not isinstance(data, list) or not all(isinstance(entry, str) for entry in data):
        errors.append(f"{path.as_posix()}: must be a JSON list of paths")
        return []
    return data


def label(path, root, scope):
    """A path as printed: relative to the repository in that scope, and as written for a path outside it, such as a manifest entry that climbs out."""
    if scope == "repo" and path.is_relative_to(root):
        return path.relative_to(root).as_posix()
    return path.as_posix()


def same(path, content):
    return path.exists() and path.read_bytes().replace(b"\r\n", b"\n") == content.replace(b"\r\n", b"\n")


def below(path, base):
    """The parts of `path` under `base`, compared as written so that no link is followed; None when it is not under it."""
    inner, outer = Path(os.path.normpath(path)), Path(os.path.normpath(base))
    keys, root_keys = [os.path.normcase(part) for part in inner.parts], [os.path.normcase(part) for part in outer.parts]
    return inner.parts[len(root_keys) :] if keys[: len(root_keys)] == root_keys and len(keys) > len(root_keys) else None


def link_free(base, parts):
    """No folder or file between `base` and the end of `parts` is a symbolic link or a junction."""
    current = Path(os.path.normpath(base))
    for part in parts:
        current = current / part
        if os.path.islink(current) or os.path.isjunction(current):
            return False
    return True


def stale_base(path, built):
    """The configured folder a stale manifest entry may be deleted from, or None.

    Only a file inside an `agentic-*` folder of a skills folder, or a generated agent file directly in an agents folder, qualifies.
    """
    for base in built.skill_bases:
        parts = below(path, base)
        if parts and len(parts) >= 2 and parts[0].startswith(SKILL_PREFIX) and link_free(base, parts):
            return base
    for base in built.agent_bases:
        parts = below(path, base)
        if parts and len(parts) == 1 and AGENT_FILE.fullmatch(parts[0]) and link_free(base, parts):
            return base
    return None


def delete_stale(path, base):
    """Delete one stale file, then the folders it leaves empty, never above `base`."""
    path.unlink()
    folder = path.parent
    while below(folder, base) and folder.is_dir() and not os.path.islink(folder) and not any(folder.iterdir()):
        folder.rmdir()
        folder = folder.parent


def can_create(root, name):
    if not NAME.match(name):
        return f"`{name}` is not kebab-case"
    if (root / ".agents/agents" / f"{name}.md").exists():
        return f"the agent `{name}` already exists; extend it instead of creating a second one"
    return None


def parse_args():
    """Read the command line, and refuse the flag combinations that would write where the owner did not ask."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail on drift, a broken rule, or a budget")
    parser.add_argument("--scope", choices=("repo", "user"), default="repo")
    parser.add_argument("--roster", action="store_true", help="print the roster")
    parser.add_argument("--only", metavar="ROLE", help="with --check: run the per-role checks for one role folder and its agents")
    parser.add_argument("--can-create", metavar="NAME", help="exit 0 if an agent of this name may be created")
    parser.add_argument("--root", type=Path, default=ENGINE_ROOT)
    parser.add_argument("--home", type=Path, help="the folder the user scope is written under, in place of the real home folder")
    parser.add_argument("--user-manifest", type=Path, help="the user-scope manifest, in place of <home>/.agents/agentic-generated.json")
    parser.add_argument(
        "--install-hooks", action="store_true", help="user scope only: merge agentic's hooks into the user settings (a dry run without --confirm)"
    )
    parser.add_argument(
        "--remove-hooks", action="store_true", help="user scope only: take agentic's hooks out of the user settings and restore attribution.commit"
    )
    parser.add_argument("--confirm", action="store_true", help="with --install-hooks: write, after the owner has seen the dry run")
    args = parser.parse_args()
    args.root = args.root.resolve()
    if args.install_hooks and args.remove_hooks or (args.install_hooks or args.remove_hooks) and (args.scope != "user" or args.check or args.roster):
        parser.error("--install-hooks or --remove-hooks takes --scope user, one at a time, and no --check or --roster")
    if args.confirm and not args.install_hooks:
        parser.error("--confirm goes with --install-hooks")
    if args.only and (not args.check or args.scope != "repo" or args.roster or args.install_hooks or args.remove_hooks or not NAME.match(args.only)):
        parser.error("--only takes one kebab-case role, and goes with --check in the repository scope")
    if args.scope == "user" and args.home is None and args.root != ENGINE_ROOT:
        parser.error("--scope user with another --root needs --home, so a test never writes to the real home folder")
    return args


def sync(root, args, home):
    """Build, then check or write, one scope."""
    built = build(root, args.scope, home)
    files, errors, warnings = built.files, built.errors, built.warnings
    if args.roster:
        print(built.roster, end="")
        return 0

    manifest = manifest_path(root, args.scope, home, args.user_manifest)
    listed = sorted(label(path, root, args.scope) for path in files)
    previous = read_manifest(manifest, errors)
    stale, refused = [], []
    for entry in previous:
        path = Path(os.path.normpath(Path(entry) if args.scope == "user" else root / entry))
        if entry not in listed and os.path.lexists(path):
            (stale if stale_base(path, built) else refused).append(path)
    for folder in sorted(built.owned):
        for path in sorted(folder.rglob("*")) if folder.is_dir() else []:
            if path.is_file() and path not in files and path not in stale and path not in refused:
                errors.append(f"{path.relative_to(root).as_posix()}: written by hand in a generated folder; move it to .agents/ or delete it")

    if args.check:
        errors += [f"{label(path, root, args.scope)}: out of sync, run sync_agents.py" for path, content in files.items() if not same(path, content)]
        errors += [f"{label(path, root, args.scope)}: no longer generated, run sync_agents.py" for path in stale]
        errors += [
            f"{label(path, root, args.scope)}: listed in the manifest but not in a generated folder, so it is never deleted; remove the entry or the file by hand"
            for path in refused
        ]
        if previous != listed:
            errors.append(f"{label(manifest, root, args.scope)}: out of sync, run sync_agents.py")
    else:
        warnings += [
            f"{label(path, root, args.scope)}: listed in the manifest but not in a generated folder, so it was not deleted" for path in refused
        ]
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    if args.check:
        print(f"in sync: {len(files)} generated files")
        return 0

    for path in stale:
        delete_stale(path, stale_base(path, built))
    for path, content in files.items():
        if not same(path, content):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(listed, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"generated {len(files)} files for the {args.scope} scope")
    return 0


def main():
    """Run the sync, the check, or the user-scope hook merge the command line asks for."""
    args = parse_args()
    root = args.root
    if args.can_create:
        problem = can_create(root, args.can_create)
        print(problem or f"`{args.can_create}` is free")
        return 1 if problem else 0
    if args.only:
        return check_role(root, args.only)
    home = (args.home or Path.home()).resolve()
    if args.install_hooks or args.remove_hooks:
        return manage_user_hooks(root, args, home, manifest_path(root, "user", home, args.user_manifest).with_name("agentic-hooks.json"))
    return sync(root, args, home)


if __name__ == "__main__":
    sys.exit(main())
