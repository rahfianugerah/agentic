> Up: [[harness/README.md]]

# Agents

This folder holds the neutral source of every agent, one file per agent in `.agents/agents/<name>.md`, in the format described in `harness/README.md`. It is the only place an agent is edited; the folder of each tool is generated from it. The role is the role command that owns the agent, `/agentic-<role>`, as its `role` field names it. The tier says which model class the agent runs on: `deep` for reasoning, `build` for code, `fast` for mechanical work.

| Agent | Role | Tier | Job |
| :- | :- | :- | :- |
| `orchestrator` | `orchestrate` | `deep` | Splits a request, launches the other agents through their role commands, and passes findings forward; never writes code. |
| `analyst` | `analyst` | `deep` | Turns a request into requirements, answers what is unknown, and designs a boundary, an API, or a data model, with the statechart of a flow with complex state. |
| `project-manager` | `project-manager` | `deep` | Orders requirements into tasks, keeps the PRD, the SRS, and the plan, reports status, and writes Needs Decision reports. |
| `backend-engineer` | `backend-engineer` | `build` | Builds one backend or infrastructure task: the endpoint, the migration, the container, the pipeline, the runbook, or an approved release. |
| `frontend-engineer` | `frontend-engineer` | `build` | Builds one frontend task on the component standards. |
| `qa-engineer` | `qa-engineer` | `build` | Chooses and writes the tests a change needs, and the formal and app checks that prove it. |
| `code-reviewer` | `code-reviewer` | `deep` | Reviews a diff for maintainability, verifies it independently by running it, and audits a folder; never edits. |
| `security-engineer` | `security-engineer` | `deep` | Reviews a design and a diff against the security rules and names the requirements; never edits. |
| `data-scientist` | `data-scientist` | `build` | Explores a dataset, builds one pipeline or model, and evaluates it, without opening real or protected data. |

## Citations

Each entry credits where the idea came from: an organisation or a person when it came from one, and the owner when it is the owner's own. An entry with a `note` field was adapted and written in this repository.

```bibtex
@misc{agent_orchestrator,
  title={orchestrator},
  author={Cursor},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/orchestrate/skills/orchestrate/SKILL.md},
  note={Adapted for this repository by rahfianugerah}
}

@misc{agent_analyst,
  title={analyst},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic}
}

@misc{agent_analyst_statechart,
  title={statechart, carried by the analyst},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/skills/statechart/SKILL.md},
  note={Adapted for this repository by rahfianugerah}
}

@misc{agent_project_manager,
  title={project-manager, from the orchestrate plan reference},
  author={Cursor},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/orchestrate/skills/orchestrate/references/planner.md},
  note={Adapted for this repository by rahfianugerah}
}

@misc{agent_backend_engineer,
  title={backend-engineer},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic}
}

@misc{agent_frontend_engineer,
  title={frontend-engineer},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic}
}

@misc{agent_qa_engineer,
  title={Testing in Production, the safe way},
  author={Cindy Sridharan},
  year={2018},
  url={https://copyconstruct.medium.com/testing-in-production-the-safe-way-18ca102d0ef1},
  note={Adapted for this repository by rahfianugerah, as the testing half of the qa-engineer}
}

@misc{agent_qa_engineer_formal,
  title={create-formal-verification-skill, the formal half of the qa-engineer},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/skills/create-formal-verification-skill/SKILL.md},
  note={Adapted for this repository by rahfianugerah}
}

@misc{agent_code_reviewer,
  title={independent verification, the verify half of the code-reviewer},
  author={Cursor},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/orchestrate/skills/orchestrate/prompts/verifier.md},
  note={Adapted for this repository by rahfianugerah}
}

@misc{agent_code_reviewer_comments,
  title={comment-sicko, the review half of the code-reviewer},
  author={Lauren Tan},
  year={2026},
  url={https://github.com/cursor/plugins/blob/main/pstack/agents/comment-sicko.md},
  note={Adapted for this repository by rahfianugerah}
}

@misc{agent_security_engineer,
  title={security-engineer},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic}
}

@misc{agent_data_scientist,
  title={data-scientist},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic}
}
```

## Related

- [[harness/README.md]]
- [[.agents/skills/README.md]]
- [[AGENTS.md]]
