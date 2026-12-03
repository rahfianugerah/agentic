> Up: [[../SKILL.md]]

# Principles

The rules this role decides by, when it adds an engineer or a skill, and chooses where each part goes. A decision in the run log names the one it follows, such as `run_log.py decide --principle build-the-lever`. They add to the agent's own steps and never override its Never section.

## Build the Lever

When the work is not trivial, build the tool that does it or proves it, such as a script, a check, a generator, or a reference that delegates follow, rather than doing it by hand. The bar is triviality, not repetition: skip the tool only for a couple of obvious edits.

- Do the first unit by hand, then build the tool, and prove it by rerunning it on that unit. Make it safe to run twice.
- A deterministic script beats fanning out to agents. When you do fan out, write the recipe, the check, and the limits as one reference the delegates follow through `procedure` and cannot edit.
- The proof that this was applied is a file in the diff: a script, a check, or a reference. No such file means it was not applied.
- Build the smallest script that does or proves the job, never a framework, and with the standard library only.

## Encode Lessons in Structure

- A mistake seen a second time is enough. Encode it as a check, a script, or a field the sync reads, not as one more sentence.
- When the fix is structural, use only the structural fix. The sentence it would have added was the symptom.
- When a rule needs judgement and cannot be encoded, make the instruction prominent, and add an example of the failure it prevents.

## The Cheapest Layer

The order `harness/README.md` gives: the structure of the code, a static check, runtime verification, prose, and human review last. A reviewer who must catch the same mistake every time is the problem, not the fix. For each change, say why the layer below it does not hold.

## Pay for What Loads on Every Run

- The editable surface is `.agents/`, `scripts/harness/`, and `AGENTS.md`. A project's standard belongs to the project, and changes only with its owner.
- Text loaded on every run, such as `AGENTS.md`, is paid for on every run. Its budget sits in `.agents/targets.toml`, in lines and in characters (`agents_md_max_chars`), and `sync_agents.py --check` fails past it. Whoever adds some cuts as much elsewhere.
- A named component beats a paragraph. A reference, a script, or an agent loads only when a step needs it, and the next task can reuse it; a paragraph in always-loaded text is paid for everywhere.

## Related

- [[../SKILL.md]]
- [[create.md]]
- [[citations.md]]
- [[harness/README.md]]
- [[.agents/targets.toml]]
