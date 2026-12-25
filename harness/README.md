> Up: [[README.md]]

# Agent Harness

> [!important]
> `.agents/` is the only place an agent, a command, or a shared source is edited. Every tool's folder is generated from it by `scripts/harness/sync_agents.py`, and a generated file is never edited by hand.

The harness is everything around the model that makes its output trustworthy without a person reading every line: the agents, the commands that launch them, the hooks, and the checks. The model's weights are fixed; this is the part that can be improved. **It is universal: it runs in any project, on that project's own standard, and agentic needs no edit per project.**

## Core Requirement

A rule is enforced at the cheapest layer that can enforce it, in this order: the structure of the code, static checks, runtime verification, prose, and human review last. A rule a script can check is never left as prose.

## Workflow

```mermaid
flowchart LR
  S[".agents/ agents, commands, shared sources"] --> Y["sync_agents.py"]
  Y --> C[".claude/ agents, skills, settings.json"]
  Y --> X[".codex/ agents, hooks.json"]
  Y --> H["Shared copies in each command's references/"]
  Y --> R["roster.md in agentic-orchestrate"]
  Y --> U["--scope user: the commands and agents for every project"]
  Y --> K["--check fails on drift, a broken rule, or a budget"]
```

## Layout

| Path | Holds | Edited by hand |
| :- | :- | :- |
| `.agents/agents/<name>.md` | One agent, in the format below | Yes |
| `.agents/skills/agentic-<command>/` | One command, in the format below | Yes, except its generated copies |
| `.agents/shared/` | The source of each file two or more commands carry: `run.md`, the run protocol, `root-cause.md`, `smallest-change.md`, and `review-bots.md` | Yes |
| `.agents/hooks.toml` | The hooks, as neutral events with a scope | Yes |
| `.agents/targets.toml` | The tools generated for, the tier to model map, the budgets, and the `[shared]` and `[provenance]` tables | Yes |
| `AGENTS.md` | The universal entry point. `CLAUDE.md` imports it | Yes |
| `standard.toml` | agentic's own `reply_language` and `ai_attribution` | Yes |
| `THIRD_PARTY_NOTICES.md` | The upstream licenses, each block pinned by its sha256 under `[provenance]` | The prose only, never a license block |
| `.claude/`, `.codex/` | Generated agents, skills, and hook configuration | No |
| `.agents/skills/agentic-orchestrate/references/roster.md` | The generated roster the orchestrator routes from | No |
| `references/run.md`, `notices.md`, `root-cause.md`, `smallest-change.md`, and `review-bots.md` in a command | Generated copies of the `[shared]` sources | No |
| `harness/generated.json` | The list of generated files, so a file no longer generated is removed too | No |
| `scripts/harness/` | The generator, the adapters, the checks, and the run scripts, with the test suite in `tests/` | Yes |

## The Agent Format

One file per agent, `.agents/agents/<name>.md`, with five frontmatter keys and no others:

```markdown
---
name: code-reviewer
description: One line that says what the agent does and when to launch it.
tier: deep
tools: read, search, run
role: code-reviewer
---
> Up: [[README.md]]

## Job
## Read first
## Do
## Never
## Output
```

| Key | Rule |
| :- | :- |
| `name` | Kebab-case, unique, and the same as the file name |
| `description` | One line. It decides when the agent is launched, so it names the trigger |
| `tier` | `deep`, `build`, or `fast`; no agent uses `fast` today. Never a model name; `targets.toml` maps the tier to a model per tool |
| `tools` | The smallest set that does the job, from the vocabulary below |
| `role` | Exactly one command, named without the `agentic-` prefix, whose folder `.agents/skills/agentic-<role>/` exists. The adapters do not emit it |

| Tool | Means |
| :- | :- |
| `read` | Read files |
| `search` | Search file names and contents |
| `edit` | Create and change files |
| `run` | Run commands |
| `web` | Fetch and search the web |
| `delegate` | Launch other agents. Only the orchestrator has it |

