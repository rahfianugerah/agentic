---
name: agentic-system-analyst
description: Runs only the system-analyst agent on the task typed after the command, and reports its result without launching the next agent. Turns a request into requirements, edge cases, data flows, and acceptance criteria, analyses the solution for a security finding, and writes the Needs Decision report. Launch it at intake, on every security finding, and after a third failed fix round or when two agents disagree.
---

# /agentic-system-analyst

Run the `system-analyst` agent, and only that agent, on the task the owner typed after the command. With no task given, ask for it in one line.

1. Take the task as written; it may be in Bahasa Indonesia or in English. Make the request slug English, and answer in English.
2. Write the brief: one JSON object with `task`, `goal`, `acceptance`, `paths_allowed`, `paths_forbidden`, `verify`, and `reports`, per `harness/README.md` in `~/agentic`. Pass the paths of earlier reports, never their text.
3. Where `system-analyst` is a verifier or a reviewer, the brief holds the requirements and the `git diff`, and nothing the author wrote about the change.
4. Launch the `system-analyst` agent with the brief and nothing else: never the conversation.
5. When it returns, read its closing JSON and tell the owner the status, the summary, the report path, and the agent it named as next.
6. Do not launch that next agent. This command runs one agent; `/agentic-orchestrate` runs the whole loop.
