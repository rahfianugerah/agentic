---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# Input and Injection Security Standard

Every injection is the same mistake: a value someone else wrote becomes part of an instruction. This file covers what comes in, how it is parsed, and how it goes out again. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here. SQL is in [[sql.rules.md]], the browser side in [[web.rules.md]], and uploads in [[files.rules.md]].

## Workflow

```mermaid
flowchart TD
  V["A value from outside the process"] --> S["Size and depth within the cap?"]
  S -->|No| X["Reject"]
  S -->|Yes| P["Parsed once, by one safe parser"]
  P --> M{"Fits the typed model, with no unknown field?"}
  M -->|No| X
  M -->|Yes| L["Used as data: a parameter, an argument, a text node"]
  L --> E["Encoded for the place it is written to"]
```

## 1. Input Validation

- Perform all validation on a trusted system (the server), never relying on the client.
- Identify every data source and classify it as trusted or untrusted; validate all data from untrusted sources, including databases, file streams, and external APIs.
- Route input through a centralized validation routine rather than ad-hoc per-call checks.
- Specify explicit character sets, such as UTF-8, for all input sources.
- Canonicalize input to a common character set *before* validating.
- Reject input on any validation failure; fail closed.
- If UTF-8 extended character sets are supported, validate *after* UTF-8 decoding completes.
- Validate all client-provided data before processing: parameters, URLs, and HTTP headers including cookie names and values, plus automated postbacks from JavaScript or embedded code.
- Verify header values in both requests and responses contain only ASCII characters.
- Validate data arriving from redirects, since an attacker can submit content directly to the redirect target and bypass earlier validation.
- Validate the expected data type.
- Validate the data range.
- Validate the data length.
- Validate against an allow-list of permitted characters wherever possible.
- If hazardous characters must be allowed, add compensating controls: output encoding, task-specific APIs, and downstream-use accounting. Common hazardous characters are `< > " ' % ( ) & + \ \' \"`.
- Where the standard routine cannot cover them, check discretely for null bytes (`%00`), newline characters (`%0d`, `%0a`, `\r`, `\n`), and path traversal sequences (`../`, `..\`, and encoded forms such as `%c0%ae%c0%ae/`), using canonicalization to defeat double encoding and obfuscation.

## 2. Output Encoding

- Perform all encoding on a trusted system (the server).
- Use a standard, tested routine for each type of outbound encoding.
- Contextually output-encode all data returned to the client that originated outside the trust boundary. HTML entity encoding is one example, not a universal answer.
- Encode all characters unless they are known safe for the target interpreter.
- Contextually sanitize all untrusted output sent into SQL, XML, and LDAP queries.
- Sanitize all untrusted output sent into operating system commands.

## Untrusted Input

Anything that arrives from outside the process is untrusted: a request body, a query parameter, a path parameter, a header, a cookie, an uploaded file and its name, a webhook payload, a model response, and any value read back from another service's API. Trusted means written by this codebase, not sent by your own frontend.

- Validate at the boundary with a Pydantic v2 model, per [[api.rules.md]]. Never read a raw `dict` out of a request and pass it into logic.
- Set `model_config = ConfigDict(extra="forbid")` on a request model, so an unexpected field is rejected rather than silently ignored.
- **Never bind a request body straight onto an ORM model.** Declare an explicit input schema listing only the fields a client may set, or a client will eventually set `role`, `is_admin`, or `tenant_id` on a record it does not own.
- Bound every string with a maximum length and every number with a range. An unbounded string is a memory and storage problem before it is a security one.
- Validate on the server even when the same rule already runs in the browser. Client-side validation is a convenience for the user, never a control.
- Reject rather than repair. Do not strip characters and continue; a value that fails validation returns a `422`, per [[api.rules.md]].
- Never build a regular expression from user input, and keep app-side patterns free of nested quantifiers, which can be driven into catastrophic backtracking.

## Command Execution, Deserialization, and Templates

- **Never pass user input to a shell.** Use an argument list and never `shell=True`; a shell is what turns a filename into a command.
- **Never deserialize untrusted data with `pickle`, `yaml.load`, or an equivalent.** Use JSON, or `yaml.safe_load`. `pickle` executes arbitrary code, which makes a downloaded model file a remote code execution vector; prefer `safetensors` or a JSON format.
- Never build a template from user input. A user value is passed to a template as data, never concatenated into the template source.
- Never let a request name a module, a class, or a function to import or call.

## Reaching Code Execution

Code execution is the worst result an input can have, so each road to it is closed on its own.

- **Call a library, not a program.** Where a program is unavoidable, its path is fixed in the code, its arguments are a list, user values come after `--`, and a value that starts with `-` is refused, so it cannot become an option.
- **Give the child process nothing it does not need**: an empty environment, a working directory of its own, a time limit, and no network.
- **Never evaluate an expression a user wrote.** A formula, a filter, or a rule is parsed into a fixed grammar of your own, never handed to the language's evaluator or to an expression language of the framework.
- **Turn off what evaluates by itself**: debug consoles, remote management endpoints, hot reload, and expression lookups inside a logging library.

### Deserialization by Language

A signed or encrypted blob is verified before it is parsed. A message queue, a cache, a cookie, and a shared disk are all untrusted sources here.

| Language | Never on data you did not write | Use |
| :- | :- | :- |
| Python | `pickle`, `marshal`, `shelve`, `jsonpickle`, `joblib.load`, `torch.load` without `weights_only=True` | JSON into a typed model, `safetensors` |
| Java, Kotlin | `ObjectInputStream`, `XMLDecoder`, default typing in Jackson | JSON into a fixed class. Where it cannot be removed, an `ObjectInputFilter` allowlist |
| .NET | `BinaryFormatter`, `LosFormatter`, `NetDataContractSerializer`, `TypeNameHandling` other than `None` | `System.Text.Json` into a fixed class |
| PHP | `unserialize`, any file function on a `phar://` path | `json_decode` |
| JavaScript | `node-serialize`, `eval`, `vm` used as a sandbox | `JSON.parse`, then a schema |
| Ruby | `Marshal.load`, `YAML.unsafe_load` | JSON, `YAML.safe_load` |

### Server Templates

- Load a template from the application's own files by a fixed name. **Never call `render_template_string`, `from_string`, or an equivalent with a value from a request, a table, or a file a user can change.**
- Keep automatic escaping on for every template, not only for files named `.html`.
- Where users must write templates, use a language with no logic, or render in a sandboxed environment inside a separate process that holds no secret and no network.

## Parsers

- **XML: turn document types off entirely** and refuse a document that declares one, rather than ignoring the declaration. No external entity, no external schema or stylesheet, no XInclude. SVG, DOCX, XLSX, SOAP, SAML, and RSS are all XML, so the rule covers each of them.
- **Cap the depth and the size before parsing**: nesting at 20 levels, and every list, string, and document at a number the feature needs.
- **Use a linear-time regular expression engine, or a time limit,** for a pattern applied to a long input.
- **Escape with the library's own function** for LDAP, XPath, and a NoSQL query. Where a string is expected, an object is refused, so an operator cannot arrive inside a value.
- **Refuse carriage return and line feed** in anything written into a header, a mail field, a redirect, or a log line.
- **Prefix a cell that starts with `=`, `+`, `-`, `@`, a tab, or a carriage return** with a single quote when exporting CSV or a spreadsheet, so an export does not run as a formula.

## Ambiguous Input

Two components that read one request differently are a way around both.

- **Refuse a duplicate**: a query parameter, a form field, a JSON key, or a header sent twice where one is expected. Never take the first or the last one silently.
- **Normalise once, first, and then validate.** Decode a value exactly once. Compare an identifier in one Unicode form, and refuse a name that mixes scripts where it would imitate another.
- **Refuse the keys `__proto__`, `constructor`, and `prototype`** in JavaScript, and merge untrusted objects only into a `Map` or an object with no prototype.
- **Ignore every header that rewrites the request**, such as `X-HTTP-Method-Override` and `X-Original-URL`. Read `X-Forwarded-For` and `X-Forwarded-Proto` only from the proxy's own address.
- **Validate the value that is used**, not a copy of it. The check and the use take the same parsed object.

## Definition of Done

- Every input is capped in size and depth, parsed once, and matched to a typed model that refuses unknown fields.
- No request value reaches a shell, an evaluator, a template source, or an unsafe deserializer, in any language the project uses.
- XML document types are off in every parser, office formats and SVG included.
- Duplicate parameters, rewriting headers, and prototype keys are refused.
- A test sends hostile text to each field that ends up in a query, a command, a template, a header, or an export.

## Related

- [[security.rules.md]]
- [[api.rules.md]]
- [[sql.rules.md]]
- [[web.rules.md]]
- [[files.rules.md]]
- [[model.rules.md]]
