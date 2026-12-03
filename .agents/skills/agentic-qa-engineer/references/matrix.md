> Up: [[../SKILL.md]]

# Test Matrix

Every kind of test costs time to write and time on every run. **Pick the fewest kinds that cover what this change can break**, and say why each one earns its place. Followed by `qa-engineer` in the `matrix` mode, which writes nothing and returns the table. In the `tests` mode it picks the same way before it writes.

## Steps

1. **Read the change.**

   ```bash
   git diff --stat <base>
   git diff <base>
   ```

   Or the paths and the plan the brief names, when nothing is written yet.

2. **Say what changed.** One change can be several of these:

   | What changed | It looks like |
   | :- | :- |
   | Pure logic | A function with no I/O: a calculation, a parser, a validator, a mapper |
   | An API contract | A route, a request or response schema, a status code, the error shape |
   | A query | A query, an index, or a schema migration |
   | A UI flow | A page, a form, a step a user takes |
   | A hot path | Code that runs per request at volume, per row, or per frame |
   | A deploy setting | An environment variable name, a service flag, the container build, a build step |

   Note two more: whether it fixes a bug, and whether it touches auth, a secret, or personal data.

3. **Take the default picks for each, then cut.**

   | What changed | Pick | Add only when |
   | :- | :- | :- |
   | Pure logic | unit | property-based when the inputs are wide: parsing, money, dates. Mutation when the logic is critical and the tests look complete |
   | An API contract | functional, contract | integration when the route touches the database |
   | A query | integration | benchmark when the table is large or the query sits on a hot path. A migration also upgrades and downgrades on a fresh database |
   | A UI flow | UI | acceptance when the owner signs the flow off; usability when the flow is new to users |
   | A hot path | benchmark | load before release when many users hit it at once; profiling after release when the benchmark cannot explain a number |
   | A deploy setting | config, smoke | canarying when a bad value takes the service down for everyone |
   | A bug fix | regression | |
   | Auth, a secret, personal data | threat modelling | penetration before release |

   - Drop a kind whose risk another picked kind already covers: a UI test through a form covers the component that only renders it.
   - Add a kind only for a risk you can name in one sentence. For an unusual risk, look it up in [[taxonomy.md]], which has one line per kind across all four stages.
   - A benchmark's number is vetted by `/agentic-code-reviewer measure` before anyone acts on it.
   - Lint, type checks, and static analysis run on every change, with the commands the standard's `stacks.rules.md` names. Never list them as a pick.

4. **Place each pick** where the standard's `testing.rules.md` puts it: the tool, the folder, and the command that runs it.
   - When the standard JSON lists `testing.rules.md` under `missing`, place each pick beside the project's existing tests of that kind, and say so under the table.
   - A kind with no place in either is written "no place yet", for the owner to decide.
   - A new test dependency is the owner's call. Name it in the table rather than adding it.

5. **Return the table**, usually two to four rows, then one line for any kind someone might expect and you left out.

## Output

Change: `POST /api/v1/orders` accepts a discount code, with a new column `orders.discount_code` and its migration. The standard's `testing.rules.md` places each kind.

| Kind | Why this change needs it | Where it lives |
| :- | :- | :- |
| functional | The route must reject an expired code with 422 and the error shape | `test/orders/test_router.py` |
| contract | The response gains `discount_code`, and the client must still match the schema | The contract check `testing.rules.md` names |
| integration | The code is looked up and stored in the database, and the migration must apply and roll back | `test/orders/test_repository.py`, on the real database the standard requires |
| unit | Discount arithmetic rounds per line, not per order | `test/orders/test_pricing.py` |

Left out: UI, because no screen changes in this task; load, because the route is not on a hot path; property-based, because one rounding rule is covered by four cases.

## Related

- [[../SKILL.md]]
- [[taxonomy.md]]
- [[citations.md]]
- [[.agents/agents/qa-engineer.md]]
