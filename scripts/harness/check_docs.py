"""Check Markdown documents against the mechanical rules of rules/docs.rules.md."""

import argparse
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath

from standard import ENGINE_NAMES, StandardError, git

ROOT = Path(__file__).resolve().parents[2]
LOCAL = {"memory", "graph", "pattern", "report"}
ENGINE_DIR = ".agents"
GENERATED_DIRS = {".claude", ".codex"}
PROMPT_FILES = {"AGENTS.md", "CLAUDE.md"}
PROMPT_CHECKS = ["banned-char", "wikilink", "linked", "up-link", "code-link"]
REPORT_CHECKS = ["up-link", "linked", "related", "code-link"]
REPORT_UP_LINE = "> Up: [[report.rules.md]]"
ENGINE_FILES = {"README.md", "AGENTS.md", "THIRD_PARTY_NOTICES.md"}
# A prompt file may link the engine's scripts and configuration: they always come from ~/agentic.
ENGINE_PREFIXES = (".agents/", "harness/", "scripts/harness/")
CALLOUT_LIMIT = 3
BLOCK_WORDS = 60
DOCUMENT_WORDS = 2000
# These two grow with the requirements, so only their blocks have a limit.
NO_TOTAL = {"SRS.md", "PLAN.md"}
CALLOUT_EXEMPT = {"rules/callout.rules.md"}
TAGS = {
    "kind": {"rule", "component", "runbook", "template", "pattern", "journal"},
    "layer": {"frontend", "backend", "database", "infra", "docs"},
    "topic": {"security", "accessibility", "data", "ux", "state", "workflow", "deploy", "memory", "performance"},
    "project": None,
}
WORKFLOW_KINDS = {"rule", "component", "runbook", "template"}
COUNT_BADGES = {
    "Rules": ("rules/*.md",),
    "Security": ("security/*.rules.md",),
    "Components": ("component/**/*.md",),
    "Templates": ("template/*.template.*", "cloud/**/*.template.*"),
    "Agents": (".agents/agents/*.md",),
    "Skills": (".agents/skills/*/SKILL.md",),
}

ARROWS = ((0x2190, 0x21FF), (0x27F0, 0x27FF), (0x2900, 0x297F), (0x2B00, 0x2BFF))
PICTOGRAPHS = ((0x2300, 0x23FF), (0x25A0, 0x25FF), (0x2600, 0x27BF), (0x1F000, 0x1FAFF), (0xFE0F, 0xFE0F))
SMART_QUOTES = {0x2018, 0x2019, 0x201C, 0x201D}

FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"(`+).+?\1")
LIST_ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s")
BLOCK_START = re.compile(r"^\s*(#|>|\||<|!\[|\[[^\]]+\]:|([-*_])\s*\2\s*\2)")
RULE_LINE = re.compile(r"^ {0,3}([-*_])(\s*\1){2,}\s*$")
CALLOUT = re.compile(r"^\s*(>\s*)+\[![A-Za-z-]+\]")
STYLED = re.compile(r'<\w+\s+style="color[^"]*"')
STATUS = re.compile(r'<code style="color: (green|yellow|red)">')
WIKILINK = re.compile(r"\[\[([^\]|#]*)[^\]]*\]\]")
HTML_TAG = re.compile(r"<!--.*?-->|</?[a-zA-Z][^>]*>")
CELL_EDGE = re.compile(r"(?<!\\)\|")
CODE_SPAN = re.compile(r"(`+)(.+?)\1")
TOKEN_SPLIT = re.compile(r"""[\s'"=,;()<>|&]+""")
LINE_REF = re.compile(r"(?::\d+(?:[-,]\d+)*)+$")
HOME_PREFIXES = ("~/agentic/", "$HOME/agentic/", "${HOME}/agentic/")
TOC_LINK = re.compile(r"\]\(#([^)]+)\)")
COUNT_BADGE = re.compile(r"img\.shields\.io/badge/([^-)]+)-(\d+)-")


def is_report(rel):
    """True for a saved report: report-*.md anywhere below a report folder of the vault."""
    parts = PurePosixPath(rel).parts
    return len(parts) > 1 and parts[0] == "report" and parts[-1].startswith("report-") and parts[-1].endswith(".md")


def parse(rel, text):
    lines = text.splitlines()
    code, opens, fence = [], {}, None
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if fence is None and m:
            fence, opens[i] = m.group(1), m.group(2).strip()
            code.append(True)
        elif fence is not None:
            code.append(True)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
        else:
            code.append(False)
    fm_end = 0
    if lines and lines[0] == "---":
        fm_end = next((i + 1 for i in range(1, len(lines)) if lines[i] == "---"), 0)
    return {"path": rel, "lines": lines, "code": code, "opens": opens, "fm_end": fm_end, "report": is_report(rel)}


