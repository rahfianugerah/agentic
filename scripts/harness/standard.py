"""Resolve the standard a project runs on, once per run, from file names and import lines only.

python scripts/harness/standard.py --slug request-slug [--project DIR] [--standard DIR] [--base SHA]
"""

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[2]

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+){1,5}")
PROJECT = re.compile(r"[A-Za-z0-9._-]{1,100}")
TASK = re.compile(r"T-\d{2,3}")
SHA = re.compile(r"[0-9a-f]{7,40}")
NAME = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*")
PROGRAM = re.compile(r"[A-Za-z0-9._-]+")
IMPORT_LINE = re.compile(r"\s*(?:[-*+]\s+)?@(\S+)")
FENCE = re.compile(r"\s*(`{3,}|~{3,})")

ATTRIBUTIONS = ("trailer", "none")
LANGUAGE_MAX = 40
IMPORT_LINE_MAX = 512
IMPORT_FILE_MAX = 256 * 1024
TOML_MAX = 64 * 1024
JSON_MAX = 256 * 1024
DIGEST_MAX = 1024 * 1024
MAX_DEPTH = 8
MAX_ENTRIES = 5000
GIT_TIMEOUT = 20

# The one definition of what a standard is made of, the engine names, and the aliases. The other scripts import these, and no file can override them.
STANDARD_SUFFIXES = (".rules.md", ".component.md", ".cloud.md", ".backend.md", ".frontend.md", ".automation.md", ".design.md")
TEMPLATE_MARK = ".template."
SKIP_DIRS = (".git", ".agents", ".claude", ".codex", "node_modules", "report", "graph", "pattern", "journal", "scripts")
FLOOR_NAMES = ("security.rules.md", "env.rules.md", "secret.rules.md", "data.rules.md")
# Every rule file in this engine folder is also part of the floor, and always comes from the engine.
FLOOR_DIR = "security/"
ENGINE_NAMES = ("report.rules.md", "report.template.md", "run-report.template.md", "harness/README.md")
ALIASES = {"auth.rules.md": ("sso.rules.md",)}
TARGETS = ".agents/targets.toml"
# The rule file whose lines decide each setting when standard.toml does not declare it.
GOVERNS = {"reply_language": ("agent.rules.md", "docs.rules.md"), "ai_attribution": ("commit.rules.md",)}

REPLACE_TRIES = 40


class StandardError(Exception):
    """A refusal whose message is safe to print: it never carries a value read from a file."""


def valid(pattern, value, what):
    """Return the value when it fully matches the pattern, else refuse naming only what it is."""
    if not isinstance(value, str) or not pattern.fullmatch(value) or value in (".", ".."):
        raise StandardError(f"{what} is not valid")
    return value


def language(value):
    """Return a reply language: letters, spaces, and hyphens, at most 40 characters."""
    ok = isinstance(value, str) and 0 < len(value) <= LANGUAGE_MAX and value == value.strip()
    if not ok or not all(char.isalpha() or char in " -" for char in value) or not any(char.isalpha() for char in value):
        raise StandardError("reply_language must be letters, spaces, and hyphens, at most 40 characters")
    return value


def attribution(value):
    """Return an attribution policy: trailer or none."""
    if value not in ATTRIBUTIONS:
        raise StandardError("ai_attribution must be trailer or none")
    return value


CHECKS = {"reply_language": language, "ai_attribution": attribution}


def is_link(path):
    """True for a symbolic link, a junction, or any other reparse point."""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def norm(path):
    """Normalise a path for comparison without touching the disk."""
    return os.path.normcase(os.path.normpath(str(path)))


def strictly_within(child, parent):
    """True when the child lies below the parent, by name alone."""
    return norm(child).startswith(norm(parent).rstrip(os.sep) + os.sep)


def link_free(path, stop):
    """True when no folder or file from just below `stop` down to the path is a link."""
    path = Path(os.path.normpath(path))
    return not any(is_link(part) for part in [path, *path.parents] if strictly_within(part, stop))


