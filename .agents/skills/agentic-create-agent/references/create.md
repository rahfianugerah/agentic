> Up: [[../SKILL.md]]

# Create an Engineer or a Skill

The `engineer` and `skill` modes grow the harness on the owner's request, never on a cue. An engineer is one command, `/agentic-<role>`, with exactly one agent. A skill is one mode, reference, or asset inside an engineer that already exists. The session does the work itself, with no agent: it checks, asks, writes, and runs the sync. Every command names the engine by its full path, so it runs from any folder.

## The Smallest Component

Ask it before either mode, and give the answer in the reply. A new piece is the smallest mix of components that does the job, chosen in this order, cheapest first:

1. A line in an existing agent.
2. A skill: a mode, a reference, or an asset in an existing engineer.
3. A script or a check in `scripts/harness/`.
4. A hook in `.agents/hooks.toml`, which ends `Needs Decision`.
5. A new engineer, last, and only when the owner asked for one.

Each step up says why the one below it does not do the job. Name the goal, what launches the piece, and what done looks like. Flag discoverability early: a description that does not name its trigger is never launched, and a command nothing names is never used. The result is a checklist of the files to write and the check that proves each.

## Engineer

1. **Check the name.**

   ```bash
   python "$HOME/agentic/scripts/harness/sync_agents.py" --can-create <role>
   ```

   A non-zero exit means the name is invalid or taken. Stop, print the script's message, and say which of the two it is. Never pick another name on the owner's behalf. The role, its command, and its agent share one name, such as `qa-engineer`.
2. **Read the roster.**

   ```bash
   python "$HOME/agentic/scripts/harness/sync_agents.py" --roster
   ```

   A job overlaps when an existing engineer already does it on the same input, or when the new job is part of an existing one. On an overlap, refuse: name that engineer, propose a skill in it instead, and stop until the owner chooses.
3. **Complete the definition.** Where it is missing or vague, ask at most three short questions, in one message: its one job and the event that launches it; the tier, or whether to pick one; and the tools it needs. Then check for an overlap again, with the answers.
4. **Pick the tier**, unless the owner named one: the cheapest that does the job well.

   | Tier | For |
   | :- | :- |
   | `deep` | Research, analysis, design, planning, orchestration, independent review, and security |
   | `build` | Writing code and tests |
   | `fast` | Mechanical work: formatting, lint fixes, renames, regenerating files |

   A hard decision inside a `build` or `fast` job goes back to the owner as `Blocked`; it is no reason to move the agent to `deep`.
5. **Pick the tools**: the smallest set from `read`, `search`, `edit`, `run`, and `web`. Never `delegate`, which only the orchestrator holds. A reviewer gets no `edit`.
6. **Write the agent.** Copy `assets/agent.template.md` to `.agents/agents/<role>.md`, and replace every line in angle brackets.
   - Five frontmatter keys, in this order, and no others: `name`, the same as the file name; `description`, one line of at most 400 characters that names the trigger; `tier`; `tools`; and `role`, the new role.
   - The breadcrumb as the first body line, then the headings in the template's order. Keep the **Stop and ask** paragraph only for a `build` or `fast` agent.
   - Keep the template's paragraph that resolves the standard, and its check of the brief, word for word.
   - At most 120 lines. No model name, no date, and no counter: a stable body keeps the prompt cache working.
   - Self-contained: it names each rule file by its file name, never by a folder path, and carries the lines it cannot work without. A stack tool is named only in a `*.examples.md` file of its role.
   - Its Output returns the full report inline, within the report budget of `run.md`, ends with the closing JSON holding `"report": "inline"`, and closes with the `Related:` line that links its role's `SKILL.md`.
7. **Write the command.** Copy `assets/role.template.md` to `.agents/skills/agentic-<role>/SKILL.md`: frontmatter `name` and `description` only, the description one plain line of at most 650 characters that names each mode and its trigger; then the breadcrumb, Before the First Step, Modes, Steps, Output, Never, and Related, within 150 lines. It names its one agent in backticks. Long material goes in `references/`, and a file the command fills in goes in `assets/`.
8. **Write each reference** with `> Up: [[../SKILL.md]]` as its first line and `## Related` as its last section. It links only engine files: `.agents/`, `harness/`, `README.md`, `AGENTS.md`, `THIRD_PARTY_NOTICES.md`, and the engine report files. A stack tool is named only in a `*.examples.md` file.
9. **Write `references/citations.md`**, with one BibTeX entry per item the command carries: `title`, `author`, `year`, `url` (the exact upstream file, never a folder), `note`, and `carried` (`SKILL.md`, `references/<file>`, `assets/<file>`, `agent:<name>`, `script:scripts/harness/<name>.py`, or `hook:<event>`, comma-separated when several). A third-party note is exactly `Adapted for this repository by rahfianugerah`, and the owner's own work is cited with `author={rahfianugerah}`. Every reference and asset is carried by an entry, and no key is used anywhere else.
10. **Sync and check**, then `check_docs.py` on each new file. The sync writes `references/run.md` and `references/notices.md` into the folder, because every role shares them: never write either by hand. Never edit a generated file under `.claude/` or `.codex/`, or the generated roster.

    ```bash
    python "$HOME/agentic/scripts/harness/sync_agents.py"
    python "$HOME/agentic/scripts/harness/sync_agents.py" --check --only <role>
    python "$HOME/agentic/scripts/harness/sync_agents.py" --check
    ```
11. **List it**: in `AGENTS.md` and in `.agents/skills/README.md`, with its role-level citation there, and its row and one BibTeX entry in `.agents/agents/README.md`. Run the full check once more.

## Skill

1. **Pick the engineer** whose command will carry it, and name the mode in one word. Check it against that engineer's modes: a skill that repeats one is refused, with the mode named.
2. **Write it** as one row in the engineer's Modes table, and a reference when its steps run past a few lines. The reference opens with `> Up: [[../SKILL.md]]` and ends with `## Related`. Keep the engineer's `SKILL.md` within 150 lines and its agent within 120; a longer procedure goes in the reference, and the agent's `procedure` points at it.
3. **Cite it.** One BibTeX entry in the engineer's `references/citations.md` where it adapts an upstream item, and in every case an entry that carries the new reference, since a reference no entry carries fails the check.
4. **Sync and check**, as in "Engineer" step 10, then `check_docs.py` on each file written.

## Install

Agentic installs as one unit, behind its own gate: the full check passes, then, on the owner's yes, the user-scope sync writes the agents and the roles for every project.

```bash
python "$HOME/agentic/scripts/harness/sync_agents.py" --check
python "$HOME/agentic/scripts/harness/sync_agents.py" --scope user
```

It is never packaged as a plugin: the user-scope sync is the only install path, so no command is ever installed twice.

## Output

```text
Created .agents/agents/api-docs-writer.md and .agents/skills/agentic-api-docs-writer/
Role: api-docs-writer    Tier: build    Tools: read, search, edit
Smallest component: a new engineer, since no engineer writes API documents
Roster: api-docs-writer - writes API.md from the route table after an endpoint changes
Check: passed
```

On a refusal, the reason and the next step:

```text
Not created: test-writer overlaps qa-engineer, which already writes the tests from the acceptance criteria.
Proposal: add the new duty as a skill of /agentic-qa-engineer.
```

## Related

- [[../SKILL.md]]
- [[principles.md]]
- [[citations.md]]
- [[../assets/agent.template.md]]
- [[../assets/role.template.md]]
- [[.agents/agents/README.md]]
- [[.agents/skills/README.md]]
- [[harness/README.md]]
- [[.agents/hooks.toml]]
- [[scripts/harness/sync_agents.py]]
