# PlaceCall: The MCP tools

Part of the PlaceCall skill ([`SKILL.md`](../SKILL.md)). Read it for the MCP path: what the tools cannot do, how to retry a failed `place_call` without a second call, and how to follow a call.

What the MCP tools cannot do. These need the key path:

- Recording and the opening notice. `place_call` takes `target_phone`,
  `brief` and `language`, and three optional arguments: `escalation` (how the
  agent may reach the account holder mid-call, the same object as on
  `POST /calls`), `on_behalf_of` (the client's name; the notice says
  "calling on behalf of <name>" instead of "calling on behalf of a client")
  and `items` (the things the call must find out or get done; see
  [Items](items.md)). Every call it places is recorded where the country
  allows it, and opens with the default notice, naming the client when
  `on_behalf_of` is set. If the user asks for no recording, a different notice
  or no notice (`record_call`, `disclosure`), do not use `place_call`, and do not try to
  get it through the brief. Tell the user this needs an API key and use
  `POST /calls` once they have one; with no key yet,
  [sign them up by email code](sign-up.md).
- Recovering from a failed `place_call`. A `place_call` that times out, loses
  its connection, or returns `internal_error` or `upstream_unavailable` may
  have placed the call anyway. Repeat it once, unchanged, within two minutes
  of the first attempt; do not reword the brief or change the number or
  language. An identical repeat inside that window is not dialed again: it
  comes back as `duplicate_call`, with the first call's `call_id` when the
  server has it. Follow that call. A `duplicate_call` with no `call_id` means
  the id cannot be read yet: wait a few seconds and repeat once more,
  unchanged. If that also returns no `call_id`, stop and tell the user the
  call may have gone through and that you cannot check it from here. Never
  repeat it after two minutes, even if the server's message suggests it, and
  never place it with `POST /calls` instead: either one can be a second real
  call. (The REST recovery steps do not apply: `GET /calls` lists only the
  key's account, which may not be the account the MCP call went to.)

Checking a call first: `check_call` takes the arguments of `place_call`, dials
nothing and is free. It refuses what `place_call` would refuse in the request
itself, and returns `questions`: choices the business is likely to ask about
that the brief leaves open. Put the user's answers in the brief.

Stopping a call: when the user asks to stop it, pass its `call_id` to
`cancel_call`. A cancel is free until 30 seconds after the business answers;
later it costs what a call that obtained something costs. `cancelled: false`
means the call had already ended. It cannot be undone.

Following a call with the MCP tools:

- Call `get_call_result` about every 5 s while `in_progress` is true. A
  running call waits for the answer to a question only while
  `get_call_result` has read the call in the last 20 seconds; otherwise the
  agent goes on without waiting for one, or phones the user with the question
  if `escalation` allows it. A question that closed unanswered is listed in
  `unanswered_questions` once the call ends. A question it did ask waits about
  60 s for the answer.
- A question the call is waiting on appears in `pending_questions`, with its
  `request_id` and `expires_at`. Ask the user straight away and pass their own
  words to `answer_question` with that `request_id`. Never make up the answer.
  `delivered: false` means the question was no longer waiting (expired, call
  ended, or already answered by an earlier attempt). Do not ask the user
  again; tell them the answer may not have reached the call.
  `pending_questions_unavailable: true` means the list could not be read, not
  that nothing is waiting: check again.
- While the call runs, `get_call_result` also carries `live`: where the call
  is, a one-line `headline` and the last lines said. `live.view_url` is a
  view-only page of the call that anyone holding the link can open without
  signing in: offer it to the user if they want to follow the call, and share
  it with nobody else. The server also lists a tool named `get_live_view`;
  only the call card some clients show under `place_call` uses it.
- Once the call has ended, `unanswered_questions` lists the questions that
  closed without the user's answer, with how each closed: tell the user what
  the call wanted to ask.
- When the call finishes, report `result`, `ended_by`, `line_kind`,
  `result_reason` and `summary`, say what each record in `items` came to,
  and read the transcript. `items` is `null` until the call is graded; with
  `items_unavailable: true` beside it, the records could not be read this
  time, so ask again. A long transcript is
  shortened (`transcript_truncated`). `transcript_status` reads `live` while
  the post-call check of the recording can still change a turn. It reads
  `final` once that check has run or is no longer expected, usually a minute
  or two after the call ends.
- If a tool says the server needs authentication, tell the user to sign in
  (Claude Code: `/mcp`, pick `placecall`; Codex: `codex mcp login placecall`).
  If they can't finish it, get a key by [email code](sign-up.md).
  The Gemini CLI extension sends the stored API key instead of signing in, so
  an authentication error there means that key is missing or wrong
  (`gemini extensions config placecall`).
