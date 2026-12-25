---
tags:
  - kind/rule
  - layer/frontend
  - topic/security
---

> Up: [[security.rules.md]]

# Web Security Standard

Everything between a browser, the proxy, and the application, plus every request the server makes on its own. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here.

## Workflow

```mermaid
flowchart TD
  R["A request arrives"] --> F{"One clear length, a known host, a known method?"}
  F -->|No| X["Rejected at the proxy"]
  F -->|Yes| O{"Changes state?"}
  O -->|Yes| C{"From the app's own origin?"}
  C -->|No| X
  C -->|Yes| H["Handled"]
  O -->|No| H
  H --> E["Answered with the security headers and an explicit content type"]
```

## HTTP Surface

- Disable the interactive API docs and the OpenAPI schema in production, or require authentication for them.
- Configure CORS with an explicit origin list. Never use `*`.
- Apply rate limiting to the login endpoint and to any other sensitive one. Store lockout state in a shared store, such as a database or cache. Never store it only in the memory of a single worker.
- Require authentication on every upload endpoint.
- Bind services to `127.0.0.1` on the host, behind a reverse proxy. Never bind a database to `0.0.0.0`.
- Terminate TLS at the proxy and serve every host over HTTPS.
- Set `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` or an equivalent CSP directive, and `Referrer-Policy` on responses.
- Serve a Content Security Policy. Start from `default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'`, and widen it only for a source the app genuinely loads. A CSP is the last line of defence when an XSS bug reaches production.
- **Never use `unsafe-inline` or `unsafe-eval` in a CSP.** They remove most of what the policy is for.
- Send `Strict-Transport-Security` on every HTTPS response.

## Cross-Site Scripting

React escapes text by default, so an XSS bug in this stack almost always comes from one of a small number of deliberate escapes from that default.

- **Never use `dangerouslySetInnerHTML`.** If rendering stored HTML is genuinely required, sanitize it with a maintained sanitizer at render time, and record the deviation in the project README.
- Never write to `innerHTML`, `outerHTML`, `document.write`, or `insertAdjacentHTML` with a value that is not a literal in the source.
- Never pass a user value to `eval`, `new Function`, `setTimeout` with a string body, or a dynamic `import()` of a user-supplied path.
- Validate any URL before putting it in `href` or `src`. Allow `http:` and `https:` only, so `javascript:`, `data:`, and `vbscript:` cannot execute. This applies to a link stored in the database as much as to one typed in a form.
- **Never build a highlighted search result by concatenating HTML around the matched text.** Split the string and render the parts as children, so the user's own query cannot become markup. This is the most likely XSS in an app that has a search box, per [[search.component.md]].
- Never inject a server value into an inline `<script>` block or into a global state assignment on `window`. Send it through the API as JSON.
- Set `Content-Type: application/json` on every JSON response and never `text/html`, so a reflected value cannot be rendered as a document.
- Treat a model response as untrusted input. It is generated from data a person typed, so it can carry markup or a prompt aimed at whatever renders it. Never render it as HTML.

## Cross-Site Request Forgery

Sessions are `HttpOnly` cookies, per [[auth.rules.md]], so the browser attaches them to a cross-site request automatically. Cookie auth without a CSRF control is exploitable.

- Set `SameSite=Lax` at minimum on the session cookie, plus `Secure` and `HttpOnly`. Use `SameSite=Strict` where the app never needs to be entered from an external link.
- Add a CSRF token, checked on every state-changing request, when any flow requires `SameSite=None`.
- **Never perform a state change on a `GET`.** A `GET` that deletes something is exploitable through an image tag.
- Keep the CORS origin list explicit, as above. `Access-Control-Allow-Credentials: true` combined with a reflected origin is equivalent to having no origin check at all.

## Redirects and Outbound Requests

- Validate every redirect target against an allowlist of known app origins. A `next` parameter in a login flow is the live example: unchecked, it turns a trusted login URL into a redirect to an attacker's page that looks like it came from the product.
- Never redirect to a target taken from a request without that check, including one taken from the `Referer` header.
- Validate every URL the server itself fetches. A user-supplied URL must not be able to reach `localhost`, a private range, or a cloud metadata address, which is how an internal service gets read from outside.
- Give every outbound request a timeout and a size cap.

## The Full Content Security Policy

The policy under "HTTP Surface" is where a project starts. A page that signs people in ends here:

