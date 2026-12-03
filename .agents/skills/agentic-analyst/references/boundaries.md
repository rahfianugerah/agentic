> Up: [[../SKILL.md]]

# Boundaries

A boundary written only in a README is broken the first time nobody rereads it. A boundary written as a lint rule is checked on every run. Here `analyst` states each boundary, and the engineer of that side writes it as a rule, shows the rule failing once, runs it on the whole project, and reports what already crosses it.

## The Flow

**Followed by the session.** Use it when a project gains a layer or a feature folder, when a review finds an import that crosses a boundary, or when a design names a new boundary.

1. **Launch `analyst`** with `procedure` set to this file, section State the Boundaries.
2. **Gate.** A boundary the analyst only proposes waits for the owner, who decides what the boundaries are. The declared ones go on.
3. **Launch the engineer of each side** the rules guard, with `procedure` set to this file, section Encode the Rules, and the analyst's report in `reports`.
   - `paths_allowed` holds the lint configuration files, and the files of any violation this task may fix.
   - `verify` is the project's lint command, per `stacks.rules.md`.
   - Two sides go in one message when their configuration files differ.
4. **Verify** with `/agentic-code-reviewer verify`, then close, per `run.md`.

## State the Boundaries

**Followed by `analyst`.**

1. **Read the folders**: every folder of the tracked tree that holds source, found with a search.
2. **Read the declared boundaries**: the layout section of the project's README, its agent instructions such as `AGENTS.md`, any architecture document, and the lint configuration already in place, nested files included.
3. **Write each boundary as one sentence**: "Files in X never import Y, because Z."
4. **Never invent one.** A boundary the code only implies, such as a folder nothing outside it imports yet, is proposed to the owner, never declared.
5. **Give each boundary its kind**, from the table in Encode the Rules, and the folder its rule must cover.
6. **Return the boundaries**, declared and proposed apart. `next` is `user` when any is proposed, otherwise the engineer of the side.

## Encode the Rules

**Followed by the engineer of the side the rules guard**, with the analyst's report in `reports`.

1. **Find the linter** the project uses for each language, per `stacks.rules.md`, and every configuration file it reads, nested ones included.
2. **Write each boundary as a rule.** `boundaries.examples.md`, in the folder this file was loaded from, holds working configurations for a TypeScript linter and a Python linter. Copy their shape.

   | Boundary | What the rule does |
   | :- | :- |
   | Folder X never imports folder or package Y | An import ban scoped to X's files, matching Y's import paths |
   | Another area only through its public face | A ban on any import path one level deeper than that area's entry point |
   | A filename convention, such as no allocation in a hot-path file | A syntax ban scoped to the files that match the convention. Where the linter has none, the code gets its own folder |
   | Every import names where it goes | A ban on parent-relative imports, so every import names a path the other rules can read |

   - Every rule's message says what to do instead, not only what is banned.
   - Many linters replace a rule's options, rather than merge them, when two configuration scopes match one file. Repeat the project-wide bans in every scope that sets the rule. The examples show this trap in both linters.
3. **Show each rule failing once.** Add one scratch import the rule must reject, run the linter on that file, see the message, then remove the scratch line. A rule never seen failing may match nothing.
4. **Run the linter on the whole project**, and list the violations grouped by boundary, each with its file and line.
5. **Never weaken a rule to make a violation pass**: no disable comment, no inline suppression, no wider allowlist, no deleted pattern, and no per-file exemption. For each violation:
   - inside `paths_allowed`: fix the import, by moving the code to where the boundary allows it or by calling the area through its public face
   - outside `paths_allowed`: leave it, and report it as open
   - where the boundary itself looks wrong: report it, with the violations as evidence. Changing a boundary is the owner's call
6. **Rerun the linter** after any fix. The count of violations inside `paths_allowed` must be zero.

## Output

```text
Boundaries: 6 declared, 6 encoded (4 in the client lint configuration, 2 in nested server configurations), 0 proposed. Shown failing: 6 of 6.
```

| Boundary | Rule | Violations |
| :- | :- | :- |
| A router never touches the database | The import ban in the configuration of `app/api/` | 2 |
| A shared component never imports a feature | The import ban for `src/components/` | 1 |

Fixed: 1, `src/components/Header.tsx:4`, by moving the cart total helper to `src/lib/`.

Open:

- `app/api/orders.py:7` imports `app.db.repositories`, outside this task's paths.
- `app/api/reports.py:3` imports the database driver, outside this task's paths.

## Related

- [[../SKILL.md]]
- [[boundaries.examples.md]]
- [[principles.md]]
- [[citations.md]]
- [[.agents/agents/analyst.md]]