def prose(doc):
    """Yield (line number, line) for every line outside the frontmatter and fenced code."""
    for i, line in enumerate(doc["lines"]):
        if i >= doc["fm_end"] and not doc["code"][i]:
            yield i + 1, line


def tags(doc):
    lines = doc["lines"][: doc["fm_end"]]
    for i, line in enumerate(lines):
        if line.startswith("tags:"):
            inline = line[5:].strip()
            if inline:
                return [(i + 1, t.strip(" '\"")) for t in inline.strip("[]").split(",") if t.strip()]
            found = []
            for j in range(i + 1, len(lines)):
                m = re.match(r"^\s+-\s*(\S+)", lines[j])
                if not m:
                    break
                found.append((j + 1, m.group(1).strip("'\"")))
            return found
    return []


def banned_name(text, i):
    c = ord(text[i])
    if c == 0x2014:
        return "em dash"
    if c == 0x2013 and not (text[i - 1 : i].isdigit() and text[i + 1 : i + 2].isdigit()):
        return "en dash used as punctuation"
    if c in SMART_QUOTES:
        return "smart quote"
    if any(lo <= c <= hi for lo, hi in ARROWS):
        return "unicode arrow"
    if any(lo <= c <= hi for lo, hi in PICTOGRAPHS):
        return "emoji or pictograph"
    return None


def check_banned_chars(doc, vault):
    for n, line in enumerate(doc["lines"], 1):
        found = {}
        for i, ch in enumerate(line):
            if ord(ch) > 0x2000 and ch not in found and (name := banned_name(line, i)):
                found[ch] = name
        for ch, name in found.items():
            yield n, f"U+{ord(ch):04X} ({name})"


def check_trailing_whitespace(doc, vault):
    for n, line in enumerate(doc["lines"], 1):
        if line != line.rstrip():
            yield n, "trailing whitespace"


FILLER = re.compile(r"\b(basically|simply|in order to|it should be noted that)\b", re.I)
QUOTED = re.compile(r'"[^"]*"|`[^`]*`')


def check_filler(doc, vault):
    for n, line in prose(doc):
        match = FILLER.search(QUOTED.sub("", line))
        if match:
            yield n, f"filler: delete `{match.group(0)}`"


def line_kind(line):
    if not line.strip():
        return "blank"
    if BLOCK_START.match(line):
        return "block"
    if LIST_ITEM.match(line):
        return "list"
    return "continuation" if line[0] in " \t" else "prose"


def check_hard_wrap(doc, vault):
    rows = list(prose(doc))
    for (n, line), (m, after) in zip(rows, rows[1:]):
        if m == n + 1 and line_kind(line) in ("prose", "list") and line_kind(after) in ("prose", "continuation"):
            yield n, "paragraph or list item continues on the next line; write it as one line"


def words(text):
    """Count the words, leaving out list markers, HTML tags, and bare punctuation."""
    return sum(any(ch.isalnum() for ch in token) for token in HTML_TAG.sub(" ", LIST_ITEM.sub("", text)).split())


def check_length(doc, vault):
    """Hold a project document to its word limits; a vault document, which has tags, is judged by a reviewer."""
    if tags(doc):
        return
    total = 0
    for n, line in prose(doc):
        row = line.lstrip(" \t>").startswith("|")
        count = max(map(words, CELL_EDGE.split(line))) if row else words(line)
        total += 0 if row else count
        if count > BLOCK_WORDS:
            yield n, f"{count} words in one {'table cell' if row else 'block'}; the limit is {BLOCK_WORDS}, so cut what the reader would not miss"
    if total > DOCUMENT_WORDS and PurePosixPath(doc["path"]).name not in NO_TOTAL:
        yield 1, f"{total} words outside code and tables; the limit is {DOCUMENT_WORDS}, so cut, or move detail to the document that owns it"


def check_blank_lines(doc, vault):
    rows = list(prose(doc))
    for (n, line), (m, after) in zip(rows, rows[1:]):
        if m == n + 1 and not line.strip() and not after.strip():
            yield m, "more than one blank line between blocks"


def check_fence_language(doc, vault):
    for i, info in doc["opens"].items():
        if not info:
            yield i + 1, "fenced code block without a language tag"


def check_horizontal_rule(doc, vault):
    for n, line in prose(doc):
        if RULE_LINE.match(line):
            yield n, "horizontal rule in the body"


