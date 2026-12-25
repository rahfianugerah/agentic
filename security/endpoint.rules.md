---
tags:
  - kind/rule
  - layer/backend
  - topic/security
---

> Up: [[security.rules.md]]

# API and Service Security Standard

Every machine-readable door: REST, GraphQL, gRPC, WebSocket, webhooks, and the keys services use between themselves. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here. The shape of the contract is in [[api.rules.md]].

## Workflow

```mermaid
flowchart TD
  R["A call arrives"] --> K{"Known version, method, and content type?"}
  K -->|No| X["404, 405, or 415"]
  K -->|Yes| A{"Token or key valid, with the scope?"}
  A -->|No| Y["401 or 403"]
  A -->|Yes| L{"Within size, rate, and cost?"}
  L -->|No| Z["413 or 429"]
  L -->|Yes| H["Handled, scoped to the caller"]
```

## 15. API Security

The API items the controls above do not already name. Tokens and sessions are owned by [[auth.rules.md]]; these add to it.

**Authentication and tokens:**

- Never use HTTP Basic authentication for an API.
- Fix the token algorithm on the server, such as `algorithms=["RS256"]`. Never read it from the token header, and reject `none`.
- A symmetric signing secret, where one is unavoidable, is at least 256 bits of random data.
- Keep the access token and the refresh token as short-lived as the product allows.
- Never put personal or sensitive data in a token payload, and keep the payload small. Anyone holding the token can read it.

**OAuth:**

- Validate `redirect_uri` on the server against an exact allowlist.
- Use the authorization code flow with PKCE. Never `response_type=token`.
- Send and check a `state` value on every authorization request, against cross-site request forgery.
- Give every client a default scope, and validate the requested scope per client.

**Access control:**

- TLS 1.2 or later, with secure ciphers only.
- Reach a private or internal API only from an allowlist of networks or addresses. On Cloud Run, internal ingress or IAM.

**Input:**

- Answer an unsupported HTTP method with `405`.
- Validate `Content-Type` on every request with a body, and `Accept` where the API serves more than one format. Reject a mismatch with `415` or `406`.
- Send a token in the `Authorization` header or the session cookie, never in a URL.
- Cap the request body size in the application, not only at the platform.

**Processing:**

- Keep a personal identifier out of a URL: `/me/orders`, not `/users/242/orders`.
- Expose a UUID as a public identifier, never an auto-increment integer. It is still not an authorization control, per "Authorization and Object Access" in [[access.rules.md]].
- Disable external entities and entity expansion in every XML parser, against XXE. In Python, parse with `defusedxml`.
- Stream a large payload, or process it in the background, rather than holding a worker on it.
- Validate an upload's size as well as its type, per [[media.rules.md]].

**Output:**

- A pure JSON API sends `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`. The frontend keeps its own policy, per "HTTP Surface" in [[web.rules.md]].
- Never return a credential, a token, a password hash, or a stack trace in a response.
- Return the status code that matches the outcome, per [[api.rules.md]].

**CI and CD:**

- Cover the security cases in unit and integration tests: a denied role, another user's object, an expired token, an oversized body.
- Review every change by someone other than its author. No self-approval.
- Run static security analysis, such as Bandit or Semgrep, on every change.
- Keep a rollback plan for every deployment, per [[deploy.rules.md]].

**Monitoring:**

- Centralize the logs of every service in one place; on this stack, Cloud Logging.
- Monitor every request, response, and error, and alert on the error rate through a channel someone reads.
- Use an intrusion detection or prevention system where the infrastructure offers one, such as Cloud Armor in front of a public load balancer.

## API Keys Between Services

- Scope every key with a `resource:action` format, for example `report:read` or `user:read`. A key must only be able to perform what it is scoped for.
- Issue one key per client. Never share a single global key across every client, so each key can be revoked and audited independently.
- Send the key in an `X-API-Key` header, and authenticate it against a stored SHA-256 hash compared with `compare_digest`. **An authentication path never decrypts anything.**
- A project may let a key be shown again after it is issued. That path stores the key encrypted under a key management service, beside the hash and never in place of it, gated by administrator access, re-authentication, a rate limit, and an audit row, per "API Key Lifecycle" in [[api.rules.md]].
- A key with no expiry is permitted only when asked for explicitly, with a written reason and a recorded `last_used_at`. Never the default.
- Never issue a key with full administrative access.
- Never write a key value to a log, a trace, an error message, or an audit row. Record the key's identifier and prefix instead.

## Limits on Everything

A limit nobody set is a limit an attacker finds. Each one below exists in the code, with a number, before release.

| What | Default |
| :- | :- |
| Body of an ordinary request | 1 MB, and an upload follows [[media.rules.md]] |
| Page size | Capped per [[api.rules.md]], and a larger request is refused |
| Items in one batch | 100 |
| Time one request may run | 30 seconds, and longer work goes to a job |
| Calls per account and per key | A number per route, lower for sign-in, export, search, and anything that costs money |

- Answer `429` with `Retry-After`. Count in a shared store, not per worker.
- Bound every fan-out: one request never starts an unlimited number of queries, emails, or calls.

## Know Every API There Is

- **An API nobody remembers is the one that gets used.** Every route is in the generated contract, and a route outside it fails the build.
- An old version has an end date from the day the new one ships, and is switched off on it. Until then it gets the same fixes.
- Staging and internal APIs carry the same controls. Being hard to find is not one of them.
- **An answer from someone else's API is untrusted input.** Validate it, cap its size, time it out, and follow no redirect out of it.

## GraphQL

- Introspection, field suggestions, and the interactive explorer are off in production.
- **Authorization is in every resolver**, or in one layer every resolver goes through, never only on the query a page happens to send.
- Cap the depth at 10, the aliases, the total cost, and the batch at 5 operations, and count each operation in a batch against the rate limit.
- Prefer a stored list of allowed queries for the project's own clients.
- No mutation over `GET`, and only `application/json`, so a form on another site cannot send one.

## gRPC

- Server reflection is off in production, and the service is reachable only from its callers' network.
- Both sides identify themselves with mutual TLS or workload identity, and an interceptor checks the right on every method.
- Set a maximum message size and a deadline on every call, and validate fields as a REST body is validated.

## WebSocket and Server-Sent Events

- **Check `Origin` against the list during the handshake.** The browser does not apply CORS here, so nothing else will.
- Authenticate during the handshake, never with a token in the URL, and check the token again when it expires on a long connection.
- **Authorize every message and every subscription**, not only the connection.
- Limit the size, the rate, and the number of connections per account, and close an idle one.

## Webhooks

- **Receiving:** check the signature over the raw body in constant time before parsing, refuse a timestamp older than 5 minutes, and process each event identifier once.
- **Sending:** a callback address is a user-supplied URL, so it passes "Requests the Server Makes" in [[web.rules.md]] at registration and again at every delivery. Sign every call with a secret per receiver.
- Never put personal data in the body where an identifier the receiver can look up would do.

## Definition of Done

- Every limit in the table has a number and a test.
- The contract lists every route, and an undocumented one fails the build.
- GraphQL, gRPC, and WebSocket each authorize per operation, not per connection.
- Every webhook is signed, dated, and handled once.
- Every old version has a date on which it ends.

## Related

- [[security.rules.md]]
- [[api.rules.md]]
- [[access.rules.md]]
- [[identity.rules.md]]
- [[web.rules.md]]
- [[secret.rules.md]]
