# PlaceCall: Opening notice: `disclosure`, `record_call`

Part of the PlaceCall skill ([`SKILL.md`](../SKILL.md)). Read it for changing or removing the opening notice, or turning recording off.

Send neither and the call opens with the default notice. In English (also for
`language: "auto"`) that is *"Hi, I'm calling on behalf of a client on a
recorded line."*; every other supported language has the same sentence in its
own words. The default names no company and does not say the caller is an AI.
Asked whether it is a person, a robot or an AI, the agent always says it is an
AI assistant acting for your client. Two optional top-level fields change the
notice.

`disclosure: {...}` builds the sentence from optional elements, in every
supported language; unknown keys are refused:

- `company_name` (≤60, default none): "this is {company_name}". Must be your own
  business or one you are authorized to represent.
- `on_behalf_of` (≤80): "on behalf of {on_behalf_of}". Unset, it is your
  `parsed_slots.caller_display_name`, else, with no `company_name` or with
  `PlaceCall`, `parsed_slots.name` or "a client"; with your own `company_name`,
  no one. Must equal `caller_display_name` when both are sent.
- `purpose` (≤100): one clause, no `. ! ? ;`, spoken as sent, so write it in the
  call's language.
- `mention_ai` (default `false`): `true` adds "I'm an AI assistant", or
  "{company_name}'s AI assistant" when a company is named.
- `mention_recording`: defaults to the value of `record_call`.

`{"company_name": "Acme Dental", "purpose": "to confirm an appointment",
"mention_ai": true}` speaks *"Hi, this is Acme Dental's AI assistant, calling on
a recorded line to confirm an appointment."*

`disclosure: false` removes the opening notice: the agent opens with a short
greeting and your request, and says who is calling only when asked.

`record_call: false` means no audio and no recording clause. `recording_status`
reads `not_recorded` and the recording download answers
`404 {"status": "not_recorded"}`. `transcript_full` is still kept, and
`transcript_status` reads `final` as soon as the transcript exists.

Refused with `422` before anything is dialed or charged:

- `recording_contradiction`: `mention_recording: true` with
  `record_call: false`.
- `disclosure_too_long`: a sentence over 180 characters.
- `disclosure_invalid_text`: a text with brackets, a phone number, a web or
  email address, an emoji, or a claim about the recording or that the caller
  is a person.
- `principal_conflict`: `on_behalf_of` and `caller_display_name` naming two
  people.
- The validation `422`: `disclosure: true`, an unknown key, an element over
  its cap or a non-boolean flag.

`GET /calls/{id}` reports `disclosure_mode` (`standard` | `custom` |
`disabled`), `record_call` and `disclosure_text` (the sentence spoken). You
are responsible for the notice your calls give meeting the law that applies to
them.
