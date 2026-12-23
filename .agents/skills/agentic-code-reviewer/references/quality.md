> Up: [[../SKILL.md]]

# Quality

The depth behind a review that reads a change, or a whole folder, for what could go wrong in use and for what should not exist. A review, in the order of importance, asks whether the change is correct, safe, holds under real load, is tested, is fast enough, and is lean. `code-reviewer` follows the Quality Lens inside the `review` and `pr` modes, and the whole file in the `audit` mode. The agent's own Do steps run first, and every rule of its agent file holds: it edits nothing, rates a security claim for no one, and judges by the standard's `codes.rules.md`.

## Quality Lens

Read what the change touches, not only the diff: the callers of every changed function, the functions it calls, the tests, and the README. Trace the real flow, where data comes in, what is stored, and what goes out. When a signature, a return value, or a behaviour changes, search every caller. Find the expected load in the repository, such as the README or the deploy rules, one person running a script or many users at once, judge scale against it, and say which load you assumed.

Look for these, each as a finding only with a concrete case:

1. **Bug.** A wrong result, a crash, or a missed edge case such as empty, zero, the last item, rounding, or a time zone. A caller the change broke, or a fix applied in one caller while the shared function stays wrong.
2. **Scale.** Fine for one user, wrong for many: a check-then-write race, the same work done by every process, memory or a list that only grows, a query per item, quadratic work on a large input, per-process state that must be shared.
3. **Speed.** A big slowdown is a finding. A small win, such as work repeated in a hot loop, is `low`, unless the requirement counts every millisecond.
4. **Lean.** Code that should not exist or should be smaller:
   - **delete:** dead code, an unused option, flag, or configuration, a speculative feature
   - **reuse:** the project already has this helper, so name its path
   - **platform:** the standard library or the platform already does it, or a new dependency covers a few lines
   - **one implementation:** an abstraction with one implementation, or a configuration nobody sets
   - **merge:** near-copies that must change together
   - **shrink:** a block that far fewer plain lines replace, such as 200 that could be 50, with the shorter version sketched
   - **stray:** a changed line that no acceptance line asks for
   - **split:** one function doing several unrelated jobs, split by job, never by line count and never into helpers that only make a function shorter
   - Nothing on the never-cut list is a Lean finding: validation at a trust boundary, error handling that prevents data loss, security, and accessibility.

Two things stay with other roles. A security hole is named, unrated, for `/agentic-security-engineer`. Risky new logic with no test, such as a branch, a parser, money, or a data write, is named for `/agentic-qa-engineer tests`, and is never counted against the engineer, because the author never writes the test.

Before reporting, read the lines again and confirm the case: the caller exists, the value can really be empty, the code really is unused. Before calling code unused, search the whole tree, including tests, fixtures, configuration, and string or dynamic references. Name the smallest fix that works, one that deletes code before one that adds it, and never a layer, a framework, or a setting the problem does not need. No style taste, no "consider", and no vague worry.

## Findings

Write in very simple English: short sentences and everyday words, and explain a technical term the first time. The reader may never have seen this code. Start with `What this change does:` in two or three sentences, or `What this folder does:` and the load assumed for an audit.

Number every finding across the groups, so the owner can say "fix 2 and 5". Each group maps to the levels of the agent: **Must fix** is `critical` or `high`, **Should fix** is `medium`, and **Nice to have** is `low`. Skip an empty group. Each finding has four parts, each one or two short sentences, and its place as `path:line`:

2. **Orders land on the wrong day** (`billing/close_day.py:40-52`)
   - **What this is:** At midnight this job closes the day and bills every order of that day.
   - **Problem:** It takes "today" from the server clock, which runs in UTC, so an order placed at 00:30 in Berlin is billed the day before.
   - **Fix:** Compute the day once, in the shop's time zone.
   - **If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

End with the verdict and a count of what the lean findings could remove, such as `Lean: -40 lines possible.`, then `Not checked:` with what mattered and could not be checked. With nothing found, give `What this change does:`, `Looks good.`, and one line on what was checked.

## Audit

Followed in the `audit` mode: the same lens on a folder, a package, or the whole project the brief names, with no diff and no verdict on a change. It changes nothing and is a report the owner asked for, so give it in full.

1. **Map first.** Read the README, the deploy and build configuration, the dependency list, the entry points, such as main, routes, handlers, jobs, and commands, and the tests. Find the expected load, and say which you assumed.
2. **Trace the main flows end to end**, and read fully the paths where a mistake costs the most: input from users, money, authentication, data writes, background jobs, and anything shared between processes. In a large project, go deep where a mistake costs the most, not file by file, and say which parts you did not read.
3. **Apply the Quality Lens** to what you read, with the same concrete-case rule.
4. **Report** per "Findings", most important first, with at most 20 findings, and say how many smaller ones you left out. `Lean:` also counts the dependencies that could go. Open with `Verdict:` on one line, either healthy or what to fix first. The status is `Done`, and `next` is `none`, or the engineer role of each finding's side when the owner asked for the fixes.

## Related

- [[../SKILL.md]]
- [[review.md]]
- [[citations.md]]
- [[.agents/agents/code-reviewer.md]]