- **Scripts by nonce**: `script-src 'nonce-<random>' 'strict-dynamic'`, with a fresh random nonce on every response. A static site uses hashes instead.
- **Trusted Types**: `require-trusted-types-for 'script'`, so assigning a plain string to a dangerous DOM property fails in the browser instead of running.
- `form-action 'self'`, so an injected form cannot send a password elsewhere, and `connect-src` limited to the project's own APIs.
- **Every violation is reported** to an endpoint someone reads. A new policy runs in report-only mode first, and is enforced within one release.
- **A third-party script is a dependency that runs with the user's session.** Host it yourself, or pin it with an integrity hash. Never load one on a sign-in or a payment page.

## Browser Isolation

- Send `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Resource-Policy: same-origin`, and loosen each only for a page that needs it. Add `Cross-Origin-Embedder-Policy: require-corp` where the page allows it.
- Send a `Permissions-Policy` that turns off the camera, the microphone, the location, and payment, unless the page uses them.
- **Check `Sec-Fetch-Site` on every state change** and refuse `cross-site`, with `Origin` as the fallback. This is a second layer beside the cookie attributes and the token, not a replacement. The one exception is a sign-in answer the identity provider posts back: one fixed callback route, on a list in the code, protected by `state` and the checks in [[identity.rules.md]].
- **Check the sender's exact origin in every `message` listener**, and name the exact target origin in every `postMessage`. Never `*`.
- Put content from a user or a third party in a sandboxed frame on another domain, without `allow-same-origin` and `allow-scripts` together.
- A service worker is served only from a path no user can write to, and its scope is as narrow as the feature.
- Look up elements by reference rather than by a global name, so injected markup with an `id` cannot replace a variable.

## Requests the Server Makes

An address a user can influence is checked in two stages, because the first check alone can be answered differently a moment later.

1. **Parse it once.** Accept `https` and the expected port only. Refuse a user name inside the address, a bare number as a host, and any host outside the allowlist where there is one.
2. **Resolve the name and check every address it returns.** Refuse loopback, private, link-local, multicast, and reserved ranges, in IPv4, in IPv6, and in IPv4 written inside IPv6.
3. **Connect to the address that was checked**, not to the name again.
4. **Follow no redirect.** Where one is needed, each hop repeats steps 1 to 3.
5. **Send no credential of the server's own**, and never return the raw answer to the caller: check its type and size, and return only the part the feature needs.

- **Send every outbound call through an egress proxy with an allowlist** where the platform offers one, and block the metadata addresses, such as `169.254.169.254`, for every workload that does not need them.
- **A converter is a client too.** A headless browser, a PDF renderer, an image library, and a link preview all fetch what a document names, so they run with no network or behind the same check.
- **Map a redirect to a name, not to an address.** `next=orders` looked up in a table cannot be pointed elsewhere.

## Request Framing, Hosts, and Caches

- **One way to state the length.** Refuse a request that carries both `Content-Length` and `Transfer-Encoding`, a repeated length, or a malformed chunk. Refuse it, do not repair it.
- **Keep the proxy and the application server current and strict, and use HTTP/2 to the application where both support it**, so the two never disagree on where a request ends. Close the connection after a malformed request.
- **Drop hop-by-hop headers and any header the client names in `Connection`** at the proxy, and overwrite every forwarding header there.
- **Accept only the project's own host names**, and build an absolute link, such as one in a reset email, from configuration and never from the `Host` header.
- **Never store an answer that depends on the session in a shared cache.** Send `Cache-Control: no-store` on it, and put everything that changes an answer into the cache key.
- **Cache by route, never by what the address looks like**, so `/account/x.css` is not stored as a style sheet.

## The Front Door

- **A web application firewall is never the only control.** It buys time while the code is fixed, and a finding is not closed because a rule blocks today's version of it.
- **The application is not reachable around the front door.** It accepts connections from the proxy only, by network rule or by a verified identity.
- Limit the rate at the edge by address and by account, and again in the application for sign-in, reset, search, export, and anything that costs money.

## Definition of Done

- A page that signs people in has a nonce or hash policy with Trusted Types, and its violations are read.
- The isolation headers are sent, and a cross-site state change is refused.
- Every server-side fetch of a user-influenced address is checked before and after resolution, follows no unchecked redirect, and cannot reach a metadata address.
- A request with two lengths, an unknown host, or a duplicate header is refused.
- No personal answer is stored in a shared cache, and the application cannot be reached except through the proxy.

## Related

- [[security.rules.md]]
- [[input.rules.md]]
- [[identity.rules.md]]
- [[infrastructure.rules.md]]
- [[auth.rules.md]]
- [[pwa.rules.md]]
