---
tags:
  - kind/rule
  - topic/workflow
---

> Up: [[README.md]]

# Testing Standard

> [!important]
> Where each kind of test lives in this stack: the tool, the folder, and the command that runs it. A test plan names a kind; this file says where that kind is written and how it runs.

## Core Requirement

A kind of test, such as integration or load, means nothing until it names a tool and a folder. This file is that map for the stack in [[stacks.rules.md]]: pytest on a real PostgreSQL for the backend, Playwright in both themes for the frontend, Locust and Lighthouse for the budgets, and Cloud Run for what runs during and after a deploy.

- **The layer files hold the detail.** [[testing.backend.md]] has the backend tools, layout, fixtures, and daily run; [[testing.frontend.md]] has the Playwright config, the `data-testid` selectors, and the frontend daily run. The general rules, such as testing behaviour rather than implementation, are in [[codes.rules.md]].
- **Pick the fewest kinds that cover the risk**, each for a risk named in one sentence. Lint, type checks, and static analysis run on every change and are never a pick.
- **A new test dependency, such as Hypothesis or fast-check, is the owner's call.** Name it in the plan rather than adding it.

## Workflow

```mermaid
flowchart TD
  A["A kind of test, picked for a named risk"] --> S{"When does it run?"}
  S -->|Before any deploy| P["Pre-production: pytest, Vitest, or Playwright in test/"]
  S -->|While a version goes out| D["Deploy: a tagged revision with no traffic, or staging"]
  S -->|While users start to reach it| R["Release: traffic moved to the new revision in steps"]
  S -->|For as long as it runs| L["Post-release: logs, metrics, and traces of the live service"]
  P --> T["scripts/test-all.sh runs it and writes JSON evidence"]
```

## Layout

- **`test/` mirrors `app/`**: the test for `app/orders/service.py` is `test/orders/test_service.py`, per [[testing.backend.md]].
- **End-to-end specs are `test/e2e/<flow>.spec.ts`**, one per flow, configured in `playwright.config.ts`, per [[testing.frontend.md]].
- **The load script is `test/load/locustfile.py`**, per [[performance.backend.md]].
- **`scripts/test-all.sh` is the one entry point that runs every suite.** It is created with the first testable code, and run as `bash scripts/test-all.sh`.
- Test infrastructure is `test/`, `scripts/test-all.sh`, and `playwright.config.ts`. Everything else is application code.

## Pre-Production

Run before the code is deployed anywhere.

| Kind | Where it lives |
| :- | :- |
| unit, backend | Plain pytest functions in `test/<area>/test_<module>.py` |
| unit, frontend | Vitest, only for a parser, a formatter, or a calculation |
| functional | pytest calling a route through FastAPI's `TestClient`, or through `httpx.AsyncClient` in an `async` test |
| component | The flow's Playwright spec, for a component that only renders; Vitest when it holds logic |
| contract | Every status code, the error shape, the pagination limits, and the response fields checked against `API.md`. `app.openapi()` compared with the committed schema, and the frontend client type-checked against it with `npx tsc -b` |
| integration | pytest through `TestClient` against a real PostgreSQL 18 from `testcontainers`, never SQLite, a mock, or a mocked database |
| property-based | Hypothesis in pytest; fast-check in Vitest |
| fuzz | Schemathesis against `/openapi.json`, or Hypothesis feeding a parser |
| formal verification | TLA+ and TLC for a model, Lean for a proof, or CrossHair for a Python function, on one module |
| static analysis | `ruff check .` and `npx tsc -b`, with Bandit or Semgrep for security |
| lint | The lint and format checks in [[stacks.rules.md]], on every change |
| mutation | mutmut for Python, StrykerJS for TypeScript, on one module, never the whole repository |
| coverage | `pytest --cov=app --cov-report=term-missing`, read as a list of gaps, never chased as a target |
| benchmark | `EXPLAIN (ANALYZE, BUFFERS)` on the query, or a timed test, with the number compared to its budget. A query count through a SQLAlchemy `before_cursor_execute` listener must not grow with the rows |
| acceptance | pytest or Playwright, one test per acceptance criterion, named after its requirement code |
| regression | A test that fails on the unfixed code for the reason reported, written before the fix, in its layer's own folder, and kept |
| smoke | The health route and one read route, run first after every deploy, on the tag URL before any traffic moves |
| usability | The owner or a user walks the flow on a phone; the findings go in the report |
| UI, end to end | One Playwright spec per flow in `test/e2e/<flow>.spec.ts`, found by `data-testid`, run in the light and the dark project, failing on any console error or failed request |
| penetration | An attacker's pass on staging with the security reviewer, never production without the owner's approval |
| threat modelling | Assets, entry points, and abuse cases listed with the security reviewer before the build |
| performance | Lighthouse on the staging URL against [[performance.frontend.md]]; route latency against [[performance.backend.md]] |

