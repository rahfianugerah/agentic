> Up: [[harness/README.md]]

# Skills

This folder holds the source of every role command, one folder per role in `.agents/skills/agentic-<role>/`, in the Agent Skills format described in `harness/README.md`. Each role runs as a slash command, and this folder is the only place a role is edited.

| Command | Use it to |
| :- | :- |
| `/agentic-orchestrate` | Run a request end to end, from intake to a local commit and one run report, pick the command for a task, or fit agentic to a project's standard |
| `/agentic-create-agent` | Add an engineer command with its one agent, or a skill inside an engineer, on the owner's request |
| `/agentic-analyst` | Turn a request into requirements, research an unknown, design a boundary, an API, or a data model, draw a flow's states, or turn a boundary or a repeated mistake into a check |
| `/agentic-project-manager` | Order requirements into tasks, write a PRD or an SRS, report status, recall past work, list deferral markers, or write a Needs Decision report |
| `/agentic-backend-engineer` | Build one backend or infrastructure task, fix a backend bug at its root cause, run a deploy after the owner's yes, or fix the items of a Fail report |
| `/agentic-frontend-engineer` | Build one frontend task, fix a frontend bug at its root cause, or fix the items of a Fail report |
| `/agentic-qa-engineer` | Pick and write the tests, or leave a formal or app check for the code reviewer to run |
| `/agentic-code-reviewer` | Review a diff, verify it independently, audit a folder, attack it, vet a number, clean it out, walk a reviewer through it, check prose, or weigh a pull request's bot comments |
| `/agentic-security-engineer` | Review a diff against the security floor, check a design, audit a release, or keep a `SECURITY.md` |
| `/agentic-data-scientist` | Explore a dataset, build a data pipeline or a model, and evaluate it, without opening real or protected data |
| `/agentic-verify` | Run every check a script settles in the foreground: documents, sync, attribution, and the harness tests |
| `/agentic-review` | Review a diff independently, with the code reviewer and then the security engineer, and report Pass only when all pass |

## Citations

Each entry credits a role command to the owner, who wrote it. The sources a role adapts are credited in that role's `references/citations.md`, one entry per item, each at its exact upstream file.

```bibtex
@misc{skill_agentic_orchestrate,
  title={agentic-orchestrate},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_create_agent,
  title={agentic-create-agent},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_analyst,
  title={agentic-analyst},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_project_manager,
  title={agentic-project-manager},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_backend_engineer,
  title={agentic-backend-engineer},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_frontend_engineer,
  title={agentic-frontend-engineer},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_qa_engineer,
  title={agentic-qa-engineer},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_code_reviewer,
  title={agentic-code-reviewer},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_security_engineer,
  title={agentic-security-engineer},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_data_scientist,
  title={agentic-data-scientist},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_verify,
  title={agentic-verify},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}

@misc{skill_agentic_review,
  title={agentic-review},
  author={rahfianugerah},
  year={2026},
  url={https://github.com/rahfianugerah/agentic},
  note={The sources this role adapts are credited in its references/citations.md}
}
```

## Related

- [[harness/README.md]]
- [[.agents/agents/README.md]]
- [[.agents/shared/run.md]]
- [[AGENTS.md]]
