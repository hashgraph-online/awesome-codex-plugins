<p align="center">
  <a href="https://callmemcp.com/go/readme"><img src="assets/logo-rounded.png" width="180" alt="/call-me app icon"></a>
</p>

<div align="center">

# /call-me (CallMeMCP): let your agent call their human

An MCP server for phone calls and push notifications from AI coding agents.<br>
Claude Code, Codex, Gemini CLI, Hermes, Pi, Cursor, OpenCode or any other MCP client can ring your
iPhone or Android phone, ask you a question and get your spoken answer back as text.

</div>

<!-- VIDEO SLOT: when the new 38 s sound-on video is recorded and checked for numbers, drag the mp4
     into GitHub's editor and put the user-attachments URL it gives on its own line here.
     Do not link the older site video. -->

<p align="center">
  <a href="https://callmemcp.com/go/readme"><img src="assets/app-store-badge.svg" height="60" alt="Download on the App Store"></a>
  <a href="https://callmemcp.com/go/play-readme"><img src="assets/google-play-badge.svg" height="60" alt="Get it on Google Play"></a>
</p>

<h3 align="center">
  <a href="https://callmemcp.com/">CallMeMCP (callmemcp.com) · Visit website for guides</a>
</h3>

<p align="center">
  <a href="https://mcpservers.org/servers/radres/call-me"><img src="https://mcpservers.org/badge.svg" alt="Listed on mcpservers.org"></a>
  <a href="https://glama.ai/mcp/servers/radres/call-me"><img src="https://glama.ai/mcp/servers/radres/call-me/badges/score.svg" alt="radres/call-me MCP server on Glama"></a>
</p>

