> Up: [[../SKILL.md]]

# Fit

The `fit` mode fits agentic to one project's standard: it shows what the standard holds, names what it lacks, and, after the owner's yes, sets up what the owner chose. The agents stay universal, so nothing in `.agents/` changes for a project. Every command names the engine by its full path, so it runs from any folder.

## The Steps

**Followed by the session, with no agent.** Only `standard.py` and the owner's choices write anything.

1. **Resolve.** Run `python "$HOME/agentic/scripts/harness/standard.py" --slug <slug> --project <dir>`. It prints the path of the JSON it wrote, which is the brief's `standard`.
2. **Read.** Read the JSON, then only the files it points at that a finding needs, and report in this order:
   1. **Where the standard comes from**: `source` and `via`, which say whether the project holds its own standard, imports a folder from its `CLAUDE.md` or `AGENTS.md`, or falls back to `~/agentic`; and `standard_root`.
   2. **The settings**: `reply_language` and `ai_attribution`, each with its source: `standard.toml`, the rule file that governs it, a flag, or none.
   3. **What it names**: a count of `files`, grouped by suffix, such as `.rules.md`, `.component.md`, and `.backend.md`.
   4. **What it lacks**: each name under `missing`, with the role that reads it and what that role does without it, which is to follow the project's code and say so.
   5. **What it shadows**: each path under `shadowed`, with the file of the same name that wins, by the order `standard.py` applies: a file in a rules folder first, then the shallower path.
   6. **What it aliases**: each pair under `aliases`, a name agentic has and the project's file that stands for it, under another name.
   7. **The warnings**, as `standard.py` wrote them.
3. **Propose**, one line per item, the smallest setup that closes each gap the owner may care about:
   - A missing rule the project needs: copy agentic's file into the project's rules folder as a starting point the owner then edits, or write the project's own.
   - A project file that covers a missing name under another name: an alias in `ALIASES` of `scripts/harness/standard.py`, added through `/agentic-backend-engineer`.
   - A shadowed file that should win: move or rename it, which the owner does.
   - A setting with no source: a `standard.toml` holding `reply_language` and `ai_attribution`, its only two keys.
   - A project with no standard of its own that should share one: an import line, `@<folder>`, in its `CLAUDE.md` or `AGENTS.md`.

   A floor file, `security.rules.md`, a rule file of the `security/` folder, `env.rules.md`, `secret.rules.md`, or `data.rules.md`, is never proposed as missing: it always also comes from `~/agentic`, and the project's file only adds to it.
4. **Ask.** Show the owner the proposals, one line each, and record each choice with `run_log.py decide`. Nothing is written before a yes.
5. **Set up** only the items chosen, per "Set Up".
6. **Confirm.** Run `standard.py` again with the same slug, and show the owner what changed in `files`, `missing`, `shadowed`, and `aliases`.

## Set Up

1. A copied rule keeps agentic's text unchanged, with its `> Up:` line and `## Related` section pointing at files the project has.
2. A `standard.toml` holds `reply_language` and `ai_attribution` and nothing else; `ai_attribution` is `trailer` or `none`.
3. Run `python "$HOME/agentic/scripts/harness/check_docs.py"` on each Markdown file written.

## Output

The Read report holds the seven parts above and the proposals, in the reply. The Set Up result lists each file written and each check with its outcome.

## Related

- [[../SKILL.md]]
- [[citations.md]]
- [[scripts/harness/standard.py]]
- [[scripts/harness/check_docs.py]]
- [[scripts/harness/sync_agents.py]]
- [[.agents/targets.toml]]