def read_file(path, cap):
    """Return the bytes of a regular file that is not a link, None when it is absent, and refuse one over the cap."""
    path = Path(path)
    if is_link(path) or not path.is_file():
        return None
    if path.stat().st_size > cap:
        raise StandardError(f"{path.name} is larger than {cap // 1024} KB")
    with path.open("rb") as file:
        return file.read(cap + 1)


def nearest_repo(start, home):
    """The nearest folder with a .git at or above `start`, never the home folder, one of its ancestors, or a drive root; None when there is none."""
    start = Path(os.path.abspath(start))
    for folder in [start, *start.parents]:
        if folder.parent == folder or norm(folder) == norm(home) or strictly_within(home, folder):
            return None
        if os.path.lexists(folder / ".git"):
            return folder
    return None


def find_project(start, home):
    """Return the project root and its name: the nearest repository folder below the home folder, else the folder itself."""
    root = nearest_repo(start, home) or Path(os.path.abspath(start))
    return root, valid(PROJECT, root.name, "the project folder name")


def is_standard_name(name):
    """True when a file name is the name of a standard file: a rule, a component, a template, and the like."""
    return name.endswith(STANDARD_SUFFIXES) or TEMPLATE_MARK in name


def find_program(name, path=None):
    """The absolute path of an executable found on PATH. The current folder is never searched, whatever the host's settings."""
    if not PROGRAM.fullmatch(name):
        raise StandardError("a program name is not valid")
    entries = (os.environ.get("PATH", "") if path is None else path).split(os.pathsep)
    pathext = [e.lower() for e in os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(";") if e] if os.name == "nt" else [""]
    extensions = [""] if os.name == "nt" and Path(name).suffix.lower() in pathext else pathext
    try:
        here = norm(os.getcwd())
    except OSError:
        here = None
    for entry in entries:
        entry = entry.strip('"')
        if not entry or not os.path.isabs(entry) or norm(entry) == here:
            continue
        for extension in extensions:
            candidate = Path(entry) / (name + extension)
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
    raise StandardError(f"{name} was not found on PATH")


def child_env(env=None):
    """The environment for a child process: on Windows, without the current folder in its own executable search."""
    child = dict(os.environ if env is None else env)
    if os.name == "nt":
        child["NoDefaultCurrentDirectoryInExePath"] = "1"
    return child


def git(*args, cwd=None, runner=subprocess.run, check=True):
    """Run git as an argument list, with fsmonitor and optional locks off, in `cwd`, and return its output as text.

    A timeout, a start failure, or with `check` a non-zero exit raises StandardError, so a failure is never read as an empty answer.
    Pass check=False where a non-zero exit is an answer: the output is then empty.
    """
    command = [find_program("git"), "-c", "core.fsmonitor=false", "--no-optional-locks", *args]
    try:
        done = runner(command, cwd=cwd, capture_output=True, timeout=GIT_TIMEOUT, env=child_env())
    except subprocess.TimeoutExpired:
        raise StandardError(f"git did not answer within {GIT_TIMEOUT} seconds") from None
    except OSError:
        raise StandardError("git could not be run") from None
    if done.returncode:
        if check:
            raise StandardError(f"git {args[0]} failed with exit code {done.returncode}")
        return ""
    # surrogateescape keeps every byte, so a blob read through here encodes back to the exact bytes that were hashed.
    return (done.stdout or b"").decode("utf-8", "surrogateescape")


def run_git(root, *args):
    """Run git in the repository at `root` and return its output as text."""
    return git(*args, cwd=root)


