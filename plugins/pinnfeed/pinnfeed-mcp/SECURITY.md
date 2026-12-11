# Security

Report a security problem to support@pinnfeed.io. Please don't open a public issue for it.

The PinnFeed MCP server at `https://pinnfeed.io/mcp` is read-only: its tools return odds data and account usage for the key that calls them, and they take no files or other credentials.

This repository only packages configuration: plugin manifests, the server address and a skill file. It holds no code that runs on your machine and no secrets. Your API key is read from the `PINNFEED_API_KEY` environment variable; never paste it into a chat or commit it. If a key leaks, revoke it from the PinnFeed dashboard.
