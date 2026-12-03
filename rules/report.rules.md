---
tags:
  - kind/rule
  - layer/docs
  - topic/workflow
---

> Up: [[README.md]]

# Report Protocol

> [!important]
> Every agent finishes every task by returning its full report in its reply, then one closing JSON object with `"report": "inline"`. No agent writes a report file. The orchestrating session saves the report into `~/agentic/report/<project>/`, the vault's report folder, never into the project, and records the saved path in the run log. A report is never committed and never passed to a git command.

## Core Requirement

Agents never talk to each other directly. A report is the only channel: an agent returns it, the orchestrating session saves it and routes on it, and a later agent reads it by its saved path where its brief lists it. A report on disk survives the session that received it; a message in a transcript does not.

The orchestrating session is the main session that runs the role command and launches the agents, per [[.agents/shared/run.md]]. This document calls it the session.

## Workflow

```mermaid
flowchart LR
  A["Task finished"] --> R["Agent replies: the full report, then the closing JSON"]
  R --> T["Session takes the timestamp from the clock, in WIB"]
  T --> S["Session saves report-agent-to-next-slug-date-time.md, with its Up line and Related links"]
  S --> L["run_log.py result records the saved path"]
  L --> N["Session routes on next"]
  N --> V["At the close or a gate, run_log.py render writes the run report"]
```

## Where Reports Live

- `~/agentic/report/<project>/`: the `report/` folder of the vault, one folder per project, flat inside it. `standard.py` and `run_log.py` create the folder if it does not exist.
- `<project>` is the name of the project's root folder, such as `~/agentic/report/github-profile-stats/`. Work on the vault itself reports into `~/agentic/report/agentic/`.
- **Never inside the project.** A project holds no `report/` folder and needs no `.gitignore` line for one, so a report cannot be staged by accident, and the reports of every project sit in one place.
- **The owner chose this location**, and only the owner moves it.
- **Never committed, never pushed, and never passed to a git command.** The vault's `.gitignore` lists `report/`, because a report names real projects, files, and findings, as a memory note does.

## The File Name

Every file of a run sits flat in the project's report folder:

| File | Written by | Holds |
| :- | :- | :- |
| `report-<agent>-to-<to>-<slug>-<YYYYMMDD>-<HH_MM_SS>.md` | The session, from an agent's reply | One agent report |
| `report-<agent>-to-<to>-<slug>-<YYYYMMDD>-<HH_MM_SS>-<tool>.json` | The session, from a file the agent left in its scratch folder | Test evidence, beside the report of the same base name, per "Test Evidence Is Named After Its Report" |
| `report-orchestrator-to-<agent>-<slug>-<YYYYMMDD>-<HH_MM_SS>-untrusted.md` | The session | Untrusted text for one agent, per "Untrusted Text" |
| `run-<slug>-standard.json` | `standard.py` | The project's resolved standard, once per run, and again at the base commit for a review |
| `run-<slug>-log.json` | `run_log.py` | The run's request, results, and decisions |
| `report-orchestrator-to-user-<slug>-<YYYYMMDD>-<HH_MM_SS>.md` | `run_log.py render` | The run report, per "The Run Log and the Run Report" |

```text
report-backend-engineer-to-verifier-login-otp-20260711-23_11_09.md
report-verifier-to-user-login-otp-20260712-09_02_44.md
report-verifier-to-user-login-otp-20260712-09_02_44-pytest.json
report-orchestrator-to-backend-engineer-issue-42-20260712-10_15_00-untrusted.md
run-login-otp-standard.json
run-login-otp-log.json
report-orchestrator-to-user-login-otp-20260712-11_40_27.md
```

| Part | Rule |
| :- | :- |
| `<agent>` | The agent's exact name, as its file in `.agents/agents/` spells it, or `orchestrator`. `run_log.py` reads the agent from the saved name and refuses a name it does not know |
| `<to>` | The closing JSON's `next`: an agent's name, or `user`. When `next` is `none`, `<to>` is `orchestrator` |
| `<slug>` | The run's request slug: kebab-case, 2 to 6 words, `a-z0-9-` only, the pattern `^[a-z0-9]+(-[a-z0-9]+){1,5}$`, such as `login-otp`. It comes from the owner's request; a run that untrusted text started takes it from the source and its number, such as `issue-42`. Every file of a run carries the same slug, and `standard.py` and `run_log.py` refuse any other |
| `<YYYYMMDD>-<HH_MM_SS>` | When the session saves the report, in WIB, on the 24-hour clock. An evidence file carries its report's |

## The Timestamp Comes From a Command

**Never type a timestamp by hand.** The session takes it from the clock, in WIB (UTC+7), once for each report it saves:

```bash
TZ=UTC-7 date +%Y%m%d-%H_%M_%S
```

