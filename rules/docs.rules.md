---
tags:
  - kind/rule
  - layer/docs
  - topic/workflow
---

> Up: [[README.md]]

# Documentation Standard

> [!important]
> Every document starts from its template in [template/](../template/), keeps that template's section order, and passes `scripts/harness/check_docs.py`. The rules the script checks are listed once, in "Checked by Script"; the rest of this file is what a script cannot judge.

## Core Requirement

Documentation is written for a competent engineer who does not know this project, usually the author six months later. It explains this project, never a tool the reader can look up.

- **Short, dense, and complete.** Every fact the reader needs is there once, and nothing else is, per "Short, Dense, Complete".
- **Plain language, no filler.** Short sentences, active voice, one idea per sentence. Delete "basically", "simply", "just", "in order to", and "it should be noted that". "Simply" is false whenever the thing is not simple.
- **Examples over adjectives.** Show the command that ran, the error it printed, and the real value. "Fast", "robust", and "easy" give the reader nothing to check.
- **Documentation lives next to the code it describes**, in the same repository, and changes in the same commit as that code.
- **No emoji decoration**: no emoji, no shortcode such as `:rocket:`, and no symbol used as one, such as a check mark, a cross, or a star as a bullet. Emphasis is bold, a warning is a callout per [[callout.rules.md]], and a status is a status indicator.
- **Every output is in English**, per "Language".
- **The work is attributed to the owner**, and an AI's help only by the commit trailer, per "Attribution".

## Workflow

```mermaid
flowchart TD
  A["A document to write"] --> T["Start from its template"]
  T --> W["Write in plain language, with real values"]
  W --> X["Cut every sentence the reader would not miss"]
  X --> S["Run check_docs.py"]
  S --> P{"Exit 0?"}
  P -->|No| W
  P -->|Yes| D{"Definition of Done holds?"}
  D -->|No| W
  D -->|Yes| C["Commit with the code it describes"]
```

## Short, Dense, Complete

**The number of facts sets the length, never the words around them.** A document is too long when a sentence can go and the reader loses nothing, and too short when the reader has to ask or guess.

| Keep, always | Cut, always |
| :- | :- |
| A command, a real value, a default, a unit, a limit, an error text | A sentence that restates the heading, the command, the code, or the line above |
| A precondition, a warning, a security or data-loss effect | An introduction beyond the lead paragraph, a transition, a closing summary, praise |
| The why of a decision, in one sentence, and what a template asks for, such as a version table | How the text or the code came to be. It belongs in the commit, the pull request, or a memory note. Only a document written to explain a decision holds its history and alternatives |
| One example per behaviour | A second example of the same behaviour |
| A link to the document that owns a fact | The same fact explained again here |

1. **One paragraph makes one point, in at most three sentences and 60 words**, and a sentence stops at about 25 words. A list item and a table cell have the same 60-word limit.
2. **Open with the answer, in technical terms**: the name, the number, the unit, the exact error. Not "may take a while" but "times out after 30 s with `504`".
3. **Use the densest form.** Facts with the same attributes are a table, steps are a numbered list, a branching flow is a diagram. Prose is for a reason.
4. **An edit replaces, it never appends.** A new feature changes the rows and sentences it touches. A document that gains a paragraph per feature has become a change log.
5. **Move detail, never squeeze it.** What does not fit goes to the document that owns it, and one line with a link stays behind.
6. **Read it once more before saving, only to delete.** For each sentence, ask what the reader can no longer do without it. If the answer is nothing, delete it.

```text
Long, 46 words: Before you get started, you will need to make sure that the database is running, because the application connects to it when it starts up, and if the database is not running then the application will not be able to start and will show an error.
Dense, 15 words: Start the database first. Without it, the API exits with `connection refused` on port 5432.
```

Code follows the same rule, with its own limits, per "Documentation in Code" in [[codes.rules.md]].

## Checked by Script

[[scripts/harness/check_docs.py]] enforces every rule in this table, and the `after-edit` hook runs it on each changed file inside agentic, saved reports included. Run it by hand with `--changed`, `--all`, `--reports`, or a list of paths, which may lie in another project. A rule in this table is not repeated below.