## Deploy

Run while a new version goes out, before users depend on it.

| Kind | Where it lives |
| :- | :- |
| integration | The pytest run above before the deploy, then the service against its staging database |
| tap compare | The same requests sent to both Cloud Run revisions through their tag URLs, and the responses diffed |
| load | Locust in `test/load/locustfile.py` against staging, with the command in [[performance.backend.md]] |
| shadowing | Real requests mirrored to the new version and its answers discarded. It needs a proxy, so it is rarely worth it at this scale |
| config | `gcloud run deploy --no-traffic --tag canary`, then requests to the tag URL |
| soak | Locust at normal load for hours, watching memory and the database connection pool |

## Release

Run while users start to reach the new version.

| Kind | Where it lives |
| :- | :- |
| canarying | `gcloud run services update-traffic <service> --to-tags canary=10`, then the canary's error rate and p95 compared with the current revision |
| monitoring | Error rate and p95 latency per revision in Cloud Monitoring |
| traffic shaping | Traffic moved in steps, such as 10, 50, then 100 percent, and rolled back with `--to-revisions <previous>=100` |
| feature flagging | A flag read at runtime, removed once the rollout is done |
| exception tracking | Uncaught exceptions grouped with their traces by Cloud Error Reporting, from the Cloud Run logs |

## Post-Release

Run against the live system, for as long as it runs.

| Kind | Where it lives |
| :- | :- |
| teeing | Production requests copied to a test system and replayed there |
| profiling | py-spy against a running process; the browser's performance panel for the frontend |
| logs and events | Structured JSON logs in Cloud Logging, queried by request ID |
| chaos | An instance killed, the database connection dropped, or a dependency slowed, on staging first |
| monitoring | Dashboards and alerts on errors, latency, traffic, and saturation, each alert with an owner |
| A/B | Traffic split between two variants, judged on one metric chosen before the test starts |
| tracing | OpenTelemetry spans from the frontend through the API to the database, in Cloud Trace |
| dynamic exploration | A person or an agent explores the live app without a script |
| real user monitoring | Web Vitals (LCP, INP, CLS) sent from real browsers to an endpoint |
| auditing | The audit trail of sensitive actions, read on a schedule |
| on-call experience | Each alert says what broke and links its runbook, tested by paging yourself |

## Running It

| To run | Command |
| :- | :- |
| Every suite | `bash scripts/test-all.sh` |
| One backend test alone | `pytest test/<area>/test_<module>.py::test_<case> -q` |
| One backend area | `pytest test/<area>` |
| One flow alone | `npx playwright test test/e2e/<flow>.spec.ts` |
| Frontend unit tests | `npx vitest run` |

- **Every run writes its result as JSON**, named after the report that cites it, with the flags in [[report.rules.md]].
- **At a release**, the full regression, the Locust load test, and Lighthouse run, and each number is compared with the last release's. A number that got worse is a finding even inside its budget.

## Definition of Done

- Every kind a change picks is written where this file places it, and runs from `bash scripts/test-all.sh` or the command listed here.
- Every test touching data runs against PostgreSQL in a container, never a mock.
- Every flow spec passes in both themes, found by `data-testid`, with no console error and no failed request.
- Every regression test failed on the unfixed code before the fix.
- Every run's result is saved as JSON beside its report.

## Applies To

- [[testing.backend.md]]
- [[testing.frontend.md]]
- [[codes.rules.md]]
- [[stacks.rules.md]]
- [[performance.backend.md]]
- [[performance.frontend.md]]
- [[deploy.rules.md]]
- [[release.rules.md]]
- [[report.rules.md]]
