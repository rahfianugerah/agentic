> Up: [[../SKILL.md]]

# Infrastructure

How `backend-engineer` builds one infrastructure task, prepares and runs a release, and answers a Fail report. An agent whose brief names this file as `procedure` follows the section its `goal` names, step by step, and keeps every rule of its own agent file. The platform, the build tool, the registry, the region, and the commands are the ones the project's `deploy.rules.md`, `deploy.cloud.md`, and `stacks.rules.md` name. Where the standard lists one of those names under `missing`, follow the project's own deploy files, and say so in the report.

## The Infrastructure Build

**Followed by `backend-engineer` in the `infra` mode.**

1. **Read the task whole**: the brief, the design report it lists, and the requirement codes. Every acceptance code must be checkable from what you will build. An ambiguous one is a question for the owner, returned as `Blocked` with `next` set to `user`, never a guess.
2. **Place the workload** in the table of `deploy.rules.md` that says what runs where: a service answers a request, a job runs to completion on its own, and some work does not run on the platform at all. A workload the table does not cover is a question for the owner, returned as `Blocked` with `next` set to `user`.
3. **Find what is there.** Search the project's code map, then the repository, for its image definition, its ignore file, its pipeline file, its runbook, and its example environment files, and follow their shape. A new file starts from the template the standard names for it. A template the standard lacks is never invented, and the report says so.
4. **Write the smallest change that meets every acceptance code**, in the files `paths_allowed` names, in the order of `smallest-change.md` in this folder, keeping every rule in the Do section of your agent file.
5. **Check the second ceiling.** The instance cap times each instance's connection pool stays inside the database's connection limit, per `deploy.rules.md`. Write the arithmetic into the report.
6. **Name what the owner must create**: each variable and secret the change needs, by name only, and the exact commands that create or mount a secret, with `[VALUE]` placeholders, in one fenced block.
7. **Check locally.** Build the image where the build tool is installed, or parse every pipeline and configuration file the task touched. Record the command and its outcome as a fact. Deploy nothing.
8. **Report** for the agents after you: each acceptance code with the file and line that meet it, the required variable names, the local check and its outcome, and the owner's commands.

## Automations

**Followed by `backend-engineer` in the `automation` mode**, for work that runs on its own inside the project, per `automation.rules.md`.

1. **Place the code** where `automation.rules.md` says: in the folder of the source it reads, deployed apart from the service, and named per its table.
2. **Keep it private.** It is invoked only by the host's own account, never public, and it carries only the values and keys of the source it reads.
3. **Read the source through its API**, never its database. No automation holds a connection string.
4. **Make a rerun converge.** It retries, so a second run from any point the last one stopped at ends in the same state, and a part sent to a recipient carries a key, so it lands once.
5. **Ship it switched off**, with a force stop. It runs first against a test target, answers `defer` when its data is not ready rather than waiting, and writes no production data of another system on a test run.
6. **List the release steps for the owner** in the report: run it in the test target, read the result, set the schedule and the real target, then release. Each step is the owner's.
7. **Check and report**, as steps 7 and 8 of "The Infrastructure Build".

## The Runbook

**Followed by `backend-engineer` in the `runbook` mode.**

1. **Copy the standard's `deploy.cloud.md`** to where the standard says each project keeps its own, and keep every section number, so any two projects compare line for line.
2. **Fill in the real names**: the project, the service, the region, the registry, each job, and each variable and secret name, from the owner or from the project's own files. Never a real value: each value stays a `[VALUE]` placeholder.
3. **Keep a section that does not apply**, with its number and one line saying why.
4. **List the required variable names** in the deploy section of the project's `README.md`.
5. **Report** the sections filled, each name still `To be confirmed`, and every command the owner runs once, such as creating a secret.

## The Deploy

Two launches, each its own task with its own saved brief. The owner's yes sits between them.

**The release of an APK follows `release.rules.md` in place of a runbook.** Prepare returns the notes, the bump, and the commands for the local tag, the signed build, the APK checks, the draft, and the publish. The owner then builds the APK, tries it, and says yes to the version, with the result of the update on their phone and, for a first release, the certificate digest. The Release launch quotes those two, runs every other APK check first, and a failed one ends it `Blocked` with the tag still local. Only then does it push the tag, create the draft, compare it with the approved notes, and publish. There is no rollback: a wrong release gets the next PATCH.

### Prepare

**Followed by `backend-engineer` in the `deploy` mode, before the owner's yes.** It changes nothing deployed.

1. **Confirm the change is ready.** The brief's `reports` show the change passed verify, the project's runbook exists, and the files meet the Definition of Done of `deploy.rules.md`. Anything missing ends the launch `Blocked`, naming it.
2. **Order the release** from the runbook's release section: the migration job first when the release carries a migration, then the build and the deploy, each with the exact image tag. A release that a push starts, such as a trigger on a branch, is a push: say so, and write no deploy command.
3. **Write the check**: the runbook's verify step and the health endpoint, with the answer each must give.
4. **Write the rollback** from the runbook's roll-back section: the command that moves traffic back to the revision or version serving now. Find its name with a read that prints no environment value. A rollback never downgrades a migration.
5. **Keep secrets apart.** A command that creates, changes, or mounts a secret goes in its own fenced block, for the owner to run before the release.
6. **Return** `Done` with `next` set to `user`, with the release commands, the check, and the rollback in fenced blocks, in order.

### Release

**Followed by `backend-engineer` in the `deploy` mode, after the owner's yes.** The brief's `acceptance` quotes the yes, the approved commands, the check, and the rollback.

1. **Run exactly the approved commands**, in their order, and nothing else. A command that differs from the approved text waits for a new yes.
2. **Never run a secret command**, even one the brief quotes. It is the owner's.
3. **Run the check**, and record each outcome, never an environment value.
4. **On a failed check, roll back and stop.** Run the approved rollback, then the check again. No retry and no second deploy. Put the failed output first in the report, and return `Blocked` with `next` set to `user`.
5. **Report** each command with its outcome, the revision or version now serving, and the check's result. A release whose check passed returns `Done` with `next` set to `user`.

## Infrastructure Fix Round

**Followed by `backend-engineer` in the `fix` mode, on an infrastructure change.** The failing report's path is in `reports`.

1. **Read each listed item**: its file, its line, and what the reviewer saw.
2. **Find each item's cause.** A failing build or a failed check is a bug: fix the first wrong setting, never by loosening the check, raising a limit, or adding a retry.
3. **Fix only the listed items.** An item you disagree with is a question for the owner, returned as `Blocked` with `next` set to `user`, never a silent skip. Another problem you notice goes into the report, unfixed.
4. **Check locally again**, as step 7 of "The Infrastructure Build".
5. **Report** each item with its cause, its fix, and the file and line, and set `next` to the reviewer whose Fail it answers.

## Related

- [[../SKILL.md]]
- [[citations.md]]
- [[.agents/agents/backend-engineer.md]]