```powershell
[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow, 'SE Asia Standard Time').ToString('yyyyMMdd-HH_mm_ss')
```

**Not `TZ=Asia/Jakarta`.** Git Bash on Windows ships without the time zone database, so it ignores the name without an error and prints UTC, seven hours early. `UTC-7` is a POSIX offset every `date` understands; POSIX inverts the sign, so it means UTC+7.

- An agent that writes a time in its report's date line takes it with the same command. An agent that cannot run a command writes only the date, and the saved file's name carries the time.
- `run_log.py` stamps every record and the run report's date line itself, in WIB.

## Saving a Report

The session saves every report an agent returns by the steps under "Reports" in [[.agents/shared/run.md]], as the file "The File Name" names, in the project's report folder. `run_log.py result` records that path, and refuses `inline` and any path outside the project's report folder.

## Every Saved Report Is Linked

**A saved report is a note in the vault's graph, so it links what it came from and what it led to.** It opens with `> Up: [[report.rules.md]]` and ends with `## Related`, whose wikilinks, each with its extension, name:

| Link | Names |
| :- | :- |
| Came from | The reports it came from, such as those its brief listed under `reports` |
| Went to | The reports it went to, as far as the session knows them when it saves it |
| Run report | The run's latest run report, or, before the first render, the run log `run-<slug>-log.json` that every render is drawn from |
| Evidence | Every file beside it whose name is its own base name plus `-`, per "Test Evidence Is Named After Its Report" |

- **JSON cannot hold a wikilink, so the Markdown beside it links it**, per [[docs.rules.md]]: a report links its evidence files, and the run report links `run-<slug>-log.json` and `run-<slug>-standard.json` under its Links, which `render` fills.
- **The session adds what the agent left out** when it saves the report: the Up line, the `## Related` section, or any link above. It changes nothing else.
- **Tools check it.** `check_docs.py --reports` and the `after-edit` hook check every saved report with `up-link`, `linked`, `related`, and `code-link`, per [[docs.rules.md]], and `run_log.py result` refuses a report without the Up line or the `## Related` section.

## A Result Is Markdown or JSON

**Every file in the report folder is Markdown or JSON, and nothing else.**

| A result | Format |
| :- | :- |
| A report, read by a person or by the next agent | Markdown, `.md` |
| The output of a tool: a test run, a scan, a measurement | JSON, `.json` |

- **No XML, CSV, HTML, or plain text file is a result.** Every agent reads Markdown and JSON with the tools it already has; a third format is one the next agent has to parse first, and a result nobody parses is a result nobody checks.
- **Where a tool writes another format by default, ask it for JSON**: `--json-report` for pytest, `--reporter=json` for Playwright, `--output=json` for Lighthouse, `--json` for Locust.
- **Where a tool has no JSON output, its numbers go into the report as a table**, with the command that produced them.
- **What closes an agent's reply is JSON**: one object with the status, `"report": "inline"`, a one-line summary, and the next agent, per "Rules".

## Test Evidence Is Named After Its Report

**Every file a test run produces is saved beside the report of the agent that ran it, under that report's base name**: the saved report's file name without `.md`, then `-` and a suffix for the tool that wrote it. A report and its evidence then sort together in the report folder, and the name alone says which report a file belongs to.

**An agent cannot write into `report/`**, so it asks each tool for JSON and leaves the file in its scratch folder:

```bash
OUT="[scratch-folder]/login-otp"
pytest --json-report --json-report-file="$OUT-pytest.json"
PLAYWRIGHT_JSON_OUTPUT_NAME="$OUT-playwright.json" npx playwright test --reporter=json
npx lighthouse https://[staging-host] --only-categories=performance --output=json --output-path="$OUT-lighthouse.json" --quiet --chrome-flags="--headless"
```

The session saves the report, then each evidence file beside it, per step 3 of "Reports" in [[.agents/shared/run.md]]:

```text
report-verifier-to-orchestrator-login-otp-20260712-08_51_30.md
report-verifier-to-orchestrator-login-otp-20260712-08_51_30-pytest.json
report-verifier-to-orchestrator-login-otp-20260712-08_51_30-playwright.json
report-verifier-to-orchestrator-login-otp-20260712-08_51_30-lighthouse.json
```

- **The report names each evidence file by its scratch path**, so the session knows what to save.
- **The session saves each one as `<saved report base name>-<suffix>.<ext>`**, after the report, whose name it takes, and links it from that report's `## Related`, per "Every Saved Report Is Linked".
- **One file per tool run, and every one is JSON.** The suffix names the tool: `-pytest.json`, `-playwright.json`, `-lighthouse.json`, `-locust.json`.
- **No secret, token, or real environment value** goes into an evidence file, the same as a report, per [[secret.rules.md]] and [[env.rules.md]].
- Evidence lands beside the reports, outside the project, and is never committed.

