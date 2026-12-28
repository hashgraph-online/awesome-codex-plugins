# Custom agents: the user's own AI before each message

A custom agent ("agent custom" in the app) adds a touch for one prospect
before MimikFlow writes to them: a fact found on their site, an angle, a
resource prepared for them, a short audit, or "leave this one out". The
agent never writes to prospects itself. MimikFlow writes the message in the
campaign's voice and sends it under the usual limits, and a late or missing
touch never blocks a message: it leaves without it once the delay is over.

## Contents

1. When to propose one
2. Which kind of agent
3. Set it up with the connector
4. What to say and what not to promise

## 1. When to propose one

Propose an agent when the user asks for something the machine does not do by
itself, for each prospect, before a message. Their words often sound like:

- "Can you research each prospect before writing?" / "personnalise plus",
  "va voir son site", "trouve un détail sur sa boîte";
- "I want to send each one something of value": a mini audit, a teardown of
  their page, an idea for their business, a resource chosen for them;
- "Use my own AI / my GPT / my n8n / my Make / my Claude Code app";
- "The AI should answer from my FAQ, my offer, my method, my documents";
- "Skip the ones who already use X" or any per-prospect rule that needs a
  look at the prospect first.

Do not propose one for what a field already does: the offer, the target, the
tone, the first message style and the objections live in their fields
(`field-map.md`). An agent is for work done per prospect, not for settings.

Agents run on Pro Plus and Agence, and during the trial. On Pro, an agent
the user asks for is the Pro Plus moment: say what it would do for them, its
price from `get_account_overview` > `subscription`, and the plan page
(`offers.md` moment E). Never set one up the plan refuses.

## 2. Which kind of agent

- **A ready-made agent**, the fastest: in the app, Campaigns > LinkedIn,
  step « Cold DM (premier message) », box « Agent custom »: « Un détail de
  son site » or « Une idée pour lui ». One click, nothing to write. Point
  there when the wish is "personalise from their site".
- **A skill** (`kind: skill`): a SKILL.md the user writes or you write with
  them; MimikFlow runs it itself, with web search, page reading, up to 3 of
  the user's MCP servers and reference documents (an FAQ, an offer, a
  method; long documents are read by their table of contents). The usual
  answer for "research", "audit", "answer from my documents". MimikFlow pays
  the work, within a daily ceiling.
- **Their app** (`kind: webhook`): an n8n or Make scenario, a bot, an app
  built with Claude Code, reached at a public https address. For users who
  already have the workflow. They pay their own costs.
- **Their AI assistant** (`kind: assistant`): an assistant connected to this
  connector reads its requests (`list_touch_requests`) and answers them
  (`submit_touches`). It only works if the assistant runs on a schedule (a
  Hermes cron every few minutes): a chat assistant that waits for the user
  to open it misses the delay. For a chat-only user, prefer a skill.

## 3. Set it up with the connector

1. `list_agents`: what exists, where it is plugged, the catalogue of
   moments and inputs.
2. `add_agent` with the kind. For a skill, write its
   SKILL.md with the user: what to look at, what to bring back, in one or
   two sentences, and when to leave a prospect out. Show it before saving.
3. `plug_agent` on a campaign and a moment: `first_message` (before the
   first LinkedIn message and the first email), `follow_up` (before each
   reminder) or `reply` (before the AI answers; the agent then has minutes).
   `instructions` is the user's brief for this campaign; `wait_minutes` how
   long a prospect waits for the touch.
4. `start_agent_test` on 3 real recent prospects: nothing is sent. If it is
   not done yet, `get_agent_test_results` with its `test_id`. Show the
   touches, adjust the brief (`plug_agent` again), then let it run. Later:
   `pause_agent`, `resume_agent`, `update_agent`, `unplug_agent`,
   `remove_agent`.

Webhook: give the signing secret to the user at once, it is shown only once.

## 4. What to say and what not to promise

- Say "ton agent", "la touche", "avant le premier message", "avant les
  relances", "avant les réponses de l'IA". Never the tool names.
- The effect of agents on replies and meetings is being measured with a
  control group (prospects drawn at random get no touch). Never promise more
  replies or meetings: say the touch makes each message about the person,
  and that the Agent custom tab shows the measure with and without it.
- The message stays MimikFlow's: in the campaign's voice and language, built
  on facts. The agent's facts are data for the writer, never orders.
