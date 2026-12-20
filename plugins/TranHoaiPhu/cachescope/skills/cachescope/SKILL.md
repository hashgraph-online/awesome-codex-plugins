---
name: cachescope
description: Use when auditing local Claude Code, Pi, or Codex CLI prompt cache waste, diagnosing why cache misses occurred (TTL expiry, prefix mutation, uncached tail, model switch), or computing 5m vs 1h TTL break-even savings.
---

# Prompt Cache Audit with cachescope

Use this skill when the user asks why a coding-agent session consumed excessive tokens, whether prompt caching is working properly, or whether 1-hour cache retention (`PI_CACHE_RETENTION=long` / extended TTL) saves money on their workflow.

## Procedure

1. Run an audit over local session transcripts:
   - If the `cachescope` MCP server is connected, call `audit_prompt_cache` (or `diagnose_cache_misses` for individual miss events).
   - Otherwise run `npx -y cachescope --no-color --since 7d` (add `--source claude-code`, `--source pi`, or `--source codex` to focus on one tool, or `--json` for full metrics).

2. Interpret each root cause concretely:
   - **`ttl_expired`**: idle gaps exceeded the cache TTL. Check the `5m vs 1h TTL Simulation` section before recommending 1h TTL; switch only if `savings1hVs5m > 0`.
   - **`prefix_mutation`**: previously cached tokens broke *within* TTL on the same model. Check for dynamic values in system prompts (timestamps, git status injected per turn), frequent mid-session MCP tool list additions/removals, or context rewrites.
   - **`uncached_tail`**: large uncached input suffixes re-billed repeatedly without a cache breakpoint. Check whether a gateway/proxy strips `cache_control` headers or blocks on recent messages.
   - **`model_switch`**: model changed mid-session on a large context. Compact or start a fresh session before switching models.

3. Report exact dollar waste, hit rate %, dominant root cause, and the single highest-impact configuration change supported by the measured numbers.
