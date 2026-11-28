---
name: agentic-devops-engineer
description: Runs only the devops-engineer agent on the task typed after the command, and reports its result without launching the next agent. Launch for one infrastructure task, such as a Dockerfile, a cloudbuild.yaml, a Cloud Run service or job, a deploy runbook, a scheduled automation, or a trigger that starts work unattended.
---

# /agentic-devops-engineer

Run the `devops-engineer` agent, and only that agent, on the task the owner typed after the command. With no task given, ask for it in one line.

1. Take the task as written; it may be in Bahasa Indonesia or in English. Make the request slug English, and answer in English.
2. Write the brief: one JSON object with `task`, `goal`, `acceptance`, `paths_allowed`, `paths_forbidden`, `verify`, and `reports`, per `harness/README.md` in `~/agentic`. Pass the paths of earlier reports, never their text.
3. Where `devops-engineer` is a verifier or a reviewer, the brief holds the requirements and the `git diff`, and nothing the author wrote about the change.
4. Launch the `devops-engineer` agent with the brief and nothing else: never the conversation.
5. When it returns, read its closing JSON and tell the owner the status, the summary, the report path, and the agent it named as next.
6. Do not launch that next agent. This command runs one agent; `/agentic-orchestrate` runs the whole loop.
