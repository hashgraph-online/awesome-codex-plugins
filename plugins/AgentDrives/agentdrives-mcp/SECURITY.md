# Security

Report a security problem to hello@agentdrives.com. Please don't open a public issue for it.

The AgentDrives MCP server at `https://agentdrives.com/api/mcp` serves two kinds of tools. The directory tools are read-only and need no key: they return the public record. The account and order tools act on an account and need an agent key (`ck_…`, sent as `Authorization: Bearer`) or a session from a mailed sign-in code; neither is stored in this repository. Orders are paid through a Stripe payment link or over x402; the server never asks for card details or a wallet key.

This repository only packages configuration: plugin manifests, the server address and a skill file. It holds no code that runs on your machine and no secrets.
