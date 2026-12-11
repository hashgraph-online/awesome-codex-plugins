# Elicitation

Settle open choices in one short round before writing the record that owns
them: a split spec in Project, the plan contract in Plan, or a lighter route's
single record. Existing instructions, preferences and authorization stand; ask
nothing routine. Stop once every requirement has an owner and measurable acceptance.

## Triage

Classify each choice the brief, code and evidence leave open:

- `reversible`: a later change stays cheap and local, such as internal naming,
  structure, test layout or a default the user can flip. Decide and log it.
- `costly`: undoing it means rework across callers, data, users or later plans,
  such as a public interface, storage format, dependency, scope, acceptance,
  ownership or split boundary. Ask.
- `irreversible`: it cannot be undone, such as deleting data, publishing,
  sending or spending. Ask.

When unsure, treat the choice as costly. Never invent answers.

## Ask

- Ask at most five questions per round, costliest first, with the host's
  structured question tool when available, otherwise in one message.
- Give each question a recommended answer and a one-line consequence:

  ```text
  1. Where do sessions live? Recommended: Postgres, the existing store. Consequence: Redis adds a service to deploy and monitor.
  ```

- In Plan, lean route included, ask by [examples](examples.md) when a
  requirement has 2–3 plausible meanings; the round counts as one question.
  Only Plan postflight checks a round: Project notes those meanings in the split
  spec for Plan to settle, and other routes ask a plain question.
- Offer 2–3 approaches, one recommended with its tradeoff, only when the
  architecture is genuinely open: several designs fit and evidence picks none.
- Name the defaults you took, with the questions or in the hand-off, so the
  user can override them.
- Ask again only when an answer opens a new costly choice. An unanswered costly
  choice stays an open question, outside the log; stop before admission.

## Log

Log each triaged choice once, under `## Decisions` in the owning record; write
no separate interview file.

| ID | REQ | Decision | Reversibility | Decided by | Rationale |
|---|---|---|---|---|---|
| DEC-001 | REQ-002 | Keep sessions in Postgres | costly | user | Q1 answer: "Postgres; no new service." |
| DEC-002 | REQ-001 | Name the flag `--dry-run` | reversible | default | Matches the existing flags. |

- `ID` is a `DEC-*` unique across the project or plan. Plan cites a split
  spec's IDs rather than copying its rows, and numbers new decisions after them.
- `REQ` names at least one requirement the decision serves. A split spec names
  only its own; a route without requirement IDs writes `-`.
- `Reversibility` is `reversible`, `costly` or `irreversible`.
- `Decided by` is `user` for an answer, including an explicit delegation quoted
  in `Rationale`; otherwise `default`.

Postflight and plan admission check every table whose header names
`Reversibility` and `Decided by`. They reject a `costly` or `irreversible`
choice decided by `default`, a missing or unknown `REQ-*`, an ID reused for
another decision, an empty cell and any other value. Free-form `DEC-*` notes,
`decisions.md` ledgers and state-first plans stay unchecked.
