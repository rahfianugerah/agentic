---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# Access and Business Flow Security Standard

What a known caller may touch, and in which order things may happen. Broken access control is the most common serious flaw in web applications, and no scanner finds it. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here.

## Workflow

```mermaid
flowchart TD
  C["A signed-in caller asks for something"] --> F{"May this role call this function?"}
  F -->|No| N["403"]
  F -->|Yes| O{"Does the scoped query find the object?"}
  O -->|No| M["404, the same as not existing"]
  O -->|Yes| S{"Is this step allowed from the current state?"}
  S -->|No| K["409"]
  S -->|Yes| W["Changed in one transaction, with only the fields this role may set"]
  W --> A["Audited"]
```

## 5. Access Control

- Base authorization decisions only on trusted server-side objects, such as the server-side session.
- Use a single site-wide component for authorization checks, including wrappers around external services.
- Ensure access controls fail securely.
- Deny all access if the application cannot reach its security configuration.
- Enforce authorization on every request, including server-side includes, scripts, and asynchronous calls.
- Segregate privileged logic from other application code.
- Restrict access to files and resources, including those outside direct control, to authorized users.
- Restrict access to protected URLs to authorized users.
- Restrict access to protected functions to authorized users.
- Restrict direct object references to authorized users.
- Restrict access to services to authorized users.
- Restrict access to application data to authorized users.
- Restrict access to the user and data attributes and policy information used by access controls.
- Restrict access to security-relevant configuration to authorized users.
- Ensure server-side enforcement and the presentation layer's representation of access rules match.
- If client-stored state is unavoidable, use encryption and server-side integrity checking to catch tampering.
- Enforce application logic flows against business rules.
- Rate-limit transactions per user or device above business need but low enough to deter automation.
- Use the `Referer` header only as a supplemental check, never as the sole authorization control, since it is spoofable.
- For long sessions, periodically re-validate authorization; on a privilege change, log the user out and force re-authentication.
- Audit accounts and disable unused ones, for example 30 days past password expiration.
- Support disabling accounts and terminating sessions when authorization ceases.
- Grant least privilege to service and external-connection accounts.
- Maintain an access control policy documenting business rules, data types, and authorization criteria.

## Authorization and Object Access

Authentication says who is calling. Authorization says whether that caller may touch this specific row, and it is the control most often missing.

- Check ownership or entitlement on every object read, update, and delete, not only on the endpoint. An authenticated user changing an `id` in a URL must not reach another user's record.
- **Scope the query itself rather than fetching and then comparing.** `where(Document.id == id, Document.tenant_id == user.tenant_id)` cannot leak a row that a later `if` might forget to check.
- Never rely on an unguessable identifier as the control. A UUID is not an authorization decision.
- Enforce the role check on the server. Hiding a button in the frontend is presentation, not a permission.
- Return the same `404` for a record that does not exist and for one the caller may not see, so the API does not confirm that a record exists.
- Apply the same checks to an export, a report, a bulk endpoint, and a search. A filter enforced on the list endpoint and forgotten on the export is a data leak, and it is the failure [[search.component.md]] requires one shared filter function to prevent.

## Four Questions per Request

| Level | The question | Where it is enforced |
| :- | :- | :- |
| Function | May this role call this at all? | One dependency on the route, and a route without one fails a test |
| Object | Is this record theirs? | The `where` clause of the query |
| Field | May this role see or set this field? | A response model and an input model per role, never the table's own model |
| Tenant | Is this inside their organization? | The tenant from the session, never from the request, and row-level security under it |

- **A test lists every route and fails when one has no authorization.** Public routes are a short list in the code, each with a reason.
- **The tenant, the user, and the role come from the session only.** One sent in a body, a header, or a path is ignored or refused.
- **Cached and indexed copies carry the same limits.** The caller or the tenant is part of the cache key, and a search index is filtered by the same rule as the table.
- **A background job runs with the rights of whoever asked for it**, checked again when it runs.
- **A file, an export, and a shared link are objects too.** A shared link names one object, expires, and can be withdrawn.

## The Server Owns the Flow

A flow can be attacked with nothing but valid requests, sent in the wrong order, twice, or with an unexpected number.

- **Write each flow as a list of states and the steps allowed between them**, and check it on the server on every step. Paying, approving, and shipping cannot be reached by calling the last step first.
- **The server computes every price, discount, total, balance, and limit** from its own data. A number from the client is a wish.
- **Refuse the numbers nobody means**: negative, zero, more decimals than the currency has, another currency, and anything above a stated maximum. Money is an integer of the smallest unit or a decimal, never a float.
- **Check the condition at the moment of the change.** A coupon, a stock level, a quota, and a permission are read again inside the transaction that uses them.
- **One person does not both ask and approve** where money, access, or deletion is concerned.

## Two Requests at Once

- **Make the check and the change one operation**: a conditional update that reports how many rows it changed, a row lock, or a unique constraint. Reading, deciding, and then writing is a race.
- **A unique constraint is what stops a second use** of a coupon, a vote, or an invitation. Code alone does not.
- **An unsafe operation takes an idempotency key**, stored with a hash of the body. The same key with another body is refused, and the same key with the same body returns the first answer.
- **Lock in a shared store when there is more than one instance.** A lock in memory protects one process.
- Test it: send twenty identical requests at the same moment and count the results.

## Automation and Volume

- Limit by account and by feature, not only by address: sign-ups, invitations, exports, searches, messages sent, and anything that costs money.
- Alert on a pattern no person makes, such as identifiers requested in order, or one account reading far more records than its peers.
- Cap what one call returns and what one day of calls returns.

## Administrators and Leavers

- An administrator has a second, ordinary account for daily work. The administrator's account is used for nothing else.
- Raise rights for a limited time and a stated reason, not permanently.
- **No account is shared.** An action must name one person.
- **Access ends on the day a person leaves or changes role**, on every system at once, from a list that exists before it is needed.
- Review who holds which role every three months, and remove what is unused.

## Definition of Done

- Every route answers the four questions, and a test fails on a route that does not.
- Tests use two users in two tenants, and each fails to read, change, delete, export, and search the other's records.
- Every role is tested against every action it may not perform.
- Every flow has its allowed steps written down and enforced on the server, and every amount is computed there.
- Twenty simultaneous requests produce one result where one is allowed.
- No shared account exists, and leavers are removed the same day.

## Related

- [[security.rules.md]]
- [[identity.rules.md]]
- [[endpoint.rules.md]]
- [[sql.rules.md]]
- [[api.rules.md]]
- [[search.component.md]]
