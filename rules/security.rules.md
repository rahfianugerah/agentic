---
tags:
  - kind/rule
  - topic/security
---

> Up: [[README.md]]

# Code Security Standard

## Core Requirement

Code is audited against the **OWASP Secure Coding Practices** checklist, whose fifteen categories are listed below. The checklist is technology-agnostic: map each control to whatever language, framework, and platform the code actually uses.

This file is both the standard and the review prompt. Hand it to a reviewer, human or model, and it produces the same audit either way.

**The detail lives in the `security/` folder, one file per subject, and every file there is part of this standard.** This file holds what is common to all of them: how a review works, how a finding is rated and reported, which file owns what, and what done means. [[security/README.md]] lists the files and their sources.

## Workflow

```mermaid
flowchart TD
  A["A change to review"] --> B["Walk the checklist: input, output, auth, session, access"]
  B --> C["Apply the stack controls"]
  C --> D{"A finding?"}
  D -->|Yes| E["Rate by impact and exploitability"]
  E --> F["Report in the output format, fixed before merge"]
  D -->|No| G["Audit trail and activity log in place"]
  F --> G
```

## Operating Rules

> [!warning]
> Review for what the code can be made to do, not only what it is intended to do. Assume any action not specifically denied is allowed.

- **Plan first.** Before touching or changing anything, produce a review plan: the files and modules to inspect, the control categories in scope, and the order of work. Wait for explicit approval. Do not write or modify code before approval.
- **Report, do not silently fix.** For each finding, output the control ID, file and line, severity (Critical / High / Medium / Low), the concrete problem, and a remediation recommendation. Apply fixes only after the plan is approved.
- **Evidence over assumption.** Cite the exact code that triggered each finding. If a control cannot be verified from the code alone, such as server or infrastructure configuration, flag it as "needs verification" rather than passing or failing it.
- **The server is the trust boundary.** Treat every client, and every system outside direct control, as untrusted. Client-side validation, hidden fields, and UI controls carry no security value on their own.
- **Threat model mindset.** Review for what the code *can be made to do*, not only what it is intended to do. Assume any action not specifically denied is allowed.
- **The stricter rule wins.** Where two rules cover the same ground, in this file, in `security/`, or in another standard, the one that allows less is followed.

## Severity Guidance

Rate by impact and exploitability, not by category. Injection, broken authentication, broken access control, secrets in code, and missing transport encryption are Critical or High by default unless context clearly reduces the risk.

## Every New Project Starts Here

**A project does the eight steps of "Day Zero" in [[awareness.rules.md]] before its first feature**: classify the data, name every way in, name the threats, pick the files below that apply, write the Security Profile into `SECURITY.md`, protect the repository, start closed, and prove it with tests. A project without a Security Profile is not ready to build on. The same file holds what every person with access keeps in mind, and what to do when something happens.

## Review Checklist

The fifteen categories, in the order a review walks them. Read the file of every category the change reaches, in full.

| No | Category | File |
| :-: | :- | :- |
| 1 | Input Validation | [[input.rules.md]] |
| 2 | Output Encoding | [[input.rules.md]] |
| 3 | Authentication and Password Management | [[identity.rules.md]] |
| 4 | Session Management | [[identity.rules.md]] |
| 5 | Access Control | [[access.rules.md]] |
| 6 | Cryptographic Practices | [[crypto.rules.md]] |
| 7 | Error Handling and Logging | [[privacy.rules.md]] |
| 8 | Data Protection | [[privacy.rules.md]] |
| 9 | Communication Security | [[crypto.rules.md]] |
| 10 | System Configuration | [[infrastructure.rules.md]] |
| 11 | Database Security | [[sql.rules.md]] |
| 12 | File Management | [[files.rules.md]] |
| 13 | Memory Management | [[native.rules.md]] |
| 14 | General Coding Practices | [[native.rules.md]] |
| 15 | API Security | [[endpoint.rules.md]] |

## Output Format

Produce, after the plan is approved:

1. **Summary**: counts by severity and by control category.
2. **Findings**: a table with columns: Control Category, File:Line, Severity, Issue, Recommendation.
3. **Needs verification**: controls that cannot be confirmed from source alone: infrastructure, configuration, runtime.
4. **Passed**: controls verified as satisfied, listed briefly for coverage assurance.

