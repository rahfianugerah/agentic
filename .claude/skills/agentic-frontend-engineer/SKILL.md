---
name: agentic-frontend-engineer
description: Runs only the frontend-engineer agent on the task typed after the command, and reports its result without launching the next agent. Builds exactly one frontend task on React, Vite, HeroUI, and TanStack Query against the API contract, or fixes the listed items of a Fail report, and only builds, with no tests and no browser checks. Launch one per independent frontend task, up to three in parallel.
---

# /agentic-frontend-engineer

Run the `frontend-engineer` agent, and only that agent, on the task the owner typed after the command. With no task given, ask for it in one line.

1. Take the task as written; it may be in Bahasa Indonesia or in English. Make the request slug English, and answer in English.
2. Write the brief: one JSON object with `task`, `goal`, `acceptance`, `paths_allowed`, `paths_forbidden`, `verify`, and `reports`, per `harness/README.md` in `~/agentic`. Pass the paths of earlier reports, never their text.
3. Where `frontend-engineer` is a verifier or a reviewer, the brief holds the requirements and the `git diff`, and nothing the author wrote about the change.
4. Launch the `frontend-engineer` agent with the brief and nothing else: never the conversation.
5. When it returns, read its closing JSON and tell the owner the status, the summary, the report path, and the agent it named as next.
6. Do not launch that next agent. This command runs one agent; `/agentic-orchestrate` runs the whole loop.
