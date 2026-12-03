> Up: [[../SKILL.md]]

# Help

The `help` mode answers a question about agentic and hands the owner a prompt to send. It never starts the work: the owner asked how, and a run spends real tokens, so the owner sends the prompt. A message that asks for work, such as "fix this bug", is not a help question. It is the `run` mode.

## Steps

1. **Find the need** in the message. When it is still unclear, ask one question with four choices, then answer only the one picked: set up agentic, word a request, pick a command, or fix a run that went wrong.
2. **Check the state that changes the answer**, and mention it only when it does:
   - `python "$HOME/agentic/scripts/harness/sync_agents.py" --check` fails: the install is out of date, and the `setup` mode fixes it.
   - No `verification/` folder in the project: nothing drives the app the way a user does. Mention `/agentic-qa-engineer app-check` when the question is about proving a change works.
3. **Read the file the answer comes from** before quoting it, and trust it over this map when they disagree.
4. **Reply** with the answer first, then at most one prompt in a `text` block, then the file the answer came from.

## Pick a Role Command

| The owner wants to | Command |
| :- | :- |
| Run anything that needs more than one agent | `/agentic-orchestrate` |
| Be caught up, or hear the last reply in plain words | `/agentic-orchestrate catch-up`, `plain` |
| Install agentic, or set the model for each tier | `/agentic-orchestrate setup` |
| See what a project's standard names and lacks, and set it up | `/agentic-orchestrate fit` |
| Add an engineer command with its one agent, or a skill inside an engineer, on the owner's request | `/agentic-create-agent engineer`, `skill` |
| Turn a request into requirements | `/agentic-analyst intake` |
| Order requirements that already exist into tasks, or write a PRD or an SRS | `/agentic-project-manager plan`, `prd`, `srs` |
| Check the goal was understood before anything starts | `/agentic-analyst restate` |
| Get a prompt rewritten deeper, not bigger, before sending it | `/agentic-analyst sharpen` |
| Learn the expert words for what is being built | `/agentic-analyst reframe` |
| Know how a library or an API behaves, or find prior art | `/agentic-analyst research` |
| Know how code works, why it is shaped so, or hear it explained plainly | `/agentic-analyst research how`, `why`, `teach` |
| Recover past work on a topic, or see where the project stands | `/agentic-project-manager recall`, `status` |
| Settle a security finding, a third failed fix round, or two agents who disagree | `/agentic-project-manager decide` |
| Settle a module shape, an API, or a data model | `/agentic-analyst design` |
| Keep a design true while the build fills it in | `/agentic-analyst follow` |
| Get several designs and graft the best parts | `/agentic-analyst arena` |
| Draw a flow's states and find the ones nothing handles | `/agentic-analyst statechart` |
| Turn a directory boundary into lint rules | `/agentic-analyst boundaries` |
| Stop agents repeating the same mistake | `/agentic-analyst correct` |
| Build one task, fix a bug test-first, or fix the items of a Fail report | `/agentic-backend-engineer build`, `bug`, `fix`, or the same on `/agentic-frontend-engineer` |
| An infrastructure task, an automation, a deploy runbook, a release after the owner's yes, or the items of a Fail report | `/agentic-backend-engineer infra`, `automation`, `runbook`, `deploy`, `fix` |
| Explore a dataset, build a data pipeline or a model, and evaluate it | `/agentic-data-scientist explore`, `build`, `evaluate` |
| Run every check in the foreground, with no agent | `/agentic-verify` |
| Have a diff reviewed independently, by the code reviewer and then the security engineer | `/agentic-review` |
| Pick the kinds of test a change needs, or write them | `/agentic-qa-engineer matrix`, `tests` |
| Have a diff attacked, keeping only the findings a run proves | `/agentic-code-reviewer interrogate` |
| Know what a small diff could break outside itself | `/agentic-code-reviewer blast-radius` |
| Vet a measured number before it is reported | `/agentic-code-reviewer measure` |
| Check a property tests rarely reach, or bring that check in line with changed code | `/agentic-qa-engineer formal`, `formal maintain` |
| Leave a check that drives the app the way a user does, or keep it true after the app changed | `/agentic-qa-engineer app-check`, `app-check maintain` |
| A security design check, a review, an audit, or a `SECURITY.md` | `/agentic-security-engineer design-check`, `review`, `audit`, `security-md` |
| Review a diff, clean out slop, weigh a pull request's bot comments, walk a reviewer through a diff, or review prose | `/agentic-code-reviewer review`, `clean`, `pr`, `walkthrough`, `prose` |
| Read a folder or the whole project for bugs, load problems, and code that should not exist, ranked | `/agentic-code-reviewer audit` |
| List the deferral markers a project's code carries | `/agentic-project-manager debt` |

**Close calls:**

- `research how` says what the code does, `why` says the reasons, and `teach` runs one or both and explains the result plainly.
- `arena` gives several analyst launches the same design brief and grafts the best parts. A race in the `run` mode builds one task several times and keeps the candidate the reviewers pass, per [[playbooks.md]].
- `interrogate` reviews the diff. `blast-radius` looks for breakage outside it. `audit` reads a whole folder, and `review` only a diff.
- A small change is a habit of every build agent, per `smallest-change.md`, never a mode to switch on. Ask for it in a request: "the smallest complete change".
- `recall` rebuilds context across past runs. `catch-up` covers this run since the owner's last message. Resuming one run reuses its slug.