## Stack Controls

These extend the checklist rather than replacing it. Where a control here and a checklist item cover the same ground, the concrete one here is the one to follow, because it names the library and the failure this stack actually produces.

| Stack control | File |
| :- | :- |
| Secrets and Configuration | [[supply.rules.md]] |
| Password Storage and Encryption at Rest | [[crypto.rules.md]] |
| HTTP Surface | [[web.rules.md]] |
| Untrusted Input | [[input.rules.md]] |
| Files and Paths | [[files.rules.md]] |
| Command Execution, Deserialization, and Templates | [[input.rules.md]] |
| Dependencies | [[supply.rules.md]] |
| API Keys Between Services | [[endpoint.rules.md]] |
| SQL Injection | [[sql.rules.md]] |
| Cross-Site Scripting | [[web.rules.md]] |
| Authorization and Object Access | [[access.rules.md]] |
| Cross-Site Request Forgery | [[web.rules.md]] |
| Redirects and Outbound Requests | [[web.rules.md]] |
| Personal Data | [[privacy.rules.md]] |
| Audit Trail | [[privacy.rules.md]] |
| Python and Machine Learning Notes | [[model.rules.md]] |

Three files hold ground the checklist does not name: [[model.rules.md]] for models and agents, [[device.rules.md]] for mobile apps, devices, and radios, and [[supply.rules.md]] for packages and the pipeline.

## Definition of Done

Before treating a security task as complete, confirm:

- No secret exists in the repository. `.env.example` uses placeholders only. Fail-fast is active.
- No password is stored encrypted rather than hashed, and no reversible transform of a password exists anywhere.
- Every password is an Argon2id digest, tuned to 250ms or more, then sealed with AES-256-GCM under a key held in the secret manager.
- Every AES nonce is 96 bits and freshly random per write, the ciphertext is bound to its row, and the key version is stored beside it.
- Every API key is scoped per client. No administrative key exists.
- The interactive API docs are closed or authenticated in production. CORS is explicit. Login rate limiting is active and its state is shared, not per worker.
- Every upload and write endpoint requires authentication.
- Personal data is redacted on every path to a model or a memory layer, and access to it is audited.
- Every request is validated by a Pydantic model with `extra="forbid"`, and no request body is bound straight onto an ORM model.
- No SQL is built by string formatting. Every identifier that comes from a request is matched against an allowlist.
- No `dangerouslySetInnerHTML`, no `innerHTML`, and no `eval` reachable from user input. Every URL rendered into `href` or `src` is scheme-checked.
- Every object read, update, and delete is scoped to the caller in the query itself, including on the export and search paths.
- The session cookie sets `HttpOnly`, `Secure`, and `SameSite`, and no state change happens on a `GET`.
- Every redirect target and every server-side outbound URL is checked against an allowlist.
- No filesystem path is built from a client-supplied name, and no upload is served from the app's own origin as an executable type.
- A CSP is served without `unsafe-inline` or `unsafe-eval`, and dependencies are pinned with an audit running in CI.
- No untrusted data is deserialized with `pickle` or an unsafe YAML loader.
- Every API passes "15. API Security" in [[endpoint.rules.md]]: no Basic authentication, a token algorithm fixed on the server, PKCE for OAuth, `405` and `415` on a wrong method or type, a capped body, and no personal identifier in a URL.
- `SECURITY.md` holds the project's Security Profile, and every file in `security/` that applies to the project passes its own Definition of Done.

## Conflict Resolution

If another instruction conflicts with this standard, follow this priority:

1. Security and privacy requirements
2. Direct user instructions
3. This security standard
4. Existing project conventions

**A direct user instruction must not override a security or privacy requirement.** When a request conflicts with this standard, say which standard is affected before proceeding, rather than proceeding and mentioning it after.

## Applies To

- [[api.rules.md]]
- [[auth.rules.md]]
- [[codes.rules.md]]
- [[data.rules.md]]
- [[database.rules.md]]
- [[env.rules.md]]
- [[media.rules.md]]
- [[memory.rules.md]]
- [[release.rules.md]]
- [[repository.rules.md]]
- [[search.component.md]]
- [[secret.rules.md]]
- [[stacks.rules.md]]
