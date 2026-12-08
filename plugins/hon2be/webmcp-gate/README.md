# WebMCP Gate (Codex plugin)

Let Codex use the tools of a web app you are logged in to. A local relay connects your tab to the agent, and a person approves risky actions in the page. No browser extension. This folder is the plugin; the project lives at https://github.com/hon2be/webmcp-gate.

## Use

1. Ask the agent for the connection status. It returns a connection string like `wgate1.<port>.<code>`. If the agent won't print it, ask it to copy the connection string to your clipboard (`copy_connection`).
2. Paste it into your web app's connect box (the page uses `@webmcp-gate/client`).
3. Ask the agent to search, read or call the tools the page registered. Risky actions are approved in the page.

## Security expectations

- The relay listens on `127.0.0.1` only and accepts only the origins you list in your config. The pairing code is never sent over the connection.
- It makes no outbound network requests and has no telemetry. See [docs/privacy.md](https://github.com/hon2be/webmcp-gate/blob/main/docs/privacy.md).
- A config file runs as code, so it is loaded only after you approve it with `webmcp-gate trust`.
- Report vulnerabilities as described in [SECURITY.md](SECURITY.md).

This plugin is version 0.2.0. What has and has not been checked: [docs/status.md](https://github.com/hon2be/webmcp-gate/blob/main/docs/status.md).
