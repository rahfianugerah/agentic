> Up: [[../SKILL.md]]

# Test Taxonomy

Every kind of test, grouped by the stage where it runs, with one line each on what it catches. [[matrix.md]] picks from here only when its default table does not cover the risk. **Where a kind lives in a project, its tool, its folder, and its command, is the standard's `testing.rules.md`**, never this file.

## Pre-Production

Run before the code is deployed anywhere.

- **unit**: one function's logic in isolation.
- **functional**: one feature's behaviour through its public entry, such as a route.
- **component**: one UI component's behaviour in isolation. A component that only renders is covered by its end-to-end flow.
- **fuzz**: crashes and unhandled errors on malformed input, generated from the API schema or fed to a parser.
- **property-based**: a rule that must hold for every generated input, such as "parse then print returns the input".
- **formal verification**: every ordering in a model, or every input of a function, checked by a tool. Set up by `/agentic-qa-engineer formal`, and left in the project as `verification/<area>/VERIFY.md`.
- **static analysis**: bug patterns found without running the code, the type check included, with a security scanner beside them.
- **mutation**: tests that pass whatever the code does. Run on one module, never the whole repository.
- **coverage**: lines no test runs. Read as a list of gaps, never chased as a target.
- **benchmark**: a time or memory number against its budget, recorded and vetted by `/agentic-code-reviewer measure`.
- **contract**: a producer and a consumer that disagree about an interface, such as an API schema and the client built on it.
- **lint**: style and suspicious constructs, on every change.
- **acceptance**: each acceptance criterion from the requirements, as a named test, one per criterion ID, signed off by the owner.
- **regression**: a fixed bug coming back. A test that reproduces it, named after the behaviour, written before the fix.
- **smoke**: a build that does not start or serve at all. The health route and one read route, run first after every deploy.
- **usability**: a flow people cannot finish or understand. The owner or a user walks it on a phone; the findings go in the report.
- **UI**: a user flow breaking end to end in the browser, driven through stable test IDs; the themes are checked when the code reviewer runs the app.
- **penetration**: what an attacker can actually do. An attacker's pass on staging with the security reviewer, never production without the owner's approval.
- **threat modelling**: abuse nobody designed against. Assets, entry points, and abuse cases listed with the security reviewer before the build.
- **performance**: a page or a route outside its budget, against the budgets in the standard's performance files.

## Deploy

Run while a new version goes out, before users depend on it.

- **integration**: parts that work alone and fail together, such as a query against the real schema. Against a real database before the deploy, then the service against its staging database.
- **tap compare**: a new version that answers differently from the old one. The same requests sent to both versions, and the responses diffed.
- **load**: failure under many users at once, against staging.
- **shadowing**: a new version failing on real traffic. Real requests mirrored to it and its answers thrown away. It needs a proxy, so it is rarely worth it at small scale.
- **config**: a service that breaks with its deployed settings. The new version deployed with no traffic, then requests sent to it directly.
- **soak**: leaks that show only after hours. Normal load for hours, watching memory and the database connection pool.

## Release

Run while users start to reach the new version.

- **canarying**: a bad release reaching everyone. A small share of traffic sent to the new version, which is compared with the current one.
- **monitoring**: the canary doing worse than the current version. Error rate and p95 latency per version.
- **traffic shaping**: a rollout too fast to stop. Traffic moved in steps, such as 10, 50, then 100 percent, with the rollback to the previous version ready.
- **feature flagging**: a feature that must be switched off without a deploy. A flag read at runtime, removed once the rollout is done.
- **exception tracking**: new errors in production, grouped with their traces.

## Post-Release

Run against the live system, for as long as it runs.

- **teeing**: behaviour on real requests, replayed offline. Production requests copied to a test system and replayed there.
- **profiling**: where the time and memory actually go. A sampling profiler on a running process, or the browser's performance panel.
- **logs and events**: what happened on one request. Structured logs, queried by request ID.
- **chaos**: a failure the system does not survive. An instance killed, the database connection dropped, or a dependency slowed, on staging first.
- **monitoring**: a live system degrading. Dashboards and alerts on errors, latency, traffic, and saturation, each alert with an owner.
- **A/B**: which of two variants serves users better. Traffic split between them, judged on one metric chosen before the test starts.
- **tracing**: where a slow request spends its time across services. Spans from the frontend through the API to the database.
- **dynamic exploration**: behaviour nobody specified. A person or an agent explores the live app without a script.
- **real user monitoring**: speed as real users get it. Web Vitals (LCP, INP, CLS) sent from real browsers to an endpoint.
- **auditing**: who did what, and whether anyone checks. The audit trail of sensitive actions, read on a schedule.
- **on-call experience**: an alert that wakes someone and does not help. Each alert says what broke and links its runbook, tested by paging yourself.

## Related

- [[../SKILL.md]]
- [[matrix.md]]
- [[formal.md]]
- [[citations.md]]