- **The body uses the five headings above, in that order.** A `build` agent ends `## Do` with a **Stop and ask** paragraph: the hard-to-reverse or ambiguous decisions it returns as `Blocked`, with `next` set to `user`. A `deep` agent has none.
- **The links sit outside the headings.** The first body line is `> Up: [[README.md]]`, and the last line of `## Output` is a `Related:` line linking the command's `SKILL.md`, `report.rules.md`, `report.template.md`, and this file. An agent links only engine files: `.agents/`, `harness/`, `README.md`, `AGENTS.md`, `THIRD_PARTY_NOTICES.md`, and the engine names.
- **An agent names a rule by its file name only**, such as `codes.rules.md`, never by a path, because the project's standard decides where that file is. It names no stack tool outside a `*.examples.md` file.
- **An agent file carries the lines it cannot work without**, so its command can launch it in any project with only the brief.
- **The body is stable.** No date, no counter, no value that changes between runs, so a tool's prompt cache keeps working.
- **No model name appears anywhere in the file.**

## The Three Tiers

| Tier | For | Default |
| :- | :- | :- |
| `deep` | Analysis and design, planning, orchestration, independent review and verification, and security | No |
| `build` | Writing code and tests | Yes |
| `fast` | Mechanical work, which the session does through scripts today, so no agent holds it | Yes, where it is enough |

A task goes to the cheapest tier that does it well. A `build` agent that meets a hard decision returns `Blocked` with its question, its options, and its leaning, and the session asks the owner, instead of the whole task moving to `deep`.

## The Command Format

One folder per command, `.agents/skills/agentic-<role>/`, in the open Agent Skills format. The command is `/agentic-<role>`, and the 12 commands are listed in [[AGENTS.md]] and [[.agents/skills/README.md]].

| Path | Holds |
| :- | :- |
| `SKILL.md` | Frontmatter `name` and `description` only, then `> Up: [[../README.md]]`, `## Before the First Step`, `## Modes`, `## Steps`, a section for each mode that needs one, `## Output`, `## Never`, and `## Related` |
| `references/` | The procedures a mode loads only when a step needs them. Each opens with `> Up: [[../SKILL.md]]` and ends with `## Related` |
| `references/citations.md` | One BibTeX entry per adapted item, whose `carried` field names the file, the agent, the script, or the hook that carries it |
| `references/*.examples.md` | The only place a command names a stack tool, as an example of one standard |
| `assets/` | A file a mode copies into a project and fills in |
| `references/run.md`, `notices.md`, `root-cause.md`, `roster.md` | Generated. Never written by hand |

- **Every agent belongs to exactly one command, and a command holds at most one agent.** A command's `SKILL.md` names its agent, so the command can launch it alone. Three commands hold none: `/agentic-create-agent`, `/agentic-verify`, and `/agentic-review`, which the session runs itself. `--check` fails on each break. A mode may still launch another command's agent: `/agentic-code-reviewer interrogate` launches `qa-engineer` adversaries, and `/agentic-review` runs `/agentic-code-reviewer` and then `/agentic-security-engineer review`.
- **No agent has a command of its own.** An agent runs alone through its command. A per-agent command an older sync wrote is deleted through the manifest.
- **The first word after the command picks the mode.** With none, the command picks the mode from what is asked, says which in one line, and goes on. A mode names its agents and the reference that drives them.
- **A reference can drive an agent.** The brief's `procedure` then holds the reference's absolute path, and the agent reads it in full and follows it step by step.
- **A command is self-contained.** Every file it names exists inside its own folder, so the folder can be copied alone, and no command reaches into another's folder through `../`.
- **The frontmatter holds `name` and `description` only**, and `name` equals the folder name. Any other key is an error in tools other than the one that invented it.
- **The roster** at `agentic-orchestrate/references/roster.md` is generated from the agents and the agent-less commands: each command, its agent or none, its tier, and when to launch it. `sync_agents.py --roster` prints it.
- **Every command is named in `AGENTS.md`**, and every `/agentic-` command named in an agent, a command, `AGENTS.md`, `CLAUDE.md`, `README.md`, or this file names one that exists. A command nothing points at is never used.

### Shared Sources

Content two commands need is a generated copy of one source, never a link into another command's folder:

```toml
[shared]
"references/run.md" = { source = ".agents/shared/run.md", roles = "*" }
"references/notices.md" = { source = "THIRD_PARTY_NOTICES.md", roles = "*" }
"references/root-cause.md" = { source = ".agents/shared/root-cause.md", roles = ["backend-engineer", "frontend-engineer"] }
"references/smallest-change.md" = { source = ".agents/shared/smallest-change.md", roles = ["backend-engineer", "frontend-engineer", "qa-engineer", "data-scientist"] }
```