| Rule | Check |
| :- | :- |
| No em dash (U+2014), no en dash (U+2013) used as punctuation, no smart quote (U+2018, U+2019, U+201C, U+201D), no Unicode arrow, and no emoji or pictograph. It applies everywhere, fenced code and Mermaid labels included. Write `-`, `"`, `>`, and `<` instead, so a flow reads `Client > API > Database` | `banned-char` |
| No trailing whitespace | `trailing-whitespace` |
| One paragraph is one line, and so is one list item. Markdown reflows a paragraph anyway, and a wrapped one turns a one-word change into a rewritten paragraph in the diff | `hard-wrap` |
| A project document, which is one without `tags`, has at most 60 words in a paragraph, a list item, or a table cell, and at most 2,000 words outside code and tables. `SRS.md` and `PLAN.md` have no total, because they grow with the requirements. In a vault document with `tags`, a reviewer judges the length | `length` |
| One blank line between blocks, never two | `blank-lines` |
| Every fenced code block carries a language tag | `fence-language` |
| No horizontal rule in the body. Headings already divide, and the frontmatter delimiters are the only `---` allowed | `horizontal-rule` |
| At most three callouts per document. [[callout.rules.md]] owns the types and is itself exempt | `callout-limit` |
| A status indicator is exactly `<code style="color: green">`, with `yellow` or `red` as the only other colors | `status-indicator` |
| Tags come from the closed lists under "Tags": exactly one `kind/`, at most two `topic/`, and `project/` only on a journal | `tags` |
| A tagged document has `> Up: [[...]]` as its first line after the frontmatter | `breadcrumb` |
| A rule, component, runbook, or template has a `## Workflow` section holding a `mermaid` diagram | `workflow` |
| Every `[[wikilink]]` names a file in the vault and carries its extension. Links into `memory/`, `graph/`, `pattern/`, and `report/` are skipped | `wikilink` |
| A document wikilinks each code, config, or data file of the vault it names in code, such as a `.py`, `.json`, `.xml`, or `.toml` file, by its path and extension, such as `[[scripts/harness/check_docs.py]]`, in the text or under `## Related`, so the graph shows what the document is about | `code-link` |
| A saved report links every file beside it whose name is its own base name plus `-`, because a JSON or XML file cannot hold a wikilink, per [[report.rules.md]] | `code-link` |
| A saved report, a `report-*.md` file under `report/`, opens with exactly `> Up: [[report.rules.md]]`, holds a wikilink, and ends with a `## Related` section that holds wikilinks, per [[report.rules.md]] | `up-link`, `linked`, `related` |
| A project document's Table of Contents links every `##` heading, and every entry names one | `toc` |
| No filler outside a quotation: "basically", "simply", "in order to", "it should be noted that" | `filler` |
| A count badge in the vault `README.md` equals the files it counts. `Rules`: every `.md` in `rules/`. `Security`: every `.rules.md` in `security/`. `Components`: every `.md` under `component/`. `Templates`: every `*.template.*` under `template/` and `cloud/`. `Agents`: every `.md` in `.agents/agents/`. `Skills`: every `SKILL.md` in `.agents/skills/`. `README.md` is never counted | `badge-count` |

- Generated files under `.claude/` and `.codex/` get `banned-char` only.
- Agent and role files under `.agents/`, and the root `AGENTS.md` and `CLAUDE.md`, get `banned-char`, `wikilink`, `code-link`, `linked`, and `up-link`, which asks for a `> Up: [[...]]` first body line. `.agents/` also gets `engine-link`, per [[harness/README.md]].
- A saved report gets the saved-report row and `code-link`. `memory/`, `graph/`, and `pattern/` are never checked.
- A new mechanical rule goes into the script and this table in one commit, and `--self-test` still passes.

## Language

Every output is in English: documents, headings, comments, commits, identifiers, and reports. A request may arrive in another language; the answer is English.

- **An existing project already written in another language keeps it.** A half-translated repository is worse than either language, so a repository has one language, and a document never mixes two.
- **Converting a repository is one deliberate pass over all of it**, in one change, never file by file.
- **Code is always English**, whatever the documentation uses: identifiers, comments, docstrings, commit messages, and branch names, per [[codes.rules.md]] and [[commit.rules.md]].
- **Two things follow their audience instead.** A `docs/PRD.md` follows its readers, per [[prd.rules.md]], and interface text follows the product's users, per [[stacks.rules.md]].
- **A technical term keeps its original form**: a library, a command, a file name, a field, a route.
- **Dates are absolute**, `YYYY-MM-DD`, in Western Indonesia Time (WIB, Asia/Jakarta). A note's date line keeps its own form, per [[notes.rules.md]].

