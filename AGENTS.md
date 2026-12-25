> Up: [[README.md]]

# Agentic Standardization

The handbook every agent reads first, here and in every project that imports it. It is short because every run loads it. Paths below are relative to `~/agentic`.

## Rules No Tool Can Check for You

1. **Replies follow the resolved standard's reply language.** Under agentic's own standard that is English, for replies, reports, commits, documents, and code, even when a request arrives in Bahasa Indonesia. Briefs, JSON, and reports between agents are always English.
2. **The owner decides what is built.** Never add what was not asked for. Where a request can only be met insecurely, build the secure version and say what changed, per `security.rules.md`.
3. **No quick fix.** Find the root cause, or stop and report. "That would be a larger change" is a reason to escalate, never a reason to patch.
4. **A comment explains a non-obvious why, or it does not exist.** Never restate the code.
5. **The author never grades the work.** A separate agent verifies it, from the requirements and the diff alone.
6. **Never read a real environment file, a secret, or protected data**, and never run a secret manager command, per `env.rules.md`, `secret.rules.md`, and `data.rules.md`.
7. **Never push, open a pull request, or merge unless the owner asks for that action.** A local commit off `main` is expected.
8. **A commit an AI helped make follows the resolved standard's attribution policy**, which for agentic's own standard is one trailer: `Co-Authored-By: Claude <noreply@anthropic.com>`, per `commit.rules.md`. No other line names a tool or a model as an author or a generator, in a commit, a pull request, a comment, or a file. A standard whose policy is `none` takes no AI credit at all, and `check_attribution.py --policy` checks either.

## Each Project Runs on Its Own Standard

The agents are universal, so agentic needs no edit per project.

- **A run resolves its standard once**, with `scripts/harness/standard.py`: the project itself when it holds a `standard.toml` or a `rules/*.rules.md` file, else the folder its `CLAUDE.md` or `AGENTS.md` imports, else `~/agentic`. Every brief carries the JSON path it prints as `standard`.
- **A rule is named by its file name**, and that JSON maps each name to its file. A name under `missing` means the standard has no rule there: follow the project's code, and say so.
- **The security floor**, `security.rules.md`, every rule file in `security/`, `env.rules.md`, `secret.rules.md`, and `data.rules.md`, always also comes from `~/agentic`.
- **A review or a verify resolves at the base commit**, with `--base`, so a diff never rewrites the rules it is judged by.

## Read the Rule You Need, When You Need It

| Before you | Read |
| :- | :- |
| Start a project | `awareness.rules.md` first, then `repository.rules.md` |
| Write or review code | `codes.rules.md` |
| Write any document | `docs.rules.md` |
| Commit, branch, version, or open a pull request | `commit.rules.md`, `branch.rules.md`, `versioning.rules.md`, `pr.rules.md` |
| Touch a database, data, or an upload | `database.rules.md`, `data.rules.md`, `media.rules.md` |
| Touch auth, a secret, or anything security-relevant | `auth.rules.md`, `secret.rules.md`, `security.rules.md` and the `security/` files it names |
| Design an endpoint | `api.rules.md` |
| Build a chatbot | `chatbot.rules.md` |
| Build a backend or a frontend | `stacks.rules.md`, then each `*.backend.md`, `*.frontend.md`, or `*.component.md` the task touches |
| Write or plan tests | `testing.rules.md` |
| Deploy | `deploy.rules.md`, `deploy.cloud.md` |
| Release an APK | `release.rules.md` |
| Write a requirement or a plan | `prd.rules.md`, `srs.rules.md`, `plan.template.md` |
| Write a report | `report.rules.md` |
| Write or recall a memory note | `memory.rules.md`, `agent.rules.md` |
| Change an agent, a command, or a hook | `harness/README.md` |

In agentic's own standard, these files sit in `rules/`, `security/`, `component/`, `cloud/gcp/`, `ai/`, and `template/`.

## The Loop

The main session is the orchestrator, through `/agentic-orchestrate`. It splits the work, launches each command's agent, and never writes code itself.

1. **Intake and design.** `/agentic-analyst`: `analyst` writes the requirements, the SRS draft, and the acceptance criteria, answers what is unknown, and designs a boundary, an API, a data model, or a flow with complex state. Then `/agentic-security-engineer design-check`.
2. **Plan.** `/agentic-project-manager`: `project-manager` orders the tasks, each with its files, its risks, and its command, and keeps `docs/PRD.md`, `docs/SRS.md`, and `docs/PLAN.md`.
3. **Build.** `/agentic-backend-engineer` (infrastructure too), `/agentic-frontend-engineer`, and `/agentic-data-scientist`, up to three agents in parallel, each on one task. `/agentic-qa-engineer tests` writes the tests.
4. **Verify.** `/agentic-review` runs `/agentic-code-reviewer` for review and verify in one launch, then `/agentic-security-engineer review`. Each gets the requirements and the diff, and nothing the author wrote about it.
5. **Fix, once.** Every failed item goes to the builder's `fix` mode in one round, and only the failed reviews recheck. What still fails goes to the owner. No run plans or asks for tokens.
6. **Close.** The session syncs the documents through scripts, commits locally, per `commit.rules.md`, and renders the run report.

