# The first message

The first message leaves once an invitation is accepted. By default it is
written automatically from two things: who the person is (independent,
business owner, manager, employee) and what the campaign sells (a service, a
coaching, a software). That method was chosen on the meetings it books, and
it improves itself over time on the whole fleet. Leave it automatic unless
the user has a reason.

## Contents

1. What the automatic message already does
2. When to write the user's own example
3. First-message instructions
4. The free offer
5. Length, emoji, call to action
6. Tu or vous
7. What not to do

## 1. What the automatic message already does

- Opens on a real fact: the person's post when there is a recent one, their
  visit or like when they came first, their role otherwise. Citing what the
  person did or wrote is what gets the most answers.
- Introduces the sender to a business owner, keeps a peer tone with an
  independent, asks one short question.
- Never names the prospect's company like a label, never invents a shared
  past, a meeting or a result.

So most "make it more personal" wishes are already done. Read a few real
first messages (`get_conversation` on prospects in `first_contact`) before
changing anything.

## 2. When to write the user's own example

`cold_dm_custom_template` (« Ton message-exemple ») holds a message the user
wrote and knows works. The AI imitates it, adapting only the name and one
fact. It wins over every other instruction of the first message.

Write it when the user has a message that already gets answers by hand, or
a precise structure they want everywhere. Not to "try something": an example
written by the assistant is usually worse than the automatic method.

Rules for the example: 40 to 70 words, one idea, one question, `{first_name}`
for the name, no bracket the AI could not fill, the user's own register
(tu/vous still comes from `formality`). Writing it clears any old ready-made
style (the tool reports it in `cleared`).

## 3. First-message instructions

`custom_cold_dm_instructions` (« Consignes pour l'IA » of the first message):
a few sentences of intent the automatic method follows, read by the first
message only. Good uses:
- an angle: "open on the regulation that changes in January for their trade";
- a fact to always use: "mention we are based in the same region when true";
- a thing to avoid that is specific: "never mention the price".

Not for: tone (that is `tone`), tu/vous (`formality`), the reminders
(`follow_up_instructions`), the replies (`custom_setter_instructions`).

## 4. The free offer

`cold_dm_free_offer` puts a free thing (a guide, an audit, a diagnosis) at
the end of **every** first message, with its link (`cold_dm_free_offer_url`)
or a document the AI writes for each prospect who says yes
(`cold_dm_free_offer_mode` = `ai_document`).

On MimikFlow's campaigns, first messages that offer something free book
fewer meetings than those that ask a real question. Use it only when the
user's business lives on a lead magnet and they want it said to everyone. A
user who later says "stop proposing audits" must have this field emptied:
an instruction elsewhere does not beat it.

## 5. Length, emoji, call to action

- `cold_dm_length`: `court` by default is right; `long` only for senior
  executives in formal sectors.
- `cold_dm_emoji`: `aucun` or `minimal`.
- `cold_dm_cta_mode`: `opener_only` (a question, no meeting request) is the
  safe default; asking for a call in the very first message gets fewer
  answers.

## 6. Tu or vous

`formality` decides it for every message. As observed on MimikFlow's
campaigns: independents, freelancers, coaches and young founders answer more
to tu; SMEs, managers, executives, regulated trades and formal markets
expect vous. When the target mixes both, pick the register of who signs.
Once a conversation is in tu (the prospect switched), the AI keeps tu in
that thread whatever the setting.

## 7. What not to do

- Do not write a script with variables in brackets: unfilled brackets are
  never sent, the message waits.
- Do not stack a template, instructions, a free offer and a style example
  that say different things: the template wins, the rest is noise.
- Do not judge on reply rate alone. A message that gets more replies can book
  fewer meetings. The criterion is meetings.
- Do not change three things at once: one change, then a week or two of
  sends before judging.

Advanced, on plans that include them (see `offers.md`): an A/B test of two
first messages, measured on replies and meetings; a connected agent that
prepares each prospect before the message.
