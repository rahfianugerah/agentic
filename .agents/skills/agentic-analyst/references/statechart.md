> Up: [[../SKILL.md]]

# Statechart

The chart shows how a feature moves between states, in the words of the person who decides whether that behaviour is right. Its value is the gaps: an event that can arrive in a state where no code decides what happens. The output is a Mermaid `stateDiagram-v2` and a list of findings, each with the shortest event path that reaches it, replayed against the real code.

## The Flow

**Followed by the session.**

1. **Bound the flow** from the request or the design report that flagged it: its entry points, such as a route, a screen, or a background job.
2. **Launch `analyst`** with `procedure` set to this file, section The Steps.
   - `goal` names the flow and its entry points.
   - `paths_allowed` is empty: `analyst` writes the replay plans into its report and runs nothing.
   - `paths_forbidden` names the product code the flow spans.
   - `verify` is the project's test command per `testing.rules.md`, which the replay plans name and `qa-engineer` runs.
3. **Replay and route the findings.** Each finding goes to `/agentic-qa-engineer tests`, or `app-check` for a live repro, with the replay plan in `reports`, for a failing test that walks its path. A test that fails for the reported reason confirms the finding, which then goes to the bug mode of the engineer role for that side. One that passes means the chart is wrong: back to `analyst` with that result. A finding that is a choice of behaviour, not a defect, goes to the owner.
4. **Model the machine** only where it is critical and the owner has Java and TLC: `/agentic-qa-engineer formal`, with the states, events, guards, and invariants from the `analyst` report. It follows its own `formal.md`, and `tla.md` holds the notes for a machine.

## The Steps

**Followed by `analyst`.**

1. **Bound the feature.** Name its entry points and the files it spans. Everything below stays inside them.
2. **List the states, the events, and the guards from the code**, each with its file and line. Start with a search, then add the shapes this project's languages use for state, such as union or literal types, reducers and state hooks, or the pending and error flags of a data-fetching call:

   ```bash
   rg -n -e '\b[Ee]num\b' -e '\w*([Ss]tate|[Ss]tatus|[Pp]hase|[Ss]tep)\w*\s*[:=]' -e '\bis[A-Z]\w+' <paths>
   ```

   - **States**: status enums and columns, union types, and combinations of boolean flags. Two booleans make four states; say which of the four are meant to exist.
   - **Events**: user actions, responses and failures, timeouts, background jobs, navigation and the back button, a refresh, a second click, a second tab, a concurrent request, and any event that arrives twice or late.
   - **Guards**: the conditions that decide which way an event goes.
3. **Write the rules.** State each promise the requirements make as a sentence the reader agrees to, such as "a paid order is never charged twice". A rule can be about a screen, a result, a stored value, or a message. When no variable can express a rule, add one. Never weaken a rule so that it holds.
4. **Draw the chart** as a Mermaid `stateDiagram-v2`:
   - Name each state by what the user sees or cares about, such as "Paying" or "Saved, sync pending", never by a variable.
   - Label each arrow with the event as the user experiences it, such as "you press pay" or "the bank declines", with a guard in brackets after it. Two events that make the same move share one arrow. Where a value the chart does not show decides the target, name the outcome in the label.
   - Keep to about twenty arrows. First merge states that behave the same, then drop a detail nobody decides on. Never merge two states that break different rules, and keep every state on a finding's path.
   - Where you hide steps, every state stays reachable from the start, every state that can move keeps an arrow out, an arrow hides all of its steps or none, and the report lists what was hidden.

   ```mermaid
   stateDiagram-v2
     [*] --> Cart
     Cart --> Paying: you press pay
     Paying --> Paid: the bank accepts
     Paying --> Failed: the bank declines
     Failed --> Paying: you press retry [fewer than 3 tries]
     Paid --> [*]
   ```

5. **Answer every state and event pair.** Build a table with one row per state and one column per event. Each cell says what the code does, with its file and line: the next state, "ignored, correctly", or **unhandled**. A cell answered from memory instead of the code is not answered. Then list:
   - **Unhandled pairs**: an event that can arrive in a state where no code decides the outcome, such as "you press pay again while Paying", or a handler that drops the event silently.
   - **Forbidden moves**: a transition the code allows and a rule forbids.
   - **Dead ends**: a state that is not final and has no way out, such as "Failed" after the third retry.
   - **Unreachable states**: a state the code defines and no path enters.
   - **Impossible combinations the types allow**, such as a pending flag and an error flag both true.
6. **Give the shortest event path to each finding.** Search breadth first from the start state, so the first path that reaches a finding is the shortest, and write it in the user's words:

   ```text
   F1 Failed is a dead end: open checkout, press pay, bank declines, press retry, bank declines, press retry, bank declines.
   ```

7. **Write the replay plan of each finding**, one step per event: the entry point, the exact steps, the result the rule expects, and the result that is the bug, with the project's test command from `testing.rules.md`, or a local instance for a live repro. You run nothing: `/agentic-qa-engineer` replays it, per The Flow. A finding no one has replayed is listed as "not confirmed", and one whose replay does not reproduce means the chart is wrong, so fix the chart and redo step 5.
8. **Optional: name the machine for a TLA+ check** where a bug costs the most: list the states, events, and guards as the chart shows them, and each rule as an invariant, for `/agentic-qa-engineer formal` to model and run in TLC, which finds the shortest trace to every broken rule and every dead end. `tla.md`, in the folder this file was loaded from, holds the notes it follows. Never install a tool.

## Output

- The chart, as a `mermaid` code block.
- The rules, each as the sentence the reader agreed to.
- The state and event table, or at least its unhandled cells.
- The findings, each with its kind, the rule it breaks, its shortest path, and its replay plan or its replay evidence once `qa-engineer` has run it:

  ```text
  F1 dead end      Failed after 3 declines: no retry, no cancel. Replay plan: a checkout test "third decline" expects retry or cancel.
  F2 unhandled     press pay while Paying sends a second charge. Replay plan: test_double_submit expects one charge.
  F3 not confirmed back button while Paying: its replay needs a stub of the bank on a local instance.
  ```

- What the chart leaves out: the merged states, the hidden steps, and, once `formal` has run, the model's bounds and its rerun command.

## Related

- [[../SKILL.md]]
- [[tla.md]]
- [[principles.md]]
- [[citations.md]]
- [[.agents/agents/analyst.md]]
