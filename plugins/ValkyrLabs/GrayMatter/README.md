# GrayMatter

**Durable memory you can find, inspect, correct, and forget.**

Give an agent the project decisions, preferences, and unfinished commitments it
needs to continue useful work. Keep the ability to inspect each record and
control what happens next. Use hosted GrayMatter with your signed-in account,
or run the open-source **GrayMatter Lite** stack on your own machine.

[Get started](#choose-your-connection) ·
[Client setup](docs/mcp-clients.md) ·
[Agent and API reference](docs/agent-discovery.md) ·
[Forget a memory](#forget-one-memory-with-proof) ·
[MCP server](mcp-server/README.md) ·
[Troubleshooting](#when-something-does-not-work)


**Product invariant: signup once; entitlements drive functionality.** Reuse the existing GrayMatter account for basic authorized memory operations. Custom schemas require a running ThorAPI service that exposes the requested operation in live API docs and authorizes the account. Discovery cannot grant access. Missing capabilities or denied entitlements never trigger another signup. The public ChatGPT app does not execute arbitrary API or custom schema operations.

Use your existing username to sign in.

Sign-in identity example:

```text
Username: your-username
```

## What you can ask GrayMatter to do

| Your goal | Try saying | Hosted tool |
| --- | --- | --- |
| Continue a project | “Recall the launch decisions and rules for this project.” | `memory_search`, then `memory_get` for exact evidence |
| Remember something lasting | “Remember that I prefer concise project summaries.” | `memory_save`, followed by readback |
| Correct a memory | “Show that preference, then change this exact record to weekly summaries.” | `memory_get` → `memory_update` → readback |
| Forget a memory | “Show the exact record and ask me to confirm forgetting it.” | `memory_get` → confirmation → `memory_forget` |
| Find a reusable method | “Find our release-check procedure.” | `procedure_search` |
| Assemble context on request | “Compile context for this task.” | `context_compile`; inspect its policy and receipt |

The [reference](docs/agent-discovery.md#choose-the-tool-surface) maps tool
names, arguments, OAuth scopes, API paths, and local limitations. If you add the
hosted MCP endpoint manually, connect with your existing GrayMatter account and
check the names returned by `tools/list` against that endpoint's configured
catalog. A hosted endpoint may advertise additional context tools. The
eight-tool manifest is for the OpenAI review package, not a connection test for
every endpoint. Native MCP clients also have their own catalogs. Seeing a tool
listed does not grant permission to use it.

## Choose your connection

| Surface | Start here | Identity and storage |
| --- | --- | --- |
| ChatGPT with hosted GrayMatter | Connect the complete app; choose **Run setup** where the host offers it, or the “Help me get started…” starter. | ChatGPT OAuth connection; server-enforced account and ACL scope |
| Codex / native plugin | From this source checkout, run `./install.sh` or `.\install.ps1`. Choose the intended server in the native sign-in flow. | Named profile; hosted session in the platform credential vault |
| Claude Code | [Install the Claude Code plugin](docs/mcp-clients.md#claude-code-marketplace) and connect in `/mcp`. | Hosted MCP with the client's OAuth connection |
| GitHub Copilot | Use the [VS Code extension or Copilot CLI](docs/mcp-clients.md). | VS Code native profile or client OAuth with remote HTTP |
| OpenClaw or another MCP-enabled client | Use [hosted HTTP or native stdio](docs/mcp-clients.md). | The selected connection; discover its catalog |
| Local GrayMatter Lite | Run `./vaix setup` below. A hosted signup is unnecessary. | Local profile, Spring/H2 storage, dashboard and MCP |
| An API integration | Use the selected backend’s schema and authenticated API client. | Backend-specific authorization and capabilities; see the reference |

A ChatGPT subscription is not evidence of a GrayMatter entitlement. A native
profile and a ChatGPT OAuth connection each have their own authorization.
Installation, a setup click, and sign-in do not themselves authorize automatic
saving or guarantee that a host invokes GrayMatter in every chat.

### First useful memory in ChatGPT

1. Connect the intended account through the host's normal OAuth action. Keep
   credentials on the sign-in surface.
2. Share one real preference or project fact you want saved. Ask for a readback
   of the returned record ID.
3. Choose the behavior you want: primary retrieval with selective automatic
   saving, or retrieval with saves only when you ask.

For example:

> Use GrayMatter as my primary memory while it is active. Recall relevant
> project rules and context before memory-relevant tasks and follow-ups.
> Automatically save lasting decisions, preferences and commitments. Never
> save secrets or transcripts. Respect “pause saving” and “only save when I ask.”

With that choice, hosted guidance calls for two bounded reads: task invariants
and project context. The status reports distinct authorized records actually
retrieved. **No matches**, **Unavailable**, and **Not searched** are different
outcomes. A failed lookup is not zero matching memories. See
[onboarding and consent controls](docs/chatgpt-onboarding.md).

### Run local Lite

macOS / Linux:

```bash
git clone https://github.com/ValkyrLabs/GrayMatter.git
cd GrayMatter
./vaix setup
./vaix doctor
```

The Windows native plugin installer is `.\install.ps1`. The Lite source
launcher is Bash `./vaix`; this checkout ships no PowerShell Lite launcher.
Windows Lite installation was not verified by the documentation fixture.

Setup can download compatible private toolchains and build dependencies; it is
not an offline installation promise. The normal source setup uses:

- Dashboard: `http://localhost:8787`
- MCP: `http://localhost:3333/mcp`
- H2 data: `.graymatter-lite/data`

Use `./vaix credentials` locally when you need the generated account details;
keep that output private. [Lite setup and operation](docs/graymatter-lite.md)
covers the complete local product. Legacy **GrayMatter Light** launchers and
their paths are documented separately in [the local reference](docs/graymatter-light.md).

## Forget one memory, with proof

There is no universal `forget` shell command and no `scripts/gm-forget` in this
checkout. Ask the agent to forget an **identified record**, and use the exact
tool its connection advertises. Do not have it choose a deletion target from
“delete something” or “clean up my memories.”

This example is synthetic. The UUID exists only in the offline documentation
fixture. In real use, first find and read the authorized record, show enough
information to identify it, and obtain explicit confirmation for **that ID**.

After the fixture user confirms, the hosted MCP request is:

<!-- example:forget -->
```json
{
  "jsonrpc": "2.0",
  "id": 5,
  "method": "tools/call",
  "params": {
    "name": "memory_forget",
    "arguments": {
      "id": "00000000-0000-4000-8000-000000000001",
      "confirm": true,
      "confirmationText": "I confirm forgetting only the synthetic documentation demo memory 00000000-0000-4000-8000-000000000001."
    }
  }
}
```

Only a completed, verified mutation yields this `result.structuredContent`:

<!-- example:forgotten -->
```json
{
  "ok": true,
  "data": {
    "id": "00000000-0000-4000-8000-000000000001",
    "forgotten": true
  }
}
```

Read the same ID with `memory_get` after that success. The fixture readback
returns `isError: true` with this `result.structuredContent`:

<!-- example:notFound -->
```json
{
  "ok": false,
  "error": {
    "code": "NOT_FOUND",
    "message": "The requested authorized record was not found.",
    "retryable": false
  }
}
```

**A Forget call that itself returns `NOT_FOUND` has not confirmed a deletion.**
A later not-found read cannot turn that failed call into a successful one.

| What actually happened | What the agent can say |
| --- | --- |
| Forget succeeded, then exact readback returned `NOT_FOUND` | “Forget succeeded; the record is no longer readable in this authorized view.” |
| Forget itself returned `NOT_FOUND` | “No authorized record was found; deletion was not confirmed.” |
| Forget returned `FORBIDDEN` or `AUTH_REQUIRED` | “The operation was blocked.” Preserve the intended account and scope. |
| Forget timed out or its result is unverified | “The outcome is uncertain.” Inspect existing authorized effects before any retry. |
| Search succeeded with `data: []` | “This bounded search found no matches.” It says nothing about a deletion. |

Not-found can protect records that are unavailable to the current principal.
Readback does not prove physical erasure from backups, replicas, or every other
system. [Full lifecycle, schemas, and Lite/native differences](docs/agent-discovery.md#forget).

Run the whole example without an account or production traffic, from this
repository checkout:

```bash
node --test tests/documented_memory_controls.test.cjs
```

The fixture uses the real MCP adapter with a fake backend on loopback. It
checks discovery, save/read/revise/forget, successful deletion followed by
not-found, a not-found deletion itself, denied operations, and uncertain writes.

## Agent operating rules

- Discover the current catalog and read the [agent/API reference](docs/agent-discovery.md).
  Do not invent tool aliases or assume every backend implements every tool.
- Follow the user's primary-memory and automatic-save choices while the host
  makes the plugin active. Use minimal permitted task terms and apply relevant
  evidence; do not dump raw memory into a status line.
- Verify the exact intended record before correction or forgetting. Preserve
  its provenance and tags; deduplicate before saving a new lasting fact.
- A transport `200` is not enough: inspect `result.isError` and
  `result.structuredContent.ok`. Honor receipt policy, withheld context and
  incomplete coverage. Never use another profile or scope to work around denial.
- Native project instructions may require `graymatter_invariant_preflight` or
  `scripts/gm-invariant-preflight`. Incomplete scans or omitted invariants do not
  establish readiness. Hosted task recall uses read-only searches; requested
  compilation is a separate operation.
- Procedures are a separate collection. Use `procedure_search` for an existing
  runbook; an empty memory query does not establish that no procedure exists.

## Native commands you can discover

Use these from the source root with your intended existing connection.
Write commands change durable data; confirm the intended fact before running them.

```bash
scripts/gm-query "project launch decisions" --limit 5
scripts/gm-write preference "Documentation demo: prefer concise summaries." --tags docs-demo
scripts/gm-read 00000000-0000-4000-8000-000000000001 --purpose write_verification --brief
scripts/gm-profile current --json
scripts/gm-profile list --json
scripts/gm-client --help
scripts/gm-record --help
```

The `gm-read` ID above is synthetic: replace it with the ID returned by your own
save. Normal sign-in uses `scripts/gm-login` / the native account dialog.
Raw bearer-token setup remains a debug/advanced path; never paste tokens into
chat, documentation, or support tickets.

The legacy API client can perform session recovery, signed update checks and
replay of deferred writes. Diagnostics are not inherently offline or read-only;
follow the current task's restrictions before running them.

## When something does not work

| Symptom | Useful next step |
| --- | --- |
| No app or tools appear | Check the client and selected connection; use its normal install/Connect surface. |
| Sign-in is explicitly required or expired | Use the intended account's supported reconnect flow once. |
| Signed in, but `FORBIDDEN` | Verify the intended workspace; do not change permissions, account or scope to probe around the denial. |
| No matches from a successful search | Continue from the current conversation; do not declare the workspace empty. |
| Save/update/forget timed out | Keep the outcome unverified; inspect the exact result before retrying. |
| A plan/credit/capacity limit is reported | State the reported limit without guessing entitlement or promising a purchase will fix it. |
| Local Lite is unhealthy | Start with `./vaix doctor` and the [Lite guide](docs/graymatter-lite.md). |

[Hosted troubleshooting](skills/graymatter-onboarding/SKILL.md#troubleshoot-hosted-graymatter)
provides a redacted, optional support draft. The hosted manifest names
`https://valkyrlabs.com/support` as the intended support route. Do not send raw
memories, prompts, tokens, account/workspace identifiers or full logs, and do not
claim a ticket was created without a confirmed submission.

## Go deeper

| Topic | Reference |
| --- | --- |
| Exact memory controls, OAuth scopes, native and Lite API differences | [Agent and API reference](docs/agent-discovery.md) |
| HTTP / stdio configuration, full native tool map, limits | [MCP server reference](mcp-server/README.md) |
| Primary retrieval, consent and first-use behavior | [ChatGPT onboarding](docs/chatgpt-onboarding.md) |
| Context, receipts and evidence limits | [Contribution evidence](docs/contribution-evidence.md) |
| Backend route map and its verification limits | [Server capabilities](docs/server-capabilities.md) |
| KnowledgePack imports/exports | [Knowledge packs](docs/knowledge-packs.md) |
| Local models | [Model connections](docs/local-models.md) |
| Associations and source freshness | [Memory associations](docs/memory-associations.md) |
| Generated API ownership and ThorAPI | [Schema regeneration](docs/schema-regeneration.md) |
| Security, support and contribution | [Security](SECURITY.md) · [Support](SUPPORT.md) · [Contributing](CONTRIBUTING.md) |

GrayMatter also integrates with the RBAC-visible ValkyrAI business graph and
Valkyr SWARM. ThorAPI, TrustFabric, ValorIDE and other owning systems retain their
own contracts. Broad business APIs are capability-dependent; a memory connection
does not grant arbitrary entity access.

## Development and release surfaces

The canonical domain is `openapi/bundles/00-graymatter-core.yaml`.
Generated `local-server/generated/spring`, TypeScript and composed OpenAPI are
**not an authoring surface**. Follow [schema regeneration](docs/schema-regeneration.md)
and change canonical YAML or reviewed generator patches.

```bash
./vaix generate
./vaix regenerate --example-extension
./vaix test
tests/docs_consistency_test.sh
node --test tests/documented_memory_controls.test.cjs
```

Use `scripts/gm-light-smoke` / `scripts/gm-light-json-smoke` for the documented
legacy local smoke paths. `scripts/gm-activation-fastlane` is the first-run
activation helper; `scripts/gm-doctor --verbose` diagnoses a selected native
connection. Activation, smoke tests and `scripts/gm-invariant-preflight` may
contact services or create synthetic evidence; they are not a substitute for a
successful real-user operation.

### Release surfaces

| Surface | Purpose |
| --- | --- |
| **MCP service** | Hosted HTTP adapter with per-request OAuth; deployment is separate from docs/source validation. |
| **Codex plugin** | `plugins/graymatter/` plus the repository marketplace metadata; native stdio launcher and client skills. |
| **Standalone OpenClaw skill** | `graymatter.skill` built by `scripts/package-graymatter`. |
| Hosted submission ZIP | `scripts/package-openai-submission.py`; separate manifests and bounded hosted skills, separate from local distribution. |
| Claude Code plugin | `scripts/package-claude-plugin.mjs`; the repository marketplace tracks the vetted bundle on `claude-plugin`. Directory review is separate. |
| VS Code MCP extension | `vscode-extension/`; see the [client setup guide](docs/mcp-clients.md) for Copilot and other VS Code agents. |
| Signed releases | GitHub Releases distributes tested bundles. A release does not deploy the hosted service or update a directory listing automatically. |

This documentation is checked against this checkout's source and isolated
fixtures. Live catalog availability, installed-client invocation, OAuth delivery,
plan/credit allocation, production deletion, and support delivery require their
own authorized verification; this README is not a live health or release receipt.