## Attribution

**The work is attributed to the owner.** The one exception is the AI co-author trailer a commit an AI helped make ends with, per [[commit.rules.md]]. Otherwise, no AI or tool is named as an author, co-author, or generator in a commit message, a pull request, code, a comment, a file header, or a document.

- No "Generated with", "created with", or "written with" line.
- No co-author trailer naming a tool or a model other than that one. A human collaborator's trailer is governed by [[commit.rules.md]].
- No session link, and no tool-specific marker or watermark in a generated file.

[[scripts/harness/check_attribution.py]] and the `commit-msg` git hook enforce it.

**Citing the source of an idea is not attribution, and it is expected.** The README of `rules/`, of `security/`, of `.agents/agents/`, and of `.agents/skills/` carries a `## Citations` section with one BibTeX entry per item:

```bibtex
@misc{conventionalcommits,
  title = {Conventional Commits 1.0.0},
  author = {Conventional Commits},
  url = {https://www.conventionalcommits.org/en/v1.0.0/}
}
```

## What Every Project Documents

| File | Holds |
| :- | :- |
| `README.md` | What it is, how to run it, what it needs. The only file most readers open |
| `docs/PRD.md` | The problem, the users, the goal, and the non-goals, per [[prd.rules.md]] |
| `docs/SRS.md` | The numbered, checkable requirements, per [[srs.rules.md]] |
| `docs/PLAN.md` | The timeline, the features with owner and status, and the done log, from [[plan.template.md]] |
| `API.md` | The endpoints, if the project has any |
| `MODEL.md` | The model card, if the project trains one |
| `.env.example` | Every variable name with a placeholder, per [[env.rules.md]] |
| `LICENSE` | `Proprietary`, or the full published license, from [[license.template.md]] |
| `CODE_OF_CONDUCT.md` | How people behave in the project, from [[code-of-conduct.template.md]] |
| `SECURITY.md` | The project's security profile, and how to report a vulnerability privately, from [[security.template.md]] |
| `CONTRIBUTING.md` | How to set up, branch, commit, and open a pull request, from [[contributing.template.md]] |

The last four are required in every repository, per [[repository.rules.md]], and carry no badge row; only `CONTRIBUTING.md` is long enough to need a Table of Contents. A project that needs a twelfth document usually needs a shorter README.

**An agent report is not a document.** It lives in `~/agentic/report/<project>/`, never in the project, and is never committed, per [[report.rules.md]].

**Release notes are not a file.** They live on the GitHub release, from the template in [[release.rules.md]], and no `CHANGELOG.md` repeats them.

## The README Is the Contract

A reader goes from a clone to a running project using only the README, or the README is incomplete. Required, in this order:

1. Title, then the badge row per [[badge.rules.md]].
2. One paragraph: what this is and why it exists.
3. Setup: the exact commands, including environment activation, in a block that pastes whole.
4. Usage: the smallest example that does something real.
5. Configuration: the variable names, never a real value.
6. Project structure, if the layout is not obvious.

## The Shape of a Project Document

A project document (a README, `API.md`, `MODEL.md`, `docs/PRD.md`) opens with the title, the badge row, the lead paragraph, and the Table of Contents, in that order. **It carries no YAML frontmatter and no `---` at all**; frontmatter belongs to vault documents.

- **The lead paragraph says what it is in one line, then why it exists**, with the claim that matters in bold. The why is the part nobody can rebuild from the code.
- **The Table of Contents is a numbered list of links to the `##` headings**, directly under the lead paragraph, updated in the commit that adds or renames a section. A document that fits on one screen skips it.
- **A heading names the answer, not the category**: `No Chat Model`, not `Architecture Notes`; `Known Limitations`, not `Notes`.
- **A command is the one that ran**, copied from a shell, with real values where they can be shown.
- **Setup is numbered steps with a bold name**: one line saying what the step is, the block that runs, then only what the next step depends on. Say up front which steps are already done.
- **A gotcha sits directly under the command that triggers it**, opens in bold, and gives three things in one sentence each at most: the mechanism, the real error text, and why the behaviour is deliberate. Not in a Troubleshooting section the reader finds only after hitting it.
- **Say what is committed and what is not.** A Data section, or a row in Project Structure, marks each location "Gitignored" or "Committed".

Weak and strong lead paragraphs:

