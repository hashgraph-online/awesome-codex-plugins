# PlaceCall: Voice: `voice`

Part of the PlaceCall skill ([`SKILL.md`](../SKILL.md)). Read it before you send `voice` with a call.

`voice` is optional and best effort: `{"gender": "female"}` or `"male"` (top
level; unknown keys are a `422`). It never fails the call. `female` is
honored only on calls in `en`, `nl`, `tr`, `ja` or `ru` (elsewhere it is
treated as `male`). When the call's language has no voice
of the asked gender, that language's default voice speaks.
`GET /calls/{id}` returns `voice.gender` (asked) and `voice.gender_used`
(the voice that spoke; `null` until audio starts): report `gender_used`.
The MCP `place_call` tool has no voice option.
