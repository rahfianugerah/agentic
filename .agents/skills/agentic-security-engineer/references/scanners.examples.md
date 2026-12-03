> Up: [[../SKILL.md]]

# Scanner Examples

Common scanners for each kind of check a security review runs, as examples. A tool the resolved standard names comes first; this list fills the kinds it leaves open. The session checks which of these is installed, and puts each installed one's command into the brief's `verify`. `<out>` is the evidence path the agent's Output section gives, ending in `-<tool>.json`.

| Kind | Where it applies | Tool | Command |
| :- | :- | :- | :- |
| Dependency audit | Python, with pinned requirements | pip-audit | `pip-audit -r requirements.txt --no-deps --disable-pip -f json -o <out>` |
| Dependency audit | Node, with a lock file | npm audit | `npm audit --json > <out>` |
| Secrets, in the tracked files and the history | Any git repository | gitleaks | `gitleaks git --redact --report-format json --report-path <out>` |
| Static analysis | Python | Bandit | `bandit -r <path> -f json -o <out>` |
| Static analysis | Many languages | Semgrep | `semgrep scan --config p/security-audit --metrics off --json --output <out>` |

**Check what is installed** before writing the brief. A missing kind is named in the run report, and installed only after the owner's yes:

```bash
command -v pip-audit npm gitleaks bandit semgrep
```

- **A dependency audit never installs the project.** pip-audit runs with `--no-deps --disable-pip` on pinned requirements, so it builds no environment from the diff. Building one would run the code of any package the diff adds, on this machine.
- **A secrets scan always redacts.** `--redact` keeps every matched value out of the JSON, so no secret reaches the report folder. A secret is reported by file and line, never by value.
- **Semgrep runs with `--metrics off`**, and a named rule set rather than `--config auto`, which needs the metrics on.
- **Without a secrets scanner**, the agent greps only the tracked files (`git grep`) for keys, tokens, and passwords, and says the history went unscanned.

## Related

- [[../SKILL.md]]
- [[citations.md]]
- [[.agents/agents/security-engineer.md]]
