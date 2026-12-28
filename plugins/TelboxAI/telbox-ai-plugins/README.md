# Telbox AI for Codex

Talk to Codex from your phone. This plugin connects Codex to the **Telbox** app, so Codex can post milestone updates to a Codex chat on your phone, wait for your choice on a card, and ask for your approval on your phone before risky commands such as deploys, schema drops or force pushes.

## Requirements

- Node.js (to start the launcher) and Python 3.10 or newer on `PATH`. The bridge uses only the standard library.
- The Telbox app on your phone (iOS or Android) and a Telbox account.

## Connect your phone

Sign in to the [Telbox mobile app](https://telbox.ai/download/) with a free account. If you still need the plugin, [open the Codex install guide](https://telbox.ai/integrations/coding-bridge/?utm_source=github&utm_medium=readme&utm_campaign=coding_agents&utm_content=codex_setup#install-codex).

Telbox includes text check-ins and replies on its free plan. Codex plugin access depends on your ChatGPT plan and workspace permissions. [OpenAI’s plugin access guide](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)

1. In a new Codex chat on your computer, ask “Show me the Telbox phone connection code.”
2. If Codex shows a QR code, open Telbox on your phone and go to **Settings → Profile**. Tap **My devices** on iPhone or **Linked devices** on Android, then **Link a device**. On Android, tap **Scan QR code**. If Codex shows a link, open it on your phone. If it opens in your browser, tap **Open in the Telbox app**. Review the request you started and check that the code matches before you tap **Allow**.
3. After you tap **Allow**, ask Codex “Check my Telbox connection.” You can reopen Codex first if you closed it. If Codex asks to run the Telbox status check, approve that request to finish linking. If the code expired, ask Codex “Show me a new Telbox phone connection code.”

Still disconnected? [Follow the connection troubleshooting steps](https://telbox.ai/integrations/coding-bridge/?utm_source=github&utm_medium=readme&utm_campaign=coding_agents&utm_content=codex_recovery#connect).

## Try one phone reply

In your Codex chat, ask:

> Send me a Telbox card asking whether to summarize my current changes or stop. Give me two choices: 1 for “Summarize” and 2 for “Stop”. Wait for my reply.

Open the **Codex** conversation in Telbox and tap **Summarize** on the card. Back at your computer, look for the summary in the same Codex chat.

If several Codex chats have sent updates, use **Reply** on the message you want to answer. The reply returns to the chat that posted that message. By default, a plain note follows the latest known update at the time you sent it. You can set unsolicited notes to start a new chat.

## Tools

- `telbox_connect`, `telbox_status`: sign in and check the connection.
- `telbox_configure_checkin`: choose silent, card or walkie check-ins.
- `telbox_checkin`: post a milestone, optionally waiting for your reply. A question left unanswered can ring you (below).
- `telbox_request_approval`: ask for your OK on your phone before a risky step. With `ring: true` it can also ring you (below). Codex waits for your answer because it is told to; the plugin cannot stop a command in Codex. Keep Codex's own permission settings on for that.
- `telbox_draft_message`: prepare a draft for a chat you picked; nothing is sent until you approve it in Telbox.

## Rings (Telbox 2.2 or later)

When Codex has waited about a minute for your answer to a question or an approval, it can ring your phone once with a Telbox call. You can also ask Codex to call you with a summary. Answer, and an AI voice reads the request to you: answer questions and approve simple low- and medium-risk steps by voice, and tap to approve everything else. It rings only if you turned on **Can ring me** for this agent in Telbox (**Settings → Connected apps**), for the risk levels and quiet hours you chose. A question counts as medium risk. The Free plan includes 3 answered one-minute calls a month; paid plans include more. If your account can't be rung yet, the card simply waits in the chat. A missed call leaves the request in the chat.

## Data

The plugin sends the check-ins, approval requests and replies you see in the chat to your Telbox account at `api.telbox.ai`. When you answer a ring, the request's text and what you say on the call go to our AI provider, Google (Gemini API), so the voice can talk with you. It stores its sign-in token in `~/.config/telbox-coding/` with owner-only permissions. Privacy policy: https://telbox.ai/privacy. Terms: https://telbox.ai/terms.

## Messages from your phone

Codex must be open on your computer. After an update of this plugin, quit and reopen Codex.

A message you send to Codex in Telbox starts in the chat it belongs to, in that chat's own folder and with that chat's own permissions. If the chat is busy, Codex takes the message after its current step. Several messages start in the order you sent them. A message turns **Read** in Telbox once Codex has started on it. If it cannot start, the Telbox chat says so and what you can do, and it does not start by itself later. The same goes for a message that waited longer than 24 hours.

A check mark on your message means Codex completed the turn it started. If the turn fails, the Telbox chat says so with a sound, and there is no check mark. If you stop it yourself, there is neither.

A step that needs your OK in the Codex window is skipped while no window is open, and the Telbox chat says that too. While the chat is open in a Codex window, Codex waits there for your OK, and the plugin cannot see that. When nothing has happened in that chat for about 5 minutes, the Telbox chat says that Codex has gone quiet and may be waiting for you. Open that chat to check.

## Good to know

- If you use two computers with the same Telbox account, keep Codex open on only one of them while you answer from your phone. The other one can take your message.
- If you close Codex at the moment it fetches your messages, Telbox can ask you to send a message again.

## Recover a saved phone reply

On the computer running Codex, open a terminal in the Telbox plugin folder containing `bin/launch.mjs`.
Run `node bin/launch.mjs recover-codex --list` to see which chats have saved replies.
Then run `node bin/launch.mjs recover-codex --conversation-id YOUR_CHAT_ID`
for the intended chat. Use `--unaddressed` for a reply with no chat listed.
Check the original chat before copying an unconfirmed reply into it.

The plugin keeps the text of unconfirmed replies in its private local data
folder until delivery is confirmed, you discard the saved copy, or you sign out.
Viewing a saved reply leaves it in place and sends no Read receipt. After you
inspect one, run `node bin/launch.mjs recover-codex --discard YOUR_MESSAGE_ID`
to remove its local recovery copy.

## License

MIT. See `LICENSE`.