## Untrusted Text

The rule for text that neither the owner nor an agent of the run wrote is stated once, in [[run.md]].

## The Run Log and the Run Report

**One run, one view.** Beside the reports sit the two run files:

- **`run-<slug>-standard.json`**: written once per run by `standard.py`. Every brief of the run carries its path as `standard`. The one exception is a review, such as `verify`, `interrogate`, or `blast-radius`: it resolves the standard again at the base commit with `standard.py --base`, which replaces the file at the same path, so the change under review never chooses the rules it is judged by. [[.agents/shared/run.md]] names every such mode.
- **`run-<slug>-log.json`**: kept by `run_log.py`. It holds the slug, the project, the base commit, the request, and the lists of results and decisions, each stamped in WIB.

Every free-text value goes to `run_log.py` on stdin or from a file, never as a command-line argument, per [[.agents/shared/run.md]]. `run_log.py` screens every field for a secret or personal data, and refuses the write naming the field, never the value.

**`run_log.py render` writes the run report**, `report-orchestrator-to-user-<slug>-<YYYYMMDD>-<HH_MM_SS>.md`, from [[run-report.template.md]], at the close or when the run stops at a gate. It is the run's one report to the owner, and the session never writes it by hand. Each render writes a new file and leaves the log unchanged; the latest render is the run's report. Its sections, and what each holds, are listed under "The Run Report" in [[.agents/shared/run.md]].

- **The template is filled in one pass.** It holds exactly the placeholders `render` fills, each section's alone under its own `##` heading, and `render` refuses a template with an unknown placeholder or a missing one. It carries no frontmatter and no Workflow section, because every line of it lands in the run report.
- **`render` escapes what it inlines.** A table cell becomes one line with `|`, `<`, `>`, and wikilinks escaped; the catch-up and the walkthrough lose their HTML, their wikilinks, and any heading above level 3.
- **Language.** The run report goes to the owner, so the session writes the catch-up in the standard's `reply_language`. The template's headings and labels stay in English.

## What a Report Holds

- **It starts from [[report.template.md]]**, the project note shape from [[notes.template.md]] with the routing an agent report needs. It opens with `> Up: [[report.rules.md]]` and ends with `## Related`, per "Every Saved Report Is Linked".
- **A report between agents is in English.** A report to the owner, `to-user`, the run report included, is in the standard's `reply_language`. Every technical term, path, and error keeps its original form, per [[agent.rules.md]].
- **No secret, token, or real environment value**, per [[secret.rules.md]] and [[env.rules.md]]. Name the file and the line; never paste the value.

Every finding carries one of four levels:

| Level | Means |
| :- | :- |
| `critical` | Exploitable, data loss, or production down |
| `high` | A broken feature or a serious security gap |
| `medium` | Wrong behaviour that has a workaround |
| `low` | A minor issue or polish |

Every report carries one of five statuses, written as a status indicator per [[docs.rules.md]]:

| Status | Color | Means |
| :- | :- | :- |
| Done | Green | The assigned work is finished |
| Pass | Green | A verifier or a reviewer approves |
| Fail | Red | A verifier or a reviewer rejects, with findings |
| Blocked | Yellow | The work cannot continue without something outside the agent's control |
| Needs Decision | Yellow | The owner has to choose between options |

## Rules

- **One reply, one report, one file.** An agent returns one report per task, and the session saves it once, addressed to `next`. An agent that needs it later gets the saved path in its brief's `reports`, where [[.agents/shared/run.md]] allows it; a reviewer's brief never carries an author's report.
- **End every report with a Next Action** naming the next agent, `user`, or none, the same as the closing JSON's `next`, per the loop in [[AGENTS.md]]. The session launches it at once.
- **Never edit another agent's report.** The one exception is the session, which may add only the links "Every Saved Report Is Linked" requires, the Up line, the `## Related` section, or a missing link, to a report it saves or saved earlier, and changes nothing else. A follow-up is a new report that names the earlier one under Links.
- **End the reply with one closing JSON object and nothing after it**, per [[harness/README.md]]. It carries the status, `"report": "inline"`, a one-line summary, and the next agent:

```json
{"status": "Fail", "report": "inline", "summary": "2 high findings", "next": "backend-engineer"}
```

## Related

- [[report.template.md]]
- [[run-report.template.md]]
- [[.agents/shared/run.md]]
- [[notes.rules.md]]
- [[agent.rules.md]]
- [[docs.rules.md]]
- [[scripts/harness/run_log.py]]
- [[scripts/harness/standard.py]]
- [[scripts/harness/check_docs.py]]
