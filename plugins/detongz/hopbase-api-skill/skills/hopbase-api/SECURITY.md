# Security Policy

## Scope

This repository ships documentation (`SKILL.md`), a static GitHub Pages landing/preflight page (`index.html`), a portable plugin manifest (`plugin.json`), and a single read-only, zero-dependency Python environment checker (`scripts/verify_hopbase_env.py`, mirrored under `skills/hopbase-api/`).

## Security & Privacy Guarantees

- **No credential logging:** `scripts/verify_hopbase_env.py` never prints, writes, or transmits full API keys. Local output is redacted to a short prefix and character length (for example, `sk-1*** (len=51)`).
- **No hardcoded secrets:** Credentials are read solely from local environment variables (such as `HOPBASE_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, or `OPENAI_API_KEY`).
- **Transparent endpoint behavior (CLI checker):**
  - The checker makes only **one** optional read-only HTTP request: `GET https://api.hop-base.com/v1/models` with `Authorization: Bearer <key>`. This endpoint is a **$0 non-billing preflight** (zero generation tokens, zero tasks created); unauthenticated requests return `401 missing_api_key` and are also unbilled.
  - The checker never calls chat, image, or video generation endpoints. It prints local reminders about `usage.cost_usd` reconciliation and DeepSeek peak/off-peak list rates without making extra network calls.
  - No telemetry, analytics, third-party endpoints, or credential forwarding exist in the checker.
  - Pass `--offline` (`python3 scripts/verify_hopbase_env.py --offline`) to validate environment variable formatting and base URL traps without making any network request.
- **Optional downstream video template** (`templates/kling45-anime-director/run_kling45.py` in the repository) previews requests offline. With `--execute` it sends credentials to the selected HTTPS host, submits one billable generation unless resuming, and polls the task. Only use trusted base URLs. Treat prompts and signed result links as private.
- **Browser page (`index.html`) key handling:**
  - Optional keys entered on the live page are stored only in browser `sessionStorage` (cleared when the tab closes) and are **never** written to `localStorage`, URL query/hash parameters, or console logs.
  - The interactive preflight button sends only one browser `fetch` call: `GET https://api.hop-base.com/v1/models` with `Authorization: Bearer <key>` directly from your browser to `api.hop-base.com`. The page has no paid generation buttons and submits no billable tasks.
  - You never have to paste a key into the browser: the page also provides copyable `curl` and Python commands you can run locally in your own shell.
- **Snippet discipline:** Documented request payloads are verified against official `llms.txt` / `llms-full.txt` contracts and synced pricing data. Pre-run cost formulas are estimates; actual billing must be reconciled against `usage.cost_usd` (and console Usage CSV export for streaming responses).
- **Zero third-party dependencies:** `scripts/verify_hopbase_env.py` uses the Python 3.8+ standard library only.

## Reporting a Vulnerability

If you discover a security issue (such as accidental secret leakage, unsafe shell instructions, or manifest/script vulnerabilities):

1. **Do not** open a public issue containing real API keys, tokens, or private account details.
2. Report privately via [GitHub Security Advisories](https://github.com/detongz/hopbase-api-skill/security/advisories/new) on this repository (preferred), or open a public issue describing the defect with all secrets redacted.
3. Include reproduction steps, affected file(s), and any suggested fix.

Expected initial acknowledgment is within **72 hours**.

## Rotating Exposed Keys

If you accidentally paste or commit an API key, revoke and rotate it immediately in the provider console (`https://api.hop-base.com/login`). This repository does not store or recover credentials.
