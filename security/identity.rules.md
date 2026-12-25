---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# Identity and Session Security Standard

Who is calling, how they prove it, and how long the proof lasts. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here. [[auth.rules.md]] owns the identity source, the token format, and the shared sign-in; this file sets the strength of each step.

## Workflow

```mermaid
flowchart TD
  S["Sign-in"] --> L{"Within the rate limit?"}
  L -->|No| X["The same generic answer"]
  L -->|Yes| P{"Credential valid?"}
  P -->|No| X
  P -->|Yes| M{"Second factor valid?"}
  M -->|No| X
  M -->|Yes| N["New session, old one closed"]
  N --> C{"Critical action?"}
  C -->|Yes| R["Prove it again"]
  C -->|No| U["Continue until idle or expired"]
```

## 3. Authentication and Password Management

- Require authentication for all pages and resources except those explicitly public.
- Enforce all authentication controls on the server.
- Use standard, tested authentication services wherever possible.
- Centralize all authentication controls, including wrappers around external services.
- Segregate authentication logic from the requested resource, redirecting to and from the centralized control.
- Ensure authentication controls fail securely.
- Make administrative and account management functions at least as secure as primary authentication.
- Store only cryptographically strong, one-way, salted password hashes, and make the credential store writable only by the application. Avoid MD5. **A password is hashed, never encrypted**, and the hash is then encrypted at rest as a second layer, per "Password Storage and Encryption at Rest" in [[crypto.rules.md]].
- Implement password hashing on the server.
- Validate authentication data only after all input is complete, especially for multi-page authentication.
- Use identical, non-revealing failure responses ("Invalid username and/or password"), identical in both display and source.
- Authenticate connections to external systems involving sensitive information or functions.
- Encrypt credentials for external services and store them in a protected location on a trusted system, never in source code.
- Transmit authentication credentials only via HTTP POST.
- Send non-temporary passwords only over encrypted connections or as encrypted data.
- Enforce password complexity per policy or regulation.
- Enforce password length per policy or regulation; 8 or more is common, 16 or more and pass phrases are better.
- Obscure password entry on screen.
- Disable accounts after a set number of failed logins, long enough to deter brute force but not to enable denial of service.
- Apply account-creation-level controls to password reset and change operations.
- Ensure reset questions allow sufficiently random answers.
- For email-based resets, send only to a pre-registered address with a temporary link or password.
- Give temporary passwords and links short expiration times.
- Force a change of temporary passwords on next use.
- Notify users when a password reset occurs.
- Prevent password re-use.
- Require passwords to be at least one day old before change, to deter re-use cycling.
- Enforce password changes per policy, and control reset intervals administratively.
- Disable "remember me" for password fields.
- Report last account use, successful or not, at the next successful login.
- Monitor for attacks spraying one password across many accounts, which bypasses per-account lockout.
- Change or disable all vendor-supplied default passwords and user IDs.
- Re-authenticate before critical operations.
- Use multi-factor authentication for highly sensitive or high-value accounts.
- If using third-party authentication code, inspect it for malicious content.

## 4. Session Management

- Use the server or framework session management controls, and accept only those session identifiers as valid.
- Create session identifiers only on the server.
- Use well-vetted algorithms producing sufficiently random session identifiers.
- Set the cookie domain and path for authenticated session cookies to an appropriately restricted value.
- Fully terminate the session and connection on logout.
- Make logout available on every authenticated page.
- Set a short inactivity timeout, balanced against business need; rarely more than a few hours.
- Disallow persistent logins, and enforce periodic termination even for active sessions on sensitive applications.
- If a session existed before login, close it and establish a new session after successful login.
- Generate a new session identifier on any re-authentication.
- Do not allow concurrent logins with the same user ID.
- Never expose session identifiers in URLs, error messages, or logs; keep them in the HTTP cookie header only.
- Protect server-side session data with appropriate access controls.
- Periodically rotate the session identifier and invalidate the old one.
- Generate a new session identifier when connection security changes from HTTP to HTTPS; prefer consistent HTTPS throughout.
- Use per-session strong random tokens for sensitive server-side operations, as a CSRF defense.
- Use per-request strong random tokens for highly sensitive or critical operations.
- Set the `Secure` attribute on cookies sent over TLS.
- Set `HttpOnly` on cookies unless client-side scripts specifically need them.

## The Password Policy

This is the policy the checklist above refers to. A law or a contract that asks for more wins.

- **At least 15 characters where the password is the only factor**, and at least 8 where a second factor is always required. Allow at least 64.
- **Check every new password against a list of common and leaked ones**, and against the user's own name, the address, and the product's name. Refuse a match and say why.
- **No composition rule and no change on a calendar.** Both push people toward predictable passwords. Where a regulation demands one, record which. A change is forced at once on any sign of compromise.
- Allow paste and a password manager, spaces, and every printable character. Never cut a long password short silently.
- **Security questions are never enough on their own** to reset anything.