```text
Weak: A CLI that reads markdown files and writes them into a vector database.
Strong: A plug-and-play memory for coding agents. Point it at a folder of markdown and that folder becomes a brain the agent searches over MCP. **No chat model anywhere in it**: the agent asking already has one.
```

A gotcha with all three parts:

```markdown
**Step 3 comes first.** `compose.yaml` declares `.env` as required, so `docker compose up` without it fails with `env file ... not found`. That is deliberate: on its defaults, the service would quietly serve the wrong database.
```

### Known Limitations

Every `README.md`, `API.md`, and `MODEL.md` ends with **Known Limitations**: what the thing does not do and the ceiling of each part, one line each with its reason. A project with none keeps the heading and says so in one line. `docs/PRD.md` has non-goals instead, `docs/SRS.md` gives a requirement a status, and an agent entry point carries none.

```markdown
- **Only markdown is digested.** PDF, docx, and csv are not read. Convert first.
```

> [!warning]
> Never write a deviation from a vault standard in a project document. It tells every reader that the standards exist, what they require, and where the project falls short. Record it as a `decision` note in the vault, per [[memory.rules.md]]. Write an effect on users as a limitation: "a restart drops a pending job", never "deviates from the deploy standard".

## Template Usage

- Read the template before writing, and keep its section order, headings, placeholders, and scope exactly. Change a template only when the owner asks.
- Write into the template's sections, and remove instructional placeholder text once real content replaces it.
- Never add a section, appendix, summary, or note the template lacks, never remove a required one, and never invent a detail the repository does not support. A required section with little to say is one line.
- Read `.env.example` for variables, never a real environment file, per [[env.rules.md]].
- A project's `deploy.cloud.md` uses [[deploy.cloud.md]] as its template: same numbering, names, and order, with an unused section kept and marked by a status indicator.
- [[run-report.template.md]] is the one template with no frontmatter and no Workflow section, because `render` in [[scripts/harness/run_log.py]] copies every line of it into the run report, as [[report.rules.md]] states.

## Formatting

- ATX headings (`#`), with one casing style per file.
- A table for anything with two or more parallel attributes; a bullet list for items; a numbered list only for ordered steps.
- A path, a file name, a variable, a command, and a value wear backticks.
- Bold the sentence that carries the point. No wall of bold, no ALL CAPS, no macOS-specific symbol, and no decorative Unicode symbol.
- A command names the executable, never its absolute path: `python`, not a path into an environment folder. An absolute path fails on every other machine, leaks a username, and hides a `PATH` problem; fix `PATH` once instead.
- A variable that takes a path, such as `CLOUDSDK_PYTHON`, gets a placeholder like `C:\path\to\python.exe`, and a path inside the repository stays relative. Other paths follow [[path.rules.md]].
- Comments in code follow [[codes.rules.md]].

## Diagrams Are Mermaid

A diagram is a fenced `mermaid` block, never an image, ASCII art, or an export from another tool, so it diffs and changes with the code.

| Content | Mermaid type |
| :- | :- |
| A flow with branches, or an architecture | `flowchart` |
| A request crossing three or more services | `sequenceDiagram` |
| Tables and their relations | `erDiagram` |
| A record's lifecycle | `stateDiagram-v2` |
| A timeline or a rollout plan | `gantt` |

- **A vault document's workflow diagram** sits in `## Workflow`, directly after `## Core Requirement`, and draws only what its own document governs. A template places it before its copy block. A memory note, a journal entry, an agent entry point, an agent skill or persona, and a slash command carry none.
- **In a project document a diagram earns its place**: a branch, three or more parties, or related tables. A straight line of two or three steps stays a sentence.
- **Labels name the real thing**: the service, the table. Mermaid connectors such as `-->` are syntax, not formatting.

## Tags

A vault document opens with YAML frontmatter carrying its tags, then the breadcrumb. A wikilink says "read that next"; a tag says "same concern", and surfaces the file you did not know to look for.

| Axis | Values | Answers |
| :- | :- | :- |
| `kind/` | `rule`, `component`, `runbook`, `template`, `pattern`, `journal` | What this document is |
| `layer/` | `frontend`, `backend`, `database`, `infra`, `docs` | Where it applies |
| `topic/` | `security`, `accessibility`, `data`, `ux`, `state`, `workflow`, `deploy`, `memory`, `performance` | The concern it belongs to |
| `project/` | The project folder name | Which project a journal touched, per [[journal.rules.md]] |

