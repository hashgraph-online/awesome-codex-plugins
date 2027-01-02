# Custom agents: the user's own AI before each message

A custom agent (« Agent custom » / "Custom agent" in the app) prepares one
prospect before MimikFlow writes to them. It hands back a **touch**: a fact
found on their site, an angle, something made for them, or "leave this one
out". MimikFlow writes the message in the campaign's voice and sends it under
the usual limits. A late or missing touch never blocks anything: the message
leaves without it.

## Contents

1. When to propose one
2. Which kind
3. Set it up
4. A brief that works
5. What to say, what not to promise

## 1. When to propose one

When the user wants work done **for each prospect** before a message:

- "research each prospect before writing", "va voir son site", "trouve un
  détail sur sa boîte";
- "send each one something of value": a mini audit, an idea for their business,
  the case study closest to them;
- "use my own AI, my GPT, my n8n, my Make";
- "the AI should answer from my FAQ, my method, my documents";
- "skip the ones who already use X".

Not for what a field already does: the offer, the target, the tone, the
objections (`field-map.md`). Not for the company's news either: the first
message already draws on it.

Agents run on Pro Plus and Agence, and during the trial. When the plan does not
include them: `offers.md`, starting from what the agent would do for them.

## 2. Which kind

| The user | Kind |
| --- | --- |
| wants a detail or an idea drawn from the prospect's site, nothing to write | **Ready-made**, in the app: Campagnes > LinkedIn > Cold DM > « Agent custom » / "Custom agent", then « Un détail de son site » / "A detail from their website" or « Une idée pour lui » / "An idea for them" |
| wants research, a small audit, answers drawn from their documents | `skill`: a page of instructions MimikFlow runs itself, with web search, page reading, their documents and up to 3 of their MCP servers. Nothing to host, nothing to pay on top |
| already has the workflow (n8n, Make, a bot, an app of their own) | `webhook`: a public https address that receives each request and answers it. They pay their own costs |
| runs an assistant on a schedule (a Hermes cron, every few minutes) | `assistant`: it reads its requests (`list_touch_requests`) and answers them (`submit_touches`) |

A chat assistant someone has to open misses the delay: for them, a `skill`.

## 3. Set it up

1. `list_agents`: what exists, where it is plugged, the moments and what can be
   sent to an agent.
2. `add_skill_agent`, `add_assistant_agent` or `add_webhook_agent`. For a
   skill, write its instructions with the user (section 4) and show them before
   saving; their MCP servers are added after, with `set_agent_tool_servers`. A
   webhook's signing secret is shown only once: hand it over at once. When you
   do not have the tool, the user does it in the app: Paramètres / Settings,
   tab « Agent custom » / "Custom agent".
3. `plug_agent` on a campaign and a moment (table below), with the user's brief
   for that campaign in `instructions`. One agent per moment and campaign:
   plugging another replaces it.
4. `start_agent_test`: three real recent prospects, nothing sent. If it is not
   finished, `get_agent_test_results` with its `test_id`. Read the touches with
   the user: is each fact true, and does it lead to the offer? Adjust the
   brief, test again, then let it run.

| Moment | How long the message waits (`wait_minutes`) |
| --- | --- |
| `first_message`: before the first LinkedIn message and the first email | 5 minutes to 24 hours, 6 hours by default; a hot prospect never waits more than an hour and a half |
| `follow_up`: before each reminder | 5 minutes to 24 hours, 6 hours by default |
| `reply`: before the AI answers someone who is waiting | 1 to 15 minutes, 5 by default |

Later: `pause_agent`, `resume_agent`, `update_agent`, `unplug_agent`,
`remove_agent`, and `renew_agent_secret` for a webhook.

## 4. A brief that works

Four parts, half a page: what to look at, what to bring back, how it leads to
the offer, what to do when nothing is found.

```markdown
---
name: hiring-angle
description: Finds the role the company is hiring for that our training shortens.
---
Read the careers page of the prospect's company, else search the web for its
open roles.
Bring back one or two open sales roles, each with the page where you read it.
Approach: one sentence linking the role to our onboarding programme, without
selling it.
Nothing found, or no sales role: return empty facts and an empty approach.
```

- Facts are about the prospect, read on a page the agent names. Never a
  compliment, never a guess about their problems.
- An empty touch is a good answer: the message simply leaves without it.
- One link at most, a public https page. A first message never carries it: it
  offers what was prepared, and the AI sends the link once the prospect says
  yes.
- Leaving a prospect out is possible before the first message only, on a reason
  the user gave.

## 5. What to say, what not to promise

- Say "ton agent", "la touche", "avant le premier message", "avant les
  relances", "avant que l'IA réponde". Never the tool names.
- Never promise more replies or more meetings. The effect is measured on each
  account: part of the prospects, drawn at random, leave without the agent, and
  the app shows both sides in « Avec et sans ton agent » / "With and without
  your agent". Say what the touch does: it makes each message about that
  person.
