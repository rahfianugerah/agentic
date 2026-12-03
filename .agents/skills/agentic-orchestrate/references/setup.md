> Up: [[../SKILL.md]]

# Setup

The `setup` mode installs agentic on a machine and sets the model each tier runs on. It follows `run.md`, so each change it makes is recorded and shown in the run report. A project needs no setup of its own: `standard.py` finds the project's standard on every run, and a project with none uses `~/agentic`.

## Install

Once per machine:

1. Clone agentic to `~/agentic`. Every command in a role names `"$HOME/agentic/scripts/harness/..."`, so the folder must be there.
2. In `~/agentic`, generate every tool's files, check them, and turn the git hooks on:

   ```bash
   python scripts/harness/sync_agents.py
   python scripts/harness/sync_agents.py --check
   git config core.hooksPath scripts/harness/githooks
   ```

3. Install the role commands for every project, then check the user scope:

   ```bash
   python "$HOME/agentic/scripts/harness/sync_agents.py" --scope user
   python "$HOME/agentic/scripts/harness/sync_agents.py" --scope user --check
   ```

4. **agentic's hooks in the user scope are a separate step, and only the owner approves it.** The first command is a dry run that lists the hook entries agentic would own and the attribution change. Show it to the owner, and run the second only after a yes. The session runs both.

   ```bash
   python "$HOME/agentic/scripts/harness/sync_agents.py" --scope user --install-hooks
   python "$HOME/agentic/scripts/harness/sync_agents.py" --scope user --install-hooks --confirm
   ```

   `--scope user --remove-hooks` takes exactly those entries out again, and restores the attribution value they replaced.

5. Start a new session. The role commands and the model map apply to new sessions only.

## Set the Model for Each Tier

Each tool's section of `.agents/targets.toml` maps the three tiers to a model ID, under `[targets.<tool>.models]`, with the keys `deep`, `build`, and `fast`. No agent names a model, so this map is the only place a model is chosen.

1. **Show the current map**: each tool's three values, read from `.agents/targets.toml`.
2. **Ask for a spend level**, and name the current one where the map shows it:
   - **Full**: the strongest model the tool offers for `deep` and `build`, and a fast one for `fast`.
   - **Lower**: the strongest model for `deep` only, a cheaper one for `build`, and the cheapest for `fast`.
   - **Lowest**: a cheaper model for `deep` as well.
3. **Fill the map from the models the tool lists as available** to this owner. Never write a model ID nobody confirmed. Where the tool cannot list them, ask the owner to paste the IDs they have. A tier with no confirmed ID keeps its current value, and the run report says so.
4. **Confirm**: show every tool and tier with its new model, and ask the owner to accept or to change single tiers.
5. **Write it**: the session edits only the `[targets.<tool>.models]` tables of `.agents/targets.toml`, then runs the sync and its check in both scopes, as in "Install" steps 2 and 3. It never runs the hook install of step 4.
6. **Close**: commit the map locally, per `run.md`. The new map applies to new sessions.

## Run a First Task

Pick something real and small, with a check that passes or fails:

```text
/agentic-orchestrate add a --json flag to the export command. the text output stays byte-identical. verify both.
```

## Keep the Cost Down

- Lower the token budget in the request, such as "budget 200k".
- Give the `build` and `fast` tiers cheaper models, per "Set the Model for Each Tier".
- Save the full loop for work that needs it: a one-file fix is a build and a verify.

## Related

- [[../SKILL.md]]
- [[help.md]]
- [[harness/README.md]]
- [[README.md]]
- [[scripts/harness/sync_agents.py]]
- [[.agents/targets.toml]]
- [[scripts/harness/hook.py]]
