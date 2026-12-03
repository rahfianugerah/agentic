"""Fail when a commit message or a file credits a tool or a model, other than the one co-author trailer.

A list of names is never complete. The check stops the known forms; the rule itself is in AGENTS.md.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

from standard import StandardError, git

# Named only for a tool, so any mention in a commit message is a credit.
ALWAYS = r"claude|anthropic|openai|chatgpt|copilot|codex|gpt|deepseek|qwen|llms?"
# Also ordinary words (a cursor, a fable, a haiku), so they count only capitalised and only after "with", "by", and the like.
IN_CREDIT = r"Cursor|Gemini|Devin|Grok|Llama|Mistral|Bard|Aider|Windsurf|Cline|Opus|Sonnet|Haiku|Fable|AI|LLM|o[134]"
VERSIONED = r"(opus|sonnet|haiku|fable|gemini|grok|llama|mistral)[- ]\d"

# A document may show a generic trailer as the example of what is forbidden, so a file is flagged only for a named tool.
TOOL_TRAILER = re.compile(rf"^\s*[\w-]+-by:.*\b({ALWAYS}|cursor|gemini|devin|grok|aider)\b", re.I | re.M)
BOT_ADDRESS = re.compile(r"noreply@(anthropic|openai)\.com", re.I)
GENERATED = re.compile(rf"generated\s+(with|by)\s+\W*({ALWAYS}|cursor|gemini)\b|\U0001F916", re.I)
SESSION_LINK = re.compile(r"claude\.ai/code/|chatgpt\.com/codex/", re.I)

# The one credit allowed: the trailer an AI-assisted commit ends with, per rules/commit.rules.md.
AI_TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"
SCISSORS = "# ------------------------ >8 ------------------------"
# Any other co-author or assistant trailer is refused, whoever it names.
SHARED_CREDIT_TRAILER = re.compile(r"^\s*(co-?authored|assisted|generated|written|created|suggested|helped|pair(ed)?[\w-]*)-by:", re.I | re.M)
NAMED = re.compile(rf"\b({ALWAYS})|\b{VERSIONED}", re.I)
CREDITED = re.compile(rf"\b(with|by|using|via|thanks\s+to|help\s+of|assistance\s+of)\s+(the\s+|an?\s+)?({IN_CREDIT})\b")
AI_MADE = re.compile(r"\b(ai|llm)[- ](assisted|generated|written|authored)\b", re.I)
# `.claude/agents`, `CLAUDE.md`, and `scripts/harness/` are files, not credits. `claude/opus` is not a file.
PATH_TOKEN = re.compile(
    r"(?<![\w/])[.~][\w.-]*/[\w./~-]*"
    r"|\b[\w.-]+(?:/[\w.-]+)*\.(?:md|json|toml|py|js|ts|ya?ml|txt|sh)\b"
    r"|(?<![\w/])[\w.-]+(?:/[\w.-]+)*/(?![\w.-])"
    r"|(?<![\w/])\.[A-Za-z][\w-]*"
)

IN_ANY_TEXT = [
    (TOOL_TRAILER, "a trailer credits a tool"),
    (BOT_ADDRESS, "a tool's no-reply address"),
    (GENERATED, "a generated-with line"),
    (SESSION_LINK, "a session link"),
]
IN_A_MESSAGE = [
    (SHARED_CREDIT_TRAILER, "a co-author or assistant trailer other than the closing AI trailer"),
    (AI_MADE, "says a model made it"),
    (CREDITED, "credits a tool or a model"),
    (NAMED, "names a tool, a vendor, or a model"),
]


POLICIES = ("trailer", "none")


def without_closing_trailer(message):
    """Drop the AI trailer when it is the message's last line, so a copy anywhere else is still caught."""
    # `git commit -v` appends the diff below a scissors line, and git drops everything from that line on.
    lines = message.split(SCISSORS, 1)[0].splitlines()
    kept = [i for i, line in enumerate(lines) if line.strip() and not line.startswith("#")]
    if kept and lines[kept[-1]].strip() == AI_TRAILER:
        del lines[kept[-1]]
    return "\n".join(lines)


