> Up: [[README.md]]

# Verify {{App Name}}

{{What a user touches, in one sentence, such as a web UI and a CLI over one notes store.}} Follow this file before calling a user-facing change done. `/agentic-qa-engineer app-check` drives it, `/agentic-code-reviewer verify` reruns the features a diff touches, and `/agentic-qa-engineer app-check maintain` keeps it true.

## Target

- **Local:** `{{the local URL, or the command a user runs}}`.
- **Staging**, only where the owner named it: `{{the staging URL, or none}}`.
- **Doctor refuses any other host.** This file is never pointed at production.
- **Seeded accounts:** the login is read from `{{LOGIN_VARIABLE}}` and `{{SECRET_VARIABLE}}`. This file names the variables, never their values, and no step prints one.
- **Side by side:** {{yes, each run with its own port and its own data folder, named by run | no, so a shared instance is never driven}}.

## Launch

```bash
{{the command that starts the app from an empty data folder, with migrations and seed data}}
```

- Ready means usable, not only answering: {{the log line, the prompt, or the request that shows it}}.
- {{For a short-lived CLI: build once with this command, then run each drive in its own isolated session.}}

## Doctor

```bash
{{one read-only command: the process is up, the build is the right one, the port is ours, the host is local or staging, the seeded login works}}
```

Run it before the first drive, after any failed drive, and whenever anything looks off. When it cannot see the failure, such as a stuck screen on a healthy process, reset or relaunch.

## Drive

- **Harness:** {{the driver, and how it is called}}.
- **Handles:** {{accessible names, test IDs, prompt strings, and routes; never screen coordinates or tab order}}.
- **Recipes:** one per feature, in `features/`, indexed by `features/README.md`. Start every recipe from the baseline state unless its preconditions say otherwise, and treat every command as literal.

## Evidence

- **Results:** each drive's command, output, and exit code, saved as JSON in the run's report folder.
- **Screenshots and snapshots:** `{{the evidence folder, ignored by version control}}`.
- **Proof:** the real user path; the action and the state it leads to; side effects as well as the screen; a second, read-only view of any stored value. A mock only where production already isolates the outside system.
- **Unreachable:** a path that cannot be reached is reported with the command tried and the unmet precondition, never as verified through another path.

## Cleanup

```bash
{{stops what this run started, by process ID; removes scratch state and seeded changes; keeps the evidence}}
```

## Helpers

| Script | Call |
| :- | :- |
| `{{path}}` | `{{the exact invocation}}` |

## Features

| Feature | File | Covers |
| :- | :- | :- |
| {{Create a note}} | `features/{{create-note}}.md` | `{{the code paths it runs through}}` |

Each feature file has five sections, in order: Sub-features, How to Get to It, Driving It, Gotchas, and Covers.

Synced at commit `{{sha}}` on {{YYYY-MM-DD}}.

## Related

- [[README.md]]
