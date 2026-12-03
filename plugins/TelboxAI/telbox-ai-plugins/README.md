# Telbox AI for Codex

Talk to Codex from your phone. This plugin connects Codex to the **Telbox** app, so Codex can post milestone updates to a Codex chat on your phone, wait for your choice on a card, and ask for your approval on your phone before risky commands such as deploys, schema drops or force pushes.

## Requirements

- Node.js (to start the launcher) and Python 3.10 or newer on `PATH`. The bridge uses only the standard library.
- The Telbox app on your phone (iOS or Android) and a Telbox account.

## Connect your phone

Sign in to the [Telbox mobile app](https://telbox.ai/download/) with a free account. If you still need the plugin, [open the Codex install guide](https://telbox.ai/integrations/coding-bridge/?utm_source=github&utm_medium=readme&utm_campaign=coding_agents&utm_content=codex_setup#install-codex).

Telbox includes text check-ins and replies on its free plan. Codex plugin access depends on your ChatGPT plan and workspace permissions. [OpenAI’s plugin access guide](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)

1. Ask Codex: “Connect my Telbox account. Use `telbox_connect` with `wait_for_approval=true` and wait for me to approve it.”
2. In Telbox, open **Settings → Profile**. Tap **My devices** on iPhone or **Linked devices** on Android, then **Link a device**. Scan the QR code, review the request and tap **Allow**. You can also open the link below the QR code in a browser.
3. Keep the coding chat open until Codex confirms the connection. If you approved but it still says disconnected, [follow the connection steps](https://telbox.ai/integrations/coding-bridge/?utm_source=github&utm_medium=readme&utm_campaign=coding_agents&utm_content=codex_recovery#connect).

## Try one phone reply

In your Codex chat, ask:

> Send me a Telbox card asking whether to summarize my current changes or stop. Give me two choices: 1 for “Summarize” and 2 for “Stop”. Wait for my reply.

Open the **Codex** conversation in Telbox and tap **Summarize** on the card. Back at your computer, look for the summary in the same Codex chat.

## Tools

- `telbox_connect`, `telbox_status`: sign in and check the connection.
- `telbox_configure_checkin`: choose silent, card or walkie check-ins.
- `telbox_checkin`: post a milestone, optionally waiting for your reply.
- `telbox_request_approval`: hold a risky step until you approve it on your phone.

## Data

The plugin sends the check-ins, approval requests and replies you see in the chat to your Telbox account at `api.telbox.ai`. It stores its sign-in token in `~/.config/telbox-coding/` with owner-only permissions. Privacy policy: https://telbox.ai/privacy. Terms: https://telbox.ai/terms.

## License

MIT. See `LICENSE`.