class DiskTree:
    """A folder on disk, read without following a link."""

    def __init__(self, root):
        self.root = Path(os.path.abspath(root))
        self.location = self.root.as_posix()

    def path(self, rel):
        """The absolute path of a file, as the resolved JSON records it."""
        return (self.root / rel).as_posix()

    def has(self, rel):
        """True when the file exists and is not a link."""
        return not is_link(self.root / rel) and (self.root / rel).is_file()

    def read(self, rel, cap):
        """The bytes of one file, or None."""
        return read_file(self.root / rel, cap)

    def holds_standard(self):
        """True when the folder holds standard.toml or rules/*.rules.md."""
        if self.has("standard.toml"):
            return True
        rules = self.root / "rules"
        if is_link(rules) or not rules.is_dir():
            return False
        with os.scandir(rules) as entries:
            return any(e.name.endswith(".rules.md") and e.is_file(follow_symlinks=False) and not is_link(e.path) for e in entries)

    def files(self, skip):
        """Every regular file, relative to the root, skipping links and named folders; refuse when too deep or too many."""
        found, seen, stack = [], 0, [(self.root, "", 0)]
        root_real = os.path.realpath(self.root)
        while stack:
            folder, prefix, depth = stack.pop()
            if depth > MAX_DEPTH:
                raise StandardError(f"the standard is nested deeper than {MAX_DEPTH} folders")
            try:
                with os.scandir(folder) as entries:
                    listing = list(entries)
            except OSError:
                raise StandardError(f"a folder of the standard could not be read: {prefix.rstrip('/') or self.root.name}") from None
            for entry in listing:
                seen += 1
                if seen > MAX_ENTRIES:
                    raise StandardError(f"the standard has more than {MAX_ENTRIES} entries")
                if entry.name in skip or is_link(entry.path):
                    continue
                if entry.is_dir(follow_symlinks=False):
                    stack.append((entry.path, f"{prefix}{entry.name}/", depth + 1))
                elif entry.is_file(follow_symlinks=False) and strictly_within(os.path.realpath(entry.path), root_real):
                    found.append(prefix + entry.name)
        return sorted(found)


class GitTree:
    """The files of one commit, read through git and never from the working folder."""

    def __init__(self, root, sha):
        self.root = Path(root)
        self.sha = valid(SHA, run_git(root, "rev-parse", "--verify", f"{sha}^{{commit}}").strip(), "the base commit")
        listing = run_git(root, "ls-tree", "-r", "-z", self.sha).split("\0")
        pairs = (record.partition("\t") for record in listing)
        self.rels = {rel for meta, _, rel in pairs if rel and meta.split(" ")[0] not in ("120000", "160000")}
        self.location = f"{self.root.as_posix()}@{self.sha}"

    def path(self, rel):
        """A commit and a path, which `git show` reads."""
        return f"{self.sha}:{rel}"

    def has(self, rel):
        """True when the commit holds the file."""
        return rel in self.rels

    def read(self, rel, cap):
        """The bytes of one file at the commit, or None."""
        if rel not in self.rels:
            return None
        if int(run_git(self.root, "cat-file", "-s", self.path(rel))) > cap:
            raise StandardError(f"{rel.rsplit('/', 1)[-1]} is larger than {cap // 1024} KB")
        return run_git(self.root, "cat-file", "blob", self.path(rel)).encode("utf-8", "surrogateescape")

    def holds_standard(self):
        """True when the commit holds standard.toml or rules/*.rules.md."""
        in_rules = (rel.startswith("rules/") and rel.count("/") == 1 and rel.endswith(".rules.md") for rel in self.rels)
        return "standard.toml" in self.rels or any(in_rules)

    def files(self, skip):
        """Every file of the commit outside the skipped folders; refuse when too deep or too many."""
        kept = sorted(rel for rel in self.rels if not skip.intersection(rel.split("/")))
        if len(kept) > MAX_ENTRIES:
            raise StandardError(f"the standard has more than {MAX_ENTRIES} entries")
        if any(rel.count("/") > MAX_DEPTH for rel in kept):
            raise StandardError(f"the standard is nested deeper than {MAX_DEPTH} folders")
        return kept


