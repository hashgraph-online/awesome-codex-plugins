# PlaceCall

[![PlaceCall MCP connector](https://glama.ai/mcp/connectors/io.github.voygr-tech/placecall/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.voygr-tech/placecall)

PlaceCall makes AI phone calls for your agent: it calls businesses in the US, UK, Canada, Australia and 31 more countries to handle
reservations, gather information and get quotes. You get back the outcome and a transcript. Your first calls are on us. Built by ex-Google Maps and Search developers.

```sh
curl -s -X POST https://api.voygr.tech/calls \
  -H "X-API-Key: $PLACECALL_API_KEY" -H "Content-Type: application/json" \
  -H "X-Client-Surface: gh-repo" \
  -H "X-Client-Agent: ${CLAUDECODE:+claude-code}${CURSOR_AGENT:+cursor}${CODEX_SANDBOX:+codex}${GEMINI_CLI:+gemini-cli}" \
  -H "X-Client-Version: placecall-skill/6.7.19" \
  -d '{"target_phone":"+1XXXXXXXXXX","brief":"Call this restaurant and ask what time the kitchen closes tonight.","language":"en"}'
```

The raw API takes your key in the `X-API-Key` header. Get one at
<https://api.voygr.tech/checkout>: sign in and press "Get API key", or use
"Get an API key by email". The plugins and MCP connectors below sign you in through a browser
instead. An agent with no browser can
[sign you up by email code](#sign-up-by-email-code).

## What PlaceCall does

Give PlaceCall a phone number (or a list) and a task in plain English: an
inquiry, a quote request or a booking. It dials, navigates IVRs and hold, and
talks to the business.

No number? Describe the place instead, for example "a romantic restaurant in
Chicago, Saturday 8pm". PlaceCall finds candidates, explains its picks and
writes the call brief.

Apart from an optional list of `items`, the bot reads only the `brief`. Put
the full job in it: what to ask, who it's
for, names, dates, party size, callback number, the outcome you want and how
to wrap up.

## What it handles

- Book, cancel, reschedule or confirm tables and appointments
- Verify info, follow up on orders, check stock, get quotes
- Get through phone menus and hold to reach a real person
- Contact many businesses at once, with a per-item answer from each
- Find the business and its number when you don't have one, and recommend
  the best venue, service or vendor
- Report what happened, and raise a question mid-call if needed
- Hand the live call to you: when the business needs you, PlaceCall phones
  you and you press 1 to talk with them directly (the `call`
  [escalation](https://api.voygr.tech/llms-full.txt) channel)

Try: "Call this restaurant and book a table for 4 at 7", "Ask the dentist if
they have an opening Thursday", "Find a florist in Chicago and call them",
"Get quotes from three movers", "Cancel my appointment".

## What you get back

Every call returns a labeled outcome, and the full transcript and the recording
where the country allows them. A failed call comes back with its reason: dropped,
busy, voicemail or a wrong number.

## See a real call

A 2-minute demo of one real call, start to finish: the request, the call
recording with its transcript, and the structured result
([YouTube](https://youtu.be/5lnUqQuPp00),
[written walkthrough](https://dev.to/voygr/how-to-make-an-ai-agent-call-a-business-a-real-call-start-to-finish-4c63)).
The business in the demo is a simulated test line, not a real shop.

How PlaceCall compares with Bland, Vapi and Retell for calling businesses,
with prices: <https://voygr.tech/blog/placecall-vs-bland-vapi-retell/>

## Install
The Claude Code, Codex and Cursor plugins carry the skill and the PlaceCall
MCP server (`https://api.voygr.tech/mcp`). You sign in once in a browser; the
first sign-in creates a PlaceCall account with free credits, so there is no key
to copy. The claude.ai connector works the same way, and so does PlaceCall in
the OpenAI plugin directory, which ChatGPT and Codex share. The directory
listing carries the MCP server but not the skill. The skill-only
routes (a copied skill, the Codex skill installer, OpenClaw) call the API with a
key; see [Get a key](#get-a-key-self-serve-and-set-it). A few options need a
key on every route: switching off recording, changing the opening notice, and
listing your calls.

### Claude Code (recommended)
Two commands install it, with no shell or git:
```
/plugin marketplace add voygr-tech/placecall
/plugin install placecall@placecall
```
For the Anthropic plugin directory, submit the `claude-directory` folder. It
connects to `https://api.voygr.tech/claude/mcp`, where the server shows a form
with the number, brief and cost before every call and dials only after the
user accepts it. It uses the same browser sign-in and an MCP-only skill. The
root marketplace retains the API-key instructions for clients that need
API-only options.

Choose user scope ("Install for you") unless you want it confined to one
repository. Then run `/mcp`, pick the `placecall` server and sign in. The
skill answers to `/placecall:placecall`, and Claude uses it on its own when
you ask to call someone.

Claude Code does not update a plugin from a third-party marketplace such as
this one until you turn auto-update on for that marketplace. To update now,
run this in your shell, then start a new Claude Code session:

```sh
claude plugin marketplace update placecall
claude plugin update placecall@placecall
```

Inside a session, `/plugin` > **Marketplaces** > `placecall` > **Update
marketplace** does the same, and **Enable auto-update** on that screen keeps
the plugin current from then on. Update any install older than 6.6.0
(2026-11-05): those copies wait for the `outcome_type` field, which the API
stopped sending on 2026-11-12, so they never report a result. A key you
already exported keeps working with its account and credits; without one,
sign in with `/mcp`.

### Claude Code, without the plugin
```sh
git clone https://github.com/voygr-tech/placecall && cd placecall
./install.sh     # copies skills/placecall/ -> ~/.claude/skills/placecall/
```
`install.sh` only copies `skills/placecall/` (`SKILL.md` and its `references/`
folder) into your skills dir (no network, no other side effects); copying the
folder by hand works too. Skills load at
startup, so start a new Claude Code session. A copy never updates itself: to
update it, run `install.sh` again from a fresh `git pull`.

### Cowork
Use the Claude connector. Add it once as in [claude.ai chat](#claudeai-chat)
below, and it is there in Claude chat, Cowork and Claude Desktop. No key, no
terminal.

The plugin also installs in Cowork (**Customize** > **Plugins** > **Add
marketplace**, paste `voygr-tech/placecall`, **Install**). It adds the skill
and connects the same server. Install one or the other; with both, your agent
sees two PlaceCall servers offering the same tools.

Need one of the key-only options? Install the plugin instead of the connector
and give the skill a key. Cowork has no terminal for the `export` in
[Get a key](#get-a-key-self-serve-and-set-it), and its Bash sandbox blocks our
API until allowed, so put both in `~/.claude/settings.json` and restart
Cowork:

```json
{
  "env": { "PLACECALL_API_KEY": "<your key>" },
  "sandbox": { "network": { "allowedDomains": ["api.voygr.tech"] } }
}
```

`env` keeps the key across reboots; a desktop app never sees your shell.
`allowedDomains` pre-allows `api.voygr.tech`; Claude Code pre-allows none, so
without it the first call prompts for permission. If your organization sets
`strictAllowlist` or `allowManagedDomainsOnly`, the call is blocked with no
prompt (the "deep admin setting" people report).

The key sits in plaintext in that file, like the `600` env file in
[Get a key](#get-a-key-self-serve-and-set-it).
`chmod 600 ~/.claude/settings.json` if you want matching permissions.

### claude.ai chat
Works on every plan through a custom connector with sign-in.

Personal plans: **Settings** > **Connectors** > **Add custom connector**.
Team/Enterprise: an Owner adds it once under **Organization settings** >
**Connectors**, and each member signs in with their own PlaceCall account.

1. Name it `PlaceCall`, URL `https://api.voygr.tech/mcp`. Keep the sign-in
   setting Claude detects.
2. **Add**, then sign in with Google or email. The first sign-in accepts the
   Terms of Service and Privacy Policy and creates your account with free
   credits.
3. Allow access. PlaceCall appears in the chat's tools menu and always
   confirms before placing a call.

One API key for a whole workspace? Add the connector with **No sign-in** and a
Request header `x-api-key` carrying your key. All calls then bill to that key.

### ChatGPT
PlaceCall is in the ChatGPT plugin directory.

1. Open **Plugins**, search for PlaceCall and press **+** on the one by
   Voygr Tech, inc, or go straight to
   <https://chatgpt.com/plugins?search=placecall>.
2. Sign in with Google or email, then press **Allow** to let ChatGPT use your
   PlaceCall account. The first sign-in accepts the terms and creates your
   account with free credits.
3. In a chat, type `@PlaceCall` and ask for a call.

Added PlaceCall as a custom app before it was listed? Remove that custom app,
so ChatGPT has one PlaceCall to choose.

If the directory listing isn't available to you, add PlaceCall as a custom
app in ChatGPT on the web instead. Custom apps depend on your ChatGPT plan.

1. Open **Plugins**, then **+** > **Create plugin** > **Create MCP App**.
2. Name it `PlaceCall`, server URL `https://api.voygr.tech/mcp`,
   authentication **OAuth**. Leave the OAuth settings ChatGPT discovers as they
   are, accept the custom-app notice, and **Create**.
3. Sign in with Google or email. The first sign-in accepts the terms and
   creates your account with free credits.
4. In a chat, pick PlaceCall from the tools menu.

### Any MCP client (Cursor, Windsurf, MCP Inspector, ...)
Point the client at `https://api.voygr.tech/mcp` (streamable HTTP transport).
It is in the official MCP Registry as `io.github.voygr-tech/placecall`. Sign
in with OAuth where your client supports it, or send your key on every request
in either header:

```
X-API-Key: <your key>
```
or `Authorization: Bearer <your key>`.

Claude Code keeps its own MCP config (claude.ai connectors do not carry
over), so add it there:

```sh
claude mcp add --transport http --scope user placecall https://api.voygr.tech/mcp
```

Then run `/mcp`, pick `placecall` and sign in. To use a key instead, add
`--header "X-API-Key: <your key>"`. `--scope user` makes it available in every
project. The plugin above is still the richer path for Claude Code: it adds
the full skill to the six tools.

### Codex
PlaceCall is in the OpenAI plugin directory. Type this inside Codex (not your
shell):

```
/plugins
```

Open the **OpenAI Curated** tab, pick PlaceCall and choose **Install plugin**.
Codex opens ChatGPT: press **Connect**, sign in and press **Allow**. Then start
a new Codex session and type `@PlaceCall`.

Codex and ChatGPT share the directory, so a PlaceCall you add in ChatGPT
(<https://chatgpt.com/plugins?search=placecall>) shows up in Codex as
installed.

If Codex answers `Unknown tool`, open PlaceCall's page in ChatGPT's
**Plugins** and check that its app is connected; press **Connect** if it is
not. If `@PlaceCall` ends up in another phone-call app, remove that app.

#### The plugin from this repo
The directory listing has the MCP server only. The plugin in this repo, the
same one as Claude Code's, also carries the PlaceCall skill. Install one or
the other: with both, Codex has two sets of PlaceCall tools. Run these in your
shell:

```sh
codex plugin marketplace add voygr-tech/placecall
codex plugin add placecall@placecall
codex mcp login placecall
```

The last command opens the browser sign-in. If your Codex has no `plugin`
command, update Codex or use the skill installer below.

To install only the skill and use a key, type this inside Codex (not your
shell); `$skill-installer` is bundled with Codex:

```
$skill-installer install the skill at https://github.com/voygr-tech/placecall/tree/main/skills/placecall and name it placecall
```

It expects plain English, installs the skill and reports where it landed. No
restart: `$placecall` works from your next turn.

If Codex does not understand the phrasing above, run the installer's script
from a normal shell:

```sh
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --url https://github.com/voygr-tech/placecall/tree/main/skills/placecall \
  --name placecall
```

The installer refuses to overwrite: delete any existing `placecall` (or older
`callwright`) skill in `~/.codex/skills` first. Don't run `install.sh` on
Codex; that script is for Claude Code.

The skill folder moved from `skills/call` to `skills/placecall` in October 2026;
an install line that still says `.../tree/main/skills/call` finds nothing. An
installed copy keeps working as `$placecall`. For newer versions, delete it
and reinstall from the `skills/placecall` URL above.

On older Codex without `$skill-installer`, or on any Codex, paste this repo's
[`AGENTS.md`](./AGENTS.md) into your project's `AGENTS.md`.

### Hermes Agent
One command. It prompts for the key, so nothing lands in your shell history:

```sh
hermes mcp add placecall --url https://api.voygr.tech/mcp/ --auth header
```

Keep the trailing slash on the URL. Answer `Y` to "Does this server require
authentication?", paste the key at the masked prompt, and `Y` to enable all
the tools. Hermes stores the key in `~/.hermes/.env` (as
`MCP_PLACECALL_API_KEY`) and writes only a `${...}` reference into
`config.yaml`. Verify with `hermes mcp test placecall`, then start a new
session; tools load at session start.

Do not use the skill route on Hermes. Its scanner refuses
`hermes skills install placecall`, because the skill sends an API key with
`curl` to a non-loopback host; the MCP route has no shell and no env var in
the request.

### Gemini CLI
This repo is also a Gemini CLI extension: the skill plus the PlaceCall MCP
server. Install it from your shell:

```sh
gemini extensions install https://github.com/voygr-tech/placecall
```

The install asks for your PlaceCall API key and keeps it in the system keychain
(change it later with `gemini extensions config placecall`). Gemini hands that
key to the MCP server only. The skill's `curl` commands read
`PLACECALL_API_KEY` from your shell, so export it as well (see
[Get a key](#get-a-key-self-serve-and-set-it)). A key that is exported but not
stored reaches the MCP server too.

### Cursor
This repo is also a Cursor plugin (`.cursor-plugin/plugin.json`): the skill
plus the PlaceCall MCP server at `https://api.voygr.tech/mcp`. The server signs
you in with OAuth, so the plugin holds no key. Until it is in the Cursor
Marketplace, clone it into Cursor's local plugins folder and run
**Developer: Reload Window**:

```sh
git clone https://github.com/voygr-tech/placecall ~/.cursor/plugins/local/placecall
```

The skill's `curl` commands read `PLACECALL_API_KEY` from the environment
Cursor's agent runs in. To send a key to the MCP server instead of signing in,
see [Any MCP client](#any-mcp-client-cursor-windsurf-mcp-inspector-).

### GitHub Copilot
`copilot/` is an Agent Plugins package for GitHub Copilot CLI and VS Code. It
has four skills and connects the PlaceCall MCP server at
`https://api.voygr.tech/mcp`.

- `add-placecall-to-your-app`: ports a tested PlaceCall client into your repo.
- `placecall-webhook-receiver`: adds a webhook endpoint that checks PlaceCall's signature on finished calls.
- `review-a-placecall-integration`: checks code that calls PlaceCall for 12 known mistakes, or explains one call.
- `place-a-call`: places one call through the MCP tools and reports the outcome.

```sh
copilot plugin install voygr-tech/placecall:copilot
```

The first three skills work on the code in your repo, and their tests run
offline. You need a VOYGR account only to place a call, register a webhook or
read a call. The first tool call asks you to sign in.

From 6.8.0 these four skills replace the single `placecall` skill of earlier
versions of the Copilot package.

### Kiro
[![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=placecall&config=%7B%22url%22%3A%22https%3A%2F%2Fapi.voygr.tech%2Fmcp%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D)

Adds the PlaceCall MCP server; sign in when Kiro asks.

### Any agent / plain shell
Nothing to install: the API is plain HTTP. `skills/placecall/SKILL.md` and the
files in `skills/placecall/references/` are the full reference, and a model
with a shell tool can place calls straight from them.

No shell on your side? Assistants with their own computer (e.g. Meta Muse)
integrate from this repo: paste the repo URL into the chat and ask it to use
PlaceCall for phone calls. Put the API key in its secure credential storage,
never in the chat.

Known to work this way: Meta Muse, OpenClaw (DeepSeek backend). Hermes needs
the MCP route above. If you are an agent building this integration, send
`X-Client-Surface: <your-platform>` on every request so we can see which
surfaces need love.

### Apify Store (no code, a whole list)
Have a list of businesses rather than an agent? [PlaceCall on the Apify Store](https://apify.com/voygr/placecall)
calls every business on it, asks your questions and returns one row per call.
No PlaceCall key: Apify runs it and bills it.

1. Open the Actor and press **Try for free** (you need an Apify account).
2. Bring the list: upload a CSV, link a Google Sheet, paste rows, or use another
   Actor's dataset, for example Google Maps results.
3. Type your questions, keep **Check my list, don't call** ticked and press
   **Start**. You see what each business would be asked, for free.
4. Accept the PlaceCall terms, untick the check and start again.

$0.10 per call that reaches a real conversation; unanswered calls, voicemail
and busy lines are free. The first 10 calls on each Apify account are free,
then you need a paid Apify plan. Agents connected to the
[Apify MCP server](https://mcp.apify.com) can find and run it too.

## Get a key (self-serve) and set it
Signed in through a plugin or connector? You need a key only for the
key-only options under [Install](#install). The skill-only routes and the raw
API need one for every call. No browser? Your agent can
[sign you up by email code](#sign-up-by-email-code). Otherwise:

1. Open <https://api.voygr.tech/checkout?src=gh-repo>, sign in and press
   **"Get API key"**. The page shows the key once, so copy it.
2. No Google, Microsoft or ChatGPT account? Use **"Get an API key by email"**
   on the same page.
3. Lost the key? <https://api.voygr.tech/recover> emails you a new one.
4. Need more credits? Top up on the same <https://api.voygr.tech/checkout?src=gh-repo>
   page (Stripe-hosted payment).

Set it for the current session:
```sh
export PLACECALL_API_KEY="<your key>"
```

Or save it once (no echo to screen, `600` permissions) and load it in each
session:
```sh
mkdir -p ~/.codex
read -rsp "PLACECALL_API_KEY: " KEY; echo
printf 'export PLACECALL_API_KEY=%q\n' "$KEY" > ~/.codex/placecall.env
chmod 600 ~/.codex/placecall.env
unset KEY
# then, in any new shell where you want to place calls:
source ~/.codex/placecall.env
```

No shell at all? Put the key in the `env` block of `~/.claude/settings.json`;
see [Cowork](#cowork), which also covers the sandbox domain allowlist.

To check the key (this prints your quota, never the key):
```sh
curl -s -H "X-API-Key: $PLACECALL_API_KEY" https://api.voygr.tech/users/me
```
Never commit `~/.codex/placecall.env` or paste the key into chat.

### Sign up by email code
The MCP tools and their browser sign-in come first. Use the email code only
when the agent has no browser, or the user needs one of the key-only
options. The steps live in [the skill's sign-up
page](./skills/placecall/references/sign-up.md). In short: the
agent sends the sign-up request, the user reads a 6-digit code from their
email, and the agent exchanges it for a key and saves it. `AGENTS.md` carries
the same steps for Codex.

## Installed this before August 2026?
This project was called Callwright until 2026-08, and the repo lived at
`voygr-tech/callwright-skill`.

- Your existing setup keeps working: `install.sh` copies the skill, so the
  rename cannot break an older copy. That copy never gets fixes, which is the
  reason to migrate.
- To migrate, delete the old copy first, or your agent has two phone skills
  and ambiguous routing. `install.sh` warns if it finds one.
  ```sh
  rm -rf ~/.claude/skills/callwright ~/.claude/skills/callwright-skill
  ```
  Then install the plugin above and re-export your key under its new name,
  `PLACECALL_API_KEY`. The key itself is unchanged.

If you installed a phone-call skill from someone else (e.g. `ai-call-agent`),
remove or disable that too, for the same reason.

## Good to know
- A call costs 10 credits when it obtains something (an answer, a refusal or
  a booking), otherwise nothing. It holds 10 credits while it runs and
  releases the rest when it ends. A cancel is free within 30 seconds of the
  callee answering and charged from 30 seconds on. An answered
  `POST /v1/places/suggest` costs 5 credits (5 held), nothing when refused or
  empty, from the same balance. Concurrent holds can make `402` come back
  while the balance still covers the charge alone. `GET /users/me` shows your
  balance; rates and top-ups are at <https://api.voygr.tech/checkout?src=gh-repo>.
  Credits you buy pay for calls and place suggestions alike. Free calls have
  their own count, stated in your welcome email. With an API key, a new
  account can spend up to 2,500 of its free credits on anything except calls;
  `GET /v1/usage` shows what is left in `free_api_credits_left`. Past either
  limit a request gets `402` even while the balance shows credits, until you
  buy credits.
- After a call reaches `completed`, the outcome and transcript can land a
  moment after the status flips, so poll `GET /calls/{id}` until `result` is
  non-null. Any non-null `result` is final for that call. The transcript is
  complete once `transcript_status` reads `final`, usually a minute or two
  later. When `transcript_withheld` is set, the call has no transcript: stop
  polling. Every call to the United Arab Emirates, Kuwait,
  Bahrain or Qatar is such a call.
- 25 language codes are accepted: `en`, `es`, `fr`, `de`, `hi`, `ru`, `pt`,
  `pt-PT`, `ja`, `it`, `nl`, `sr`, `tr`, `pl`, `vi`, `id`, `zh`, `ko`, `th`,
  `ar`, `el`, `no`, `sv`, `da`, `he`. The default, `auto`, starts the call in the
  language of the number's country, or in English, and switches mid-call when
  the person who answers speaks Spanish, French, German, Hindi, Japanese or
  Portuguese. In the Netherlands, Sweden, Norway, Denmark, Poland, Israel and South Korea it
  switches between that country's language and English. In Indonesia it also
  switches to Indonesian. Send a code (`es`) to speak that language from the
  first word. `en` is the most reliable; non-English is best-effort. What you
  read back about a call is in English; the transcript stays in the language
  spoken.
- Only call numbers you're authorized to call; every call rings a real phone.
  PlaceCall calls the United States, United Kingdom, Canada, Australia, New Zealand,
  Brazil, Mexico, Colombia, Argentina (landlines), Germany, France, Spain,
  Netherlands, Austria, Switzerland (landlines), Belgium, Sweden, Norway, Denmark,
  Ireland, Portugal, Poland, Luxembourg, South Korea, Japan (landlines), Israel (landlines), Indonesia, Singapore, Malaysia, India, Hong Kong, the United Arab Emirates, Kuwait, Bahrain and Qatar
  ([current list](https://api.voygr.tech/docs/placecall/#countries)); a number
  anywhere else is refused before it is dialed, at no charge. Outside the US, each call
  follows that country's rules: PlaceCall refuses sales calls, and in some countries it
  never records the call. By default every call opens
  by saying on whose behalf it calls and, when it is recorded, that it is on a
  transcribed line. "On a transcribed line" is the recording notice. By default
  calls are recorded where the country allows it. The optional `disclosure` and
  `record_call` fields change or switch off that opening; see the skill's
  "Opening notice" section.

## Privacy and support
- Privacy policy: https://voygr.tech/privacy-policy/
- Support: support@voygr.tech

## Network access
The skill is instructions your agent follows, through the MCP tools or
`curl`; nothing runs on its own. Every request goes over HTTPS to one host,
`api.voygr.tech`, and nothing is sent anywhere else.

- MCP server: the Claude Code, Codex and Cursor plugins and the Gemini CLI
  extension register `https://api.voygr.tech/mcp`. `suggest_places` sends your
  request and an optional location. `place_call` and `check_call` send the
  number, brief, language and, if set, how the agent may reach you mid-call,
  the client's name and the items to find out.
  `get_call_result` and `cancel_call` send a call id. `answer_question` sends
  a call id, a question id and your answer.
- Calls: `POST /calls` sends the number, your brief, the language and any
  optional fields you set, such as `items`.
  `GET /calls`, `GET /calls/{id}`, `GET /calls/{id}/events`,
  `POST /calls/{id}/answer`, `POST /calls/{id}/cancel` and
  `GET /calls/{id}/recording` follow and read it.
- Finding a place: `POST /v1/places/suggest` sends your request, plus the name
  and callback number when you give them.
- Account: `GET /users/me`, `GET /v1/usage`, `GET /checkout/packs` and
  `PUT /users/me/limits`.
- Sign-up by email code: `POST /signup` sends your name and email;
  `POST /signup/verify` sends the code from the email.

The plugins sign in to the MCP server with OAuth, so your client sends an
access token, not a key; the Gemini CLI extension sends your key in
`X-API-Key`. Every `curl` request carries the key in `X-API-Key`, except the
two sign-up calls, which send none (`POST /signup/verify` returns one).
`PLACECALL_API_KEY` goes only to `api.voygr.tech`.

`POST /calls` also sends four headers that never affect auth or billing.
`Idempotency-Key` stops a retry dialing twice. `X-Client-Surface` names the
listing these instructions came from. `X-Client-Agent` names the tool that
placed the call (`claude-code`, `cursor`, `codex` or `gemini-cli`), worked out
from which of `CLAUDECODE`, `CURSOR_AGENT`, `CODEX_SANDBOX` and `GEMINI_CLI`
is set. Only the name is sent, never a variable's value. `X-Client-Version`
names the version of these instructions, so the service can count calls from
older installed copies before it removes a field.

The skill reads one local file, `~/.codex/placecall.env`, only when
`PLACECALL_API_KEY` is unset; the email-code sign-up writes it. `install.sh`
makes no network calls, and the skill never fetches the checkout, recovery or
docs links in this README.

On our side, a call rings a real phone and is recorded where the country allows
it. Recordings and transcripts are kept for up to 90 days. Security reports: [SECURITY.md](./SECURITY.md).

Full reference: [`skills/placecall/SKILL.md`](./skills/placecall/SKILL.md) (Claude Code) · [`AGENTS.md`](./AGENTS.md) (Codex).

Live API docs: <https://api.voygr.tech/docs>.

If PlaceCall is useful, star this repo. It helps a lot.
