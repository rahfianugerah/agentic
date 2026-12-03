> Up: [[../SKILL.md]]

# Citations

Every upstream item the create agent command adapts, one BibTeX entry each, plus the owner's own work it carries on. The command has no agent. `carried` names where the item lives: `SKILL.md`, a file in `references/` or `assets/`, or `script:scripts/harness/<name>.py` for a function built into a script. The two Harness2 entries name the exact repository file and the arXiv paper with its authors. The run protocol travels in `references/run.md`, a copy of `.agents/shared/run.md` that carries its own Citations section, and the licence texts travel in `references/notices.md`.

```bibtex
@misc{pstack_principle_build_the_lever,
  title={principle-build-the-lever},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/skills/principle-build-the-lever/SKILL.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/principles.md}
}

@misc{pstack_principle_encode_lessons_in_structure,
  title={principle-encode-lessons-in-structure},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/skills/principle-encode-lessons-in-structure/SKILL.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/principles.md}
}

@misc{cursor_create_plugin_architect,
  title={plugin-architect, the smallest viable component mix},
  author={Cursor},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/create-plugin/agents/plugin-architect.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/create.md}
}

@misc{cursor_create_plugin_scaffold,
  title={create-plugin-scaffold, as a role scaffold; the plugin manifest and marketplace wiring are dropped},
  author={Cursor},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/create-plugin/skills/create-plugin-scaffold/SKILL.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/create.md, assets/role.template.md, SKILL.md}
}

@misc{cursor_create_plugin_packaging,
  title={create-plugin packaging, as one install unit behind the sync check; no plugin manifest},
  author={Cursor},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/create-plugin/README.md},
  note={Adapted for this repository by rahfianugerah},
  carried={references/create.md, SKILL.md}
}

@misc{harness2_editable_surface,
  title={Harness2, the editable surface and the cap on always-loaded text},
  author={Ruiyao Xu and Yanfei Chen and Zhongying CuiZhu and Bhavana Dalvi Mishra and Yifei Ming and Han Yu and Rujun Han and Chen-Yu Lee and Tomas Pfister},
  year={2026},
  eprint={2610.14224},
  archivePrefix={arXiv},
  url={https://github.com/google-research/harness2/blob/main/harness2/core/tree.py},
  note={Adapted for this repository by rahfianugerah},
  carried={script:scripts/harness/sync_agents.py, references/principles.md}
}

@misc{harness2_provenance_checksums,
  title={Harness2, provenance checksums, as pinned hashes of the licence blocks},
  author={Ruiyao Xu and Yanfei Chen and Zhongying CuiZhu and Bhavana Dalvi Mishra and Yifei Ming and Han Yu and Rujun Han and Chen-Yu Lee and Tomas Pfister},
  year={2026},
  eprint={2610.14224},
  archivePrefix={arXiv},
  url={https://github.com/google-research/harness2/blob/main/scripts/check_provenance.py},
  note={Adapted for this repository by rahfianugerah},
  carried={script:scripts/harness/sync_agents.py}
}

@misc{agentic_create_agent,
  title={Create an agent, with the name check, the overlap refusal, the tier, the template, the sync, and the citation},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={Written for this repository, from its earlier create skill},
  carried={references/create.md, assets/agent.template.md}
}
```

## Related

- [[../SKILL.md]]
- [[create.md]]
- [[principles.md]]
- [[../assets/agent.template.md]]
- [[../assets/role.template.md]]
- [[THIRD_PARTY_NOTICES.md]]