def index(tree):
    """Map each standard file name to its path in the tree, and list the files a better one shadows."""
    groups = {}
    for rel in tree.files(set(SKIP_DIRS)):
        name = rel.rsplit("/", 1)[-1]
        if is_standard_name(name):
            groups.setdefault(name, []).append(rel)
    chosen, shadowed = {}, []
    for name, rels in groups.items():
        rels.sort(key=lambda rel: ("rules" not in rel.split("/")[:-1], rel.count("/"), rel))
        chosen[name] = rels[0]
        shadowed += rels[1:]
    return chosen, sorted(shadowed)


def imports(tree, name, warnings):
    """Yield (line number, path) for each `@path` line outside a code fence, within the size caps."""
    try:
        data = tree.read(name, IMPORT_FILE_MAX)
    except StandardError:
        warnings.append(f"{name} is over {IMPORT_FILE_MAX // 1024} KB, so its imports were not read")
        return
    fence = None
    for number, line in enumerate((data or b"").decode("utf-8", "replace").splitlines(), 1):
        marker = FENCE.match(line)
        if marker:
            fence = None if fence and marker.group(1)[0] == fence else (fence or marker.group(1)[0])
        elif fence is None and len(line) <= IMPORT_LINE_MAX and (found := IMPORT_LINE.match(line)):
            yield number, found.group(1).rstrip(".,;")


def import_root(token, base_dir, home):
    """Walk up from an import to the first folder with a standard, never at or above the home folder and never through a link."""
    target = Path(os.path.expanduser(token) if token.startswith("~/") else token)
    target = Path(os.path.normpath(target if target.is_absolute() else Path(base_dir) / target))
    if not strictly_within(target, home) or not link_free(target, home) or not target.exists():
        return None
    for folder in [target if target.is_dir() else target.parent, *target.parents]:
        if not strictly_within(folder, home):
            return None
        if DiskTree(folder).holds_standard():
            return folder
    return None


def choose_root(ptree, root, standard, home, warnings):
    """Return (tree, source, via) by the first rule that applies, or None when the project names no standard."""
    if standard:
        if is_link(standard) or not Path(standard).is_dir():
            raise StandardError("--standard is not a folder")
        return DiskTree(standard), "flag", None
    if ptree.holds_standard():
        return ptree, "self", None
    for name in ("CLAUDE.md", "AGENTS.md"):
        for number, token in imports(ptree, name, warnings):
            folder = import_root(token, root, home)
            if folder:
                return DiskTree(folder), "import", f"{name}:{number} @{token[:200]}"
    return None


def digest(tree, rel):
    """The sha256 of a file's bytes. The bytes are hashed and never decoded or shown."""
    return hashlib.sha256(tree.read(rel, DIGEST_MAX)).hexdigest()


def declared(tree):
    """Read reply_language and ai_attribution from the tree's standard.toml; any other key is an error."""
    data = tree.read("standard.toml", TOML_MAX)
    if data is None:
        return {}, None
    try:
        table = tomllib.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError):
        raise StandardError("standard.toml is not valid TOML") from None
    if set(table) - set(GOVERNS):
        raise StandardError("standard.toml has a key other than reply_language and ai_attribution")
    return {field: CHECKS[field](value) for field, value in table.items()}, hashlib.sha256(data).hexdigest()


def kept(earlier, check, governs, sha):
    """True when a value recorded earlier still binds: read from the same file, whose hash has not changed."""
    try:
        return earlier["source"] == "read" and earlier["governs"] == governs and earlier["sha256"] == sha and check(earlier["value"]) == earlier["value"]
    except (KeyError, TypeError, StandardError):
        return False