def problems(text, message=False, policy="trailer"):
    # Under policy "none" the trailer is a credit like any other, in a message, a file, and a command.
    if policy == "none":
        pass
    elif message:
        text = without_closing_trailer(text)
    else:
        # A rule document quotes the trailer and a commit command carries it, so outside a message it may appear anywhere.
        text = text.replace(AI_TRAILER, "")
    found = [reason for pattern, reason in IN_ANY_TEXT if pattern.search(text)]
    if message:
        lines = [line for line in text.splitlines() if not line.startswith("#")]
        if not "\n".join(lines).isascii():
            # A look-alike letter or a typographic dash is how a name gets past a pattern.
            found.append("is not plain ASCII")
        prose = "\n".join(PATH_TOKEN.sub(" ", line) for line in lines)
        for pattern, reason in IN_A_MESSAGE:
            match = pattern.search(prose)
            if match:
                found.append(f"{reason}: `{match.group(0).strip()}`")
    return found


def check_files(paths, read, policy="trailer"):
    return [f"{path}: {reason}" for path in paths for reason in problems(read(path), policy=policy)]


def check_staged(repo=None, policy="trailer", runner=subprocess.run):
    """Problems in the files staged in one repository, as `path: reason` lines; the hook calls it in process."""
    staged = git("diff", "--cached", "--name-only", "--diff-filter=ACM", cwd=repo, runner=runner).splitlines()
    return check_files(staged, lambda path: git("show", f":{path}", cwd=repo, runner=runner), policy)


def check_commits(revision_range, policy="trailer", repo=None):
    out = []
    for commit in git("log", "--format=%H", revision_range, cwd=repo).split():
        out += [f"commit {commit[:7]}: {reason}" for reason in problems(git("log", "-1", "--format=%B", commit, cwd=repo), message=True, policy=policy)]
    return out


def closing_line(policy="trailer"):
    """The sentence that ends a failed check, naming the one credit the policy allows."""
    allowed = "No AI credit is allowed under this project's standard." if policy == "none" else f"The only credit allowed is the trailer `{AI_TRAILER}`."
    return f"{allowed} Remove the rest and try again."


def read_message(source):
    """Read a commit message from stdin when the source is `-`, else from the file, so it never travels as a command-line value."""
    if str(source) == "-":
        return sys.stdin.buffer.read().decode("utf-8", errors="replace")
    return Path(source).read_text(encoding="utf-8", errors="replace")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--policy", choices=POLICIES, default="trailer", help="trailer: the closing AI trailer is allowed; none: no AI credit at all, in every mode"
    )
    parser.add_argument("--message", metavar="FILE|-", help="a commit message file, as the commit-msg hook passes it, or - for stdin")
    parser.add_argument("--text", metavar="STRING|-", help="a string, such as the command about to be run, or - for stdin")
    parser.add_argument("--repo", metavar="DIR", help="the repository git reads; the working folder by default")
    parser.add_argument("--staged", action="store_true", help="the staged files")
    parser.add_argument("--commits", metavar="RANGE", help="the commit messages in a revision range")
    parser.add_argument("--all", action="store_true", help="every tracked file, and the commits not yet pushed")
    args = parser.parse_args()

    found = []
    try:
        found += run_checks(args)
    except StandardError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for line in found:
        print(line, file=sys.stderr)
    if found:
        print(closing_line(args.policy), file=sys.stderr)
    return 1 if found else 0


def run_checks(args):
    """Every check the command line asks for, as a list of problems."""
    found = []
    if args.message:
        found += [f"commit message: {reason}" for reason in problems(read_message(args.message), message=True, policy=args.policy)]
    if args.text:
        text = read_message("-") if args.text == "-" else args.text
        found += [f"command: {reason}" for reason in problems(text, policy=args.policy)]
    if args.staged:
        found += check_staged(args.repo, args.policy)
    if args.all:
        base = Path(args.repo or ".")
        tracked = git("ls-files", cwd=args.repo).splitlines()
        found += check_files(tracked, lambda path: (base / path).read_text(encoding="utf-8", errors="replace") if (base / path).is_file() else "", args.policy)
    revision_range = args.commits
    if args.all and not revision_range:
        if git("rev-parse", "--abbrev-ref", "@{upstream}", cwd=args.repo, check=False).strip():
            revision_range = "@{upstream}..HEAD"
        else:
            print("note: this branch has no upstream, so no commit message was checked; pass --commits RANGE", file=sys.stderr)
    if revision_range:
        found += check_commits(revision_range, args.policy, args.repo)
    return found


if __name__ == "__main__":
    sys.exit(main())
