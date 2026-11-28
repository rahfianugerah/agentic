---
name: agentic-security-reviewer
description: Runs only the security-reviewer agent on the task typed after the command, and reports its result without launching the next agent. Runs the security design check of a planned change, reviews the diff of every built change, audits the full codebase at a release, and keeps the content of a project's SECURITY.md. Launch it after the plan, on every built change alongside the verifier and the slop-reviewer, at a close, and at a release.
---

# /agentic-security-reviewer

Run the `security-reviewer` agent, and only that agent, on the task the owner typed after the command. With no task given, ask for it in one line.

1. Take the task as written; it may be in Bahasa Indonesia or in English. Make the request slug English, and answer in English.
2. Write the brief: one JSON object with `task`, `goal`, `acceptance`, `paths_allowed`, `paths_forbidden`, `verify`, and `reports`, per `harness/README.md` in `~/agentic`. Pass the paths of earlier reports, never their text.
3. Where `security-reviewer` is a verifier or a reviewer, the brief holds the requirements and the `git diff`, and nothing the author wrote about the change.
4. Launch the `security-reviewer` agent with the brief and nothing else: never the conversation.
5. When it returns, read its closing JSON and tell the owner the status, the summary, the report path, and the agent it named as next.
6. Do not launch that next agent. This command runs one agent; `/agentic-orchestrate` runs the whole loop.
