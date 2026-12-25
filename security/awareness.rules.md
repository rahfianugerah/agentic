---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# Security Awareness Standard

> [!warning]
> Security starts on the day a project is created, not at its first review. A project with no Security Profile is not ready for its first feature.

This file says what every new project does before anything is built on it, and what every person and every agent keeps in mind afterwards. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here.

## Workflow

```mermaid
flowchart TD
  N["A new project"] --> D["Classify the data"]
  D --> S["Name every way in"]
  S --> T["Name the threats behind each one"]
  T --> F["Pick the security files that apply"]
  F --> P["Write the Security Profile into SECURITY.md"]
  P --> R["Protect the repository and the accounts"]
  R --> B["Build the first feature"]
  B --> C{"A new way in, a new kind of data, or a release?"}
  C -->|Yes| D
  C -->|No| B
```

## Day Zero

Every project does these eight steps before its first feature, whatever its size. An experiment that never leaves one machine still does steps 1, 4, 6, and 7.

| No | Step | Done when |
| :-: | :- | :- |
| 1 | **Classify the data** | Every kind of data the project will hold has a class, per [[data.rules.md]] |
| 2 | **Name every way in** | The list holds each route, upload, webhook, queue, scheduled job, model prompt, build workflow, third-party script, device, and person with access |
| 3 | **Name the threats** | Each way in has who would abuse it, what they would reach, and the control that stops them. Ask six questions of each: can someone pretend, tamper, deny it later, read, block, or gain rights? |
| 4 | **Pick the files** | The files from "Which Files Apply" are listed, and each one left out has a reason |
| 5 | **Write it down** | The Security Profile section of `SECURITY.md` is filled in, from [[security.template.md]] |
| 6 | **Protect the repository** | `main` is protected per [[branch.rules.md]], secret scanning, push protection, and dependency alerts are on, or a local scanner runs before every push where the platform's plan has none, and every account with access uses multi-factor authentication |
| 7 | **Start closed** | The first skeleton already refuses: every route needs sign-in, unknown fields are rejected, the security headers are sent, CORS is a list, the container runs as a non-root user, and a missing secret stops the start |
| 8 | **Prove it** | Each threat in step 3 has a test that tries it and fails, before the first release |

- **The owner approves the profile** together with the first requirements. It is short: one table, not an essay.
- **It is kept true.** A new way in, a new kind of data, or a new outside service updates the profile in the same change.
- **An existing project without a profile gets one** at its next change to a boundary or its next release, whichever comes first.
- In the harness, `analyst` drafts the profile at intake and `security-engineer` checks it in the design check, before anything is built.

## Which Files Apply

| The project has | Read |
| :- | :- |
| Anything at all | [[awareness.rules.md]], [[input.rules.md]], [[supply.rules.md]], [[privacy.rules.md]] |
| A page in a browser | [[web.rules.md]] |
| Sign-in, sessions, or tokens | [[identity.rules.md]] |
| More than one user, role, or tenant, or anything of value to order, pay, or book | [[access.rules.md]] |
| A password, an encrypted value, or a network connection | [[crypto.rules.md]] |
| An API, a webhook, or a call between services | [[endpoint.rules.md]] |
| A database | [[sql.rules.md]] |
| An upload, a download, or a generated file | [[files.rules.md]] |
| A server, a container, a cloud project, or an office network | [[infrastructure.rules.md]] |
| A model, an agent, or a dataset | [[model.rules.md]] |
| A mobile app, a connected device, or a radio | [[device.rules.md]] |
| Native code, a parser, a desktop program, or an elevated process | [[native.rules.md]] |

## Threats to Assume

These happen to small projects as often as to large ones, because the tools that look for them are automatic.

| Threat | How it arrives | First control |
| :- | :- | :- |
| Stolen sign-in | A password reused from another leak, or typed into a copy of the page | Passkeys or another phishing-resistant factor, per [[identity.rules.md]] |
| Someone else's record | A signed-in user changes an `id` | The query is scoped to the caller, per [[access.rules.md]] |
| Injection | A value becomes part of a query, a command, a template, or a prompt | Data stays data, per [[input.rules.md]] |
| A leaked secret | A commit, a log, a build output, a notebook, or a screenshot | Secret manager, scanning, and rotation, per [[secret.rules.md]] |
| A hostile package | A misspelled name, an internal name taken on the public registry, or a hijacked release | Exact names, a lock file, and no install scripts, per [[supply.rules.md]] |
| A poisoned build | A pull request that changes what the pipeline runs | Least-privilege workflows, per [[supply.rules.md]] |
| The server fetching for an attacker | A URL field that reaches an internal address | Checked twice, per [[web.rules.md]] |
| An abused feature | A discount used twice, a negative quantity, a skipped payment step | The server owns the flow, per [[access.rules.md]] |
| An instructed model | Text in a document or a page that tells the model what to do | Tools with no more rights than the user, per [[model.rules.md]] |
| An open cloud resource | A public bucket, a public snapshot, or a wide role | Private by default, per [[infrastructure.rules.md]] |
| A lost device | A laptop or a phone with a live session on it | Disk encryption, screen lock, and remote sign-out |
| A person under pressure | A call, a message, or a meeting that asks for an exception right now | A second channel, per "People" below |

