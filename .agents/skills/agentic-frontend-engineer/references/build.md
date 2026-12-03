> Up: [[../SKILL.md]]

# Build

The procedure `frontend-engineer` follows in the `build` and `fix` modes. It sets the order of the work and the two principles that aim it: subtract before you add, and the experience first. What every screen must meet is in the agent's Do section, and every line under its Never still applies.

## Build

1. **Read the ground.** The task's requirements and wireframes, the API contract, and the code the task touches: each screen, each component it imports, and every place those are used, found by a search for each name.
2. **Subtract first**, per "Subtract Before You Add". Make the removal its own step, and report it first, so a reviewer sees the base get simpler before the new code lands.
3. **Settle each element before writing it.** For every element on the screen, ask whether the component library the standard names ships it:
   - It does: look up its current props, variants, and anatomy in the component lookup tool that `stacks.rules.md` and `uix.component.md` name, then use it as it ships.
   - It does not: build it from the library's parts and the theme tokens, as `uix.component.md` says, never as a second component beside the library's.
   - The standard names no lookup tool: read the reference implementation it names, and the project's shared components.

   A component's API is never written from memory, because memory is what goes stale between versions. When the named tool cannot be reached, return `Blocked`, naming it.
4. **Build the main task first.** The path a user takes most, from the wireframe, working end to end against the contract, or against typed mocks that match it, before any secondary control.
5. **Then everything the Do section asks**, screen by screen, in the order of `smallest-change.md` in this folder: every state, every theme, the forms, the test IDs, accessibility, and the performance budget.
6. **Typed code.** When the project's code is TypeScript, follow `typescript.examples.md` in this folder as well. The project's `codes.rules.md` wins where they differ.
7. **Check the result against "Experience First"**, line by line, and fix what falls short before finishing.
8. **Finish with the frontend build command** `stacks.rules.md` gives, or the project's own build script where it gives none. A build error is fixed at its cause. Nothing else runs.
9. **Report** what a user can now see and do first, then what was removed, the files changed, the screens and their test IDs, each mock still in place, each control left out, and how to run the app.

## Subtract Before You Add

The base the change builds on gets simpler first, then the change goes in. Leave the code a little simpler than you found it, and its surface no larger.

- **Remove before building.** Inside `paths_allowed`, and only in code the task touches, remove what the new code would otherwise build on: a component, a prop, a style, or a piece of state nobody reads; a hand-built copy of something the component library ships; a wrapper that only passes its props through; a stub that renders nothing.
- **Cut to the minimum, then polish.** Get the screen to the fewest parts that meet the requirement before refining any of them.
- **Build for observed use, not imagined use.** No prop, variant, option, guard, or validator for a case no requirement or wireframe names.
- **Never widen the task to subtract.** Dead weight outside `paths_allowed`, or outside the code the task touches, goes in the report as a suggestion, never into the diff.

## Experience First

The target of the build. When the easier code and the better experience disagree, build the better experience, inside the task's scope.

- **Know who the user is.** The person on the screen, first. For a shared component, also the engineer who imports it, and for every file, the engineer who maintains it next. Weigh each, and describe the impact from their side.
- **Every control earns its place.** Each field, button, option, and setting traces to a requirement or a wireframe. One that traces to neither is left out, and the report names it for the owner.
- **Finished over many.** A screen is finished when every state and every theme the standard requires is finished. When the task cannot bring every screen to that bar, return `Needs Decision` naming which screens would be finished. Never ship one rough.
- **The details are the work.** Alignment, spacing, transitions, focus, feedback after every action, and an error message that says what to do next. Each comes from the standard's values, never by eye.
- **Tighten the core loop.** The screen's main task is the easiest thing on it to reach. Every other control serves it or stays out of its way.
- **Try before committing, when trying is cheaper.** A layout choice the wireframes leave open is a question for the owner, returned as `Blocked` with `next` set to `user`, with the options, and the session may settle it with a prototype before this task builds it. Never build both inside one task.
- **Foundations serve the experience.** A helper, an abstraction, or a refactor goes in because this screen needs it now, never for its own sake.

## Fix

1. **List the items** of the failing report whose path is in `reports`. The list is the whole scope.
2. **Find each item's cause**: the first wrong state, not the place it showed. Fix it there. An item you believe is wrong is a question for the owner, returned as `Blocked` with `next` set to `user`, with the evidence. Never drop it silently.
3. **Change nothing the report does not list.** Anything else you notice goes in the report under its own heading.
4. **Run the frontend build again**, and nothing else.
5. **Report each item**: where it was, its cause, and the change. `next` names the reviewer whose `Fail` it answers.

## Related

- [[../SKILL.md]]
- [[typescript.examples.md]]
- [[citations.md]]
- [[.agents/agents/frontend-engineer.md]]
- [[.agents/shared/root-cause.md]]