- **The sync copies each source into every listed command**, in both scopes, and lists each copy in `harness/generated.json`.
- **`--check` reports a copy that differs from its source as out of sync**, so a hand edit to a copy fails. Edit the source.
- **An entry names a known command, at least two of them**, and a source in `.agents/shared/` or a `.md` file at the root. Each source in `.agents/shared/` carries its own `## Citations` block.

## What an Agent Is Given

The session passes each agent a brief, and nothing else:

```json
{"task": "login-otp/T-03", "goal": "Reject an expired OTP", "acceptance": ["FR-AUTH-03"], "paths_allowed": ["app/auth/"], "paths_forbidden": ["app/billing/"], "verify": "scripts/test test/auth", "reports": [], "standard": "~/agentic/report/shop-backend/run-login-otp-standard.json"}
```

| Key | Holds |
| :- | :- |
| `task` | The request slug and the task's ID |
| `goal` | One sentence: the outcome, not the steps |
| `acceptance` | Requirement codes, or short statements, each checkable |
| `paths_allowed`, `paths_forbidden` | What the agent may and must not change |
| `verify` | The command that proves the result, with the project's own test command |
| `reports` | Paths of earlier reports the agent needs, never their text |
| `standard` | Required. The path `standard.py` printed for the run. Without it, the agent returns `Blocked` |
| `procedure` | Optional. The absolute path of a reference in the launching command's own folder |

There is no `report` key: no agent writes a report file, per "What an Agent Returns". Each key's rules, the brief for each command, and untrusted text are in [[.agents/shared/run.md]].

Never the conversation, never the whole repository. **A code reviewer or a security engineer gets the requirements and the diff, and never the author's report or reasoning.**

## What an Agent Returns

An agent ends its reply with its full Markdown report, per [[report.rules.md]], then one JSON object and nothing after it:

```json
{"status": "Pass", "report": "inline", "summary": "12 checks ran, 0 failed", "next": "none"}
```

| Field | Holds |
| :- | :- |
| `status` | `Done`, `Pass`, `Fail`, `Blocked`, or `Needs Decision` |
| `report` | Always `inline` |
| `summary` | One line: the number that matters, or the first finding |
| `next` | The agent that goes next, `user`, or `none` |

- **The session saves the report.** It takes the timestamp from the clock, writes the report unchanged to `~/agentic/report/<project>/report-<agent>-to-<to>-<slug>-<YYYYMMDD>-<HH_MM_SS>.md`, and records the JSON with `run_log.py result`, its `report` set to that path. So a read-only agent and a build agent return the same way.
- **The session routes on the JSON alone**, opens a report only when it needs the detail, and never receives a transcript.

## Universal

The same agents and commands serve every project, because each run resolves the project's standard once and every brief carries it.

- **`standard.py` picks the standard root**, first match wins: a `--standard` folder; the project itself, when it holds a `standard.toml` or a `rules/*.rules.md` file; the folder that the project's `CLAUDE.md`, then its `AGENTS.md`, imports with an `@path` line; then `~/agentic`. It reads file names, the import lines, and `standard.toml`, and no other content.
- **It writes `run-<slug>-standard.json`** into `~/agentic/report/<project>/`, mapping every rule file name to its file. A name the standard lacks goes under `missing`, with no fallback to agentic's file, so a personal rule never leaks into a team's project.
- **Some files always come from `~/agentic`.** The engine files, `report.rules.md`, `report.template.md`, `run-report.template.md`, and this file, because the harness itself follows them. The security floor, `security.rules.md`, every rule file in `security/`, `env.rules.md`, `secret.rules.md`, and `data.rules.md`, because a project's own file may only add to it.
- **A review or a verify resolves at the base commit** with `--base`, so a diff cannot weaken the rules it is judged by, and the JSON lists every standard file the diff changed.
- **`reply_language` and `ai_attribution`** come from the standard's `standard.toml`. Without one, the JSON names the rule file that governs each, the session reads those lines once, and records the values with `--reply-language` and `--ai-attribution`. So a team's standard folder needs no edit.
- **In the user scope**, Claude Code reads the commands from `~/.claude/skills/` and Codex from `~/.agents/skills/`. Every command in them names `"$HOME/agentic/scripts/harness/..."`, because PowerShell does not expand `~` in an argument.

