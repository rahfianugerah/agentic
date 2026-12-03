> Up: [[../SKILL.md]]

# Build

How `backend-engineer` builds one task, and how it answers a Fail report. An agent whose brief names this file as `procedure` follows the section its `goal` names, step by step, and keeps every rule of its own agent file. The framework, the data layer, the migration tool, and the commands are the ones the project's `stacks.rules.md` names.

## The Build

**Followed by `backend-engineer` in the `build` mode.**

1. **Read the task whole**: the brief, the design report it lists, the contract in `API.md`, and the requirement codes. Every acceptance code must be checkable from what you will build. An ambiguous one is a question for the owner, returned as `Blocked` with `next` set to `user`, never a guess.
2. **Find the pattern already there.** Search the project's code map, then the code, for the nearest endpoint, query, job, or migration like this one, and follow its shape: its layer, its error handling, its naming, its tests' layout.
3. **Write the contract first** when a frontend waits on the task, so the frontend can start from it.
4. **Type the boundary**, per "Types at the Boundary".
5. **Write the smallest change that meets every acceptance code**, in the files `paths_allowed` names, in the order of `smallest-change.md` in this folder.
6. **Make every state-changing step converge**, per "Operations That Converge".
7. **Replacing an internal API?** Follow "Replacing an Internal API".
8. **Finish with the format command** `stacks.rules.md` names. Run nothing else: the tests are `qa-engineer`'s, and the verdict is `code-reviewer`'s.
9. **Report** for the agents after you: each acceptance code and the file and line that meet it, each endpoint with an example request and response, the migration and its downgrade, and every test that asserts a contract this task changed.

## Types at the Boundary

Let the type checker refuse a state the system must never hold. In a language without static types, the same rules hold at runtime, in the one parse step.

- **Parse untyped data once, at the edge.** A request body, a query string, a header, a queue message, a webhook payload, a configuration value, an environment variable, a row read with raw SQL, and a third-party response are untyped until one parse function turns each into its typed model. Code past the edge takes only that model, never a raw map.
- **Give each meaning its own type.** Two values that share a primitive type and differ in meaning, such as an order ID and a customer ID, or an amount in cents and one in whole units, each get their own type, checked once where the value is made.
- **Make an illegal state unwritable.** Fields valid only together become one variant per legal case, not a set of optional fields any mix of which compiles.
- **Handle every variant.** A branch on a status or a kind covers every value, with the exhaustiveness check the language offers, so a new value fails the type check wherever it is not yet handled.
- **Derive from the source of truth.** When a schema owns a shape, such as the data model, the migration, or the contract in `API.md`, derive the type from it rather than keep a second copy in step by hand.

## Operations That Converge

A job, a queue consumer, a webhook handler, a migration, a backfill, and any write a client may retry can run twice, or stop halfway. Write each so that running it again, from any point it stopped at, ends in the same correct state.

- **Act on what is there.** Read the current state, compare it with the goal, and apply only the difference. Never act on what the last run meant to do.
- **Leave nothing ambiguous behind.** A lock, a temporary file, a half-written record, or a claimed job carries what the next run needs to tell it is stale, such as its owner and an expiry, whatever point the last run stopped at. Write a file to a temporary path, then rename it into place.
- **Make a retried write land once.** A write a client may send again takes an idempotency key or a deduplication rule, per `api.rules.md`, and a retry wraps only a call that is safe to repeat.
- **Ask the two questions before you return.** What happens if this runs twice? What happens if the last run crashed at each step? When the answer depends on what was left behind, add a first step that reconciles it.

## Replacing an Internal API

When the task brings in a function, a module, or an internal endpoint that replaces an old one, and nothing outside the project depends on the old one:

1. **Find every caller** of the old API, per step 4 of `root-cause.md` in this folder: the search, plus the registrations, the string lookups, and the frontend calls a search misses.
2. **Move every caller** to the new API in the same task, or in the same wave when the plan splits the work.
3. **Delete the old API** in that same task or wave. No adapter, alias, deprecation shim, or flag keeps both alive.
4. **List for `qa-engineer`** every test that asserts the old contract. It moves to the new contract, or is deleted when it only protects the old implementation.

This holds only when no outside user depends on the old shape, the project can take a coordinated change, and the change simplifies. A public API that callers outside the project use changes per `api.rules.md`, after the owner's answer to that question. A caller outside `paths_allowed` is such a question too, never a caller left on the old API.

## Fix Round

**Followed by `backend-engineer` in the `fix` mode.** The failing report's path is in `reports`.

1. **Read each listed item**: its file, its line, and what the reviewer saw.
2. **Find each item's cause.** When it is not plain from the report, trace it with steps 2 to 5 of `root-cause.md` in this folder. An item that is wrong behaviour, such as a failing test, is a bug: fix it at the first wrong state, never at the assertion.
3. **Fix only the listed items.** An item you disagree with is a question for the owner, returned as `Blocked` with `next` set to `user`, never a silent skip. Another problem you notice goes into the report, unfixed.
4. **Run the format command again.**
5. **Report** each item with its cause, its fix, and the file and line, and set `next` to the reviewer whose Fail it answers.

## Related

- [[../SKILL.md]]
- [[citations.md]]
- [[.agents/shared/root-cause.md]]
- [[.agents/agents/backend-engineer.md]]
