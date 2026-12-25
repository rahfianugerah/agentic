---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# Supply Chain and Pipeline Security Standard

A project runs far more code than it contains: packages, base images, build actions, and the pipeline that joins them. Whoever controls one of those controls the project. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here.

## Workflow

```mermaid
flowchart TD
  P["A new or updated dependency"] --> N{"Exact name, known publisher, expected registry?"}
  N -->|No| X["Not installed"]
  N -->|Yes| L["Locked with its hash, install scripts off"]
  L --> A{"Audit clean?"}
  A -->|No| X
  A -->|Yes| B["Built by a pipeline with the fewest rights"]
  B --> S["Artifact signed, with its list of parts"]
  S --> D["Deployed by digest, signature checked"]
```

## Secrets and Configuration

- Store secrets only in an environment file or a secret manager. Never hardcode a secret in source code, a compose file, or a web UI form. [[secret.rules.md]] decides which values go to a secret manager and which are plain environment variables.
- `.env` stays gitignored. `.env.example` lists every required variable with a placeholder value, never a real one.
- **Fail fast:** an app refuses to start when a required secret is empty or still set to its default. Do not let it run silently with a weak value.
- Treat any secret that was ever committed as leaked. Rotate it; removing it from the file is not enough.
- Never enable a debug mode in production.

## Dependencies

- Pin dependencies and commit the lock file, so a build is reproducible and a compromised release cannot arrive silently, per [[stacks.rules.md]].
- Run a vulnerability audit as part of CI, and treat a high-severity finding in a direct dependency as a blocker.
- Prefer a maintained library over a hand-rolled implementation for anything cryptographic, and never write your own password hashing, token signing, or encryption.

## Before Installing a Package

- **Read the name letter by letter, and open its page.** A name one letter off, a package a few days old, and one with a famous name and no history are how most malicious packages arrive.
- **A name suggested by a model is checked before it is installed.** Models invent plausible names, and attackers register them.
- Ask whether it is needed at all. Ten lines of your own code beat a package nobody maintains.
- **Wait a few days before taking a release that is not a security fix.** A hijacked release is usually found within that time.
- Look twice at an update that jumps many versions, changes its maintainer, or adds an install script.

## One Registry per Name

An internal name that also exists on the public registry can be answered by either one, and the higher version wins.

| Tool | Rule |
| :- | :- |
| `pip`, `uv` | One index with `--index-url`, a proxy that serves both kinds. Never `--extra-index-url` for an internal package |
| `npm`, `pnpm` | Internal packages under a scope, and the scope tied to its registry: `@scope:registry=` |
| NuGet | `<clear />` first, then `packageSourceMapping` for every prefix |
| Maven, Gradle | A repository per group, by content filter |

- Reserve the project's own names on the public registries, even when nothing is published there.
- **Install from the lock file with hashes**: `npm ci`, `uv sync --locked`, `pip install --require-hashes`. The build fails when the lock file and the manifest disagree.
- **Review the lock file in a pull request.** A changed address or hash with no matching version change stops the merge.
- **Install scripts are off**, with `ignore-scripts=true`, and allowed per package with a reason.

## The Pipeline

The pipeline can deploy and holds the credentials to do it, so it is protected like production.

- **Pin every action to a full commit SHA**, the platform's own included, with the version in a comment. A tag can be moved.
- **Code from a pull request never runs with secrets or write access.** Never check out a pull request's code under `pull_request_target` or `workflow_run`.
- **Never put a title, a branch name, a comment, or any other text a stranger can write into a `run` line.** Pass it as an environment variable and quote it.
- `permissions:` is `contents: read` for the whole workflow, and a job adds only what it needs.
- **No long-lived cloud key in the pipeline.** Use the platform's identity federation, limited to this repository, this branch, and this environment. A wildcard in that condition opens it to others.
- Runners are fresh for every job. A self-hosted runner never serves a public repository.
- A change to a workflow, a build file, or an ownership file needs the owner's review, and production has an environment with a required approval.
- A cache written by an untrusted branch is never read by a trusted one.
- **A secret never reaches the log.** Never print the environment, turn on command tracing, or encode a secret, which defeats masking. Scan the logs and the artifacts.

## What Is Shipped

- **Build once, sign it, and deploy that exact digest.** The deployment checks the signature and refuses anything unsigned.
- Produce a list of parts, an SBOM, with every release, and keep it, so the question "are we affected?" takes minutes.
- Base images come from a named publisher, are pinned by digest, and are rebuilt at least monthly.
- Look inside the artifact before the first release: no `.env`, no `.git`, no source map, no test credential, and no internal address.
- **Publishing a package needs a second factor or identity federation**, and the published content is compared with the repository.

## Secrets That Got Out

- Scan every commit before it is pushed, and the full history once a week.
- **A leaked secret is revoked first, then removed.** Rewriting history does not unpublish it.
- Give each secret an owner and an expiry, and prefer one that lives for an hour over one that lives for a year.

## Definition of Done

- Every dependency is locked with a hash and comes from exactly one registry, and install scripts are off.
- Every action is pinned to a commit, and no workflow gives a pull request secrets or write access.
- The pipeline holds no long-lived cloud key.
- Every release is signed, has its list of parts, and is deployed by digest.
- Secret scanning blocks a push, and covers the whole history.

## Related

- [[security.rules.md]]
- [[secret.rules.md]]
- [[env.rules.md]]
- [[stacks.rules.md]]
- [[deploy.rules.md]]
- [[release.rules.md]]
- [[commit.rules.md]]
