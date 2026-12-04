# Security Policy

## Supported Versions

Security fixes apply to the latest `1.x` release of `llm-api-purity-check` and its bundled `aiapipk-check` Agent Skill.

## Privacy & Credential Architecture

`llm-api-purity-check` has **zero npm dependencies** and is designed so every line of network code can be audited locally before execution.

1. **Mode 1 — Default Local Zero-Upload CLI (`npx -y llm-api-purity-check`)**:
   - All probe requests are sent **directly from the user's machine** to the user-specified `--base-url`.
   - API keys are never transmitted to `aiapipk.com` or any third-party service.
   - Error logs and `--markdown` forum cards automatically redact `Bearer` tokens, `sk-*` keys, URL query secrets, and embedded basic-auth credentials.
2. **Mode 2 — Explicit Opt-In AIAPIPK Online Full Suite (`/api/detect/suite`)**:
   - The bundled Agent Skill **strictly prohibits** reading local environment variables (`ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `OPENAI_API_KEY`, `LLM_API_KEY`) or local config files (`~/.claude/settings.json`, `~/.codex/config.toml`, `.env`) for submission to remote services.
   - Browser submission at `https://www.aiapipk.com/detect/` is always the default path. Direct Agent API calls require all three explicit user confirmations (explicit online request, user-pasted revocable temporary key, and explicit single-probe consent) and pass credentials via subprocess environment variables or stdin rather than CLI arguments.
   - Reading public report snapshots (`/api/detect/records/public/:jobId`) requires zero API keys.
3. **Mode 3 — Zero-Key Benchmark & Provider Lookup**:
   - Uses read-only `GET` requests against public endpoints only; requires zero credentials and accesses zero local files.

## Recommended Key Hygiene

- Always test third-party relays using a **low-limit, immediately revocable temporary test API key**, and revoke it after auditing.
- Prefer passing keys via child-process environment variables (`LLM_API_KEY`) rather than `--api-key` or `curl -d` command-line arguments so secrets do not appear in shell history or `ps` process listings.

## Reporting a Vulnerability

If you discover a security issue, secret-redaction bypass, or unsafe skill behavior:

- **Do not** open a public issue containing live API keys or sensitive credentials.
- Report privately via GitHub Security Advisories: <https://github.com/yiios/llm-api-purity-check/security/advisories/new>
- For non-sensitive hardening suggestions, you may also open an issue at <https://github.com/yiios/llm-api-purity-check/issues>.

We aim to acknowledge security reports within 72 hours and publish fixes promptly.
