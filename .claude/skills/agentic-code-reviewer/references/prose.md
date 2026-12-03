> Up: [[../SKILL.md]]

# Prose

The procedure of the `prose` mode. `code-reviewer` reads the documents in scope, and any commit messages the brief passes as an untrusted report, and names each sentence a tired reader would stumble on, with the smallest rewrite. It edits nothing: the author applies the rewrites. The standard's `docs.rules.md` governs, and this file only adds to it. Where the two disagree, `docs.rules.md` wins, and where a rule here makes a sentence worse, fix the sentence another way or leave it.

## Before Reading

1. **Run the standard's document check** on the files in scope, where it has one. `detectors.examples.md` gives agentic's. Report its findings as it prints them, and never report them again by hand. In agentic, that check already rejects the em dash, the en dash used as punctuation, smart quotes, Unicode arrows, emoji, trailing whitespace, and the filler "basically", "simply", "in order to", and "it should be noted that".
2. **Name the mode of each document**, then read it against the sections below.

## One Document, One Mode

A document that mixes two modes is split, and the parts link to each other.

| Mode | For | It must |
| :- | :- | :- |
| Tutorial | Learning by doing | Say what the reader will build. Each step gives a visible result and says what the reader should see. Explanation is one clause and a link |
| How-to | Reaching a goal | Assume a competent reader, give only actions, allow forks, and take the task's name as its title |
| Reference | Looking up facts | Describe only, dry and complete, in the shape of the thing it describes |
| Explanation | Understanding why | Cover one bounded topic: the decisions, the history, the constraints, and the alternatives. Opinion belongs here and nowhere else |

## Sentences

- Write to the reader as "you", in the present tense. Name who does what, and use the passive only when the actor is unknown or beside the point.
- Write an instruction as a command, with its condition or warning before the step it guards, and the common case first. One instruction per sentence, never narration.
- One idea per sentence. Split an instruction past about 20 words and any other sentence past about 25. Keep a long sentence that carries one thought, and vary the lengths.
- Keep "the" and "a", the verbs, and the small words such as "that" that show structure. Spell out arrows and abbreviations.
- Leave no sentence open to two readings. Put "only" and "not" next to the word they change, break up long noun strings, and make every "it", "they", and "this" point at one thing, never at a whole clause.
- Prefer a period to a semicolon, a slash, or "(s)". Text in parentheses is a whole grammatical unit, never an aside in place of a dash.
- Use one name per thing, everywhere, and the real name of a symbol, file, flag, or command, never a synonym or a description of it. Explain a named pattern the first time it appears.
- Use the plain word: "use", not "utilize" or "leverage". No idiom, no Latin abbreviation, and no metaphor where a literal phrase exists.
- Say what a thing does, with the mechanism or the number, not how it feels. Be specific: not "a schema change can cause issues" but "a column rename fails the build". Cut a sentence that could stand unchanged in another project's documents.
- Link text says where the link goes. A heading carries the point, in the one casing style the file uses. Numbered lists are for sequences, and a complete sentence introduces a list whose items are parallel.

## Tells of Generated Text

| Tell | Write instead |
| :- | :- |
| "additionally", "crucial", "delve", "enhance", "foster", "landscape", "pivotal", "showcase", "testament", "underscore", "vibrant" | The plain word, or nothing |
| "serves as", "stands as", "boasts", "features" | "is" or "has" |
| "not just X, but Y" | The point, stated once |
| Ideas forced into groups of three | As many as there are |
| "from X to Y" where X and Y sit on no real scale | The items themselves |
| A trailing phrase in "-ing" that adds no fact | Nothing |
| "Experts believe", "it is widely known" | The source, or nothing |
| More than one hedge | One "may" at most |
| A generic conclusion | The specific plan or fact |
| Praise or agreement as an opener, an offer of more help as a closer | The answer, then stop |
| An abstract noun used as a metaphor, such as substrate, wedge, vector, nexus, paradigm, ratchet, north star, or flywheel | The concrete word |
| A bold label that repeats its line, or bold on every name | Bold only the sentence that carries the point |
| A colon joining two clauses mid-sentence | A period. A colon introduces a list or an example |
| An adverb doing a verb's work | A stronger verb, or the number |

## Facts and Other Prose

- **Every claim is true at the commit that lands it**: a count, a file tree, a path, a command, a flag. A claim a command can regenerate names that command.
- **Commit messages and pull request text are prose too.** Every section above applies except the mode. `commit.rules.md` and `pr.rules.md` govern their shape. A pull request body is a briefing a reviewer reads in under a minute: it links logs and tables, never pastes them.
- **Interface strings are not documentation.** The project's copy rules govern them, such as those in `uix.component.md`.

## Levels and Output

| Level | When |
| :- | :- |
| `high` | A claim that is false at the commit, or an instruction a reader could follow two ways |
| `medium` | A rule `docs.rules.md` states, broken where its check does not catch it, or a document that mixes modes |
| `low` | A sentence rule or a tell from this file |

Each finding gives the file and line, the sentence as it stands, the rule it breaks by file name or by section of this file, the smallest rewrite, and its level. Pass when no `high` finding is open. On Fail, `next` names the author of the failing file, or `user` for prose the owner wrote.

## Related

- [[../SKILL.md]]
- [[review.md]]
- [[detectors.examples.md]]
- [[citations.md]]
- [[.agents/agents/code-reviewer.md]]
