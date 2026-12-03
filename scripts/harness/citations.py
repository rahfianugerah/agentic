"""Read the BibTeX entries of the role folders, the shared sources, and the READMEs, and check each one."""

import re

from user_hooks import HOOK_EVENTS

BIB_FENCE = re.compile(r"^```bibtex[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
BIB_ENTRY = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")
BIB_FIELD = re.compile(r"(\w+)\s*=\s*")
CITATION_FIELDS = ("title", "author", "year", "url", "note", "carried")
OWNER = "rahfianugerah"
ADAPTED_NOTE = f"Adapted for this repository by {OWNER}"
CITATIONS_DEST = "references/citations.md"
# A folder of the plugin repository, or its root, credits nothing in particular; a third-party entry may not stop at any repository root.
PLUGIN_FOLDER = re.compile(r"github\.com/cursor/plugins(?:/(?:tree|blob)/main(?:/[\w-]+)?)?/?\Z")
REPO_ROOT = re.compile(r"https?://github\.com/[\w.-]+/[\w.-]+/?\Z")
# A `/tree/` url names a folder, and a folder is not the exact upstream file.
FOLDER_URL = re.compile(r"github\.com/[\w.-]+/[\w.-]+/tree/")
CITATION_READMES = (".agents/agents/README.md", ".agents/skills/README.md", "rules/README.md", "harness/README.md")


def read_bib_value(block, pos):
    """The value of one BibTeX field starting at `pos`, braced, quoted, or bare, and the position after it."""
    if block.startswith("{", pos):
        depth = 0
        for end in range(pos, len(block)):
            depth += (block[end] == "{") - (block[end] == "}")
            if depth == 0:
                return block[pos + 1 : end], end + 1
    elif block.startswith('"', pos):
        end = block.find('"', pos + 1)
        if end > 0:
            return block[pos + 1 : end], end + 1
    else:
        match = re.compile(r"\w+").match(block, pos)
        if match:
            return match.group(0), match.end()
    raise ValueError("a field value is not closed")


def read_bibtex(text):
    """The entries of every ```bibtex fence as [{key, fields}], and a list of what is malformed."""
    entries, problems = [], []
    for block in BIB_FENCE.findall(text):
        pos = 0
        while (entry := BIB_ENTRY.search(block, pos)) is not None:
            fields, pos = {}, entry.end()
            try:
                while True:
                    while pos < len(block) and (block[pos].isspace() or block[pos] == ","):
                        pos += 1
                    if pos < len(block) and block[pos] == "}":
                        pos += 1
                        break
                    field = BIB_FIELD.match(block, pos)
                    if not field:
                        raise ValueError("a field is not `name={value}`")
                    fields[field.group(1).lower()], pos = read_bib_value(block, field.end())
            except ValueError as error:
                problems.append(f"the entry `{entry.group(1)}` is malformed: {error}")
                break
            entries.append({"key": entry.group(1), "fields": fields})
    return entries, problems


def read_citations(root, role_folders, shared):
    """{relative path: (entries, problems)} for every file that carries citations: the role files, the shared sources, and four READMEs.

    `role_folders` are the relative paths of the role folders, in the order the results are reported.
    """
    paths = [f"{folder}/{CITATIONS_DEST}" for folder in role_folders if (root / folder / CITATIONS_DEST).is_file()]
    paths += [source for source in shared if (root / source).is_file()]
    paths += [rel for rel in CITATION_READMES if (root / rel).is_file()]
    return {rel: read_bibtex((root / rel).read_text(encoding="utf-8", errors="replace")) for rel in paths}


def shared_sources(table):
    """{source: [destinations]} for each [shared] entry whose source is a file of .agents/shared/."""
    found = {}
    for dest, entry in table.items():
        source = entry.get("source") if isinstance(entry, dict) else None
        if isinstance(source, str) and source.startswith(".agents/shared/"):
            found.setdefault(source, []).append(dest)
    return found


def check_entry(where, entry, why_not_carried, errors):
    """The fields and the note of one entry; `why_not_carried(target)` says what is wrong with one carried target, or returns None."""
    fields, label = entry["fields"], f"{where}: the entry `{entry['key']}`"
    for name in CITATION_FIELDS:
        if not fields.get(name, "").strip():
            errors.append(f"{label} has no `{name}`")
    if fields.get("year", "").strip() and not re.fullmatch(r"\d{4}", fields["year"].strip()):
        errors.append(f"{label} has a `year` that is not four digits")
    note = fields.get("note", "").strip()
    if note and fields.get("author", "").strip() != OWNER and note != ADAPTED_NOTE:
        errors.append(f"{label} is third-party, so its note must be `{ADAPTED_NOTE}`")
    targets = [target.strip() for target in fields.get("carried", "").split(",") if target.strip()]
    for target in targets:
        problem = why_not_carried(target)
        if problem:
            errors.append(f"{label} carries `{target}`: {problem}")
    return set(targets)


def check_role_citations(root, rel, files, made, agent_names, cites, errors):
    """One role's references/citations.md: each entry complete, each carried target real, and every hand-written reference or asset carried."""
    path = f"{rel}/{CITATIONS_DEST}"
    if CITATIONS_DEST not in files:
        errors.append(f"{path}: missing; a role keeps one BibTeX entry for each item it adapts")
        return
    entries, _ = cites.get(path, ([], []))
    if not entries:
        errors.append(f"{path}: holds no entry in a ```bibtex block")

    def why_not_carried(target):
        if target.startswith(("references/", "assets/")):
            return None if target in files else "is not a file of this role"
        if target == "SKILL.md":
            return None
        if target.startswith("agent:"):
            return None if target[6:] in agent_names else "is not an agent of this role"
        if target.startswith("script:"):
            ok = re.fullmatch(r"scripts/harness/[\w-]+\.py", target[7:]) and (root / target[7:]).is_file()
            return None if ok else "is not a script of scripts/harness/"
        if target.startswith("hook:"):
            return None if target[5:] in HOOK_EVENTS else f"is not a hook event; the events are {', '.join(HOOK_EVENTS)}"
        return "must be SKILL.md, a file of references/ or assets/, agent:<name>, script:scripts/harness/<name>.py, or hook:<event>"

    carried = set()
    for entry in entries:
        carried |= check_entry(path, entry, why_not_carried, errors)
    for name in sorted(files):
        if name.startswith(("references/", "assets/")) and name not in made and name != CITATIONS_DEST and name not in carried:
            errors.append(f"{rel}/{name}: is carried by no entry in {CITATIONS_DEST}")


def check_shared_citations(root, table, cites, errors):
    """Each shared source carries its own `## Citations` block, and each entry carries the copy it is for."""
    for source, dests in sorted(shared_sources(table).items()):
        if not (root / source).is_file():
            continue
        if not re.search(r"^## Citations[ \t]*$", (root / source).read_text(encoding="utf-8", errors="replace"), re.M):
            errors.append(f"{source}: has no `## Citations` section")
            continue
        entries, _ = cites.get(source, ([], []))
        if not entries:
            errors.append(f"{source}: its Citations section holds no entry in a ```bibtex block")
        for entry in entries:
            check_entry(
                source, entry, lambda target, dests=dests: None if target in dests else f"is not a copy; its copies are {sorted(dests)}", errors
            )


def check_citation_files(cites, errors):
    """Malformed entries, a repository-root or folder url, and a key used twice."""
    where = {}
    for rel, (entries, problems) in cites.items():
        errors += [f"{rel}: {problem}" for problem in problems]
        for entry in entries:
            where.setdefault(entry["key"], []).append(rel)
            url = entry["fields"].get("url", "").strip()
            third_party = entry["fields"].get("author", "").strip() != OWNER
            if PLUGIN_FOLDER.search(url) or third_party and REPO_ROOT.match(url):
                errors.append(f"{rel}: the entry `{entry['key']}` has a url that stops at a plugin folder or a repository root; give the exact file")
            elif third_party and FOLDER_URL.search(url):
                errors.append(
                    f"{rel}: the entry `{entry['key']}` has a url that points at a folder (`/tree/`); give the exact file, such as `/blob/<ref>/<path>/SKILL.md`"
                )
    for key, paths in sorted(where.items()):
        if len(paths) > 1:
            errors.append(f"citation key `{key}` is used {len(paths)} times: {', '.join(paths)}")
