> Up: [[../SKILL.md]]

# Verify

The independent review of a diff, and the verify step of every run. Three reviews judge the change one after another, each from the requirements and the diff alone: `/agentic-code-reviewer review` reads it for maintainability, `/agentic-code-reviewer verify` runs it, and `/agentic-security-engineer review` reads it for security. The session that launches them runs no agent of its own and grades nothing. Each review runs whatever the one before it returned, so the verdict always rests on all three.

## Steps

1. **Find the diff.** The base is the run's base commit inside a run, `HEAD` for uncommitted work, or `git merge-base HEAD <default branch>` for a feature branch.

   ```bash
   git diff --stat <base>
   git diff --name-only <base>
   git ls-files --others --exclude-standard
   ```

   A new file that is not yet tracked is missing from `git diff`, so the third command lists those. An empty diff with no new file stops here: report "nothing to verify".

2. **Resolve the standard at the base commit**, so the change is judged by the standard as it was before it, never by one it rewrote:

   ```bash
   python "$HOME/agentic/scripts/harness/standard.py" --slug <slug> --base <base>
   ```

   Run alone, this is the run's resolve. Launched with a brief, it runs again and rewrites the run's standard JSON at the same path. When the JSON's `standard_changed` lists a file, the verify goes on against the base standard, and each file goes to the owner under Waiting on You.

3. **Collect the requirements**, from the first source that has them: the brief's `acceptance`; the requirement codes in `docs/SRS.md` that the change claims; the owner, asked in one line. Never write requirements from the diff: criteria read off the code pass whatever the code does.
4. **Find the project checks the diff touches.** Each `verification/<area>/VERIFY.md` at the base commit names the paths it covers: the Coverage section of a formal check, the Features table of the app check. A check is touched when the diff changes one of its paths.
   - A touched formal check goes through `/agentic-qa-engineer formal maintain` first, so the model describes the code as it is now.
   - A `VERIFY.md` that is new or changed in the diff runs only when this run's `/agentic-qa-engineer formal` or `app-check` wrote it. Any other goes to the owner, unrun.
5. **Write one brief per review**, per "By Role" in `references/run.md`, the same for all three. `task` gets its own ID, such as `login-otp/T-03`, the form `run_log.py` accepts. `paths_allowed` lists the changed and new files, which each agent reads and none edits. `verify` starts with `git diff <base>`, then the test command `testing.rules.md` names. `reports` stays empty: leave out the author's report, summary, commit message, and reasoning, and this conversation.
   - The copy for `/agentic-code-reviewer verify` adds one acceptance line per touched check: "`verification/<area>/VERIFY.md` passes, run as written". For the app check, the line names each touched feature, driven through every entry point its feature file lists. For a check this run wrote, it adds "run end to end once, from Launch to Cleanup, with the evidence still where `VERIFY.md` says after Cleanup".
   - The copy for `/agentic-code-reviewer review` adds the walkthrough line, per "By Role" in `references/run.md`.
6. **Launch the three one after another**: `/agentic-code-reviewer review`, then `/agentic-code-reviewer verify`, then `/agentic-security-engineer review`, each on its copy of the brief and none given another's report.
7. **Gather the three closing JSON objects**, one from each review's agent. Save each report and record each result, per `references/run.md`. Where one is missing or malformed, relaunch that agent once with the same brief; a second miss counts as `Blocked`.
8. **Decide the verdict**, from the three statuses alone:

   | The three statuses | Verdict |
   | :- | :- |
   | All `Pass` | Pass |
   | Any `Fail` | Fail |
   | No `Fail`, any `Blocked` | Blocked |
   | No `Fail` or `Blocked`, any `Needs Decision` | Needs Decision |

   - Never turn a `Fail` into a Pass: not by rerunning the tests, by arguing with the finding, or by relaunching until an agent passes. A finding that looks wrong goes to the owner, with its saved report path.
   - A critical security finding goes to the owner at once, and the rest of the work carries on.

## Output

The run report lists, under Waiting on You, each changed standard file, each check left unrun, and each verified finding with the role command that fixes it. The reply:

```text
Verify login-otp/T-03: Fail
code-reviewer review    Fail  comment restates the code at app/auth/otp.py:42
code-reviewer verify    Pass  12 checks ran, 0 failed
security-engineer       Pass  no finding
Reports: report-code-reviewer-to-backend-engineer-login-otp-20261128-09_02_44.md
Next: the agent that built T-01 fixes the code reviewer's items
```

Launched by another role or by `/agentic-orchestrate`, the verdict and the saved report paths go back to that session, which routes a fix to the agent that built the task.

## Related

- [[../SKILL.md]]
- [[citations.md]]
- [[.agents/shared/run.md]], the source of the generated `references/run.md`
- [[scripts/harness/standard.py]], [[scripts/harness/run_log.py]]
- [[.agents/skills/agentic-code-reviewer/SKILL.md]], [[.agents/skills/agentic-security-engineer/SKILL.md]]