def check_callout_limit(doc, vault):
    if doc["path"] in CALLOUT_EXEMPT:
        return
    starts = [n for n, line in prose(doc) if CALLOUT.match(line)]
    for count, n in enumerate(starts[CALLOUT_LIMIT:], CALLOUT_LIMIT + 1):
        yield n, f"callout {count} of {len(starts)}; the limit is {CALLOUT_LIMIT} per document"


def check_status_indicator(doc, vault):
    for n, line in prose(doc):
        line = INLINE_CODE.sub("", line)
        for m in STYLED.finditer(line):
            if not STATUS.match(line, m.start()):
                yield n, 'status indicator is not <code style="color: green|yellow|red">'


def check_tags(doc, vault):
    found = tags(doc)
    if not found:
        return
    axes = [t.split("/", 1)[0] for _, t in found]
    for n, tag in found:
        axis, _, value = tag.partition("/")
        if axis not in TAGS or not value or (TAGS[axis] is not None and value not in TAGS[axis]):
            yield n, f"tag {tag} is not in the closed lists"
    first = found[0][0]
    if axes.count("kind") != 1:
        yield first, f"{axes.count('kind')} kind/ tags; exactly one is required"
    if axes.count("topic") > 2:
        yield first, f"{axes.count('topic')} topic/ tags; at most two"
    if "project" in axes and "kind/journal" not in [t for _, t in found]:
        yield first, "project/ tag on a document that is not a journal"


def check_breadcrumb(doc, vault):
    if not tags(doc):
        return
    first = next(((n, line) for n, line in prose(doc) if line.strip()), (doc["fm_end"], ""))
    if not first[1].startswith("> Up: [["):
        yield first[0], "breadcrumb > Up: [[...]] is not directly under the frontmatter"


def check_workflow(doc, vault):
    kinds = {t.split("/", 1)[1] for _, t in tags(doc) if t.startswith("kind/")}
    if not kinds & WORKFLOW_KINDS:
        return
    in_section = False
    for i, line in enumerate(doc["lines"]):
        if doc["code"][i] and i not in doc["opens"]:
            continue
        if line.startswith("## "):
            in_section = line.strip() == "## Workflow"
        elif in_section and doc["opens"].get(i) == "mermaid":
            return
    yield doc["fm_end"] or 1, "no ## Workflow section with a mermaid diagram"


def beside(rel, target):
    """A path written relative to the document `rel`, as a path from the vault root."""
    return os.path.normpath(os.path.join(os.path.dirname(rel), target)).replace("\\", "/")


def matches(target, rel, vault):
    """Return the files [[target]] means: the document's own folder first, then the shortest path."""
    if not target or target.endswith(".memory.md"):
        return [target]
    if "/" in target and PurePosixPath(target).parts[0] in LOCAL:
        return [target]
    if (near := beside(rel, target)) in vault["paths"]:
        return [near]
    if "/" not in target:
        found = vault["by_name"].get(target, [])
    elif target in vault["paths"]:
        return [target]
    else:
        found = [p for p in vault["paths"] if p.endswith("/" + target)]
    shortest = min(map(len, found), default=0)
    return [p for p in found if len(p) == shortest]


def links(doc):
    """Yield (line number, target) for every [[wikilink]] outside code."""
    for n, line in prose(doc):
        for m in WIKILINK.finditer(INLINE_CODE.sub("", line)):
            yield n, m.group(1).strip().rstrip("\\")


def check_wikilinks(doc, vault):
    for n, target in links(doc):
        found = matches(target, doc["path"], vault)
        if len(found) == 1:
            continue
        if found:
            yield n, f"[[{target}]] matches {len(found)} files; use a path-form link"
        elif matches(target + ".md", doc["path"], vault):
            yield n, f"[[{target}]] lacks its .md extension"
        else:
            yield n, f"[[{target}]] names no file in the vault"


def is_engine(path, vault):
    return path.startswith(ENGINE_PREFIXES) or path in ENGINE_FILES or path in vault["engine"] or PurePosixPath(path).name in vault["engine"]


def check_engine_links(doc, vault):
    for n, target in links(doc):
        found = matches(target, doc["path"], vault)
        if target and len(found) == 1 and not is_engine(found[0], vault):
            yield (
                n,
                f"[[{target}]] is not an engine file; agent and role files link only .agents/, harness/, scripts/harness/, README.md, AGENTS.md, THIRD_PARTY_NOTICES.md, and the engine names",
            )


def check_linked(doc, vault):
    if not next(links(doc), None):
        yield 1, "no [[wikilink]]; every document links to at least one other"