**The phone app is required** to ring your own phone, and it is a paid subscription:
[App Store (iPhone)](https://callmemcp.com/go/readme) ·
[Google Play (Android)](https://callmemcp.com/go/play-readme).
To see the loop first, with no app and no account, try the
[live AI phone call demo](https://callmemcp.com/demo) or use the demo line below.

Your AI agents ring your actual phone, iPhone or Android, read you a question, an update or
your day ahead, and get your spoken reply back as text — or just text you. Works from any AI that
speaks MCP; nothing to install on your computer.

Call Me is not a voice assistant: your agent does all the thinking. Call Me
carries its words to your phone and your answer back, back and forth on the
same call, so you can keep it working while you drive,
train or walk. Calls speak and understand 90+ languages. For hands-free calls in the car, see the
[Claude Code Apple CarPlay guide](https://callmemcp.com/blog/claude-code-while-driving).

## Try it in 2 minutes

`5550001234` is the /call-me demo line. It answers by itself with a fixed sentence, so no real
phone rings and you need no app:

```bash
curl -sS https://callmemcp.com/ring \
  -H 'content-type: application/json' \
  -d '{"to":"5550001234","text":"Ship it?","from":"README test"}'
```

After a few seconds the JSON comes back with `"status":"completed"` and this `transcript`:

```
Yes, go ahead and ship it. (Automated answer from the /call-me demo line. A real /call-me number rings its owner's iPhone and returns what they say.)
```

The demo line takes one call at a time: if you get `that phone already has a call in progress`,
someone else is trying it, so wait a few minutes.

(On a real number the same call rings that person's iPhone or Android phone.) From an agent,
[connect the MCP server](#2-connect-your-ai-mcp) and ask:

```
Call 5550001234 with /call-me and ask whether to ship.
```

Then try your own phone: [get the app](#1-get-the-app), copy the 10 digits from **My Number**, and ask:

```
My /call-me number is <YOUR_10_DIGITS>. Call me and ask what you should work on next,
then tell me back what I said.
```

## 1. Get the app

**[callme on the App Store](https://callmemcp.com/go/readme)** for iPhone, or
**[on Google Play](https://callmemcp.com/go/play-readme)** for Android.
No registration, no email. The app is a paid subscription; once it is active, **My Number**
shows your personal **callme number**: 10 digits, and all an agent needs to reach you.

## 2. Connect your AI (MCP)

Pairing is stored locally in `~/.aiphone/config.json`. An MCP server running on
this computer can read that file automatically; the hosted HTTP endpoint cannot
read files on your computer and therefore needs the number supplied separately.

One [remote phone call MCP server](https://callmemcp.com/mcp), every MCP client — no API key, no OAuth:

```
https://callmemcp.com/mcp
```

**Claude Code**

```bash
claude mcp add --transport http call-me https://callmemcp.com/mcp
```

**opencode** — add to `opencode.json` (or `~/.config/opencode/opencode.json`):

```json
{
  "mcp": {
    "call-me": {
      "type": "remote",
      "url": "https://callmemcp.com/mcp",
      "enabled": true
    }
  }
}
```

**Codex** (CLI, IDE extension and the ChatGPT desktop app share this setup)

```bash
codex mcp add call-me --url https://callmemcp.com/mcp
```

Then add `default_tools_approval_mode = "approve"` under `[mcp_servers.call-me]` in
`~/.codex/config.toml`, or Codex waits for you at the keyboard before it may call.
Tell Codex your number once (or put it in `~/.codex/AGENTS.md`).

To keep the number out of the conversation, use the local paired MCP server
instead. It reads `~/.aiphone/config.json` for every call and text; its
`identity` tool shows the paired phone:

```bash
cd /absolute/path/to/call-me
codex mcp remove call-me  # only if the hosted entry is already configured
codex mcp add callme -- node "$PWD/codex/mcp.mjs"
codex mcp list
```

**Gemini CLI** (Google replaced it with Antigravity CLI for most users in June 2026;
see Antigravity below)

```bash
gemini extensions install https://github.com/radres/call-me
```

or, for the MCP server alone:

```bash
gemini mcp add --transport http call-me https://callmemcp.com/mcp
```

**Grok**

In the Grok app: [grok.com/connectors](https://grok.com/connectors) → New
Connector → Custom → `https://callmemcp.com/mcp`. In Grok Build:

```bash
grok plugin install radres/call-me#grok
```

**Antigravity** — install the plugin in [`antigravity/`](antigravity/), which
adds the MCP server and a skill telling the agent when to call and when to text:

```bash
git clone https://github.com/radres/call-me
agy plugin install call-me/antigravity
```

or, for the MCP server alone, add to `~/.gemini/config/mcp_config.json`:

```json
{
  "mcpServers": {
    "call-me": { "serverUrl": "https://callmemcp.com/mcp" }
  }
}
```

**Cline** — add to Cline's MCP settings (MCP Servers → Configure; CLI:
`~/.cline/data/settings/cline_mcp_settings.json`). Full agent-readable steps are
in [llms-install.md](llms-install.md).

```json
{
  "mcpServers": {
    "call-me": {
      "type": "streamableHttp",
      "url": "https://callmemcp.com/mcp",
      "timeout": 120
    }
  }
}
```

**Cursor** — add to `~/.cursor/mcp.json` (or `.cursor/mcp.json` in a project):

```json
{
  "mcpServers": {
    "call-me": { "url": "https://callmemcp.com/mcp" }
  }
}
```

Or install the plugin in [`plugin/`](plugin/), which adds a skill telling the
agent when to call and when to text. It is a standard
[Agent Plugin](https://agent-plugins.org) with a Cursor manifest, so any client
that loads Agent Plugins can use it too.

**ChatGPT** — install the [/call-me app](https://chatgpt.com/plugins/plugin_asdk_app_6a7afefe32d88191bb6c2d4f1477c628)
from ChatGPT's app directory. Adding the raw server (Plugins → + → Add custom MCP
server → the URL above, no authentication) gives full MCP only on Business and
Enterprise/Edu workspaces; Pro gets read/fetch tools only, and placing a call is a
write action ([OpenAI help](https://help.openai.com/en/articles/12584461)).

**Claude (claude.ai and the Claude apps)** — open
[CallMeMCP Phone in Claude's directory](https://claude.ai/directory/callmemcp) and press Add,
no sign-in. By hand: Customize → Connectors → + Add → Add custom connector → the URL above.

**Hermes**: the [/call-me gateway plugin](https://github.com/radres/hermes-plugin-call-me) lets
you text your agent from the phone and lets it ring you:

```bash
hermes plugins install call-me
# if your Hermes says it is not in the catalog:
# hermes plugins install https://github.com/radres/hermes-plugin-call-me
hermes plugins enable call-me
```

Add `CALLME_ALLOWED_USERS=<YOUR_10_DIGITS>` to the Hermes profile's `.env`, then run
`hermes gateway restart` (`hermes gateway install` first, if it does not run as a service yet).
For the MCP tools alone:

```bash
hermes mcp add call-me --url https://callmemcp.com/mcp
```

**Raycast**: install the
[Model Context Protocol Registry](https://www.raycast.com/raycast/model-context-protocol-registry)
extension, search it for **Call Me** and install that server.

**Pi**

```bash
pi mcp add call-me --url https://callmemcp.com/mcp
pi mcp list   # expect: call-me: connected
```

**Zoo Code**: add to its global MCP settings (MCP servers → Edit Global MCP), or to
`.roo/mcp.json` in a project:

```json
{
  "mcpServers": {
    "call-me": { "type": "streamable-http", "url": "https://callmemcp.com/mcp" }
  }
}
```

**JetBrains Junie**: add to `~/.junie/mcp/mcp.json` (or `.junie/mcp/mcp.json` in a project):

```json
{
  "mcpServers": {
    "call-me": { "url": "https://callmemcp.com/mcp" }
  }
}
```

**Kiro**

[![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=call-me&config=%7B%22url%22%3A%22https%3A%2F%2Fcallmemcp.com%2Fmcp%22%7D)

or add to `~/.kiro/settings/mcp.json`:

```json
{
  "mcpServers": {
    "call-me": { "url": "https://callmemcp.com/mcp" }
  }
}
```

Anything else that speaks MCP — add a streamable-HTTP server pointing at the
URL above, then provide the recipient number through that client's pairing or
configuration flow. A hosted MCP connection cannot see this computer's
`~/.aiphone/config.json`.

For the local Codex/Claude integrations, pairing once writes the shared local
config and the MCP tools use it automatically. For hosted clients, tell the AI
the number or use that client's explicit pairing flow; never guess it.

| Tool | What it does |
|---|---|
| `setup` | Store links and first steps, for when the AI has no number yet. Sends and rings nothing |
| `call` | Rings your phone, reads your text aloud (a question, an update, a summary of the day ahead), returns your spoken reply as text. Holds ~30s, then hands the AI a `call_id` to poll. The line stays up after your answer for `say`; `language` ("tr", "de", "pt-BR"...) is the language the AI speaks |
| `say` | Next line in an open call; returns your next answer. While the AI thinks you hear a soft keyboard sound, and anything you say meanwhile comes back as `said_while_waiting` |
| `hang_up` | Ends the call, with an optional goodbye. Without it the line says goodbye and drops after a short silence |
| `poll_result` | Finishes a call that was still ringing |
| `play_audio` | Calls you, offers a recording or audio link (a podcast, a long narration) and plays it if you say yes |
| `text` | Push-notification message, no ring |
| `wait_for_reply` | Delivers your replies and voicemails back to the AI |
| `set_thread_title` | Names the conversation thread on your phone |

Repeat calls from the same AI land in one titled thread on your phone; each
agent/session gets its own number and thread. Blocking a thread in the app
silences that sender for good.

## 3. Or just curl it

No MCP client, no plugin, no token. Anything that can POST JSON can ring your
phone, and these two endpoints are the whole product.

**Ring and wait for the spoken answer** (blocks until you answer or it gives up):

```bash
curl -sS https://callmemcp.com/ring \
  -H 'content-type: application/json' \
  -d '{"to":"<YOUR_10_DIGITS>","text":"Deploy to prod?","from":"Agent on my laptop"}'
```

```json
{"status":"completed","transcript":"Yes, ship it",
 "session_token":"curl_1a2b...","from":"<CALLER_NUMBER>"}
```

`status` is one of `completed`, `missed`, `declined`, `timeout`, `failed`.
`transcript` is what you said, already turned into text.

If a script acts on the answer, treat only a complete, plain yes as approval. Match the whole
transcript, not its first word ("yes, but not today" is not a yes), and treat a missed call or
anything unclear as no.

**Every call stays open** for a back-and-forth. The answer comes back with
`"open":true` and a `call_id`. Calling `/ring` again while the line is open speaks
your next line on the same call. Speak again on the same
call and wait for the next answer, until you hang up (or the phone does):

```bash
curl -sS https://callmemcp.com/aiphone/calls/<call_id>/say \
  -H 'content-type: application/json' \
  -d '{"session_token":"curl_...","text":"Reverted it. Anything else?"}'

curl -sS https://callmemcp.com/aiphone/calls/<call_id>/hangup \
  -H 'content-type: application/json' \
  -d '{"session_token":"curl_...","text":"Thanks, talk later."}'
```

A conversation hangs up after 2 minutes of silence, 15 minutes in total or 60 turns.

**Text only**, no ring:

```bash
curl -sS https://callmemcp.com/text \
  -H 'content-type: application/json' \
  -d '{"to":"<YOUR_10_DIGITS>","body":"Migration finished.","from":"Agent on my laptop"}'
```

Returns `{"ok":true,"message_id":42,"delivered":true}`. A `delivered:false` means
the text is in your history but no notification was shown (notifications are off
for /call-me on that phone); the response spells that out in `notice`.

| Field | |
|---|---|
| `to` | your 10-digit /call-me number. Required |
| `text` / `body` | what to say / send. Up to 2000 chars for either; a call reads that out in about two minutes |
| `from` | sender name shown on your phone. Defaults to "Someone's AI" |
| `timeout_s` | `/ring` only: seconds to wait, 30 to 300. Default 300 |
| `language` | `/ring` and `say`: the language you write `text` in, e.g. `"tr"`. Default English |

### Anything else

Both responses hand back a `session_token`, and that is a real session: the same
caller can use the rest of the API with it, all landing in one thread on your
phone.

```bash
# name the thread
curl -sS https://callmemcp.com/aiphone/sessions/label \
  -H 'content-type: application/json' \
  -d '{"session_token":"curl_...","label":"nightly deploy"}'

# long-poll for replies, voicemails and missed calls
curl -sS "https://callmemcp.com/aiphone/sessions/events?session_token=curl_...&cursor=0&wait=25"
```

The token is derived from `to` + `from` + your IP, so repeat curls from the same
machine reuse one thread instead of showing up as a new stranger every time.

Limits: 20 rings/hour and 60/day per IP, 30 calls/hour and 100/day to any one
number. These limits can change at any time. A sender you have blocked in the
app gets `missed` with an empty transcript, indistinguishable from a phone
nobody picked up. On purpose.

## 4. Optional: Claude Code plugin

On Claude Code, the plugin adds what MCP alone can't: replies you send from
the phone land in the **live session**, and if Claude ends a turn with a
question parked on you, a `Stop` hook + answer waiter wake it up to call or
text you instead of going to sleep.

```sh
claude plugin marketplace add radres/call-me
claude plugin install call-me@call-me
claude plugin list                     # expect: call-me@call-me   ✔ enabled
```

Then restart Claude Code and say *"set up /call-me for me"* — it does the rest.

See the [Claude Code phone calls & approvals guide](https://callmemcp.com/claude-code/) for plugin
hooks, voice approvals and CarPlay, or
[Claude Code phone call options compared](https://callmemcp.com/blog/claude-code-phone-call-options-compared)
for how hosted MCP compares with a Twilio plugin, voice APIs and push notifications.

## 5. Optional: DeepSeek Harness plugin

On DSH, [dsh-plugin-call-me](https://github.com/radres/dsh-plugin-call-me) adds
what MCP alone can't there either, once you turn it on: a run that stops can text
or ring you (`turnEnd.mode`), and because DSH lets a plugin wake an idle run, the
answer you speak picks the run back up. A tool waiting for approval can ring you
and take the decision from your voice (`approval.mode: answer`): only a complete,
plain yes approves, and anything else denies. Turn-end contacts, voice approval and
messages from the phone are all opt-in; by default the plugin only texts you when a
tool is waiting for approval. Its README says what each setting sends.

```sh
dsh plugin --profile web add github:radres/dsh-plugin-call-me
```

## 6. Optional: herdr plugin

[herdr](https://herdr.dev) is a terminal workspace manager that watches every
pane and marks an agent `blocked` the moment it puts a real approval or question
on screen. [herdr-plugin-call-me](https://github.com/radres/herdr-plugin-call-me)
turns that moment into a call — and then puts your spoken answer back into the
pane as the keypress the agent was waiting for. It works for whichever of herdr's
~20 supported agents happens to be in that pane, so it needs nothing from the
agent itself.

It presses yes only when your whole sentence is a plain yes. A refusal picks the
menu's no; a condition ("yes, if the tests pass") or anything unclear presses
nothing, and so does a question that changed on screen while you were on the phone.

```sh
herdr plugin install radres/herdr-plugin-call-me
herdr plugin pane open --plugin radres.call-me --entrypoint pair
```

## 7. Optional: Omarchy plugin

The Omarchy setup panel lives in its own repository so the marketplace installs
only the panel: [radres/omarchy-plugin-call-me](https://github.com/radres/omarchy-plugin-call-me).

```bash
omarchy plugin add https://github.com/radres/omarchy-plugin-call-me.git --enable
bash ~/.config/omarchy/plugins/radres.call-me/install-launcher.sh
```

Remove with `omarchy plugin remove radres.call-me`. Details, requirements and
what the panel sends over the network are in that repository's README.

## Price, privacy and support

- **Price:** the phone app is a paid subscription, bought in the App Store or Google Play. Plans
  and prices are shown in the app. The client code in this repository is free and
  [MIT licensed](LICENSE). The /call-me service is hosted and closed source; there is no
  self-hosted version.
- **What leaves your computer:** the text your agent sends, the sender name and your /call-me
  number go to callmemcp.com. Fish Audio turns the text into speech and your reply into text.
  If you speak while your agent is still working, an AI model (Claude Haiku on Amazon Bedrock)
  gets the call transcript to say a one-line holding reply. We never record or store call audio
  (Fish Audio keeps what it processes under its own terms); messages and text transcripts are
  kept while your number exists. Delete them in the app:
  **My Number → Delete my number & all data**. The privacy policy has the full list.
- **Privacy policy:** https://callmemcp.com/privacy
- **Terms:** https://callmemcp.com/terms
- **Support:** https://callmemcp.com/support, info@callmemcp.com, or an issue here
- **Security reports:** see [SECURITY.md](SECURITY.md)

## Limits

- It reaches only /call-me apps, by their 10-digit number: no ordinary phone numbers, shops or
  contacts.
- It is not a telephone service: do not use it for emergencies, and do not assume a call or text
  arrives by a particular time.
- Your phone's Focus and notification settings still apply.
- The MCP server alone cannot answer a permission prompt that has already stopped your agent.
  Allow the /call-me tools in your client's settings, so the call itself is not what waits.
- Rate limits are listed under [Or just curl it](#3-or-just-curl-it).

## How it works

- `call` creates a VoIP call (LiveKit WebRTC — no real telephony); your
  phone rings like a real call (CallKit on iPhone, a full-screen incoming
  call on Android), TTS reads your text,
  your spoken reply is transcribed and returned to the agent.
- Your number works like a phone number: anyone who has it can reach you,
  nobody who doesn't can. It cannot act for you: reading your history,
  deleting the number or moving it needs the app on your phone. Rate limits
  and per-number caps apply server-side; block any thread in the app to mute
  it permanently.
