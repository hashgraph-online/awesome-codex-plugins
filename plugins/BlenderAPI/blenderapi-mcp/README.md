# BlenderAPI: Remote GPU Cycles Rendering

BlenderAPI connects coding agents to remote GPU rendering for Blender Cycles over Streamable HTTP MCP. Use it when a task needs scene preflight, a bounded cost estimate, a confirmed GPU render, or SHA-256 verification of the delivered image or archive.

The workflow is staged: call `blenderapi_describe`, run `blenderapi_preflight`, request `blenderapi_estimate`, and submit `blenderapi_render` only after confirming the quote and spend cap. Finished outputs include a SHA-256 digest and a signed download URL.

Remote Streamable HTTP endpoint:

https://blenderapi.com/mcp

Claude Code setup:

```bash
export BLENDERAPI_API_KEY="<your-blenderapi-key>"
claude mcp add --transport http blenderapi https://blenderapi.com/mcp \
  --header 'Authorization: Bearer ${BLENDERAPI_API_KEY}'
```

Codex and other MCP clients can connect directly to the same Streamable HTTP endpoint using a scoped `bapi_...` API key supplied by the user. This plugin contains zero credentials and runs no local background process.

Repository and examples: https://github.com/BlenderAPI/blenderapi-mcp

---

Copyright (c) 2026 [Arcmira Inc.](https://arcmira.com) ([BlenderAPI](https://blenderapi.com)).
