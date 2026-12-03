> Up: [[../SKILL.md]]

# Catch-Up

The catch-up tells the owner what changed and what waits on them, in plain words, so they can decide every waiting call from it alone. It is the `## Catch-Up` section of every run report, and the `catch-up` mode on demand. The `plain` mode restates the last reply the same way.

## When It Is Written

- **At every render.** The session writes the catch-up and passes it to `run_log.py render` on stdin, at the close and at every gate stop, per `run.md`. The other sections of the run report come from the run log.
- **On demand**, in the `catch-up` mode. Its window starts at the last message the owner wrote before the command; agent results and notices are not the owner's messages. The mode reads only: it changes no code, starts no agent or job, and posts nothing. When the run has a log, render the run report again with this catch-up, so the newest run report holds it.
- **In plain words**, in the `plain` mode: the last reply again, shorter, with no jargon, as one person would say it to another. It adds no fact the reply did not have.

## The Voice

- Plain words and short sentences. Say what changed for the owner, not how the agents did it: "the tests pass", not "CI is green".
- Leave out hashes, paths, commands, and counts unless the owner needs one to act.
- Call each task, branch, or agent by a name the owner knows, never by a label the run invented.
- Check every number against the fact it comes from. Say so when one is corrected.
- Write in `reply_language`, with each technical term in its original form.

## What Changed

1. **Open with one sentence** that names what waits on the owner, or says nothing does. If nothing happened and nothing waits, say so and stop.
2. **Then what happened**, in under 100 words: one line for each thing the owner asked for, saying what came of it and whether it is done, still running, failed, or not checked. Each line stays true read alone. Name any bug found and fixed on the way. Never call something done that still waits on the owner.
3. **At most three lines** that change what the owner knows or must do, then one line naming any work left that the run can still do itself.
4. **A diagram only where it explains a change** better than a sentence, such as how two parts now connect, or a before and after. Use a Mermaid fence of at most six boxes, with at most eight plain words in each. Never draw a status list, and never give a fact twice.

## Waiting on You

The last part is `### Waiting on You`. An item is a call only the owner can make: a product choice, an approval, an irreversible step such as a push, or access the run lacks. Work the run can still do itself is not an item, and an item is never invented to fill the list. List every item still waiting, including one raised before the owner's last message.

- **One call about one thing** is one bullet of about 30 words: the call, the pick, what it changes for users, the evidence behind the pick, and its risk, even when low, such as "Low risk: only the colours change".
- **One call about several things**, such as several branches ready to push, gives the call and the pick once, then one bullet per thing, the riskiest first.
- **A call between options** gives every option weighed, each with what it gets and what it costs. Those costs are the risk.
- **A fact the call needs and the run does not know** is written "unknown".
- Say what waiting costs only when it is more than a delay, such as a deadline or lost data.
- Never cut an item, or replace it with a count or a link, to stay short. A link may add depth, but the catch-up alone must be enough to decide.

```markdown
Two calls wait on you: whether to push, and whether to fix the duplicate email now.

- Expired codes are now refused at login. Done, and checked against both requirements.
- The duplicate email on retry is still open. It needs your call below.

### Waiting on You

- **Push `login-otp`?** My pick: yes. It changes only the login check, all three reviewers passed, and the tests pass on the real database. Low risk: one function changed.
- **Fix the duplicate email now?** My pick: yes, through the backend bug route. The trace points at the retry handler, and no other caller shares it. Low risk: the fix runs on a local branch.
```

## Related

- [[../SKILL.md]]
- [[.agents/shared/run.md]]
- [[run-report.template.md]]
- [[report.rules.md]]
