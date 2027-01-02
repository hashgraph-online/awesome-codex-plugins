# The first message

It leaves once an invitation is accepted (step « Cold DM »). By default
MimikFlow writes it for each person, from who they are and what the campaign
sells, and keeps improving it on the meetings booked across its campaigns.
Leave it automatic unless the user has a precise reason.

Before changing anything, read two or three that really left
(`get_conversation` on prospects in `first_contact`). Half of the wishes about
it are already done. The app also shows examples written for the user's own
prospects, sending nothing: Cold DM > « Style du message » / "Message style".

## Contents

1. What the automatic message already does
2. The wish, and what to do
3. The user's own example
4. Instructions for the AI
5. Something free
6. Tu or vous
7. What not to do

## 1. What the automatic message already does

- It opens on something real: what the person did towards the user or
  published, when there is something, their work otherwise.
- It fits the person: very short and direct with an independent, one sentence
  on who the user is with a business owner, one precise question about their
  work with a manager or an employee.
- One idea, one question, no meeting request, no link.
- It never invents a shared past, a meeting or a result.

## 2. The wish, and what to do

| The user says | Do |
| --- | --- |
| "more personal" | read real ones first; then a precise fact to use (section 4), or an agent that looks at each prospect's site (`agents.md`) |
| "less salesy", "more like me" | `start_voice_import` (`field-map.md` section 4), never a list of bans |
| "shorter", "longer" | `cold_dm_length`: `court` (right for most), `moyen`, `long` (senior executives, formal sectors) |
| "no emoji" | `cold_dm_emoji` `aucun` |
| "propose the call at once" | `cold_dm_cta_mode` `soft_meeting`. Say first that asking for a call in the first message gets fewer answers |
| "I have a message that works" | section 3 |
| "offer my guide" / "stop offering an audit" | section 5 |
| "tu" / "vous" | section 6 |
| "which of my two ideas is better?" | the A/B test, in the app: Cold DM > « Test A/B » / "A/B test" (Pro Plus and Agence). It needs about 30 sends on each side before it says anything |

## 3. The user's own example

`cold_dm_custom_template` (« Ton message-exemple » / "Your example message")
holds a message the user wrote. The AI imitates its tone and shape and fits it
to each person. It wins over every other instruction of the first message, and
that campaign's first message no longer improves by itself.

Worth it when they have a message that already gets answers by hand, or a
shape they want everywhere. Not "to try something": an example written by the
assistant usually does worse than the automatic message.

A good one: 40 to 70 words, one idea, one question, `{first_name}` for the
name, no other bracket, in the user's own words. Tu or vous still comes from
`formality`. Writing it clears an older ready-made style (`cleared` in the
answer). Emptying it (`""`) goes back to automatic.

## 4. Instructions for the AI

`custom_cold_dm_instructions` (« Consignes pour l'IA » / "Instructions for the
AI", in the Cold DM step): a few sentences of intent, read by the first message
only. Good uses:

- an angle: "open on the regulation that changes in January for their trade";
- a fact to use when it is true: "we are based in the same region";
- one precise thing to leave out: "do not mention the price".

Not for the tone (`tone`), tu or vous (`formality`), the reminders
(`follow_up_instructions`) or the answers (`custom_setter_instructions`).

## 5. Something free

`cold_dm_free_offer` (« Offrir quelque chose » / "Offer something"): a guide,
an audit, a diagnosis. **Every** first message then closes on it, as a
question, without the link. When the prospect says yes, the AI that answers
sends the link (`cold_dm_free_offer_url`), or a document written for that
prospect (`cold_dm_free_offer_mode` `ai_document`).

On MimikFlow's campaigns, first messages that offer something free book fewer
meetings than those that ask a real question. Keep it for a business that lives
on a resource and wants it said to everyone.

"Stop proposing audits" means emptying this field. An instruction written
elsewhere does not win against it.

## 6. Tu or vous

`formality` decides it for every message. Independents, freelancers, coaches
and young founders answer more to tu; owners of established companies,
managers, executives, regulated trades and formal markets expect vous. When the
target mixes both, take the register of who signs. A conversation keeps the
register the prospect uses, or the one it opened with: changing the setting
never flips a thread already started.

## 7. What not to do

- Brackets the AI could not fill: a message with an empty one never leaves.
- An example, instructions and a free offer that say different things: the
  example wins, the rest is noise.
- Judging on replies alone. A message that gets more replies can book fewer
  meetings, and meetings are the point.
- Three changes at once. One change, then a week or two of sends.
