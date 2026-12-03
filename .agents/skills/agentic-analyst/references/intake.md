> Up: [[../SKILL.md]]

# Intake

How the analyst role turns a request into requirements, hands them on for a plan, and how it reworks a request first when the owner asks. Each section names who follows it. An agent whose brief names this file as `procedure` follows only the section its `goal` names, and keeps every rule of its own agent file.

## The Intake Flow

**Followed by the session.** The analyst turns the request into requirements, and the project manager orders them into a plan.

1. **Check the record first.** Search `docs/PRD.md`, `docs/SRS.md`, and `docs/PLAN.md` for the request. A requirement already written skips the analyst, and a plan that already covers it skips `/agentic-project-manager plan`. Record each skip with `run_log.py decide`.
2. **Launch `analyst`.** Its `goal` is the request restated in English, in the session's own words. Its `acceptance` says what the report must hold: the restated problem, the assumptions, the impact, numbered and checkable requirements, the edge cases, and options with a recommendation where more than one approach fits. `paths_allowed` is `docs/`.
3. **Launch `analyst` again for each unknown** that blocks a requirement, per `references/research.md`: how a library or an API behaves, what prior art exists, or where the codebase already does it. Launch it in the same message as the first when the unknown is plain from the request, or after, when the first report names an unknown. Its `goal` is one question that a finding can settle, and its `paths_allowed` is empty.
4. **Hand the plan to the project manager.** `/agentic-project-manager plan` runs with the saved path of every intake report in `reports`. It writes the tasks into `docs/PLAN.md`, each with its files, risks, dependencies, agent, and verify command.
5. **Stop at the gate** when the plan holds a new feature or a change of scope, which the project manager signals with `next` set to `user`. The run report lists each item, and each `To be confirmed` fact, under Waiting on You. Nothing is built until the owner approves.
6. **Hand on.** Run alone, the role names the next step in its reply, such as `/agentic-project-manager plan`, `design` in this role for a boundary change, or `/agentic-orchestrate` for the whole loop, and stops. Launched by another role, it replies to that role.

## Restate

**Followed by the session, which launches no agent.** The restatement comes from the conversation, and no agent sees the conversation.

Use it when the owner asks, or when a request could mean two different things.

1. Name the goal: the outcome the owner wants, in one or two sentences.
2. Name the problem behind it: what is missing or wrong today that makes the goal worth reaching.
3. Name what the request leaves open, as questions with two or three possible answers each.
4. Stop. The owner confirms or corrects the restatement before intake starts.

## Sharpen

**Followed by `analyst`.** The brief's `goal` holds the request in the session's words. The aim is a deeper task, not a bigger one.

1. Say what a senior practitioner of the field would do here that the request does not ask for.
2. Name the rawest material they would start from, in place of a summary someone already made: the code, the data, the logs, or the users' own words.
3. Name the methods and the checks they would use.
4. Name what would show the result is right, other than the author or the reviewer: a test, a measurement, a user, or a signal from production.
5. Rewrite the request to ask for exactly that. Where an experiment can settle a choice, the rewrite asks for a prototype and a recommendation from what it showed. Where only the owner's preference can settle it, the rewrite leaves the choice open and lists it for the owner.

The report holds the four answers and the rewritten request, with `next` set to `user`. The rewrite adds nothing to scope by itself: the owner decides whether intake runs on it.

## Reframe

**Followed by `analyst`.** Gives the owner the expert words for what they are building, so they can ask for it precisely.

1. Start from the project's own files and code and the request in the brief, never from a summary.
2. When the request could name more than one problem, list two or three. For each, give the term that names it and the sign that tells it apart from the others. Pick the likeliest, and say why.
3. Give 8 to 12 terms, ranked by how much each would change what gets built. For each term, give its meaning in one plain sentence, the part of the request it names, one real project, paper, or system that uses it that way, with a link, and what it lets the owner ask an agent for.
4. Name two or three neighbouring fields that solved the same shape of problem under other names. For each, say what carries over, where the analogy breaks, and which terms it brings back.
5. Name what the request leaves out but should care about.
6. Rewrite the request with the new terms.

Open every link and confirm it uses the term that way. Drop any citation that cannot be confirmed. Search the web with general terms only, never with the project's code, its name, or a personal detail.

## Related

- [[../SKILL.md]]
- [[research.md]]
- [[citations.md]]
- [[.agents/agents/analyst.md]]