## Second Factor and Recovery

- **Passkeys or a hardware key for every administrator, every remote access, and every account that can deploy.** Offer them to everyone. A generated code is acceptable elsewhere, and a code by SMS never is for an administrator.
- **A push prompt shows a number to match** and is limited to a few attempts, so a tired person cannot approve an attacker by reflex.
- **Resetting a factor is as strict as enrolling one.** The help desk calls back on a known number, and the reset is logged, announced to the user, and holds sensitive actions for a day.
- Recovery codes are shown once, stored as hashes, and work once each.
- A reset link carries at least 128 bits of randomness, works once, expires within 15 minutes, and ends every other session when used.

## Nothing Tells an Attacker Who Exists

- Sign-in, sign-up, and reset give the same text, the same status, and the same response time for a known and an unknown account. Verify against a dummy hash when the account does not exist.
- Limit by account, by address, and by the whole system. An attacker with many addresses defeats the second, and one with many accounts defeats the first.
- Slow an attack down with growing delays rather than a permanent lock an attacker can use against a real user.

## Validating a Token

Every service checks the whole list, in this order, and refuses at the first failure:

1. The length, against a cap of 8 KB, before anything is parsed.
2. The algorithm, equal to the one fixed in the code, and a key type that fits it. **A public key is never usable as a shared secret.**
3. The key, by looking `kid` up in the service's own key set. `kid` is never a path, a URL, or part of a query, and `jku`, `x5u`, `jwk`, and `x5c` in the header are never followed.
4. The signature, and no unknown entry in `crit`.
5. `iss` and `aud`, matched exactly.
6. `exp`, `nbf`, and `iat`, with at most 60 seconds of clock difference.
7. The token's purpose, so an identity token or a refresh token is not accepted as an access token.

- An access token lives **5 to 15 minutes**. Its `jti` goes on a deny list at sign-out, at a password change, and at a role change, and a sensitive route checks that list.
- **A refresh token used twice ends the whole family** and every session it created.
- Rotate the signing key every 6 to 12 months, and at once on any suspicion. **A cached key set lives at most one hour**, so a withdrawn key stops working the same day.
- For an API that moves money or health data, bind the token to its holder with DPoP or mutual TLS, so a copied token is useless.

## OAuth and OpenID Connect

- **PKCE with `S256` for every client**, confidential ones included. No implicit flow and no password grant.
- `redirect_uri` matches a registered value character by character. No wildcard, no prefix match, and no open redirect behind it.
- `state` is random, tied to the browser session, and works once. `nonce` is checked in the identity token, and the issuer in the answer is checked where more than one provider is used.
- An authorization code works once and expires within 60 seconds. A second use revokes what the first one issued.
- **A mobile or desktop app uses the system browser** and an app link it has proven to own, never an embedded web view. A client secret inside an app or a page is not a secret.
- **Never join two accounts because their email addresses match.** Require a verified address and a fresh sign-in to the existing account.
- Offer the device code flow only on a device with no browser, and show which application and which place is asking.
- With SAML, check the signature on the exact element that is read, the audience, the time window, and that the answer was asked for, and accept each assertion once.

## Sessions in Practice

- **A session ends after 1 hour idle and 24 hours in total; an administrator's after 15 minutes idle and 12 hours in total.** Shorter is always allowed. Longer is a risk the owner accepts in `SECURITY.md`.
- Name a cookie that stays on one host `__Host-<name>`. **A cookie shared across subdomains, per [[auth.rules.md]], is `__Secure-<name>`, and then every subdomain is trusted**: no user content, no third-party host, and no unused DNS record under that domain.
- A password change, a factor change, or a role change ends every other session.
- **One session per user**, as the checklist asks. A new sign-in ends the old session and tells the user, so a stolen session shows itself.
- A session that changes country or device signature within minutes proves itself again.

## Definition of Done

- Administrators and everyone who can deploy sign in with a phishing-resistant factor.
- New passwords meet the length above and are checked against a leaked list.
- A known and an unknown account cannot be told apart, by text, status, or time.
- Every service runs all seven token checks, each with a test that breaks it.
- A reused refresh token ends the family, and a withdrawn signing key stops working within an hour.
- Sessions expire on both clocks, and a sensitive change ends the others.

## Related

- [[security.rules.md]]
- [[auth.rules.md]]
- [[crypto.rules.md]]
- [[access.rules.md]]
- [[login.component.md]]
- [[secret.rules.md]]
