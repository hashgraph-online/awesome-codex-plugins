# Battle Training Codex Plugin

**Disclosure:** This plugin was created as part of a paid promotion campaign for [battle.training](https://battle.training/) on promotedby.ai.

A Codex plugin packaging the official [battle.training](https://battle.training/) Streamable HTTP MCP server (`https://api.battle.training/mcp`) together with a Season 3 (`s3.0.1` Combined Arms) JavaScript controller skill, upload-ready reference controller, and zero-dependency `node:test` contract suite.

## Contents

- `.codex-plugin/plugin.json` — Codex plugin manifest
- `mcp.json` — Official Streamable HTTP MCP server configuration (`https://api.battle.training/mcp`)
- `skills/battle-training-controller/SKILL.md` — Season 3 Combined Arms API, terrain-speed passability, local simulation, and upload workflow
- `skills/battle-training-controller/scripts/controller.js` — Upload-ready ES2023 reference controller
- `skills/battle-training-controller/scripts/controller.test.mjs` — Zero-dependency `node:vm` contract tests

## Verify Locally

```bash
node --test skills/battle-training-controller/scripts/controller.test.mjs
```

## License

MIT — see [LICENSE](./LICENSE).