## Budgets

| File | Limit |
| :- | :- |
| `AGENTS.md` | 150 lines and 10,000 characters |
| `CLAUDE.md` | 150 lines and 10,000 characters |
| An agent file | 120 lines |
| A `SKILL.md` | 150 lines |
| An agent's description | 400 characters |
| A command's description | 650 characters |

`[budget]` in `.agents/targets.toml` holds each limit, `agents_md_max_chars` among them, and `sync_agents.py --check` fails past one. Text that is loaded on every run is paid for on every run.

## Commands

```bash
python scripts/harness/sync_agents.py                                   # generate every target in this repository
python scripts/harness/sync_agents.py --check                           # fail on drift, a broken rule, or a budget
python scripts/harness/sync_agents.py --check --only qa-engineer        # only the checks of one command and its agent
python scripts/harness/sync_agents.py --roster                          # print the roster
python scripts/harness/sync_agents.py --can-create api-docs-writer      # exit 0 if an agent of this name may be created
python scripts/harness/sync_agents.py --scope user                      # install the commands and agents for every project
python scripts/harness/sync_agents.py --scope user --check              # check the user scope
python scripts/harness/sync_agents.py --scope user --install-hooks      # dry run: the hook entries and attribution change, no values
python scripts/harness/sync_agents.py --scope user --install-hooks --confirm   # write them, after the owner read the dry run
python scripts/harness/sync_agents.py --scope user --remove-hooks       # take them out, and restore attribution.commit
python scripts/harness/sync_agents.py --scope user --home DIR           # write the user scope under another folder, as a test does
python scripts/harness/standard.py --slug login-otp [--project DIR] [--standard DIR] [--base SHA]   # resolve the standard once per run
python scripts/harness/run_log.py start|result|decide|render --slug login-otp ...   # record a run, render its report
python scripts/harness/check_attribution.py --all                       # the tracked files, and the commits not yet pushed
python scripts/harness/check_attribution.py --policy none --message MSG # one message under a standard's policy
python scripts/harness/check_docs.py --all                              # the document format rules
python scripts/harness/test_harness.py                                  # the full test suite, with every file in tests/, in parallel
```

`sync_agents.py` imports two modules that have no command of their own:

- [[scripts/harness/user_hooks.py]]: merges agentic's hook entries into the user-scope settings files, or takes them out, for `--install-hooks` and `--remove-hooks`.
- [[scripts/harness/citations.py]]: reads the BibTeX entries of the command folders, the shared sources, and the READMEs, and checks each one.

The `pre-commit` and `commit-msg` git hooks run the sync check, the attribution check, the document check, and the test suite whichever tool wrote the change. Turn them on once per clone:

```bash
git config core.hooksPath scripts/harness/githooks
```

## Hooks

`.agents/hooks.toml` names two events. Each runs `python {engine}/scripts/harness/hook.py <event> --scope {scope}`, and each adapter writes it into its tool's own configuration:

| Event | Runs |
| :- | :- |
| `after-edit` | Repository scope only. For a changed file inside agentic, and only there, the document check on a `.md` file, saved reports included, and the sync check on a change under `.agents/`. The full test suite runs at `/agentic-code-reviewer verify` |
| `before-commit` | Both scopes. The attribution check on a `git commit` command and the staged files, under the project's own `ai_attribution` |

- **Two scopes.** The repository scope is `.claude/settings.json` and `.codex/hooks.json` here, and acts only in agentic. The user scope is `~/.claude/settings.json` and `~/.codex/hooks.json`, written only by `--install-hooks --confirm`, holds only `before-commit`, and acts in every other project. It sets the user-level `attribution.commit` to `""`, so the resolved policy decides the trailer.
- **Repository scope blocks on a failed check.** A finding, or a check that times out, cannot start, or exits other than 0 or 1, blocks with exit 2 and one line.
- **User scope blocks only on a finding.** Any other failure exits 0 with one line, so a broken hook never blocks work in a project agentic does not own.
- **A bad payload or a crash of the hook itself** exits 0 with one line, in both scopes.

> [!warning]
> A tool with no hooks still gets every check, because the git hooks and `--check` do not depend on the tool. A tool with no setting for commit attribution is covered the same way: the `commit-msg` hook allows only the AI co-author trailer and rejects any other credit, whoever wrote it. In this repository, the Claude Code adapter writes that trailer into `attribution.commit`, so Claude Code adds it to every commit it makes here.

