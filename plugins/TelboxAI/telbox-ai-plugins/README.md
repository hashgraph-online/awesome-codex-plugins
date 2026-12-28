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
- `telbox_checkin`: post a milestone, optionally waiting for your reply.
- `telbox_request_approval`: hold a risky step until you approve it on your phone.
- `telbox_draft_message`: prepare a draft for a chat you picked; nothing is sent until you approve it in Telbox.

## Data

The plugin sends the check-ins, approval requests and replies you see in the chat to your Telbox account at `api.telbox.ai`. It stores its sign-in token in `~/.config/telbox-coding/` with owner-only permissions. Privacy policy: https://telbox.ai/privacy. Terms: https://telbox.ai/terms.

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

If the standalone Codex CLI rejects the model used by your desktop app, set
`TELBOX_CODEX_MODEL` to a model available to the CLI's signed-in account in the
Telbox MCP server's environment. This applies only to turns started from Telbox.

## License

MIT. See `LICENSE`.
