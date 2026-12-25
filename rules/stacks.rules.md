---
tags:
  - kind/rule
  - topic/workflow
---

> Up: [[README.md]]

# Tech Stack Standard

> [!important]
> The approved stack for every layer, the pinning rules, and the choices prohibited without a written decision.

## Core Requirement

When scaffolding, building, or modifying a project, follow the stack defined here.

One stack across every project is what makes a second project cheap. A stack chosen per project means every setup is a first setup, every bug is a new bug, and nothing learned on one carries to the next.

> [!warning]
> **Where this text and a real manifest disagree, the manifest is correct and this file gets updated to match it.** A standard describing what was true a year ago is worse than none, because it is believed.

## Workflow

```mermaid
flowchart TD
  A["A layer to choose"] --> B{"In the approved stack?"}
  B -->|Yes| P["Use it: pin the major version, commit the lockfile"]
  B -->|No| C{"Required by a specific library?"}
  C -->|No| AP["Use the approved choice"]
  C -->|Yes| D["Written decision with the reason"]
  D --> P
```

## Backend

- **Language:** Python 3.13, per [[codes.rules.md]]. Declare `requires-python = ">=3.13"` in the manifest and build on `python:3.13-slim`.
- **Framework:** FastAPI with Pydantic v2. Keep the auto-generated OpenAPI enabled and functional, and closed or authenticated in production per [[security.rules.md]].
- **Settings:** `pydantic-settings`. Configuration is read once into a typed settings object, never with a bare `os.getenv` scattered through the code, per [[env.rules.md]].
- **Server:** `uvicorn[standard]`, at least one worker, behind a static web server or proxy. Do not hold request state in memory; an instance can disappear between two requests.
- **Database driver:** `psycopg[binary]` v3. A project running async SQLAlchemy uses `asyncpg` on the app path and keeps `psycopg` for the migration path, because the migration tool runs sync.
- **Auth:** `PyJWT[crypto]` for RS256 verification and `passlib[argon2]` for any local hash. Never hand-roll token signing or a password hash, per [[security.rules.md]] and [[auth.rules.md]].
- **Uploads:** `python-multipart` for request parsing and an object-store client for storage, per [[media.rules.md]].
- **Scheduled work:** APScheduler in-process, or a scheduled container job. Do not build an event bus at this stage.
- **Dev tooling**, kept in `pyproject.toml` under `[project.optional-dependencies]` and out of the runtime image: `mypy`, `pytest`, `pytest-asyncio`, `pytest-cov`, and `testcontainers[postgresql]` for integration tests against a real database.

## Frontend

- **Scaffold:** `npm create vite@latest`, then React, then TypeScript with the React Compiler, then ESLint.
- **Runtime:** React 19 with `react-dom` 19. Do not start a new project on Create React App or a legacy bundler setup.
- **Build:** Vite, built on `node:20-alpine`, served from `nginx:1.27-alpine` as a static bundle. The frontend ships as files; do not introduce server-side rendering or a Node runtime in production without a documented exception.
- **Routing:** `react-router-dom` v7.
- **Language:** TypeScript. A JavaScript project is a legacy state to converge, not a second option for something new.
- **Components: HeroUI v3**, `@heroui/react` and `@heroui/styles`, currently 3.2.8 and pinned to the 3 major, per [[uix.component.md]]. Every button, field, select, overlay, table, and feedback element HeroUI ships is used from HeroUI and never rebuilt. HeroUI needs no provider.
- **Component lookup: the HeroUI MCP server**, `@heroui/react-mcp`, for every prop, variant, and anatomy. A model's memory of a component API is exactly what goes stale between minor versions, so it is never the source. The server needs Node 22 or later on the developer machine.
- **Icons: Tabler**, per [[uix.component.md]]. `@tabler/icons-react` in a HeroUI project. A glyph a HeroUI component draws itself, such as a select chevron or a search glass, is part of that component and not a second icon set; every icon the project adds is Tabler. Never an emoji as an icon.
- **Fonts: Google Sans, and only Google Sans**, per [[uix.component.md]]. One family carries display, headings, body, UI, and numerals, with a system sans-serif fallback stack behind it.
- **Styling: Tailwind CSS v4** through `@tailwindcss/vite`, which HeroUI requires. The CSS entry imports `tailwindcss` first and `@heroui/styles` second; the order matters. The token contract in [[uix.component.md]] maps onto HeroUI's theme variables, so a project changes a color by overriding a HeroUI variable, never by restyling a component.
- **Themes: light and dark, both, in every project**, per [[darkmode.component.md]]. Switched with HeroUI's `useTheme`, defaulting to the system preference.
- **Data fetching:** `@tanstack/react-query` v5 with `axios`. A project starts here rather than writing its own fetch and cache layer. **Each resource has one query key, and every write invalidates it**, so no screen shows stale data.
- **State:** React context and hooks. Introduce a state management library only when complexity genuinely requires it, and only with the owner's approval. Do not over-engineer.
- **Charts:** Chart.js, per [[dashboard.component.md]] and [[analytics.rules.md]].
- **Testing:** `@playwright/test` for end-to-end flows, per [[testing.rules.md]].
- **UI language:** the language the project's users speak, per [[prd.rules.md]]. Technical terms may stay in their original language.

## Database

- **Engine:** PostgreSQL 18, one instance, one database per project, per [[database.rules.md]].
- **ORM:** SQLAlchemy 2.x, with raw SQL for the cases [[database.rules.md]] names.
- **Migrations:** Alembic is mandatory. Never apply a manual schema change directly to a database.
- **Extensions:** `pg_trgm` and `unaccent`, enabled through a migration, wherever text search is implemented, per [[search.component.md]]. Never enabled by hand on a live database.

