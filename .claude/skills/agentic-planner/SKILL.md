---
name: agentic-planner
description: Runs only the planner agent on the task typed after the command, and reports its result without launching the next agent. Turns a spec into ordered tasks, each with its files, risks, dependencies, and agent, and keeps a project's docs/PRD.md, docs/SRS.md, and docs/PLAN.md. Launch it at intake after the system-analyst, after the security design check, at a release, and for the session-start status.
---

# /agentic-planner

Run the `planner` agent, and only that agent, on the task the owner typed after the command. With no task given, ask for it in one line.

1. Take the task as written; it may be in Bahasa Indonesia or in English. Make the request slug English, and answer in English.
2. Write the brief: one JSON object with `task`, `goal`, `acceptance`, `paths_allowed`, `paths_forbidden`, `verify`, and `reports`, per `harness/README.md` in `~/agentic`. Pass the paths of earlier reports, never their text.
3. Where `planner` is a verifier or a reviewer, the brief holds the requirements and the `git diff`, and nothing the author wrote about the change.
4. Launch the `planner` agent with the brief and nothing else: never the conversation.
5. When it returns, read its closing JSON and tell the owner the status, the summary, the report path, and the agent it named as next.
6. Do not launch that next agent. This command runs one agent; `/agentic-orchestrate` runs the whole loop.
