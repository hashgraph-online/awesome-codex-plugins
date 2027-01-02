# Setup and API fallback

## Existing MCP connection

The creation server is `https://mcp.magichour.ai/`. Discover tools, call `ping`, then use `get_account_info` before the first paid job to check actual API authorization. Discovery can work without credentials. A missing bearer token produces `Authentication required`; an invalid token can still receive `pong` from `ping` while the account read returns `401`. Do not reinstall skills to fix a credential error or treat `pong` alone as authenticated readiness.

For client-specific authentication, follow the maintained [MCP user guide](https://github.com/magichourhq/magic-hour-mcp/blob/main/user.md). For Claude's custom connector, add the creation endpoint, select **Connect**, sign in to Magic Hour and select **Allow**; the connector's API key is created automatically. Do not ask the user to create or paste a key for that authorization flow. API-key bearer authentication remains available in compatible clients, including the Codex CLI setup below.

For Codex CLI, with `MAGIC_HOUR_API_KEY` already set securely in the shell used to launch Codex:

```sh
codex mcp add magic-hour --url https://mcp.magichour.ai/ --bearer-token-env-var MAGIC_HOUR_API_KEY
```

Restart the client session if the new tools are not discovered. Follow the user's configuration scope and preserve unrelated MCP servers.

## Use the Magic Hour CLI (`mh`)

When working in a terminal with shell access and MCP tools are not connected (or shell execution is preferred), use the official [Magic Hour CLI](https://github.com/magichourhq/magic-hour-cli):

```sh
brew install magichourhq/tap/mh
mh login
mh whoami
```

Without Homebrew, ask the user to follow the [Scoop or checksum-verified release steps](https://github.com/magichourhq/magic-hour-cli#install).

`mh whoami` checks the active account, tier, and credit balance. For non-interactive runs, set `MAGIC_HOUR_API_KEY` in the environment; never print keys or paste them in chat.

Core verified commands:

- Estimate credits: `mh image estimate --tool <tool> ...`, `mh video estimate --tool <tool> ...`, `mh audio estimate --tool <tool> ...` (add `--format json` for machine-readable `estimated_credits`)
- Generate or edit images: `mh image generate --prompt "..." --output out.png`, `mh image edit --image input.png --prompt "..." --output edited.png`
- Generate video from text or an image: `mh video generate --prompt "..." --aspect-ratio 16:9`, `mh video generate --image photo.png --prompt "..." --duration 5`

Local paths passed to `--image` upload automatically, and `mh` waits for completion and downloads outputs without overwriting existing files.

## Use the API without MCP

The base URL is `https://api.magichour.ai`. Read the [current OpenAPI document](https://docs.magichour.ai/api-reference/openapi.json) for the exact request schema and send API requests with `Authorization: Bearer` using the environment value. Keep credentials on the server or local runtime, never in a browser bundle.

Prefer the official [Python SDK](https://github.com/magichourhq/magic-hour-python) or [Node SDK](https://github.com/magichourhq/magic-hour-node) already used by the project. Their `generate` helpers handle supported uploads, polling, and downloads. Consult the installed SDK's current signature before using it.

For direct HTTPS, the lifecycle is:

1. Upload inputs when required: `POST /v1/files/upload-urls`, then `PUT` the bytes to the returned URL.
2. Submit one job using the desired generation endpoint, such as `POST /v1/ai-image-generator` or `POST /v1/image-to-video`.
3. Retain the returned `id` and poll `GET /v1/image-projects/{id}`, `GET /v1/video-projects/{id}`, or `GET /v1/audio-projects/{id}` as appropriate.
4. On `complete`, use `downloads` to retrieve the output. Stop on `error` or `canceled`. Bound polling by time and respect rate limits.

Do not retry a creation POST automatically after an ambiguous network failure. Retry or resume retrieval of a known job instead. Do not claim that an idempotency header is supported unless the current API documents it.

Useful maintained references:

- [Create an API key](https://magichour.ai/developer?tab=api-keys)
- [Quick start](https://docs.magichour.ai/get-started/quick-start)
- [Inputs and outputs](https://docs.magichour.ai/integration/inputs-and-outputs)
- [Postman collection](https://docs.magichour.ai/integration/postman)
- [API pricing and calculator](https://magichour.ai/api)