### Prohibited Without a Written Decision

- **SQLite in production.** It locks the whole database on write and does not survive multiple instances. It is fine for a local, single-user tool.
- **Any additional engine as a primary store**, such as MongoDB, Neo4j, or Redis. Each one is another thing to back up, patch, and learn. A memory or search layer that runs on top of PostgreSQL does not replace it.

## Commands

The commands each layer runs, from the project root. The rules each lint command enforces are in [[codes.rules.md]].

| Step | Backend | Frontend |
| :- | :- | :- |
| Format | `ruff format .` | None in this stack |
| Lint autofix | `ruff check --fix .` | `npm run lint -- --fix` |
| Lint and format check | `ruff check .` and `ruff format --check .` | `npm run lint` |
| Type check | `mypy`, where the project runs it | `npx tsc -b` |
| Build | `docker build .`, from the root `Dockerfile`, per [[deploy.rules.md]] | `npm run build`, which runs `tsc -b` and then `vite build` |
| Test | `pytest` | `npx playwright test` |

- **A build finishes with the command that writes files**: `ruff format .` on the backend, `npm run build` on the frontend. Both change or produce files, so neither counts as a check; the check, type check, and test rows decide whether a change passes.
- **An autofix keeps only what the tool fixed.** A lint error the tool cannot fix is reported, never silenced.
- **`npx tsc --noEmit` at the root checks nothing.** A Vite project's root `tsconfig.json` lists no files, only references to `tsconfig.app.json` and `tsconfig.node.json`, so the command exits 0 having read no file. `npx tsc -b` follows the references.
- `bash scripts/test-all.sh` runs every suite, and [[testing.rules.md]] says where each kind of test lives and how to run one alone.

## AI and Model Usage

- **Provider:** Claude, through the official `anthropic` Python SDK. Do not add a second provider or a local model without a written decision.
- **Call the model from the backend only.** An API key never reaches the browser.
- **Redact personal data before it reaches the model**, per [[security.rules.md]]. This is why a document is not sent as raw bytes: extract the text first with `pypdf` or `python-docx`, redact the extracted text, then send it. Raw PDF bytes cannot be redacted.
- Pin the SDK major version like any other dependency, and treat a model identifier as configuration rather than a literal spread through the code.
- Any write action performed by a model requires a confirmation flow and an audit trail.
- **Treat every model response as untrusted input.** It is generated from data a person typed, so it is never rendered as HTML and never executed.
- **A chatbot follows [[chatbot.rules.md]]**: every reply in TOON, checked by the server, and one guardrail file per field.
- The memory layer runs on PostgreSQL, per [[memory.rules.md]]. It is an index over markdown, not a replacement for the database.

## Runtime and Deployment

- Backend image: `python:3.13-slim`. Frontend: a `node:20-alpine` build stage producing a static bundle served by `nginx:1.27-alpine`.
- Target: Cloud Run by default, following [[deploy.rules.md]] and the runbook in [[deploy.cloud.md]]. A project deploys elsewhere when the owner names another platform, per the same standard.
- Machine learning work runs in a conda environment rather than a container image, per [[ai.rules.md]]. That is the one place this stack splits.

## Versioning and Dependencies

- Pin the major version in the manifest (`requirements.txt`, `pyproject.toml`, `package.json`). Do not float on `latest`.
- Use a bounded range rather than an exact pin for a library that patches often, such as `fastapi>=0.115,<1.0`, so a security patch arrives without a manual bump but a major cannot land unreviewed.
- Commit a single lockfile (`package-lock.json`, a pip freeze output, or `uv.lock`).
- **When a pin exists to work around a specific bug, write the reason next to it.** `bcrypt>=4.0,<4.1` is the ecosystem-wide example: passlib 1.7.4 reads `bcrypt.__about__.__version__`, which bcrypt 4.1 removed, so an unpinned install prints a false traceback at every start. An unexplained pin is removed by the next person who reads it, and the bug comes back.
- Keep runtime and development dependencies separate, so the production image does not carry the test and lint toolchain.
- Apply security updates on a cadence, not only when something breaks, and run the audit in CI, per [[security.rules.md]].

## Documented Exceptions

A project may use a different runtime only when a specific library requires it. Any exception must:

1. Be recorded in the vault as a `decision` note with the reason, per [[memory.rules.md]], never in the project README.
2. Still comply with every other rule here, including the database, versioning, and model rules.

A deploy platform the owner names is not an exception. It follows [[deploy.rules.md]] and needs no `decision` note.

## Definition of Done

- The manifest pins a major version for every direct dependency, and a lockfile is committed.
- Configuration is read once into a typed settings object, and no secret is in source.
- Migrations run from an empty database.
- No model is called from the browser, and no personal data reaches one unredacted.
- The frontend carries one icon set and one font family.
- Every component HeroUI ships is used from HeroUI, and both the light and the dark theme render every screen.
- Any deviation from this stack is recorded in the vault with its reason, and no project document names a standard in this vault.

## Conflict Resolution

If another instruction conflicts with this standard, follow this priority:

1. Security and privacy requirements
2. Direct user instructions
3. This tech stack standard
4. Existing project conventions

A direct user instruction must not override security or privacy requirements. If a request conflicts with this standard and is not a documented exception, tell the user which standard is affected before proceeding.

## Applies To

- [[api.rules.md]]
- [[auth.rules.md]]
- [[codes.rules.md]]
- [[database.rules.md]]
- [[deploy.rules.md]]
- [[deploy.cloud.md]]
- [[env.rules.md]]
- [[media.rules.md]]
- [[release.rules.md]]
- [[repository.rules.md]]
- [[security.rules.md]]
- [[testing.rules.md]]
- [[uix.component.md]]
- [[darkmode.component.md]]
