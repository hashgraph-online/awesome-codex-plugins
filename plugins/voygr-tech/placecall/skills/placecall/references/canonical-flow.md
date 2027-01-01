# PlaceCall: Canonical flow

Part of the PlaceCall skill ([`SKILL.md`](../SKILL.md)). Read it for the order of steps from finding a place to reporting the result.

On the MCP path ([Which path](../SKILL.md#which-path-mcp-tools-or-curl)): no number?
`suggest_places`, pick a card and take its `phone_e164` and `call_brief` (there
is no `suggestion_id` on this path). Write the brief, confirm it with the user,
then `place_call` and take its `call_id`. Follow with `get_call_result` and
`answer_question` as described there. Then report `result`, `ended_by`,
`line_kind`, `result_reason`, `summary`, `items` and the `transcript`.

On the `curl` path:

0. No number? `POST /v1/places/suggest` with the user's need, show the cards and
   pick one: its `phone_e164` + `call_brief` + `suggestion_id` are steps 1-2's
   inputs.
1. Write a clear `brief` with every detail (or start from the card's
   `call_brief`), then confirm the number and the brief with the user: both go
   to VOYGR's service at api.voygr.tech.
2. `POST /calls`, then capture the top-level `call_id`; stop if it is empty.
3. Run the poll loop; answer any `ask_user` promptly, then re-poll.
4. On outcome, poll `GET /calls/{id}` until `result` is non-null (any
   non-null value is final for this call), then read the four verdict
   fields + `items` + `outcome_summary` + `transcript_full`. Report from the
   transcript as well as the verdict fields. For the complete transcript, keep
   polling until `transcript_status` is `final` or `transcript_withheld` is set.