def check_up_link(doc, vault):
    start = doc["fm_end"]
    if doc["report"]:
        if doc["lines"][start : start + 1] != [REPORT_UP_LINE]:
            yield start + 1, f"first line after the frontmatter is not exactly {REPORT_UP_LINE}"
        return
    first = next(((n, line) for n, line in enumerate(doc["lines"][start:], start + 1) if line.strip()), (start or 1, ""))
    if not first[1].startswith("> Up: [["):
        yield first[0], "first body line is not the breadcrumb > Up: [[...]]"


def check_related(doc, vault):
    section = found = False
    for n, line in prose(doc):
        if line.startswith("#"):
            section = line.strip() == "## Related"
            found = found or section
        elif section and WIKILINK.search(INLINE_CODE.sub("", line)):
            return
    yield 1, "## Related has no [[wikilink]]" if found else "no ## Related section"


def code_tokens(doc):
    """Yield (line number, token) for every word inside an inline code span or a fenced block."""
    for i, line in enumerate(doc["lines"]):
        if i < doc["fm_end"] or i in doc["opens"]:
            continue
        spans = [line] if doc["code"][i] else [m.group(2) for m in CODE_SPAN.finditer(line)]
        for span in spans:
            for token in TOKEN_SPLIT.split(span):
                yield i + 1, token


def named_file(token, rel, vault):
    """The vault file a code token names, or None: an exact path, once the home prefix, a line number, and a leading ./ are dropped."""
    token = LINE_REF.sub("", token.rstrip(".,:;!?"))
    for prefix in HOME_PREFIXES:
        token = token.removeprefix(prefix)
    token = token.removeprefix("./")
    if not token:
        return None
    return next((p for p in (token, beside(rel, token)) if p in vault["paths"]), None)


def linked_files(doc, vault):
    """The vault files the document links with a wikilink outside code."""
    found = (matches(target, doc["path"], vault) for _, target in links(doc))
    return {hit[0] for hit in found if len(hit) == 1}


def counts_as_named(path, doc, vault):
    """True when a file named in code must be linked.

    The file must be tracked by git, or would be, or sit in the saved report's own folder (report/ is local by design). An agent or role prompt
    under .agents/ is universal, so a non-engine file it names means the reading project's own file, and only an engine file needs a link.
    """
    if PurePosixPath(doc["path"]).parts[0] == ENGINE_DIR and not is_engine(path, vault):
        return False
    if vault["tracked"] is None or path in vault["tracked"]:
        return True
    return doc["report"] and os.path.dirname(path) == os.path.dirname(doc["path"])


def unlinked_code_files(doc, vault):
    """Yield (line number, path) for each vault file the document names in code, once, with no wikilink to it."""
    linked, reported = linked_files(doc, vault), set()
    for n, token in code_tokens(doc):
        path = named_file(token, doc["path"], vault)
        if path and PurePosixPath(path).suffix not in ("", ".md") and path not in linked and path not in reported and counts_as_named(path, doc, vault):
            reported.add(path)
            yield n, path


def check_code_links(doc, vault):
    for n, path in unlinked_code_files(doc, vault):
        yield n, f"names {path} in code with no [[{path}]] wikilink; link it so the graph shows what the document is about"
    linked = linked_files(doc, vault)
    if doc["report"]:
        folder, base = os.path.dirname(doc["path"]), PurePosixPath(doc["path"]).stem + "-"
        for path in sorted(vault["paths"]):
            name = PurePosixPath(path).name
            if os.path.dirname(path) == folder and name.startswith(base) and not name.endswith(".md") and path not in linked:
                yield 1, f"sibling file {name} is not linked; add [[{name}]] to ## Related"


def heading_slug(text):
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def check_toc(doc, vault):
    if tags(doc):
        return
    rows = list(prose(doc))
    headings = [(n, line[3:].strip()) for n, line in rows if line.startswith("## ")]
    toc = next((n for n, h in headings if h == "Table of Contents"), None)
    if toc is None:
        return
    end = next((n for n, _ in headings if n > toc), len(doc["lines"]) + 1)
    anchors = {a for n, line in rows if toc < n < end for a in TOC_LINK.findall(line)}
    slugs = {heading_slug(h) for n, h in headings if n != toc}
    for n, h in headings:
        if n != toc and heading_slug(h) not in anchors:
            yield n, f"heading '{h}' is missing from the Table of Contents"
    for a in sorted(anchors - slugs):
        yield toc, f"Table of Contents entry #{a} names no ## heading"


def check_badge_counts(doc, vault):
    if doc["path"] != "README.md":
        return
    for n, line in enumerate(doc["lines"], 1):
        for label, value in COUNT_BADGE.findall(line):
            label = label.replace("_", " ")
            if label in vault["counts"] and int(value) != vault["counts"][label]:
                globs = " + ".join(COUNT_BADGES[label])
                yield n, f"{label} badge says {value}, {globs} holds {vault['counts'][label]}"