## People

Most attacks begin with a person, not with code. These hold for everyone with access, the owner included.

- **Nobody legitimate asks for a password, a one-time code, a recovery code, or a key.** Not support, not a colleague, not the owner. The answer is always no, and the request is reported.
- **Verify an unusual request through a second channel you already had**, never through a number or a link inside the message. That covers a payment, a changed bank account, a new access right, a reset of someone's second factor, and any request to skip a control.
- **Urgency, authority, and secrecy together are the warning.** A voice, a face, and a writing style can all be generated, so a familiar voice is not proof.
- **Never run a command that a page, a message, or a dialog tells you to paste**, whatever it promises to fix.
- **Reach a sign-in page by typing its address or from a bookmark**, never from a link or a QR code in a message. A password manager that does not offer to fill is a warning in itself.
- **Refuse a sign-in prompt you did not start, and report it.** Never enter a device code someone sends you, and read which application is asking before granting it access.
- **Never connect a USB device, a cable, or a charger of unknown origin.**
- **Run unknown code only in a disposable environment** with no credentials in it. That covers a take-home test, a recruiter's repository, and an extension nobody else uses.
- **Keep the machine closed**: disk encryption, an automatic screen lock, current updates, and a separate browser profile for administration.
- **Report at once, and nobody is blamed for reporting.** A mistake reported in ten minutes is an incident; the same mistake found in a month is a breach.
- **Everyone with access reads this section** when they join, and again every year.

## What the Public Can Already See

An attacker reads before touching anything. Look at the project from outside, at every release and at least every three months.

- **Certificates list every host name** ever issued to, so an internal host behind a public certificate is not hidden. Never rely on a name nobody was told.
- **A repository keeps what was deleted.** Search the full history for secrets, internal host names, and personal addresses before a repository becomes public.
- **Remove DNS records that point at a service no longer used.** Someone else can claim the service and answer under the project's own name.
- **Strip metadata from every published document and picture**: the author, the path, the device, and the location.
- **Ship no source map, no internal package name, and no staging address** to the public site, unless the source is public.
- **Publish no more than needed about who runs what.** A job posting or a status page that names exact versions is a plan for an attacker.
- **Commit with an address meant to be public**, such as the platform's private relay address.

## A Domain and Its Email

For every domain a project owns, sending or not:

- Publish SPF, DKIM, and DMARC, and move DMARC to `p=reject` once the reports are clean. A domain that sends no email says so, with `v=spf1 -all`, a null MX record (`0 .`), and `p=reject`. With no MX record at all, mail falls back to the address record.
- Turn on the registrar lock and multi-factor authentication at the registrar and at the DNS provider. Whoever controls DNS controls everything else.
- Publish a CAA record naming the only authorities that may issue certificates, and watch the certificate logs for one you did not request.
- Send every automatic email from a subdomain, and never ask for a credential in one.

## When Something Happens

1. **Say so at once**, through the private channel in `SECURITY.md`. Do not wait to be sure.
2. **Contain before investigating.** Revoke the key, end the sessions, and take the affected part offline. A revoked key costs an hour, and a live one costs everything it opens.
3. **Keep the evidence.** Copy logs and snapshots somewhere the affected identity cannot write, and never wipe a machine before that.
4. **Assume reach.** Rotate every secret the affected identity could read, not only the one seen in use.
5. **Remove the way in**, and look for what was left behind: a new user, a new key, a scheduled job, a changed workflow, or a mail rule.
6. **Tell the people affected**, within the deadline the law sets, per [[data.rules.md]].
7. **Write it down without blame**: the timeline, the root cause, what detected it, and the control added so it cannot repeat. Add the test that would have caught it.

## Definition of Done

- `SECURITY.md` holds a Security Profile: the data, the ways in, the threats with their controls, and the topics that apply.
- The repository protections of step 6 are on, and were checked, not assumed.
- The first skeleton refuses by default.
- Every threat in the profile has a test.
- Everyone with access has read "People", and knows where to report.
- Every domain rejects email forged in its name.

## Related

- [[security.rules.md]]
- [[security.template.md]]
- [[repository.rules.md]]
- [[branch.rules.md]]
- [[data.rules.md]]
- [[secret.rules.md]]
