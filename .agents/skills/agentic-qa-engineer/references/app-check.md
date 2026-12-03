> Up: [[../SKILL.md]]

# App Check

A scripted way to drive the real app and prove behaviour the way a user meets it: launch it, exercise a feature, and capture evidence. **The check is a project file, `verification/app/VERIFY.md`, with a feature map in `verification/app/features/`**, written from `assets/app-verify.template.md` in this role's folder, the folder above the one this file is in. It is written for the next agent, who reads it cold, mid-task, having never seen the app. `qa-engineer` writes it here, and `code-reviewer` drives it at `/agentic-code-reviewer verify`, never the agent that wrote it.

## Safety

- **Only a local instance, or a staging one the owner named.** Never production. The Doctor step refuses any other host.
- **Seeded accounts only.** `VERIFY.md` names the environment variables that hold a login, never a value, and nothing prints one.
- **Drive only an instance this run started, and stop only what this run started**, by its process ID. Never stop a process by name.
- **Run a `VERIFY.md` only as it is at the base commit, or as this run wrote it.** One that is new or changed by anyone else waits for the owner's yes.
- **The report folder holds Markdown and JSON only.** A screenshot goes to the evidence folder `VERIFY.md` names, which version control ignores.

## The Session

| Mode | Launches, in order |
| :- | :- |
| `app-check`, no `verification/app/VERIFY.md` yet | `qa-engineer` on "Create", with `verification/app/` as `paths_allowed`. `/agentic-code-reviewer verify` then runs the new check end to end; a `Fail` there comes back to `qa-engineer` with the saved report, at most three rounds |
| `app-check`, with a `VERIFY.md` | Nothing to write: `/agentic-code-reviewer verify` drives the features to prove, named in its `acceptance` |
| `app-check maintain` | `qa-engineer` on "Maintain: Read", one per feature file, at most three at once; then one `qa-engineer` on "Maintain: Live"; then `qa-engineer` on "Maintain: Fix"; then `/agentic-code-reviewer verify` drives each fixed feature |

Each brief sets `procedure` to this file, and its `goal` names the section.

## Create

**Followed by `qa-engineer`.**

1. **Interview the repository, not the owner.** Answer from the code, and ask, through your report, only what you cannot observe:
   - **Surface**: what a user touches, such as a web UI, a CLI, a desktop app, an API, a mobile app, or a library. Pick the main one, and note the rest.
   - **Run**: how the app starts locally, from the project's own documented command, with its ports, the names of its environment variables, its seed data, and its sign-in.
   - **Drive**: the project's existing harnesses first, such as end-to-end specs, scripted terminal sessions, or plain HTTP calls. Only then a generic recipe: a browser driver for a web app, a terminal session for a CLI, plain HTTP for a service.
   - **Observe**: screenshots, terminal output, response bodies, logs, exit codes, and stored state.
   - **Isolate**: whether two instances can run side by side, on their own ports, data folders, and profiles. When they cannot, `VERIFY.md` says so and refuses to drive a shared instance.
2. **Stop on a broken base.** When the checkout does not build or start as it is, return `Blocked` with the exact failure. A missing asset the app never serves, such as a sample config, may be created as marked verification scaffolding that Cleanup removes.
3. **Write `verification/app/VERIFY.md`** from the template, every section grounded in what the interview found, with no placeholder left:
   - **Launch**: the exact command, from an empty data folder, with migrations and seed data done. Ready means usable, not only that a process answers. For a short-lived CLI, build once, then run each drive in its own isolated session.
   - **Doctor**: one read-only check that the instance is worth driving: the process is up, the build is the right one, the port is ours, the host is local or staging, and the seeded login works.
   - **Drive**: the harness recipe, with this repository's real handles, such as accessible names, test IDs, prompt strings, and routes, never screen coordinates or tab order.
   - **Evidence**: what to capture, and where. The real user path, never an internal setter or a test-only route. The action and the state it leads to, not only the final screen. Side effects, such as a file written, a row stored, or a message sent, as well as what is visible. A mock only where production already isolates the outside system. A dry run is verified by observing what it skips, never trusted by its name.
   - **Cleanup**: tears down what the run started, removes scratch state, and keeps the evidence.
   - **Helpers**: any script it ships is executable, and `VERIFY.md` shows how to call it.