CHECKS = {
    "banned-char": check_banned_chars,
    "trailing-whitespace": check_trailing_whitespace,
    "filler": check_filler,
    "hard-wrap": check_hard_wrap,
    "length": check_length,
    "blank-lines": check_blank_lines,
    "fence-language": check_fence_language,
    "horizontal-rule": check_horizontal_rule,
    "callout-limit": check_callout_limit,
    "status-indicator": check_status_indicator,
    "tags": check_tags,
    "breadcrumb": check_breadcrumb,
    "workflow": check_workflow,
    "wikilink": check_wikilinks,
    "toc": check_toc,
    "badge-count": check_badge_counts,
    "linked": check_linked,
    "up-link": check_up_link,
    "engine-link": check_engine_links,
    "related": check_related,
    "code-link": check_code_links,
}
PROMPT_ONLY = {"up-link", "engine-link"}
REPORT_ONLY = {"related"}


def checks_for(rel):
    first = PurePosixPath(rel).parts[0]
    if is_report(rel):
        return REPORT_CHECKS
    if first in LOCAL:
        return []
    if first in GENERATED_DIRS:
        return ["banned-char"]
    if first == ENGINE_DIR:
        return PROMPT_CHECKS + ["engine-link"]
    if rel in PROMPT_FILES:
        return PROMPT_CHECKS
    return [name for name in CHECKS if name not in PROMPT_ONLY | REPORT_ONLY]


def make_vault(paths, counts, generated=(), engine=ENGINE_NAMES, tracked=None):
    """The vault index. `tracked` is the set of files git tracks or would track; None counts every path."""
    by_name = {}
    for p in sorted(paths):
        by_name.setdefault(PurePosixPath(p).name, []).append(p)
    return {
        "paths": set(paths),
        "by_name": by_name,
        "counts": counts,
        "generated": set(generated),
        "engine": set(engine),
        "tracked": None if tracked is None else set(tracked),
    }


