> Up: [[.agents/skills/README.md]]

# The Smallest Complete Change

The best code is the code never written, and a change is finished only when it reaches everything the task needs. Be lean about the solution, never about the change. This order applies to every build, to a fix, and to a choice of dependency, and the brief's acceptance codes and the standard's rules always come first.

## Before You Write

Read the task and the code it touches. Name the assumption the change rests on. List every place the change must reach: callers, fixtures, configuration, exports, and the tests the change breaks, which the report names for `/agentic-qa-engineer`. Check what the change could break for users: data it would destroy or expose, and callers that stop working. That is scope. A feature nobody asked for is not.

## The Order

Take the first option that fully works:

1. **Does it need to exist?** Skip features, options, and flexibility nobody asked for, and name them in the report. A vague request gets the smallest version that does the core job.
2. **Is it already in this codebase**, as a helper, a component, a service, or a pattern? Use it the way the surrounding code does.
3. **Does the standard library or the platform do it?** Use it, unless the project has its own. A house component beats a native one.
4. **Is a dependency already installed that does it?** Use it. Never add a dependency for a few lines.
5. **Can it be one line a reader understands at a glance?** Write the one line.
6. **Otherwise,** the minimum code that works.

- **No abstraction, wrapper, type conversion, option, configuration, or "for later" code** nobody asked for, and no handling for a case that cannot happen. Keep a value in the form the platform gives it. Deletion beats addition.
- **The shortest working diff wins,** once it covers everything it must touch. A one-liner that needs decoding is not short.
- **Read it back once and shrink it.** When 200 lines could be 50, rewrite them before the report, by the YAGNI, KISS, and DRY tests of `codes.rules.md`.
- **Code you move or merge keeps its error handling and its validation.**
- **Between two options of equal size,** take the one that is correct on the edge cases.
- **A bug is fixed once,** at the cause in shared code, after every caller of the function is found, per `root-cause.md` where the role carries it.

## Surgical

Every changed line traces to the task.

- The structure the codebase has stays: its layers, interfaces, and conventions. Shrinking never flattens one.
- Leave neighbouring code, comments, and formatting alone, and match the style already there.
- Remove the import, variable, or function your change left unused. Dead code that was there before is named in the report, not deleted.

## Never Cut

Validation at a trust boundary, error handling that prevents data loss, security, accessibility, any calibration real hardware needs, and anything the owner asked for.

## Left Out on Purpose

- **ponytail's session-wide mode with levels:** no mode outlives its task.
- **A test written by the builder**, which both sources ask for: tests come from `/agentic-qa-engineer`, so the author never grades the work.
- **ponytail's `shortcut:` comment:** it is a quick fix in waiting, which `AGENTS.md` rule 3 stops. A limit worth keeping goes into the report's `Risk:` line.
- **"Loop until verified" from the Karpathy guidelines:** a run has one fix round.

## Closing Lines

The report ends with the two lines `run.md` requires. Put into `Skipped or not checked:` each feature, option, or part of scope left out and the check not run, and into `Risk:` anything the owner must know, such as data a change could touch or a caller still on the old behaviour.

## Citations

```bibtex
@misc{ponytail_ponytail,
  title={ponytail: the smallest complete change, the never-cut list, and the skipped-and-risk closing lines},
  author={DietrichGebert},
  year={2026},
  url={https://github.com/dietrichgebert/ponytail/blob/ebd8654/skills/ponytail/SKILL.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/smallest-change.md}
}

@misc{karpathy_guidelines,
  title={karpathy-guidelines: think before coding, simplicity first, surgical changes, and goal-driven execution},
  author={multica-ai},
  year={2026},
  url={https://github.com/multica-ai/andrej-karpathy-skills/blob/2c60614/skills/karpathy-guidelines/SKILL.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/smallest-change.md}
}
```

## Related

- [[.agents/shared/run.md]]
- [[.agents/shared/root-cause.md]]
- [[AGENTS.md]]
- [[THIRD_PARTY_NOTICES.md]]
- [[harness/README.md]]