## Adding a Tool

1. Add `scripts/harness/adapters/<tool>.py` with four functions: `render(agents, skills, target)` returns a mapping of `("agents" or "skills", relative path)` to file content, `render_hooks(hooks, existing)` returns the tool's repository hook configuration as a JSON object, `user_group(key, command, timeout)` returns the event and the settings group of one user-scope hook, and `warnings(agents, hooks)` returns one line for each feature the tool lacks. It also sets `USER_HOOKS_FILE` and `OWNS_ATTRIBUTION`.
2. Add a `[targets.<tool>]` table to `.agents/targets.toml` with `agents_dir`, `skills_dir`, and `hooks_file` for the repository, `user_agents_dir`, `user_skills_dir`, and `user_hooks_file` for the user scope, and a `[targets.<tool>.models]` table that maps `deep`, `build`, and `fast` to model IDs. The table's name is the adapter's file name unless an `adapter` key says otherwise. An empty folder value skips that kind of file.
3. Run `sync_agents.py`. No agent and no command changes.

Where a tool lacks a feature, the adapter turns it into the closest thing the tool has and prints a warning. It never drops it silently.

| Tool | Agents | Commands | Hooks |
| :- | :- | :- | :- |
| Claude Code | `.claude/agents/*.md` | `.claude/skills/`, copied | `.claude/settings.json` |
| Codex | `.codex/agents/*.toml` | `.agents/skills/`, read in place | `.codex/hooks.json` |
| Cursor, Gemini CLI, OpenCode | No adapter yet | `.agents/skills/`, read in place | No adapter yet |

## Copying One Piece Into Another Repository

- **Usually, copy nothing.** `sync_agents.py --scope user` puts every command in every project, and each run follows that project's own standard.
- **A command:** copy its folder, generated copies included, into the other repository's `.agents/skills/`, and into `.claude/skills/` for Claude Code. Its agents come with it only if their files are copied too.
- **An agent:** copy its file into the other repository's `.agents/agents/` with its command's folder, and run that repository's sync, or translate the frontmatter by hand: `tier` becomes the tool's `model`, `tools` becomes the tool's tool list, and `role` is dropped.
- **The whole harness:** copy `.agents/`, `scripts/harness/`, `harness/README.md`, `AGENTS.md`, `standard.toml`, and `THIRD_PARTY_NOTICES.md`, then run the sync and turn the git hooks on. The document check runs only where `rules/docs.rules.md` is present, because that file is what it enforces.

## Fitting a Project

`/agentic-orchestrate fit` fits agentic to a project's standard, and `/agentic-create-agent` grows the harness only on the owner's request:

1. **`fit`**: `standard.py` resolves the project's standard, and the session reports what it names, lacks, shadows, and aliases, with the smallest setup that closes each gap. Nothing is written before the owner chooses.
2. **`/agentic-create-agent engineer`**: a new engineer command with its one agent, held to the agent format, the command format, and the budgets above.
3. **`/agentic-create-agent skill`**: a new mode or reference inside an engineer that exists.

The agents never change for one project: a project's differences live in its own standard.

## Citations

The core requirement credits pstack's principle of encoding a repeated mistake in structure rather than in prose. Its one entry, `pstack_principle_encode_lessons_in_structure`, is kept by the create-agent command, in [[.agents/skills/agentic-create-agent/references/citations.md]].

## Related

- [[AGENTS.md]]
- [[.agents/shared/run.md]]
- [[.agents/agents/README.md]]
- [[.agents/skills/README.md]]
- [[THIRD_PARTY_NOTICES.md]]
- [[report.rules.md]]
- [[codes.rules.md]]
- [[docs.rules.md]]
- [[agent.rules.md]]
- [[.agents/hooks.toml]]
- [[.agents/targets.toml]]
- [[standard.toml]]
- [[harness/generated.json]]
- [[scripts/harness/sync_agents.py]]
- [[scripts/harness/user_hooks.py]]
- [[scripts/harness/citations.py]]
- [[scripts/harness/standard.py]]
- [[scripts/harness/run_log.py]]
- [[scripts/harness/hook.py]]
- [[scripts/harness/check_attribution.py]]
- [[scripts/harness/check_docs.py]]
- [[scripts/harness/test_harness.py]]
