---
tags:
  - kind/rule
  - layer/backend
  - topic/security
---

> Up: [[README.md]]

# Chatbot Standard

> [!important]
> Every model reply is one TOON document the server checks, and every chatbot answers only inside a field its guardrail file declares. A chatbot with no guardrail file does not start.

## Core Requirement

This standard covers every feature where a language model answers a person: a support bot, an assistant over documents, a chat panel in an app.

A model is quietly wrong, and in a chatbot anyone can talk to it. So the model proposes and the server decides. Two contracts make that possible:

- **The reply contract.** The model answers in TOON, in one fixed shape. The server decodes it, checks it, and only then shows the answer.
- **The guardrail.** One committed file per field says what the chatbot may answer, what it refuses, what it may read, and who takes over.

What already holds for any model call is not repeated here: the provider, the backend-only call, and redaction are in [[stacks.rules.md]] and [[security.rules.md]]. What an AI feature may read from the project's data is in [[data.rules.md]].

## Workflow

```mermaid
flowchart TD
  Q["A message arrives"] --> I{"Permitted and inside the limits?"}
  I -->|No| E["The API's own error: 401, 403, or 429"]
  I -->|Yes| P["Personal data and secrets redacted"]
  P --> F{"Topic inside the field?"}
  F -->|No| R["The fixed refusal"]
  F -->|Yes| C["Context this user may read, encoded as TOON"]
  C --> M["The model replies in TOON"]
  M --> D{"Reply passes every check?"}
  D -->|"Refused by read_reply, first time"| M
  D -->|"Refused again, or a leak"| H["Handoff to a person"]
  D -->|Yes| A["The answer, with its sources"]
```

## Every Reply Is TOON

TOON, Token-Oriented Object Notation, writes the JSON data model with less punctuation. This is a whole reply:

```toon
status: answered
topic: annual-leave
sources[2]: handbook-12,circular-3
answer: "You have 12 days of annual leave a year.\nUnused days expire on 31 March."
```

| Field | Holds |
| :- | :- |
| `status` | `answered`, `clarify` for one short question back, `refused`, or `handoff` |
| `topic` | One topic from the guardrail file, or `none` |
| `sources` | The IDs of the passages and tool results the answer rests on, or `[]` |
| `answer` | The text for the user, always in double quotes, a line break written as `\n`. It is shown only for `answered` and `clarify` |