def decide(field, tree, table, toml_hash, governs, flag, earlier):
    """One setting: from standard.toml, else from the flag, else the value recorded earlier, else null."""
    check = CHECKS[field]
    if field in table:
        if flag is not None and check(flag) != table[field]:
            raise StandardError(f"--{field.replace('_', '-')} conflicts with standard.toml")
        return {"value": table[field], "source": "toml", "governs": tree.path("standard.toml"), "sha256": toml_hash}
    path = tree.path(governs) if governs else None
    if flag is not None and not governs:
        raise StandardError(f"no rule file governs {field}, so the value cannot be recorded")
    sha = digest(tree, governs) if governs and (flag is not None or earlier) else None
    if flag is not None:
        return {"value": check(flag), "source": "read", "governs": path, "sha256": sha}
    if sha and kept(earlier, check, path, sha):
        return {"value": earlier["value"], "source": "read", "governs": path, "sha256": sha}
    return {"value": None, "source": None, "governs": path, "sha256": None}


def alias_map(rels, engine_names, aliases):
    """Map each name agentic has and this standard lacks to the equivalent name this standard has."""
    found = {}
    for name, others in aliases.items():
        group = [name, *others]
        for member in group:
            present = next((m for m in group if m in rels), None)
            if member not in rels and member in engine_names and present:
                found[member] = present
    return found


def load_earlier(folder, slug):
    """The resolved JSON a run wrote earlier, or an empty dict."""
    try:
        data = read_file(folder / f"run-{slug}-standard.json", JSON_MAX)
        earlier = json.loads(data) if data else {}
    except (StandardError, ValueError):
        return {}
    return earlier if isinstance(earlier, dict) else {}


def report_folder(project, report_root):
    """The project's report folder, created when needed, refusing a link anywhere on the way."""
    folder = Path(report_root) / project
    if is_link(report_root) or is_link(folder):
        raise StandardError("the report folder is a link")
    folder.mkdir(parents=True, exist_ok=True)
    if is_link(folder) or not strictly_within(os.path.realpath(folder), os.path.realpath(report_root)):
        raise StandardError("the report folder is outside the report root")
    return folder


def write_atomic(path, text):
    """Write a file through a temporary file in the same folder and one rename."""
    path = Path(path)
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=".part-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as file:
            file.write(text)
        for attempt in range(REPLACE_TRIES):
            try:
                os.replace(temporary, path)
                break
            except PermissionError:  # Windows refuses the rename while a reader still has the target open
                if os.name != "nt" or attempt == REPLACE_TRIES - 1:
                    raise
                time.sleep(0.05)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def standard_change(name):
    """True for a file whose change alters how a standard resolves: a standard file, an import file, the engine's configuration, or its code."""
    code = name.startswith("scripts/harness/") and name.endswith(".py") and not name.startswith("scripts/harness/tests/")
    return is_standard_name(name) or name in ("standard.toml", "CLAUDE.md", "AGENTS.md", TARGETS) or code


def standard_changes(root, sha):
    """Every standard file, standard.toml, import file, and engine file that differs from the base commit, floor files first, none left out."""
    out = run_git(root, "diff", "--name-only", "--no-renames", "-z", sha, "--") + run_git(root, "ls-files", "-o", "--exclude-standard", "-z")
    names = {n for n in out.split("\0") if n and standard_change(n)}
    in_floor = lambda n: n.rsplit("/", 1)[-1] in FLOOR_NAMES or (n.startswith(FLOOR_DIR) and n.endswith(".rules.md"))
    return sorted(names, key=lambda n: (not in_floor(n), n))


def security_floor(engine_tree):
    """Map each rule file of the engine's security folder to its path; refuse a name any other engine file also has, a floor name included."""
    listing = engine_tree.files(set(SKIP_DIRS))
    found = {}
    for rel in listing:
        name = rel.rsplit("/", 1)[-1]
        if rel.startswith(FLOOR_DIR) and name.endswith(".rules.md"):
            clash = next((other for other in listing if other != rel and other.rsplit("/", 1)[-1] == name), None)
            if clash:
                raise StandardError(f"{rel} and {clash} share the name {name}; a security rule name must be unique in the engine")
            found[name] = engine_tree.path(rel)
    return found


