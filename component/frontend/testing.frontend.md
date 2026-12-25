---
tags:
  - kind/rule
  - layer/frontend
  - topic/workflow
---

> Up: [[README.md]]

# Frontend Testing Standard

> [!important]
> Every user flow a feature adds has a Playwright test in `test/e2e/`, found by `data-testid`, run in both the light and the dark theme, and run again every night.

## Core Requirement

A frontend breaks where a user clicks, so it is tested where a user clicks: in a real browser, through the real screens. The qa-engineer writes these tests and the code-reviewer runs them, per [[AGENTS.md]]. The frontend-engineer makes them possible by giving every element a test will touch a stable `data-testid`.

## Workflow

```mermaid
flowchart LR
  A["Feature handed to QA"] --> B["Spec per flow in test/e2e/"]
  B --> C["Run in light and dark"]
  C --> D{"All pass?"}
  D -->|No| F["Fail report with the failing spec"]
  D -->|Yes| L["Lighthouse against the budgets"]
  L --> N["The daily run keeps it passing"]
```

## Tools

- **Playwright**, `@playwright/test`, for every end-to-end flow, per [[stacks.rules.md]].
- **Vitest only when a unit needs it**: a parser, a formatter, a calculation. A component that only renders is covered by its flow.
- **Lighthouse** for the budgets in [[performance.frontend.md]].

## Layout

```text
test/
  e2e/
    login.spec.ts
    orders.spec.ts
playwright.config.ts
scripts/
  test-all.sh
```

```ts
/** Playwright config: specs in test/e2e, every flow in light and dark. */
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./test/e2e",
  use: { baseURL: process.env.BASE_URL ?? "http://localhost:5173" },
  projects: [
    { name: "light", use: { colorScheme: "light" } },
    { name: "dark", use: { colorScheme: "dark" } },
  ],
});
```

Both projects exist because every screen renders in both themes, per [[darkmode.component.md]], and a contrast or visibility bug usually lives in only one of them. The `colorScheme` emulation reaches HeroUI through `useTheme("system")`, which resolves `"system"` from `prefers-color-scheme`, so a spec starts with no stored theme choice; a spec of the theme control itself picks a theme through the control.

## Selectors Come From `data-testid`

**Every interactive element a test touches carries a `data-testid`**, named `<screen>-<element>` in kebab-case. A selector built from a class or a text label breaks the day the design or the wording changes; a test ID changes only when someone changes it on purpose.

```ts
/** Login: a wrong password reads the same as an unknown user. */
import { test, expect } from "@playwright/test";

test("a wrong password shows the generic error", async ({ page }) => {
  await page.goto("/login");
  await page.getByTestId("login-username").fill("user-0001");
  await page.getByTestId("login-password").fill("not-the-password");
  await page.getByTestId("login-submit").click();
  await expect(page.getByTestId("login-error")).toBeVisible();
});
```

- **A HeroUI part takes the attribute like any element**: HeroUI's own documentation passes a `data-*` attribute to `Table` and `Drawer.Content` (`data-scrollbar`), so `<Button data-testid="login-submit">` is the form. A part whose root does not carry it is reported, not worked around with a class selector.
- **A field's test ID goes on its `Input`**, the element a spec fills, and not on `TextField`, which is the wrapper: `<Input data-testid="login-username" />`. A table row is found by its `id` and its cells by role, since `Table.Row` has a key and `Table.Cell` has no ID of its own.
- Where no test ID exists yet, `getByRole` with the accessible name is the fallback, and the missing ID goes in the QA report to the frontend-engineer. HeroUI's controls are React Aria's, so a button, a tab, a menu item, and a dialog already carry their ARIA roles and names.
- **A toast is found by its text or its landmark region**, never by a position: HeroUI renders each as an `alertdialog` inside a labelled region, and a toast leaves after its `timeout` (4 seconds by default), so a spec asserts on it at once.
- **No real account and no real personal data in a spec.** Use a placeholder such as `user-0001`, per [[data.rules.md]]. A login the tests need comes from repository secrets the CTO sets.

## Running It

```bash
npm run dev                      # locally, the app first
npx playwright test              # every spec, both themes
npx playwright test --ui         # step through one
npx playwright show-report       # the last run
```

`scripts/test-all.sh` is the one entry point, and the daily run calls nothing else:

```bash
#!/usr/bin/env bash
# Run every frontend suite; stop at the first failure.
set -euo pipefail
npm run lint
npx playwright test
```

## The Daily Run

Every night at 00:00 WIB, which is 17:00 UTC, against the staging deployment:

```yaml
# .github/workflows/daily-tests.yml
name: daily-tests
on:
  schedule:
    - cron: "0 17 * * *"
  workflow_dispatch:
permissions:
  contents: read
jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262  # v4.4.0
      - uses: actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020  # v4.4.0
        with:
          node-version: 20
      - run: npm ci
      - run: npx playwright install --with-deps chromium
      - run: bash scripts/test-all.sh
        env:
          BASE_URL: ${{ vars.STAGING_URL }}
```

- **Every action is pinned to a full commit SHA, and the token only reads**, per [[supply.rules.md]]. Look up the current release when copying this, and update the SHA and the comment together.
- **A schedule runs from the default branch only.** A workflow that exists only on `dev` never fires while `main` is the default.
- **`bash scripts/test-all.sh`, not `scripts/test-all.sh`.** A file created on Windows reaches git without the execute bit, and the runner stops with `Permission denied`.
- Outside GitHub, the same run is one scheduler line on a machine whose clock is WIB: `0 0 * * * cd /path/to/project && bash scripts/test-all.sh`.
- The result of each daily run goes to the CTO in a QA report at the next session.

## Definition of Done

- Every flow the feature adds has a spec in `test/e2e/`, passing in both themes.
- Every element a spec touches is found by `data-testid`.
- `scripts/test-all.sh` runs the whole suite, and the daily run calls it.
- The budgets in [[performance.frontend.md]] hold on staging.

## Related

HeroUI v3 documentation followed by this file, through the HeroUI MCP server: `/docs/react/getting-started/dark-mode`, `/docs/react/getting-started/theming` (its Scrollbars section), `/docs/react/components/table`, `/docs/react/components/drawer`, `/docs/react/components/toast`, and `/docs/react/components/text-field`.

- [[performance.frontend.md]]
- [[testing.backend.md]]
- [[darkmode.component.md]]
- [[codes.rules.md]]
