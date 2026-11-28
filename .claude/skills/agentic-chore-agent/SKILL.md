---
name: agentic-chore-agent
description: Runs only the chore-agent agent on the task typed after the command, and reports its result without launching the next agent. Does mechanical work that needs no decision, namely formatting, lint autofixes, renames, regenerating files, and syncing documents at a close, such as the Done log in docs/PLAN.md or a README. Launch it for any task a command or a find-and-replace can finish.
---

# /agentic-chore-agent

Run the `chore-agent` agent, and only that agent, on the task the owner typed after the command. With no task given, ask for it in one line.

1. Take the task as written; it may be in Bahasa Indonesia or in English. Make the request slug English, and answer in English.
2. Write the brief: one JSON object with `task`, `goal`, `acceptance`, `paths_allowed`, `paths_forbidden`, `verify`, and `reports`, per `harness/README.md` in `~/agentic`. Pass the paths of earlier reports, never their text.
3. Where `chore-agent` is a verifier or a reviewer, the brief holds the requirements and the `git diff`, and nothing the author wrote about the change.
4. Launch the `chore-agent` agent with the brief and nothing else: never the conversation.
5. When it returns, read its closing JSON and tell the owner the status, the summary, the report path, and the agent it named as next.
6. Do not launch that next agent. This command runs one agent; `/agentic-orchestrate` runs the whole loop.
