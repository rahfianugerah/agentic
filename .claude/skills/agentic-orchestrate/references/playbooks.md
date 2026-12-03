> Up: [[../SKILL.md]]

# Playbooks

The `run` mode keeps one loop and three gates. A playbook only picks which steps of that loop a task needs, and what each step must prove. Match the task to one shape, and record the match with `run_log.py decide --principle <name>`. Every later decision names the principle it follows too, from the map in [[help.md]]. A principle named with no decision behind it was not applied.

## Shapes

| Task | Steps | What it must prove |
| :- | :- | :- |
| A question about the code, with no change | `/agentic-analyst research how`, `why`, or `teach` | A cited answer, or a recommendation with its trade-offs. Nothing is committed |
| A one-file fix, a rename, or a mechanical change | Build, verify | The command that found the work comes back clean |
| A bug | `/agentic-<side>-engineer bug`, verify, fix | The symptom reproduced, then a regression test that failed first and passes after the fix |
| A feature inside the existing boundaries | Intake, build, verify, fix, close | Every acceptance criterion, checked on the real artifact |
| A change to a boundary, an API, or a data model | Intake, design, build, verify, fix, close | The same, plus the design's security requirements |
| A refactor | Intake, build, verify, close | Behaviour pinned by a test before anything moves, and unchanged after. Dead code goes first, then the new shape |
| A slow path | `/agentic-code-reviewer measure`, then the bug shape | A baseline measured before the change, and the number after, each vetted |
| A flow with complex state | `/agentic-analyst statechart` before the build | Every state nothing handles, named with its shortest path |
| A property tests rarely reach | `/agentic-qa-engineer formal` | The property seen failing on a broken variant first |
| Resuming a run | Reuse the slug, read the run log and the newest run report, and continue from the first open task | Nothing done twice. Each inherited result checked against the goal, not trusted on its word |
| None of these, or large, cross-cutting work | Figure It Out, below | The predicate its frame states |

`<side>` is `backend` or `frontend`, the side the bug's code is on.

**Pausing.** When the owner says to pause, finish or back out of the current step, start nothing new, and take no irreversible step. Then render the run report with status `Blocked`, and put the first step on resume under Waiting on You. Words such as "keep going" never pause a run.

## Figure It Out

The fallback when no shape fits. The deliverable before any code is the run's own design, which the owner can audit after stepping away.

1. **Frame.** State done as a predicate that a command or an artifact passes or fails, never a duration. State the scope in rough units, and the rigor: more gates for a one-way door, fewer for a reversible step. Show the frame to the owner before a long run. A new scope is Gate 1.
2. **Design the run.** Split the work into units that each land and verify alone, the riskiest unknown first. Build the check before the work, with a baseline taken before the change, so each result reads as before against after. Fan out only across seams, each worker in its own worktree.
3. **Run the loop.** Each unit is a hypothesis. Make the smallest change, check it against the predicate on the real artifact, keep it when it moved the predicate, and revert it when it did not. A verdict is verified, not verified, or inconclusive, and inconclusive is not a pass. A plateau is a reason to change the approach, never to relax the predicate.
4. **Keep the trail.** One `run_log.py decide` per unit and per pivot, with its evidence and its result, written as it happens rather than at the end.
5. **Hand back.** Check the whole against the predicate. A correction needed twice becomes a check, through `/agentic-analyst correct`.

## Race

For a task that admits several valid shapes, where a wrong pick costs more than the extra builds, or when the owner asks for a race.

- At most three build agents run the same brief. Each candidate has its own task ID, its own worktree, and its own branch.
- Declare the selection rule with `decide` before the launch: `first pass`, the first candidate the reviewers pass, or `best-of`, the passing candidate that best meets one measure named up front, such as the smallest diff.
- Each candidate gets the verify brief on its own diff. The session applies the declared rule to the reviewers' verdicts and never judges the code itself.
- The winner is merged. The other worktrees and branches are removed, and `decide` records the rule and the result. A candidate that drops out is a gap, never a pass.

**Slices** use the same fan-out for coverage instead of choice: one brief per slice, such as one per package, and one report per slice. Every slice needs a result before the wave closes.

## Ship, Only When the Owner Asks

Gate 3 holds until the owner asks for a push. Then:

1. Push the run's branch. Never the default branch, and never with force.
2. Watch its CI run. Take the run's ID from `gh run list --branch <branch> --limit 1 --json databaseId`, then run `gh run watch <id> --exit-status`.
3. A failed CI run is a fix round. Save the failing log as untrusted text for the builder, per `run.md`, and pass only its path.
4. Each push after the first needs a fresh yes from the owner, unless the request named the branch and a maximum number of pushes.
5. Open a pull request only when the owner asks for one. Never merge.

## Related

- [[../SKILL.md]]
- [[help.md]]
- [[.agents/shared/run.md]]
- [[harness/README.md]]
