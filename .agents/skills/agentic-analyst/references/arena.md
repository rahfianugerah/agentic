> Up: [[../SKILL.md]]

# Arena

Two or three independent attempts at one task, compared on evidence, then one result built from the best of them. One attempt at a hard design locks in the first shape that came to mind; an arena puts a named alternative beside it. It costs about one build per candidate, so it is for a choice that is expensive to get wrong.

## When to Run It

- A design whose report recommends it: large, contested, or costly to reverse.
- A standalone choice where independent attempts help, such as a name, a data format, an algorithm, or a cache key.
- An open question that running something answers better than a debate, such as a layout, a timing, or an approach. The candidates are then prototypes.
- The owner asks for one.

Not for coverage across slices, nor for a race won by the first build to pass: those belong to `/agentic-orchestrate`.

## The Two Kinds

| Kind | Candidates | Each writes to | Evidence |
| :- | :- | :- | :- |
| `design` | Two or three `analyst` launches | Its own report only, with `paths_allowed` empty | Each criterion scored against the file and line it rests on |
| `prototype` | Two or three build agents of one side: `backend-engineer` or `frontend-engineer` | Its own worktree and branch | `/agentic-code-reviewer verify` run on each candidate's diff |

This harness runs at most three build agents at once, so an arena never has more than three candidates. With fewer than two, there is nothing to compare.

## The Flow

**Followed by the session.** Record each step's decision with `run_log.py decide`.

1. **Frame.** Every candidate gets the same brief, so the brief is the contract.
   - State the artifact each candidate produces.
   - Write the rubric: three to six criteria for this task, each true or false or a measured number. It is for picking, and no candidate sees it.
   - Name the `verify` command whose output decides every criterion that can be run.
   - Record the rubric with `decide` before the launch, so nothing is bent to fit a result.
   - Confirm that the cost, about one build per candidate, fits the run's token budget.
2. **Fan out.** Launch every candidate in one message. Each has its own task ID, such as `T-04` to `T-06`, and the same `goal`, `acceptance`, and `verify`. Add two lines to each `acceptance`:
   - "The report names the alternatives considered, and why each was rejected."
   - "The report shows, for each acceptance line, the file and line or the command output that meets it."
3. **Give each prototype its own worktree**: the tool's worktree isolation where it has one, otherwise `git worktree add -b arena/<slug>-<task> <folder> <base>`, with `<folder>` outside the project, and that candidate's `paths_allowed` and `verify` written inside it. Two candidates never share a worktree, a branch, or a file.
4. **Count the dropouts.** A candidate that returns nothing, or returns `Blocked`, drops out: go on with the rest, and record the gap. With one candidate left, there is no arena. Report it and stop.
5. **Gather the evidence.** For a prototype, launch `/agentic-code-reviewer verify` on every candidate in one message. Each brief runs `git diff <base>` and the shared `verify` command inside that candidate's worktree, with the same `acceptance`. Save each candidate's diff as a report of this run. A `Fail` on a criterion the rubric marks required takes that candidate out of the pick.
6. **Pick and graft.** Launch a fresh `analyst`, one that wrote no candidate, with `procedure` set to this file, section The Grafter. Its `acceptance` holds the rubric. Its `reports` hold every candidate's report, diff, and code reviewer report, each named by its task ID. The session adds no judgment of its own about the candidates.
7. **Build the result.**
   - `design`: the grafter's report is the design. It goes on to `/agentic-security-engineer design-check`, like any other.
   - `prototype`: the build agent of that side folds the grafts into the base candidate's worktree, with the goal "Fold in the grafts the report lists, and nothing else" and the grafter's report in `reports`. Then `/agentic-code-reviewer verify` checks the result.
8. **Close the arena.** A problem the verification finds that the arena missed means the frame was wrong, so reframe and run again, or a graft was missed, so go back to step 6. Never patch around it. Once the result passes, merge the base branch into the run's branch locally, then remove the other worktrees and branches with `git worktree remove` and `git branch -D`. Nothing is pushed.

Candidates that still diverge after a second frame are `Needs Decision`: they go to the owner as the options.

## The Grafter

**Followed by `analyst`, launched fresh, at step 6.**

1. Read every candidate end to end before scoring any of them.
2. Score each candidate against each rubric criterion in turn, citing its evidence: the code reviewer's result, a file and line, or a measured number. Never score on overall feel.
3. Pick as the base the candidate that will be easiest to extend later without breaking an invariant. Between two that tie, take the cleaner boundary or the smaller public API.
4. Walk each other candidate once more for what is worth porting, usually one or two things each. Fold each graft in by redesigning the base around it, so the result keeps one mental model. Never paste a part across.
5. Candidates that converge on one shape are strong agreement: say so, keep that shape, and graft nothing. Candidates that diverge wildly mean the frame left too much open: name what the brief left open, and recommend a reframe instead of averaging them.
6. Write the synthesis: the base and why it won, each criterion's score for each candidate with its evidence, each graft with the candidate it came from, what was rejected and why, and any convergence or dropout.

## What Changed From the Source

- The upstream arena draws its candidates and an independent judge from different models. Here an agent's model comes from its tier, so independence comes from the code reviewer's evidence and from a grafter that wrote no candidate.
- At most three candidates, each in its own worktree, because this harness runs at most three build agents at once.
- The result is verified by the qa role and merged only on the run's local branch.

## Related

- [[../SKILL.md]]
- [[principles.md]]
- [[citations.md]]
- [[.agents/agents/analyst.md]]
- [[.agents/shared/run.md]]