4. **Seed the feature map**: `verification/app/features/README.md` as the index, and one file per user-facing feature, the top three to five first, found from routes, commands, menus, and documents. Each feature file has five sections, in order:
   - **Sub-features**: a short ID and one line for each behaviour.
   - **How to Get to It**: every entry point a user has.
   - **Driving It**: `Preconditions:` first, then one labelled step per user action, each with its exact command and the result a user would see.
   - **Gotchas**: the traps that waste or spoil a run. A journey whose precondition the seed data lacks reports a failure, with the reason here; the journey is never weakened to pass.
   - **Covers**: the code paths the feature runs through, so `verify` can tell when a diff touches it.

## The Run at Verify

`code-reviewer` runs the check at `/agentic-code-reviewer verify`, as written, so `VERIFY.md` must carry everything a drive needs. Write it to these bars:

- A new check runs end to end once, as the next agent would: Launch, Doctor, drive one mapped feature, capture its evidence, and Cleanup, with the evidence still where `VERIFY.md` says after Cleanup. A check proved on a stand-in, such as a container in place of a fresh machine, lists every step the stand-in did that the real target will not; those steps stay unverified.
- Doctor runs before the first drive, again after any failed drive, and a reset or relaunch follows when Doctor cannot see the failure, such as a stuck screen on a healthy process.
- Each feature is driven through every entry point its file lists. A proof through one convenient entry point is incomplete when the map lists others, and a feature that cannot be reached is `verified-unreachable` only with the missing prerequisite and the route tried.
- Each drive's command, output, and exit code is saved as `"$RUN-app-<feature>.json"`, and Cleanup runs after the last drive. The evidence stays.

## Maintain

A feature map goes stale the moment the app changes. The unit of rigour is the feature: every feature file read from source, and every feature driven live.

**Outcomes**: `clean`, every feature covered and nothing to change; `changed`, proven corrections to the map or the harness; `blocked`, coverage or a proven fix could not finish, with exactly what blocked it. **Edit only `verification/app/`.** A behaviour the map describes that the app no longer has is either drift, fixed in the map, or a product regression, reported and never papered over in the map.

1. **Read**, followed by `qa-engineer`, one per feature file, read only, driving nothing: how the user-facing feature works, from source; the likely drift, with citations; and one live recipe. Return a summary, the source entry points, the likely drift or none, and the recipe. Note any missing, extra, duplicate, or dead entry in the index.
2. **Live**, followed by one `qa-engineer`, with the readers' saved reports in `reports`:
   - Check every feature has a summary, and merge overlapping recipes into as few app states as practical. Spot-check the drift cited; do not prove clean claims again.
   - Sweep recent changes for a user-facing surface the map lacks, naming a concrete source path before calling one missing.
   - Drive every feature at least once, holding three rules the whole time: Doctor before trusting an instance that did something surprising; evidence survives every Cleanup, checked where it is saved; and nothing a drive started outlives its use.
   - Triage each gap: a wrong or missing description is drift; working behaviour the harness cannot drive is a harness gap; app behaviour that is broken is a product gap, for the owner and the bug mode of the engineer role.
3. **Fix**, followed by `qa-engineer`, with the Live report in `reports`: fix the drift, the harness gaps, and the index, and nothing else. A helper it adds is executable and called from `VERIFY.md`.
4. **Verify.** `/agentic-code-reviewer verify` drives each fixed feature again on `code-reviewer`, then runs the final Cleanup.
5. **Close.** `changed`: the corrections stay in the working tree for a local commit of their own. `clean` or `blocked`: nothing to commit. The report states the outcome and the coverage honestly. No pull request is opened.

## Related

- [[../SKILL.md]]
- [[../assets/app-verify.template.md]]
- [[citations.md]]
- [[.agents/agents/qa-engineer.md]]
- [[.agents/agents/code-reviewer.md]]
