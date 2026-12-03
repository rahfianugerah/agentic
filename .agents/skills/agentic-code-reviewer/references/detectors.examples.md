> Up: [[../SKILL.md]]

# Detectors: Examples

The commands that `no-slop.md`, `prose.md`, and the bug mode's repro step run, written for one stack: agentic's own, as its `stacks.rules.md` and `testing.rules.md` name it. They are examples. A project on another stack runs the same families of rule through its own linters, per its standard, and the text search works on any language.

## Collect Candidates

```bash
ruff check --no-fix --output-format concise --select F401,F841,ERA001,BLE001,E722,S110,PGH003,PGH004,RUF100,FIX001,FIX003,FIX004,ASYNC251 <paths>
npx tsc -b
npx eslint --report-unused-disable-directives <paths>
rg -n -e 'setTimeout\([^)]*,\s*0\s*\)' -e 'setTimeout\(\s*\w+\s*\)' -e 'asyncio\.sleep\(0\)' -e 'time\.sleep|asyncio\.sleep|waitForTimeout' -e 'retry|retries|tenacity|flaky|reruns' -e '\.(skip|only|fixme)\(' -e 'pytest\.(mark\.)?(skip|xfail)' -e 'noqa|type: ignore|@ts-ignore|@ts-expect-error|eslint-disable' -e 'catch\s*(\([^)]*\))?\s*\{\s*\}' -e 'except\s*(Exception|BaseException)?\s*:' <paths>
```

| Rule code | Finds |
| :- | :- |
| `F401`, `F841` | An unused import, an unused local variable |
| `ERA001` | Commented-out code |
| `BLE001`, `E722`, `S110` | A blind `except Exception`, a bare `except`, a `try` whose `except` only passes |
| `PGH003`, `PGH004` | A blanket `type: ignore`, a blanket `noqa` |
| `RUF100` | A `noqa` that suppresses nothing |
| `FIX001`, `FIX003`, `FIX004` | A FIXME, an XXX, and a HACK marker |
| `ASYNC251` | A blocking `time.sleep` inside an async function |

- **`npx tsc -b`, never `npx tsc --noEmit`.** A Vite project's root `tsconfig.json` lists no files, only references to `tsconfig.app.json` and `tsconfig.node.json`, so `--noEmit` at the root exits 0 having read nothing. `-b` follows the references.
- The Vite template's `tsconfig.app.json` turns on `noUnusedLocals` and `noUnusedParameters`, so the type check reports unused symbols as well. Where a project turns them off, ESLint's `@typescript-eslint/no-unused-vars` rule reports them.
- `--report-unused-disable-directives` reports an `eslint-disable` that suppresses nothing.
- A suppression that is kept names one rule and a reason, such as `// eslint-disable-next-line no-console -- CLI output` or `# noqa: T201  CLI output`.

## After the Edits

The engineer that applied the deletions reruns the candidate commands on the edited files, then formats them and checks the types:

```bash
ruff format <paths> && ruff check <paths>
npx eslint <paths> && npx tsc -b
```

## The Document Check

In agentic, the `prose` mode starts from the document check that enforces its `docs.rules.md`:

```bash
python "$HOME/agentic/scripts/harness/check_docs.py" <paths>
```

## Run One Test Alone

A quick-fix flag goes to the bug mode of its side's engineer role, whose root-cause steps run the repro alone with the command `testing.rules.md` gives. In agentic's stack:

```bash
pytest test/<area>/test_<module>.py::test_<case> -q
npx playwright test test/e2e/<flow>.spec.ts
```

## Related

- [[../SKILL.md]]
- [[no-slop.md]]
- [[prose.md]]
- [[citations.md]]
- [[scripts/harness/check_docs.py]]
