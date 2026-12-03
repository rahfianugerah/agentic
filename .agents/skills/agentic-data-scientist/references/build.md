> Up: [[../SKILL.md]]

# Build

How `data-scientist` explores a dataset, builds one pipeline or model, evaluates it, and answers a Fail report. An agent whose brief names this file as `procedure` follows the section its `goal` names, step by step, and keeps every rule of its own agent file. The rules are the project's `ai.rules.md`, `ml.rules.md`, `dl.rules.md`, and `data.rules.md`, and the commands are those of `stacks.rules.md`. Where the standard lists one of them under `missing`, follow the project's own code, and say so in the report.

## Explore

**Followed by `data-scientist` in the `explore` mode.** The agent never opens the data.

1. **Read what describes it**: the migration or the model, the data dictionary, the `README.md`, and the requirement the data serves. Name where the data came from, its licence and consent, and the personal data it may hold, per `ai.rules.md`.
2. **Write one exploration script** over the schema's columns, in a module, never a notebook cell: shape, types, missing counts per column, the number of distinct values, and a histogram or a quantile summary per numeric column. Leave out every free-text column and every protected column, per `data.rules.md`, and say which were left out.
3. **Run it on generated data** that the repository's generator builds from the schema, so the script is shown to work. Never claim a property of the real data from that run.
4. **Hand the owner the command** that runs the script on the real data, with what to send back: the printed summary, which holds counts, shapes, and quantiles and no row. The owner reads it, and may share it, per "What the User Chooses to Share" in `data.rules.md`.
5. **Report** what the schema implies for a model: the target and its balance if the owner shares it, the likely leaks, the split the data needs, such as grouped or chronological, and each question only the owner can answer. Record a finding as a count or a shape, never as a value.

## The Build

**Followed by `data-scientist` in the `build` mode.**

1. **Read the task whole**: the brief, the design report it lists, and the requirement codes. Every acceptance code must be checkable from what you will build. An ambiguous one is a question for the owner, returned as `Blocked` with `next` set to `user`.
2. **Find the pattern already there**: the project's modules, its environment file, its seed helper, and its run record. Follow their shape.
3. **Set up the run**: the environment file, with the Python version pinned and conda-forge as the only channel, the seed in the configuration, and one place that records the seed, the data version, the row count, the environment, and the commit with the result.
4. **Pipeline.** `data/raw/` stays read-only and every transform writes to `data/processed/`. Split first, from a recorded seed or a split written to disk, then fit each transform on train only. A classical model puts every step inside one `Pipeline`, and a split by group or by time follows the data, per `ml.rules.md`.
5. **Model.** A baseline first, the majority class or the mean, then the simplest model that could beat it, boosting before a network on a table. A network overfits one batch before it trains on the dataset, per `dl.rules.md`. Change one variable at a time and log each run with a tracking tool, with its parameters, metrics, seed, data version, and commit.
6. **Persist** the whole pipeline with its metadata, or a `state_dict` with its optimizer state, epoch, and seed. Check that the saved file loads in the same environment to the same output.
7. **Write the smallest change that meets every acceptance code**, in the files `paths_allowed` names, in the order of `smallest-change.md` in this folder. Finish with the format command and the run of your code on the generated fixture, and nothing else: the tests are `qa-engineer`'s.
8. **Report** for the agents after you: each acceptance code with the file and line that meet it, the baseline and the metric as a range, the seed, the data version, the commit, the environment file, the command the owner runs on the real data, and what to send back.

## Evaluate

**Followed by `data-scientist` in the `evaluate` mode**, on a model that already exists.

1. **Fix the metric first**, from the problem and before any run, with the owner's word where the problem leaves it open. Accuracy on an imbalanced set is not a metric.
2. **Compare with the baseline** from the same split and the same seeds. A model that does not beat it has learned nothing, and the report says so.
3. **Report a range**: cross-validation on train, or several seeds, and the held-out set scored once at the end. Tuning on the held-out set is a failed evaluation, and so is a number without a baseline, a seed, and a data version.
4. **Look at the errors**: the confusion matrix and a sample of wrong predictions from generated data or from the output the owner shares. For a model that decides about a person, add the explanation `ml.rules.md` asks for, and treat a top feature that should not matter as a leak.
5. **Write `MODEL.md`**, per `model.template.md`, with what the model is bad at, which is the section that stops its misuse.
6. **Hand the owner the command** that produces the numbers on the real data, and ask for the printed result. Name each figure that `/agentic-code-reviewer measure` must vet before it is reported or acted on.

## Fix Round

**Followed by `data-scientist` in the `fix` mode.** The failing report's path is in `reports`.

1. **Read each listed item**: its file, its line, and what the reviewer saw.
2. **Find each item's cause**: the first wrong value, split, or step, not the place it showed. A wrong metric is a bug: fix it where the number is made, never at the assertion or the threshold.
3. **Fix only the listed items.** An item you disagree with is a question for the owner, returned as `Blocked` with `next` set to `user`. Another problem you notice goes into the report, unfixed.
4. **Run the generated fixture and the format command again**, and nothing else.
5. **Report** each item with its cause, its fix, and the file and line, and set `next` to the reviewer whose Fail it answers.

## Related

- [[../SKILL.md]]
- [[citations.md]]
- [[.agents/shared/smallest-change.md]]
- [[.agents/agents/data-scientist.md]]