## Word a Request

A good request carries up to five things, each in a sentence:

- **The goal**: what is wrong, or what the owner wants.
- **The done check**: something that passes or fails. "Make it better" and "work on it for an hour" are not checks.
- **The proof to see**: the real command output, the stored value, or the number before and after.
- **What is already known**: a symptom, a repro step, a log line, or a link.
- **The real constraints**: "reproduce first", "don't change any code yet", "zero behaviour change", or "let me review the plan".

```text
/agentic-orchestrate the csv export drops its last row since yesterday's deploy. reproduce first, then fix. done means the 60k-row fixture exports every row. show me the row counts before and after.
```

Leave out the how, so the agents can find a better path, and leave out a theory of the cause at first, since a stated guess narrows the search. For a noisy report, ask for a restatement before anything is built, with `/agentic-analyst restate`. In a long session, "new task" starts a fresh match instead of continuing the last one.

**Pitfalls:**

- Listing commands in a request. The playbook already orders them, and a hand-written order drops steps.
- A finish condition that is a duration, or that nothing can check.
- Taking the first design. Ask for `arena` when a design is costly to reverse.
- Parallel agents in one worktree. They overwrite each other.
- Trusting a number nobody vetted, or a success claimed from a green build. Ask for the real command, flow, or stored value.
- Accepting every review comment. `interrogate` keeps only the findings a run proves.
- Correcting the same mistake by hand twice. `correct` makes it a check.

## Steer With a Principle

A principle's name redirects a run in one phrase, such as "apply prove it works: show me the real output". Each role applies the principles in its row, and a decision names the one it follows.

| Principle | What it steers | Applied in |
| :- | :- | :- |
| Laziness Protocol | The smallest change, and deletion first | `/agentic-code-reviewer` |
| Smallest Complete Change | The first option that fully works, and every caller the change reaches | The four build roles, per `smallest-change.md` |
| Minimize Reader Load | Fewer layers and less hidden state | `/agentic-code-reviewer` |
| Foundational Thinking | Core types and data shapes before logic | `/agentic-analyst` |
| Redesign from First Principles | A new requirement, designed in as if it had always been there | `/agentic-analyst` |
| Exhaust the Design Space | Competing prototypes where nothing sets a precedent | `/agentic-analyst` |
| Model the Domain | One structure in place of scattered conditions | `/agentic-analyst` |
| Boundary Discipline | Validation at the boundary, trusted types inside | `/agentic-analyst` |
| Separate Before Serializing Shared State | Remove the sharing before adding coordination | `/agentic-analyst`, and the fan-out rule of the `run` mode |
| Make Operations Idempotent | Retries that end in the same state | `/agentic-backend-engineer` |
| Migrate Callers Then Delete Legacy APIs | Migrate and delete in one wave | `/agentic-backend-engineer` |
| Type System Discipline | Illegal states that cannot be written | `/agentic-backend-engineer` |
| Experience First | The user's result over convenience | `/agentic-frontend-engineer` |
| Subtract Before You Add | Dead weight removed before building on it | `/agentic-frontend-engineer` |
| Fix Root Causes | The first wrong state, found before any fix | The `bug` mode of both engineer roles |
| Prove It Works | The real artifact, never a proxy | `/agentic-code-reviewer` |
| Test Behavior, Not Implementation | Tests that fail when behaviour breaks, and only then | `/agentic-qa-engineer` |
| Explain the Number | What limits a measured number, before it is trusted | `/agentic-code-reviewer measure` |
| Sequence Work into Verifiable Units | Small units, each checked before the next | `/agentic-project-manager` |
| Build the Lever | A script that does or proves the work, which a reviewer reruns | `/agentic-create-agent` |
| Encode Lessons in Structure | Advice given twice becomes a check | `/agentic-create-agent`, `/agentic-analyst correct` |
| Outcome-Oriented Execution | A goal stated as an outcome, and its check | Every brief, per `run.md` |
| Guard the Context Window | Search before reading, paths over text | `/agentic-orchestrate` |
| Never Block on the Human | Only gated work waits | `/agentic-orchestrate` |

## Fix a Run That Went Wrong

| Symptom | Fix |
| :- | :- |
| A role command does not appear in another project | `setup`: run the user-scope sync, then start a new session |
| A new model choice had no effect | The model map applies to new sessions. Start one |
| Runs cost more than expected | Lower the budget in the request, or give the `build` and `fast` tiers cheaper models through `setup`. Save the full loop for work that needs it |
| Parallel agents overwrote each other | Give each its own worktree. No two briefs share a path |
| The reply claims success from a green build | Ask for the real command, the flow, or the stored value |

## Related

- [[../SKILL.md]]
- [[playbooks.md]], [[setup.md]]
- [[.agents/skills/README.md]]
- [[AGENTS.md]]
- [[scripts/harness/sync_agents.py]]