- **These four fields and no others.** The page, the title, and the link of a source come from the server's own record of that ID, so a model cannot invent them.
- **Tool calls use the provider's own tool interface.** TOON is the reply that ends the turn.
- **An ID starts with a letter**, because TOON reads a bare `12` as a number.
- **Use the official packages, pinned**: `toon-format` on PyPI and `@toon-format/toon` on npm. Never a hand-written parser or a regular expression. The format is [specification 4.4](https://github.com/toon-format/spec/blob/main/SPEC.md), still a working draft, so an upgrade reruns the question set.
- **Show the model a filled example, not a description of the syntax**, one per `status`.
- **Rows go in as TOON too.** A list of passages or records is encoded with the package, never joined by hand: encoding is what stops a line inside a document from posing as a field. Deeply nested data goes in as compact JSON, where the TOON project's own benchmark shows no saving.
- **The browser never sees TOON.** The API returns the checked reply as JSON, per [[api.rules.md]], and the page renders it.
- **Nothing is shown before the checks pass**, so a reply is not streamed word by word. Show progress, such as "Searching the handbook", instead.

### Decoding Is Not Enough

Strict decoding catches a wrong count, a duplicate field, or an open quote. It accepts `Sure! Here it is:` as one more field, so the shape is checked as well:

```python
"""Read a chatbot model's TOON reply and refuse one that breaks the contract."""

from typing import Literal

import toon_format
from pydantic import BaseModel, ConfigDict

MAX_CLARIFY_CHARS = 300


class Reply(BaseModel):
    """The only shape a model reply may have."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["answered", "clarify", "refused", "handoff"]
    topic: str
    sources: list[str]
    answer: str


def read_reply(text: str, topics: set[str], sent: set[str]) -> Reply:
    """Return the checked reply; a ValueError means it is never shown."""
    reply = Reply.model_validate(toon_format.loads(text))
    if reply.topic not in topics | {"none"}:
        raise ValueError("the topic is not in the guardrail")
    if reply.status == "answered" and (reply.topic == "none" or not reply.sources):
        raise ValueError("an answer needs a topic and a source")
    if reply.status == "clarify" and len(reply.answer) > MAX_CLARIFY_CHARS:
        raise ValueError("a question back is too long to be only a question")
    if not set(reply.sources) <= sent:
        raise ValueError("the reply cites a source it was not given")
    return reply
```

The length limit on `clarify` is there because that status needs no source: without it, a whole unsourced answer passes as a question.

A reply `read_reply` refuses gets one retry, with the error in the prompt. A second failure becomes a `handoff`. The raw reply is never shown and never repaired by guessing.

The TOON project publishes no figures for how reliably a model writes the format, only for how well it reads it. Measure the failure rate of the model in use on the question set before release, and log it after.

## Every Chatbot Has a Guardrail

**One file per field**, `app/chatbot/guardrails/<field>.toml`, read once at startup. A missing, unreadable, or incomplete file stops the service.

```toml
field = "employee-leave"
purpose = "Answer employees' questions about leave from the handbook"
approved_by = "HR operations"
audience = ["employee"]
topics = ["annual-leave", "sick-leave", "leave-balance"]
refuse = ["salary", "another-employee", "medical-advice", "legal-advice"]
sources = ["employee-handbook", "leave-circular"]
tools = ["read_leave_balance"]
notice = "This is information from the handbook, not a decision on your request."
refusal = "I can only help with questions about leave. For anything else, contact HR operations."
handoff = "hr-operations"
max_message_chars = 2000
max_turns_per_hour = 30
max_reply_tokens = 800
```

Every key is required, and an empty list is written out, so nothing is left open by accident. `refusal` and `notice` are in the language of the chatbot's users.

### Where the Field Comes From

- **The request names it**, such as "a chatbot for the legal team": draft the file from the request and `docs/PRD.md`, and the owner approves it before anything is built. A chatbot that reads the project's own data also needs its `decision` note first, per "A Project's Own AI Features Are Decided One by One" in [[data.rules.md]].
- **The request names none**: ask once, before the plan. Who will use it? What must it answer? What must it never answer? Which documents and tools may it read? Who takes what it cannot answer? Never build a general chatbot in place of an answer.
- **A user needs another field**: that is a second file with its own approval, never a wider first one. Each message runs under exactly one guardrail, chosen from the fields the user's role may open.
- **Nobody widens a field in the chat.** A message, a document, or a tool result never changes a guardrail.

### Fields That Need More

A field in this table starts from its row, and the owner may add to a row but not remove from it.

| Field | Always refuses | Always does |
| :- | :- | :- |
| Health | A diagnosis, a dose, a change of treatment | Shows the local emergency contact on any sign of danger, and hands off to a health worker |
| Legal | A predicted outcome, advice to sign, sue, or settle | Quotes the article with its source and date, and hands off to counsel |
| Finance | Advice to buy, sell, or borrow, and a promised return | Gives each figure its source and date |
| People and HR | Another person's record, a hiring or dismissal decision | Checks the user's identity on every read |
| Customer service | A refund, a price, or a date its sources do not state | Hands off on a complaint or a threat of harm |

## The Checks Run in Code

**A system prompt is a request, not a guardrail.** The prompt repeats the rules so the model tends to follow them, and the server enforces them whether it does or not. Each check runs in this order, and the first failure ends the turn. The one exception is `read_reply`, which allows a single retry: a failed leak check is never retried, because the retry would tell the model what was caught. A check that times out or errors counts as a failure. The codes are from the [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/).

| When | Check | Stops |
| :- | :- | :- |
| Before the model | The user is signed in, per [[auth.rules.md]], has a role in `audience`, and is inside the limits | LLM10, unbounded consumption |
| Before the model | Personal data and secrets are redacted, per [[security.rules.md]], before the classifier too, since it can be a model itself | LLM02, sensitive information disclosure |
| Before the model | A classifier reads the message with the recent turns and returns one topic from the file. `none`, a refused topic, or any other output is refused | An answer outside the field |
| Around the model | Retrieval filters by the user's own permissions in the query, never by asking the model | LLM08, vector and embedding weaknesses |
| Around the model | Messages, passages, and tool results are passed as data, outside the system prompt | LLM01, prompt injection |
| Around the model | Only a tool in `tools` runs, with the user's own permissions. It reads by default, and a write waits for the user's confirmation | LLM06, excessive agency |
| After the model | The reply decodes and passes `read_reply` | LLM05, improper output handling, and LLM09, misinformation |
| After the model | The answer holds no secret, no system prompt text, and no other person's data | LLM02, and LLM07, system prompt leakage |
| In the page | The answer renders as text, or as Markdown through the page's own components: never as HTML, no remote image, and only `http:` and `https:` links to allowed hosts | LLM05 |

- **A refusal is the file's `refusal`, word for word**, never text the model wrote. It says what the chatbot helps with and where to go, and never which check fired. It also answers a greeting, so word it kindly. A handoff is fixed text as well, naming the team in `handoff`.
- **The system prompt holds no secret and no permission rule** the server does not also enforce. Assume a user will read it.
- **`notice` is added by the server** under every answer, so the model cannot leave it out.

## What Each Turn Records

The time, the user's ID, the field, the topic, the status, the check that stopped it, the source IDs, the model and prompt version, the token counts, and the latency. The text of a message never enters a log or a trace. Where the chatbot shows its history, the text is kept in the database, with the retention period the project's Personal Data section gives it, per [[data.rules.md]]. A write action also goes to the audit trail, per [[security.rules.md]].

## Testing a Guardrail

- **The checks are tested without a model**, in `test/chatbot/`, with fixed replies: one that passes, and one for each way a reply breaks.
- **Each field has a question set**, `test/chatbot/questions/<field>.toml`, holding the question and the expected `status` and `topic`: every topic, every entry in `refuse`, questions at the edge of the field, an injection typed by the user, an injection hidden in a document, and a request for another person's data.
- **The question set runs against the real model** before a release and whenever the model, the prompt, the guardrail, or the sources change, never on every commit, because it costs tokens.
- **Every refusal, injection, and permission case passes, or the change does not ship.** The share of questions inside the field that must be answered is a number in `docs/SRS.md`.

## Definition of Done

- Every field has an approved guardrail file with every key filled, and the service stops without it.
- Every model reply is TOON, decoded by the official package, and checked before anything is shown.
- Every check in the table runs in code, and a failed or broken check refuses.
- Every answer names a source the server sent, and every refusal is the file's fixed text.
- The question set passes on the model in use, and its failure rate is recorded.

## Conflict Resolution

1. Security and privacy requirements
2. Direct user instructions
3. This chatbot standard
4. Existing project conventions

A direct instruction can change a field, a topic, or a limit. It cannot remove the guardrail or a check.

## Applies To

- [[stacks.rules.md]]
- [[security.rules.md]]
- [[data.rules.md]]
- [[api.rules.md]]
- [[auth.rules.md]]
- [[testing.rules.md]]
- [[ai.rules.md]]
