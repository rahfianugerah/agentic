> Up: [[../SKILL.md]]

# Citations

Every item the backend engineer role carries, one BibTeX entry each: the upstream items it adapts, and one owner entry for its infrastructure modes. `carried` names where the item lives in this role: `SKILL.md`, a file in `references/`, or `agent:<name>`. The root-cause steps, and the regression test the test designer writes before the fix, travel in `references/root-cause.md`, a copy of `.agents/shared/root-cause.md`, which carries their citations, tdd included. The smallest-change order travels in `references/smallest-change.md`, a copy of `.agents/shared/smallest-change.md`, which carries its citation. The licence texts travel with the role in `references/notices.md`.

```bibtex
@misc{pstack_principle_make_operations_idempotent,
  title={principle-make-operations-idempotent},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/skills/principle-make-operations-idempotent/SKILL.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/build.md}
}

@misc{pstack_principle_migrate_callers_then_delete_legacy_apis,
  title={principle-migrate-callers-then-delete-legacy-apis},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/skills/principle-migrate-callers-then-delete-legacy-apis/SKILL.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/build.md}
}

@misc{pstack_principle_type_system_discipline,
  title={principle-type-system-discipline},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/skills/principle-type-system-discipline/SKILL.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/build.md}
}

@misc{agentic_infra_build,
  title={Infrastructure: build, automation, runbook, deploy, and fix},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={Written for this repository, from its own deploy and automation standards},
  carried={references/infra.md, agent:backend-engineer}
}
```

## Related

- [[../SKILL.md]]
- [[build.md]]
- [[infra.md]]
- [[.agents/shared/root-cause.md]]
- [[.agents/shared/smallest-change.md]]
- [[THIRD_PARTY_NOTICES.md]]
