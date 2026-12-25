---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# Data Protection and Logging Security Standard

What is kept, who sees it, what the logs say, and how a leak is noticed. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here. The data classes and the duties the law sets are in [[data.rules.md]].

## Workflow

```mermaid
flowchart TD
  E["Something happens to data"] --> L["Logged with who, what, and when, and no secret in it"]
  L --> O["Copied off the host, append-only"]
  O --> A{"Matches an alert?"}
  A -->|Yes| I["A person looks, per the awareness standard"]
  A -->|No| R["Kept for the retention period, then deleted"]
```

## 7. Error Handling and Logging

- Do not disclose sensitive information, such as system details, session identifiers, or account information, in error responses.
- Use error handlers that suppress debugging and stack trace output.
- Use generic error messages and custom error pages.
- Handle errors in the application rather than relying on server configuration.
- Free allocated memory properly when errors occur.
- Make security-control error logic deny access by default.
- Implement all logging on a trusted system (the server).
- Log both success and failure of specified security events.
- Ensure logs contain important event data: timestamp, severity, security tag, account identity, source IP, outcome, and description.
- Ensure untrusted data in log entries cannot execute as code in the log viewer, defending against log injection.
- Restrict log access to authorized individuals.
- Use a master routine for all logging.
- Never store sensitive information, such as system details, session identifiers, or passwords, in logs.
- Ensure a mechanism exists for log analysis.
- Log all input validation failures.
- Log all authentication attempts, especially failures.
- Log all access control failures.
- Log all apparent tampering, including unexpected state-data changes.
- Log attempts to use invalid or expired session tokens.
- Log all system exceptions.
- Log all administrative functions, including security configuration changes.
- Log all backend TLS connection failures.
- Log cryptographic module failures.
- Use a cryptographic hash to validate log entry integrity.

## 8. Data Protection

- Implement least privilege, restricting users to only the functionality, data, and system information their tasks require.
- Protect cached and temporary copies of sensitive data on the server, and purge them as soon as they are no longer needed.
- Encrypt highly sensitive stored data, such as authentication verification data, even server-side, using vetted algorithms.
- Protect server-side source code from download.
- Never store passwords, connection strings, or sensitive data in clear text or in an insecure client-side format.
- Remove comments in user-accessible production code that reveal backend or sensitive details.
- Remove unnecessary application and system documentation that could aid an attacker.
- Do not put sensitive information in HTTP GET parameters.
- Disable autocomplete on forms containing sensitive information, including authentication.
- Disable client-side caching on pages with sensitive information, using `Cache-Control: no-store` plus `Pragma: no-cache` for HTTP/1.0.
- Support removal of sensitive data when it is no longer required.
- Apply appropriate access controls to sensitive server-side data, including cached data and temporary files.

## Personal Data

Personal data means anything that identifies a person: a name, a national identity number, a bank account, a phone number, an email address, a location, a photograph of a face. Most data protection law treats it the same way, and the rules below satisfy the common core rather than any one statute.

- **Redact personal data before it reaches a model or a memory layer.** Extract text first, redact the extracted text, then send it. Raw bytes cannot be redacted. **The stronger rule is that it never reaches one at all**: an AI never reads protected data and reads other rows only with the user's approval, per [[data.rules.md]], so there is normally nothing to redact.
- Use a provider whose region satisfies the project's obligations, and record that choice in the README.
- **Log access to personal data:** who accessed it, what data, and when. This is mandatory for any project holding employee or customer records.
- Minimize collection. Do not store or log personal data that is not required, and never write it into application logs.
- Store confidential material only in the memory scope reserved for it. Never expose it to a general recall scope, per [[memory.rules.md]].
- A model can memorize its training data. Know that before publishing weights trained on anything private.

## Audit Trail

- Log important actions, such as a login, a failed login, a configuration change, and a destructive action, together with the acting identity and a timestamp.
- **A project with sign-in and more than one user ships the activity log** in [[log.component.md]]: each page opened and closed, each click, each sign-in and sign-out, and every create, update, and delete with its before and after values, timed to the second.
- **Any write action performed by a model requires a confirmation flow and an audit trail** recording who approved it.
- An audit entry is append-only. A record that can be edited by the same role it audits is not an audit trail.

## Logs That Survive an Attacker

The first thing an intruder does with enough rights is remove the record.

- **Send logs off the machine as they are written**, to a store the application can add to and cannot change or delete from. In a cloud, that store belongs to another project or account.
- **Silence is an alert.** A source that stops logging, a changed retention, and a disabled audit setting each raise one.
- Every machine uses the same time source, and every entry carries the time zone or UTC.
- **Security events stay searchable for at least 90 days and archived for a year**, unless a data protection duty sets a shorter time for the personal part.
- One request carries one identifier through every service, so a story can be put together afterwards.
- Read-only access to the logs is itself logged.

## What Raises an Alert

| Signal | What it may mean |
| :- | :- |
| Many accounts failing with the same password, or one account from many places | Password spraying, or a stolen password |
| A new administrator, a new key, a new sign-in application, or a weakened setting | Someone settling in |
| One account reading or exporting far more than its peers | Data being collected |
| Large or regular traffic to a new destination, or many long DNS names under one domain | Data leaving |
| A process the service never starts, such as a shell under a web server | Code execution |
| A changed system file, scheduled job, or start-up entry | Persistence |
| Any use of a canary | Someone is where nobody should be |

- **Every alert has an owner and a written first step.** One nobody acts on is removed or fixed.
- **Plant canaries**: a record, a key, and a file that nothing legitimate touches. They cost nothing and are never a false alarm for long.

## Data Leaving the System

- **Outbound traffic is denied by default** for a server that holds personal data, and allowed per destination.
- An export needs its own permission, is limited in size and count, and is audited with its filter and its row count.
- A shared link expires, names one object, and is never indexed.
- **A copy is as protected as the original**: a backup, a test database, a spreadsheet, a screenshot, and a model's training set. A test database holds generated data, never a copy of production.
- **Backups are encrypted, kept in an account the application cannot delete from, and restored in a drill**, per [[database.rules.md]].
- Delete means deleted everywhere the data was copied to, on a date the project states, with the backups named.

## Definition of Done

- No log line, error, or trace holds a secret, a token, or protected data, and a test greps for it.
- Logs leave the host at once, and the application cannot alter them.
- Each alert above that fits the project exists, has an owner, and was triggered once on purpose.
- Every export and every shared link has a permission, a limit, and an audit row.
- No environment below production holds production data.

## Related

- [[security.rules.md]]
- [[data.rules.md]]
- [[log.component.md]]
- [[awareness.rules.md]]
- [[database.rules.md]]
- [[memory.rules.md]]
