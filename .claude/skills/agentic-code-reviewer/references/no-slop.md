> Up: [[../SKILL.md]]

# No Slop

The procedure of the `clean` mode. Cut what a reader has to skip, and surface what a reader must not miss. A deleted comment costs nothing, while a hidden workaround costs a bug later, so a workaround is reported, never deleted. Two agents share this file, each with its own section: `code-reviewer` runs Scan and edits nothing, and the engineer of a side, `backend-engineer` or `frontend-engineer`, runs Apply and Encode. Comments get their pass from an agent that did not write them, because an author defends its own comments.

## Scope

The paths the brief names. Otherwise every file changed against the default branch, plus untracked files:

```bash
git diff --name-only --merge-base <default branch>
git ls-files --others --exclude-standard
```

Change only files in scope. Search the whole repository when proving something is unused.

## Scan

`code-reviewer` runs this section. It deletes nothing: it returns the lists that Apply and Encode work from.

1. **Collect candidates with tools before reading anything**: the lint command `stacks.rules.md` names, with the rules for unused symbols, commented-out code, broad catches, blanket suppressions, and to-do markers turned on; the type check, with unused locals and parameters reported; the linter's report of suppressions that suppress nothing; and a text search for timers, sleeps, retries, skipped tests, suppressions, and empty catches. `detectors.examples.md` gives the commands for one stack, with each rule code. Skip a command whose language the scope does not contain, and say which ran.
2. **Classify every comment in scope**, one row of this table each:

   | The comment | Action |
   | :- | :- |
   | Restates the code, narrates a change ("added", "fixed", "now uses"), names a ticket with no why, or is a banner or a divider | Delete |
   | Is commented-out code | Delete, since git keeps it |
   | Contradicts the code | Delete it, and report the mismatch when the code may be the wrong half |
   | Is a licence or legal header | Keep |
   | Defines a public API's contract, or is the one-line file header or public docstring the standard requires | Keep, and shorten it when it repeats the signature |
   | Gives a non-obvious why about something this code cannot change: an external dependency, a platform, a vendor, or a protocol, with a link to the issue or the upstream bug where one exists | Keep, cut to one line |
   | Explains a surprise in this project's own code: an invariant, an odd order, or a misleading name | Keep it while `codes.rules.md` allows such a comment, and flag the symbol as a reshape target: a rename, an extracted function, or a type that would make the comment unnecessary |
   | Hides a workaround or a suppression: "hack", "temporary", "for now", "workaround" with no link, or text that explains a suppression away | A finding: keep it and report it open |
   | Guards a constraint: "do not remove", "do not change", "keep in sync with", "ask X before changing" | A constraint, per step 4 |

   A `TODO(<owner>): <action>` line is kept. A bare TODO, FIXME, XXX, or HACK is a finding.

   **A keep needs proof.** Read the code around the comment, and trace the symbol it names with `git log -L` or `git blame`. A word such as "IMPORTANT" or "too risky" is a reason to look, not a reason to keep. A long justification with no proven keep is deleted, never cut down into a shorter excuse. When doubt remains after the trace, the comment goes.
3. **Prove each piece of dead code**: unused imports, variables, parameters, and functions, unreachable branches, flags that never change, and commented-out code.
   - A symbol is unused when a whole-word search of the whole repository, such as `rg -n -w <name>`, returns only its definition.
   - Check dynamic use too: route and task registration, string lookups, export lists, and package exports.
   - A symbol another repository may import, such as a public package export or an endpoint, is reported, never listed for deletion.
4. **Turn each constraint comment into a proposed check.** Find what it protects, then name the cheapest encoding:
   - a type: a literal or enum type, a constant, a read-only field, or a union
   - a test that fails when the constraint breaks
   - a lint rule, where an import constraint goes to `/agentic-analyst boundaries`
5. **Flag quick-fix patterns.** Each is a symptom whose cause nobody found, and none is fixed in `clean`:

   | Pattern | Why it is a finding |
   | :- | :- |
   | A zero-delay timer or a zero-length sleep | Reorders work to dodge a race instead of fixing the order |
   | A sleep, a wait, or a retry added where a failure was seen | Makes a timing bug rarer, not gone |
   | A broad catch, a bare catch, or an empty catch block | Turns a crash with a trace into silent wrong state |
   | A skipped or focused test, an expected failure, or a rerun on failure | Removes the signal instead of the bug |
   | A lint or type suppression with no specific rule and no reason, or one that silences a rule guarding correctness or safety | Silences the tool that found the problem |

   A suppression that names one rule and gives a one-line reason, for a rule about style, is kept. A retry that is part of the design, such as a backoff on a network call with a documented limit, is kept. Each flag names its side, so the role can route it to the bug mode of that side's engineer role.
6. **Return three lists**, each item with its file, its line, and its proof: Delete, the comments and the dead code; Constraints, each with its proposed encoding; and Flags, the quick fixes, the workaround comments, the bare markers, and the reshape targets. The status is `Done`, and `next` is `none`.

## Apply

The engineer of the side that owns the files runs this section, with the saved scan report in `reports`.

1. Delete exactly the items on the scan's Delete list, and nothing else. An item whose line no longer matches is skipped and reported.
2. **Check that the edits changed no behaviour.** Rerun the Scan step 1 commands on the edited files, then the format command and the type check `stacks.rules.md` names. A deletion that breaks a check is restored and reported.
3. Report each file with its counts, every restored or skipped item, and the commands that ran with their result. The test suite runs at verify, not here.

## Encode

The engineer of the constraint's side runs this section, once the owner has approved that encoding.

1. Write the encoding the scan proposed, inside `paths_allowed`.
2. Show it failing on a deliberate break of the constraint, then undo the break.
3. Delete the comment it replaces.

Not approved: the comment stays, and the constraint is reported open.

## Output

```text
Scope: 14 files, diff against main
Comments: 23 deleted, 6 kept, 2 findings
Dead code: 4 symbols removed, 61 lines
Quick-fix flags: 3
Constraints: 1 encoded as a test, 1 open
Open items:
- app/orders/service.py:88  broad except swallows the payment error; route: /agentic-backend-engineer bug
- src/features/cart/useCart.ts:40  setTimeout(fn, 0) before the refetch; route: /agentic-frontend-engineer bug
- app/billing/models.py:12  "keep in sync with the invoice template": encoding not approved
```

Every open item carries a file, a line, what it is, and where it goes next.

## Related

- [[../SKILL.md]]
- [[detectors.examples.md]]
- [[review.md]]
- [[citations.md]]
- [[.agents/agents/code-reviewer.md]]
- [[.agents/agents/backend-engineer.md]]
- [[.agents/agents/frontend-engineer.md]]
- [[.agents/shared/root-cause.md]]