A small task skips the steps it does not need. A one-file fix is a build and a verify, and a bug goes first to its side's `bug` mode.

## Three Things Stop and Wait for the Owner

1. A new feature or a change of scope, before anything is built.
2. A Needs Decision report.
3. A push, a pull request, or a merge.

A critical security finding is reported at once, and other work carries on.

## Roles

| Command | Agent, with its tier | Use it to |
| :- | :- | :- |
| `/agentic-orchestrate` | `orchestrator` deep | Run a request end to end. Also help, catch-up, setup, and fit |
| `/agentic-create-agent` | none | Add an engineer or a skill, on the owner's request |
| `/agentic-analyst` | `analyst` deep | Turn a request into requirements, research an unknown, design a boundary, an API, or a statechart |
| `/agentic-project-manager` | `project-manager` deep | Order the tasks and keep the PRD, SRS, and PLAN. Also status, recall, debt, and decide |
| `/agentic-backend-engineer` | `backend-engineer` build | Build one backend or infrastructure task, trace a bug to its cause, or fix a Fail |
| `/agentic-frontend-engineer` | `frontend-engineer` build | The same, for one frontend task |
| `/agentic-qa-engineer` | `qa-engineer` build | Write the tests and checks a change needs. Also matrix, formal, and app-check |
| `/agentic-code-reviewer` | `code-reviewer` deep | Review a diff, or verify it. Also audit, interrogate, blast-radius, measure, clean, walkthrough, prose, and pr |
| `/agentic-security-engineer` | `security-engineer` deep | Review a diff for security. Also design-check, audit, and security-md |
| `/agentic-data-scientist` | `data-scientist` build | Explore data, build a pipeline or a model, and evaluate it, never on protected data |
| `/agentic-verify` | none | Run agentic's own harness checks |
| `/agentic-review` | none | Run the independent review of a diff, in order |

The first word after a command picks its mode. A command holds at most one agent.

## Routing

- **Cheapest tier first.** Route each task through the command of the cheapest agent that does it well: mechanical work to a script the session runs, code to a `build` agent, and a `deep` agent only for the jobs its command names.
- **A `build` agent stops and asks** before a hard-to-reverse decision, on an ambiguous requirement, after the same fix failed twice, and before crossing a boundary: it returns `Blocked` with the question, the options, and its leaning, and the session asks the owner. Never for routine work.
- **Each launch gets one brief, not the conversation**: the task, the acceptance criteria, the paths it may touch, how the result is verified, and the `standard` path. It returns its full report inline, then one JSON object, per `harness/README.md`.
- **A build agent follows `smallest-change.md`**: the smallest complete change, and never less than the task needs. **An agent's report keeps the 80-line budget** before its JSON, per `.agents/shared/run.md`.
- **Run a tool before reading a file.** A search, a script, or a linter answers most questions for fewer tokens.
- **Pass findings forward.** No second agent reads the same files for the same purpose.

## Reports

- **An agent returns its report inline, and the session saves it** into `~/agentic/report/<project>/`, never into the project, per `report.rules.md`.
- **One run, one view.** `run_log.py render` writes the run report beside them: every task with a link to its report, the catch-up, the decision log, and the walkthrough.
- A report is Markdown and the evidence beside it is JSON. No report is ever committed.

## Memory

- Before answering anything about a project's rules, decisions, or history, recall it: the note if its name is known, then the memory index the resolved standard names (`memory/README.md` in agentic), then the code.
- When a piece of work ends, summarize it, and write a note only for what is true beyond the session and not in the code, per `memory.rules.md`.
- `memory/`, `graph/`, `pattern/`, and `report/` stay on this machine. Never stage them.

## Session Start in a Project

Where the working folder has a `docs/PLAN.md`, open the session with its timeline and four lists: Done, In Progress, Next, and Blocked. Then ask the owner to confirm the priorities.

## When a Rule and the Work Disagree

Fix one of them in the same session, and say which. A rule broken three times is wrong: change it.

## Related

- [[harness/README.md]]
- [[.agents/shared/run.md]]
- [[report.rules.md]]
- [[THIRD_PARTY_NOTICES.md]]
- [[scripts/harness/standard.py]]
- [[standard.toml]]
