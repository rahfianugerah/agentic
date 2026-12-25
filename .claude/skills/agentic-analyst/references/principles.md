> Up: [[../SKILL.md]]

# Design Principles

How the analyst role decides a shape. The Design Pass and Follow the Build are the procedures `analyst` follows when the brief's `procedure` names this file, in the section its `goal` names. They add to the agent's own steps and never override its Never section. Each step names the principle behind it, and The Principles below say when each one applies and how to tell it was skipped.

## The Design Pass

**Followed by `analyst` in the `design` mode.**

1. **Trace first.** Before any shape, follow every system the change touches: the callers, the callees, the data each one reads and writes, the folders and who imports whom, and the tables. Reuse a boundary that already holds.
2. **Settle the data shape**, per Foundational Thinking: the core types, every way the data is read and written, and the structure the commonest path wants.
3. **Put the domain in a structure**, per Model the Domain. A flow whose states multiply is flagged for the `statechart` mode.
4. **Place every guard at a boundary**, per Boundary Discipline, and make each module one folder with one public entry point.
5. **Remove shared state before coordinating it**, per Separate Before Serializing Shared State.
6. **Sketch at least two shapes**, per Exhaust the Design Space: three where nothing in the codebase sets a precedent. Each shape names its types, its function signatures, and its module boundaries. Pick the one where each piece of state has one owner, each task has one supported way, and callers need to know least. Name each rejected shape and why it lost.
7. **For a change to an existing design**, redesign it per Redesign From First Principles. Never bolt the change on.
8. **Write the caller's view first** for a module or an API other code will use: the usage a caller would read, in `API.md` or the README, then the design worked back from it. That usage becomes the target the build is checked against.
9. **Name what running something should settle.** An open question a prototype could answer goes in the report as a prototype to build, the riskiest first, with a recommendation for the `arena` mode. So does a design that is large, contested, or costly to reverse. Give the arena its rubric: three to six criteria a candidate can be scored on.
10. **Order the tasks scaffold first**: dead code removed, then what every later task leans on, such as shared types, the test setup, and a new check, then the features. Each task is small, has one purpose, and owns its files.

## Follow the Build

**Followed by `analyst` in the `follow` mode**, after a build wave of tasks the design covers. The design is a plan, not a contract: it changes when the code shows it was wrong.

1. Read the design report and each build report in `reports`, then the files those reports name as changed.
2. Check the code against the design: the types and signatures, each boundary, one owner per piece of state, and one way per task.
3. Sort each difference:
   - **Holds**: the code differs from the design, but every boundary and every owner holds. Record the difference in the design, and move on.
   - **Drift**: a boundary is crossed, or a piece of state gains a second owner. It becomes a fix task for a new launch of the role that built it, naming the design line it breaks.
   - **Repeat**: the same workaround in two places, or a second flag that must stay in step with a first. Stop patching. Redesign per Redesign From First Principles, and deliver the new shape as ordered tasks.
4. A redesign that changes scope, an API that other code already calls, or a data model already shipped is `Needs Decision`.

## The Principles

### Foundational Thinking

**Apply it** before writing logic: when choosing the core types and structures, when ordering scaffold against feature work, and when deciding what concurrent actors share.

- Define the core types early, and trace each way the data is read and written. Choose the structure the dominant path wants. Deduplicate the shape of the data, and tolerate small repetition in the code.
- Before two actors share state, ask what happens when one changes it while the other works. Any answer other than "nothing" means the state is isolated.
- Build the scaffold first: whatever every later phase leans on, once the dead code is gone. Keep each commit small and single-purpose.

**The test:** with the types in place, does the code that uses them look obvious?

### Model the Domain

**Apply it** to stateful logic, to code that branches a lot, and to a shape assumption repeated across files.

- Hold the domain in a data structure, not in conditions spread across files. The right structure makes an invalid state impossible to write, and deletes branches.
- Typical moves: a state machine in place of scattered flags or phase checks, a typed model in place of loose parameters, a map, a registry, or a tagged union in place of one branch repeated across files, a reducer in place of ad hoc mutation, and an index, a queue, or a normalized collection where the access pattern asks for one.
- Leave plain code alone when its shape is obvious, stays in one place, and is unlikely to grow. Be wary of an abstraction that adds a layer but removes no branch and no invalid state.

**A sign it was skipped:** each new feature lengthens the same if-else chain, or a new flag has to be kept consistent with an old one by hand.

### Boundary Discipline

**Apply it** when placing validation, error handling, or a framework adapter.

- Validate, narrow the types, and handle errors where data enters the system: command-line arguments, configuration, the network, an external API. Parse raw input into domain types there.
- Inside, trust the types: no second validation, and no defensive check for a value the types already rule out.
- Keep transport and framework types out of a module's public surface. Business logic lives in pure functions that import no framework, and the shell that calls them stays thin.

**Two tests:** does this data enter the system at this point? If not, the check repeats one made at the edge. Would this logic work as a pure function the shell calls? Then make it one.

### Separate Before Serializing Shared State

**Apply it** when concurrent actors might write the same file, branch, key, or object: parallel agents, workers, requests, or browser tabs.

- First ask whether they need one shared object, or each publish a fact of their own. By default, give each actor its own file, key, branch, or folder, and merge only where the state is read. Two writers each updating their own field of one file still share that file.
- Serialize only when one shared target is a real invariant, and then in the structure: a single writer, a lock file, ordered phases, or compare-and-swap. A sentence asking agents to take turns is not concurrency control.

**A sign it was skipped:** "we need a lock", said before anyone asked whether the sharing is needed. In this harness, it is why no two parallel tasks share a path, and why each arena candidate gets its own worktree.

### Exhaust the Design Space

**Apply it** to a new interaction or an architectural decision with no precedent in the codebase, and to a product choice that depends on how it feels rather than on logic.

- Never take the first shape. Explore two or three, and where running something can tell them apart, build competing prototypes and compare them side by side before committing: the `arena` mode.
- Prototype the riskiest question first. A prototype answers a question and is thrown away; it is never grown into the product.

**The test:** can the chosen shape be defended against a named alternative, with evidence?

### Redesign From First Principles

**Apply it** when a new requirement meets an existing design.

- Never bolt the requirement onto the current shape. Read every affected file, then ask what would be built if the requirement had been known from the start.
- Update everything that describes the old shape, not only the code: the types, the documents, the examples, and the reasons written down for the old choice.
- Settle the whole redesign before the first edit, then ship it in steps that each land on their own.

**A sign it was skipped:** a special case that exists only because the requirement arrived late.

## Related

- [[../SKILL.md]]
- [[arena.md]]
- [[statechart.md]]
- [[boundaries.md]]
- [[citations.md]]
- [[.agents/agents/analyst.md]]