def read_generated():
    try:
        data = json.loads((ROOT / "harness" / "generated.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [p for p in data if isinstance(p, str)] if isinstance(data, list) else []


def build_vault():
    paths = []
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if (d == ENGINE_DIR or not d.startswith(".")) and d not in ("__pycache__", "node_modules")]
        paths += [(Path(folder) / name).relative_to(ROOT).as_posix() for name in files]
    counts = {label: len({p for g in globs for p in ROOT.glob(g) if p.is_file() and p.name != "README.md"}) for label, globs in COUNT_BADGES.items()}
    return make_vault(paths, counts, read_generated(), ENGINE_NAMES, git_files("ls-files", "--cached", "--others", "--exclude-standard"))


def git_files(*args):
    return [p for p in git(*args, "-z", cwd=ROOT).split("\0") if p]


def vault_name(path):
    """A resolved path as findings print it: from the vault root, or absolute when it lies outside the vault."""
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()


def target_files(args):
    if args.all:
        return git_files("ls-files", "--cached", "--others", "--exclude-standard")
    if args.changed:
        return git_files("ls-files", "--modified", "--others", "--exclude-standard") + git_files("diff", "--cached", "--name-only", "--diff-filter=ACM")
    return [vault_name(Path(p).resolve()) for p in args.paths]


def check_file(rel, text, vault, report=False):
    if rel in vault["generated"]:
        return
    doc = parse(rel, text)
    doc["report"] = doc["report"] or report
    for name in REPORT_CHECKS if doc["report"] else checks_for(rel):
        for n, message in CHECKS[name](doc, vault):
            yield f"{rel}:{n}: {name}: {message}"


def report_vault(path, vault=None):
    """The report's name in the vault, and the vault it is checked against; outside the vault, its own folder is what its siblings and links resolve against."""
    path = Path(path).resolve()
    vault = vault or build_vault()
    if not path.is_relative_to(ROOT):
        names = [p.as_posix() for p in path.parent.iterdir() if p.is_file()]
        vault = make_vault([*vault["paths"], *names], vault["counts"], vault["generated"], vault["engine"], vault["tracked"])
    return vault_name(path), vault


def check_report(path, vault=None):
    """Check one saved report: its breadcrumb, its links, its ## Related section, and the code and evidence files it names.

    Returns the findings as `path:line: check: message` lines; an empty list means the report passes. The path may lie outside the vault.
    """
    path = Path(path).resolve()
    if not path.is_file():
        return [f"{vault_name(path)}:1: report: not a file"]
    rel, vault = report_vault(path, vault)
    return list(check_file(rel, path.read_text(encoding="utf-8-sig", errors="replace"), vault, report=True))


def unlinked_files(path, text, vault=None):
    """The vault files a report's text names in code with no wikilink, sorted: what a writer must link for the report to pass `code-link`."""
    rel, vault = report_vault(path, vault)
    doc = parse(rel, text)
    doc["report"] = True
    return sorted({found for _, found in unlinked_code_files(doc, vault)})


def report_files(folder):
    """Every report-*.md below a folder, in a stable order."""
    return sorted(p for p in Path(folder).rglob("report-*.md") if p.is_file())


SELF_TEST = {
    "banned-char": (
        "rules/x.md",
        "A {} B {} done {} ok {} {}q{}\n".format(*map(chr, (0x2192, 0x2014, 0x2013, 0x1F680, 0x201C, 0x201D))),
        'A > B - done, pages 10{}20, "q".\n'.format(chr(0x2013)),
    ),
    "trailing-whitespace": ("rules/x.md", "text  \n", "text\n"),
    "filler": ("rules/x.md", "Run it in order to check.\n", 'Delete "simply" and `basically`.\n\n```text\nsimply\n```\n'),
    "hard-wrap": (
        "rules/x.md",
        "One sentence that\ncontinues here.\n\n- an item that\n  wraps\n",
        "# T\n\nOne line.\n\n- item\n- item\n  - nested\n\n| a |\n| - |\n\n```text\nwrapped\nlines\n```\n",
    ),
    "length": ("README.md", f"# T\n\n{'word ' * 61}\n", f"# T\n\n{'word ' * 60}\n\n```text\n{'word ' * 61}\n```\n"),
    "blank-lines": ("rules/x.md", "a\n\n\nb\n", "a\n\nb\n\n```text\n\n\n```\n"),
    "fence-language": ("rules/x.md", "```\nls\n```\n", "```bash\nls\n```\n\n````markdown\n```\nx\n```\n````\n"),
    "horizontal-rule": (
        "rules/x.md",
        "---\ntags:\n  - kind/rule\n---\n\ntext\n\n---\n",
        "---\ntags:\n  - kind/rule\n---\n\ntext\n\n```text\n---\n```\n",
    ),
    "callout-limit": (
        "rules/x.md",
        "> [!info]\n> a\n\n> [!note]\n> b\n\n> [!tip]\n> c\n\n> [!warning]\n> d\n",
        "> [!info]\n> a\n\n> [!note]\n> b\n\n> [!tip]\n> c\n\n```markdown\n> [!warning]\n```\n",
    ),
    "status-indicator": (
        "rules/x.md",
        '<code style="color:red">Not Used</code>\n<span style="color: red">X</span>\n',
        '<code style="color: red">Not Used</code> not `<span style="color: red">`\n',
    ),
    "tags": (
        "rules/x.md",
        "---\ntags:\n  - kind/rule\n  - kind/component\n  - topic/auth\n---\n",
        "---\ntags:\n  - kind/rule\n  - layer/docs\n  - topic/workflow\n---\n",
    ),
    "breadcrumb": ("rules/x.md", "---\ntags:\n  - kind/rule\n---\n\n# Title\n", "---\ntags:\n  - kind/rule\n---\n\n> Up: [[README.md]]\n"),
    "workflow": (
        "rules/x.md",
        "---\ntags:\n  - kind/rule\n---\n\n## Workflow\n\nText.\n\n## Other\n\n```mermaid\nflowchart TD\n```\n",
        "---\ntags:\n  - kind/rule\n---\n\n## Workflow\n\n```mermaid\nflowchart TD\n  A --> B\n```\n",
    ),
    "wikilink": (
        "rules/x.md",
        "See [[missing.md]] and [[commit.rules]].\n",
        "[[commit.rules.md]], [[README.md|home]], [[agents/qa/SKILL.md]], [[graph/README.md]], `[[no.md]]`,"
        " [[x.decision.memory.md]], [[commit.rules.md#Tags]]\n\n```text\n[[no.md]]\n```\n",
    ),
    "toc": (
        "README.md",
        "# T\n\n## Table of Contents\n\n1. [Setup](#setup)\n2. [Gone](#gone)\n\n## Setup\n\n## Usage\n",
        "# T\n\n## Table of Contents\n\n1. [Setup](#setup)\n2. [Known Limitations](#known-limitations)\n\n## Setup\n\n## Known Limitations\n",
    ),
    "badge-count": (
        "README.md",
        "![Rules](https://img.shields.io/badge/Rules-3-4C1D95)\n",
        "![Rules](https://img.shields.io/badge/Rules-2-4C1D95)\n![Python](https://img.shields.io/badge/Python-3.13-3776AB)\n",
    ),
    "linked": (
        "rules/x.md",
        "# T\n\nOnly `[[code.md]]` and\n\n```text\n[[fenced.md]]\n```\n",
        "# T\n\nSee [[README.md]].\n",
    ),
    "up-link": (
        ".agents/agents/x.md",
        "---\nname: x\n---\n\n# Title\n\n> Up: [[README.md]]\n",
        "---\nname: x\n---\n\n> Up: [[README.md]]\n\n# Title\n",
    ),
    "engine-link": (
        ".agents/agents/x.md",
        "Rules in [[codes.rules.md]], [[rules/codes.rules.md]], [[CLAUDE.md]], and [[report/p/r.md]].\n",
        "[[README.md]], [[../skills/agentic-qa-engineer/SKILL.md]], [[report.rules.md]], [[report.template.md]],"
        " [[harness/README.md]], [[THIRD_PARTY_NOTICES.md]], [[AGENTS.md]], [[.agents/shared/run.md]], [[#top]],"
        " [[scripts/harness/hook.py]], [[.agents/targets.toml]], [[.agents/hooks.toml]]\n\n"
        "```text\n[[codes.rules.md]]\n```\n",
    ),
    "related": (
        "report/p/report-a.md",
        "# T\n\n## Related\n\nNothing here.\n\n```text\n[[README.md]]\n```\n",
        "# T\n\n## Related\n\n- [[README.md]]\n\n```json\n{}\n```\n",
    ),
    "code-link": (
        "rules/x.md",
        'Run `python scripts/harness/hook.py` or\n\n```bash\npython "$HOME/agentic/.agents/targets.toml"\n```\n',
        "Run `python scripts/harness/hook.py:12-20` ([[scripts/harness/hook.py]]), see `README.md`, `scripts/gone.py`, and `src/*.py`.\n\n"
        '```bash\ncat "~/agentic/.agents/targets.toml"\n```\n\nSee [[targets.toml]] and `[[scripts/harness/other.py]]`.\n',
    ),
}

VAULT_PATHS = (
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "THIRD_PARTY_NOTICES.md",
    "harness/README.md",
    "rules/commit.rules.md",
    "rules/codes.rules.md",
    "rules/report.rules.md",
    "template/report.template.md",
    "agents/qa/SKILL.md",
    "a/dup.md",
    "b/dup.md",
    "m/n/p.md",
    "o/n/p.md",
    "deep/er/solo.md",
    "solo.md",
    ".agents/shared/run.md",
    ".agents/skills/README.md",
    ".agents/skills/agentic-qa-engineer/SKILL.md",
    ".agents/skills/agentic-qa-engineer/references/run.md",
    ".agents/skills/agentic-orchestrate/references/run.md",
    ".agents/targets.toml",
    ".agents/hooks.toml",
    "scripts/harness/hook.py",
    "scripts/harness/other.py",
    "report/p/report-a-20261202-10_00_00.md",
    "report/p/report-a-20261202-10_00_00-pytest.xml",
    "report/p/report-a-20261202-10_00_00-run.json",
)

REPORT = "report/p/report-a-20261202-10_00_00.md"
SAMPLE_UP = "> Up: [[report.rules.md]]"
# (label, document, text, check, whether the check must find something)
REPORT_CASES = (
    ("the report breadcrumb is exact", REPORT, f"{SAMPLE_UP}\n\n# T\n", "up-link", False),
    ("the report breadcrumb may follow frontmatter", REPORT, f"---\nx: 1\n---\n{SAMPLE_UP}\n", "up-link", False),
    ("another breadcrumb target is refused", REPORT, "> Up: [[README.md]]\n", "up-link", True),
    ("a blank first line is refused", REPORT, f"\n{SAMPLE_UP}\n", "up-link", True),
    ("an empty report is refused", REPORT, "", "up-link", True),
    ("evidence files beside the report must be linked", REPORT, f"{SAMPLE_UP}\n", "code-link", True),
    (
        "linked evidence files pass",
        REPORT,
        f"{SAMPLE_UP}\n\n## Related\n\n- [[report-a-20261202-10_00_00-pytest.xml]]\n- [[report-a-20261202-10_00_00-run.json]]\n",
        "code-link",
        False,
    ),
)

# (label, document, text, the one message expected, or None when the links must resolve)
LINK_CASES = (
    (
        "a bare name matching two files of one length is a tie",
        "rules/x.md",
        "[[dup.md]]",
        "[[dup.md]] matches 2 files; use a path-form link",
    ),
    (
        "a path form matching two files of one length is a tie",
        "rules/x.md",
        "[[n/p.md]]",
        "[[n/p.md]] matches 2 files; use a path-form link",
    ),
    ("the document's own folder wins over a tie", "b/x.md", "[[dup.md]]", None),
    ("the shortest path wins a bare name", "rules/x.md", "[[solo.md]]", None),
    ("the shortest path wins among copies", "rules/x.md", "[[run.md]]", None),
    (
        "a root-relative path form resolves",
        "rules/x.md",
        "[[.agents/skills/agentic-qa-engineer/SKILL.md]]",
        None,
    ),
    (
        "a path form resolves relative to the document",
        ".agents/skills/agentic-qa-engineer/references/run.md",
        "[[../SKILL.md]]",
        None,
    ),
    ("a suffix path form resolves", "rules/x.md", "[[qa/SKILL.md]]", None),
    (
        "a missing extension is named",
        "rules/x.md",
        "[[solo]]",
        "[[solo]] lacks its .md extension",
    ),
    (
        "a missing file is named",
        "rules/x.md",
        "[[gone.md]]",
        "[[gone.md]] names no file in the vault",
    ),
)


def self_test():
    vault = make_vault(VAULT_PATHS, {"Rules": 2}, generated=["rules/gen.md"])
    failures = []
    for label, rel, text, expected in LINK_CASES:
        got = [m for _, m in check_wikilinks(parse(rel, text), vault)]
        if got != ([expected] if expected else []):
            failures.append(f"wikilink: {label}: got {got}")
    for name, (rel, bad, good) in SELF_TEST.items():
        if not list(CHECKS[name](parse(rel, bad), vault)):
            failures.append(f"{name} missed its bad sample")
        if hits := list(CHECKS[name](parse(rel, good), vault)):
            failures.append(f"{name} flagged its good sample: {hits}")
    failures += [f"{name} has no self-test" for name in CHECKS if name not in SELF_TEST]
    for label, rel, text, name, expected in REPORT_CASES:
        if bool(list(CHECKS[name](parse(rel, text), vault))) != expected:
            failures.append(f"report: {label}")
    if checks_for(REPORT) != REPORT_CHECKS or checks_for("report/p/run-a.md") or "related" in checks_for("rules/x.md"):
        failures.append("a report does not get exactly the report checks")
    if checks_for("memory/a.md") or checks_for("report/p/a.md"):
        failures.append("a local folder is checked")
    if checks_for(".claude/agents/a.md") != ["banned-char"] or checks_for(".codex/agents/a.md") != ["banned-char"]:
        failures.append("a generated folder gets more than the banned-character check")
    if checks_for(".agents/agents/a.md") != PROMPT_CHECKS + ["engine-link"] or checks_for("CLAUDE.md") != PROMPT_CHECKS:
        failures.append("a prompt file does not get the prompt checks")
    if {"up-link", "engine-link"} & set(checks_for("rules/x.md")) or "linked" not in checks_for("rules/x.md"):
        failures.append("a regular document gets the wrong prompt or link checks")
    if list(check_file("rules/gen.md", "no link  \n", vault)):
        failures.append("a generated file is checked")
    if not list(check_file("rules/other.md", "no link  \n", vault)):
        failures.append("a file outside generated.json is not checked")
    for failure in failures:
        print(f"self-test: {failure}")
    print(f"self-test: {len(CHECKS)} checks, {len(failures)} failures")
    return 1 if failures else 0


def main(argv=None):
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description="Check Markdown documents against rules/docs.rules.md.")
    parser.add_argument("paths", nargs="*", help="files to check")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--changed", action="store_true", help="files git reports as modified, added, or untracked")
    mode.add_argument("--all", action="store_true", help="every tracked or untracked non-ignored .md file")
    mode.add_argument("--reports", nargs="?", const=str(ROOT / "report"), metavar="DIR", help="every saved report-*.md under DIR, report/ by default")
    mode.add_argument("--self-test", action="store_true", help="run every check against a bad and a good sample")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    try:
        violations = check_reports(args.reports) if args.reports else check_documents(args)
    except StandardError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if violations:
        print("\n".join(violations))
    return 1 if violations else 0


def check_reports(folder):
    """The findings for every saved report under a folder."""
    paths = report_files(folder)
    vault = build_vault() if paths else {}
    return [line for path in paths for line in check_report(path, vault)]


def check_documents(args):
    """The findings for the documents the command line selects."""
    rels = sorted({rel for rel in target_files(args) if rel.endswith(".md")})
    vault = build_vault() if rels else {}
    violations = []
    for rel in rels:
        path = ROOT / rel
        if path.is_file():
            violations += check_file(rel, path.read_text(encoding="utf-8-sig", errors="replace"), vault)
    return violations


if __name__ == "__main__":
    sys.exit(main())