Most documents carry one `layer/`; one that applies everywhere, such as the commit standard, carries none rather than a wrong one. The lists are closed: a new value is added to this table and to `TAGS` in `check_docs.py` in one commit, never invented in one file, because `topic/auth` beside `topic/security` splits one concern across two names.

## Status Indicators

A documented condition is marked with an HTML `code` element in one of three colors, and the text is in the document's own language.

| Color | Means |
| :- | :- |
| Green | Active, available, complete, enabled, supported |
| Yellow | Pending, partial, optional, under review, needs attention |
| Red | Not used, unavailable, disabled, failed, missing |

```html
<code style="color: yellow">Needs Confirmation</code>
```

Never color a paragraph, a heading, a command, or source code.

## Obsidian

The vault is an Obsidian vault, and so is the local memory, per [[memory.rules.md]].

- A wikilink carries the extension, `[[commit.rules.md]]`, so it still means something outside Obsidian.
- A wikilink to a code, config, or data file, such as `[[scripts/harness/check_docs.py]]`, shows in Obsidian's graph only with **Detect all file extensions** turned on, under Settings > Files and links.
- A callout marks the one thing on a page a reader must not miss, per [[callout.rules.md]].
- Badges follow [[badge.rules.md]].

| Block | Where |
| :- | :- |
| Frontmatter | The very first line |
| Breadcrumb, `> Up: [[README.md]]` | Directly under the frontmatter |
| `## Index` | A `README.md` only |
| `## Applies To` | The end of a rules document |
| `## Related` | The end of any other document |

Update a block in place; never append a second one.

## API Documentation

When a project has an `API.md`, every endpoint path, parameter, request and response body, and endpoint-specific status code or error lives only there. The main documentation may describe the API's architecture and links to `API.md`.

## Machine Learning Documents

A `MODEL.md`, from [[model.template.md]], records what the model does and must not be used for, the data (source, version, size, split), the training setup (parameters, seed, hardware, runtime), the metrics against a baseline, and the failure modes. An experiment's result belongs in its pull request, per [[pr.rules.md]], and its durable finding in a memory note.

## When Something Is Missing

- **No template:** say so and ask for it. Never improvise one or copy another project's.
- **No information:** never guess. Write the template's placeholder, or `To be confirmed`, marked `<code style="color: yellow">Needs Confirmation</code>`.
- **No file to reference:** mark it `<code style="color: red">Not Available</code>`.

## Keeping It True

A stale document is worse than none, because it is believed.

- Update the document in the commit that makes it wrong, and delete a section about something that no longer exists.
- A code example that stops working is a bug.
- When the document and the code disagree, the code is right and the document is fixed.
- An older document over the word limits is cut in the sections a change touches, and whole only when the owner asks. The rest stays, and the report names it.
- When editing an existing document, keep what is valid, fix what is not, and remove sections added outside the template.

## Definition of Done

- `python scripts/harness/check_docs.py` exits 0 on the changed files, apart from a `length` finding in a section the change left alone or on the total of an older document, and `check_attribution.py` passes.
- Written from the right template, in its section order, in plain language with real values.
- The reader would miss every sentence the change wrote, each fact is stated once, and an edit replaced text instead of adding to it.
- A project document opens with title, badge row, lead paragraph, and Table of Contents, and carries no frontmatter.
- Every heading names its answer, and Known Limitations is present where required.
- No deviation from a vault standard is written in a project document.
- The README takes a reader from clone to running with no other source.
- No real value from an environment or configuration file, and no absolute path to an executable.
- No AI or tool attribution anywhere but the commit trailer; sources of ideas are cited where required.
- Missing information is marked, not guessed, and nothing contradicts the code.

## Conflict Resolution

1. Security and privacy requirements
2. Direct user instructions
3. The template
4. This documentation standard
5. Existing project documentation
6. General repository conventions

A direct instruction never overrides a security or privacy requirement, and never makes a banned character or format acceptable.

## Applies To

- [[project.template.md]]
- [[api.template.md]]
- [[model.template.md]]
- [[agent.template.md]]
- [[badge.rules.md]]
- [[callout.rules.md]]
- [[codes.rules.md]]
- [[env.rules.md]]
- [[prd.rules.md]]
- [[release.rules.md]]
- [[plan.template.md]]
- [[deploy.cloud.md]]