def resolve(slug, project_dir, flags=None, standard=None, base=None, home=None, engine=ENGINE, report_root=None):
    """Resolve the standard once and return the JSON object and the report folder it belongs in."""
    valid(SLUG, slug, "the slug")
    base = valid(SHA, base, "--base") if base else None
    flags, home = flags or {}, Path(home or Path.home())
    warnings = []
    root, project = find_project(project_dir, home)
    ptree = GitTree(root, base) if base else DiskTree(root)
    review_of_engine = norm(root) == norm(engine)
    tree, source, via = choose_root(ptree, root, standard, home, warnings) or (DiskTree(engine), "agentic", None)
    rels, shadowed = index(tree)
    engine_tree = ptree if review_of_engine else DiskTree(engine)
    engine_rels = rels if engine_tree is tree else index(engine_tree)[0]
    folder = report_folder(project, report_root or Path(engine) / "report")
    earlier = load_earlier(folder, slug)
    same_root = earlier.get("standard_root") == tree.location
    table, toml_hash = declared(tree)
    governs = {field: next((rels[n] for n in names if n in rels), None) for field, names in GOVERNS.items()}
    chosen = {f: decide(f, tree, table, toml_hash, governs[f], flags.get(f), earlier.get(f) if same_root else None) for f in GOVERNS}
    aliases = alias_map(rels, set(engine_rels), ALIASES)
    where = {entry: engine_rels.get(entry) if "/" not in entry else entry for entry in ENGINE_NAMES}
    engine_files = {entry: engine_tree.path(rel) for entry, rel in where.items() if rel and engine_tree.has(rel)}
    warnings += [f"engine file not found: {entry}" for entry in ENGINE_NAMES if entry not in engine_files]
    floor = {}
    for name in FLOOR_NAMES:
        if not engine_tree.has(f"rules/{name}"):
            raise StandardError(f"floor file not found in the engine: {name}")
        floor[name] = engine_tree.path(f"rules/{name}")
    floor.update(security_floor(engine_tree))
    result = {
        "slug": slug,
        "project": project,
        "project_root": root.as_posix(),
        "standard_root": tree.location,
        "source": source,
        "via": via,
        **chosen,
        "memory_index": tree.path("memory/README.md") if tree.has("memory/README.md") else None,
        "files": {**{name: tree.path(rel) for name, rel in rels.items()}, **{name: tree.path(rels[other]) for name, other in aliases.items()}},
        "floor": floor,
        "aliases": aliases,
        "missing": sorted(set(engine_rels) - set(rels) - set(aliases) - set(floor) - {rel.rsplit("/", 1)[-1] for rel in ENGINE_NAMES}),
        "shadowed": [tree.path(rel) for rel in shadowed],
        "engine": engine_files,
        "warnings": warnings,
    }
    if base:
        result["base_commit"] = ptree.sha
        result["standard_changed"] = standard_changes(root, ptree.sha)
    return result, folder


def main():
    """Resolve the standard for one run and print the path of the JSON it wrote."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--slug", required=True, help="the request slug, 2 to 6 lowercase words joined by hyphens")
    parser.add_argument("--project", default=".", help="the project folder; the working folder by default")
    parser.add_argument("--standard", help="a folder to use as the standard, over every other rule")
    parser.add_argument("--base", help="resolve the project's own files at this commit, as a review must")
    parser.add_argument("--reply-language", help="the language read from the governing rule, when standard.toml has none")
    parser.add_argument("--ai-attribution", choices=ATTRIBUTIONS, help="the policy read from the governing rule, when standard.toml has none")
    args = parser.parse_args()
    try:
        flags = {"reply_language": args.reply_language, "ai_attribution": args.ai_attribution}
        flags = {field: CHECKS[field](value) for field, value in flags.items() if value is not None}
        result, folder = resolve(args.slug, args.project, flags, args.standard, args.base)
        target = folder / f"run-{args.slug}-standard.json"
        write_atomic(target, json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    except StandardError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(target.as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
