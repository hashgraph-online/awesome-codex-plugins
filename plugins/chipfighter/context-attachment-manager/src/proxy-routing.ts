// Resolve the local address and isolate provider headers before opening a connection.
import type { IncomingHttpHeaders } from "node:http";
import { CLAUDE_HOST } from "./adapters/claude/engine.ts";
import { CODEX_BASE, OPENAI_API_HOST, UPSTREAM_HOST } from "./adapters/codex/engine.ts";
import { readRoute, validateBaseUrl, type ForwardRoute, type Platform } from "./core/routes.ts";
import { HOP_BY_HOP } from "./core/engine/transport.ts";
import { dataDir } from "./core/paths.ts";

// Codex logged in with an API key keeps the base URL the plugin set and sends its key (Bearer sk-…, no
// chatgpt-account-id), which chatgpt.com does not take: those requests go to api.openai.com, /backend-api/codex/
// becoming /v1/ (2026-10-22, seen with a fake key against a local server). The request bodies are the same Responses
// requests, so they are rewritten as before.
export type { ForwardRoute };
export function routeOf(url: string, headers: IncomingHttpHeaders, root = dataDir()): (ForwardRoute & { officialClaude?: boolean }) | null {
  const claude = !!(headers["x-claude-code-session-id"] || headers["anthropic-version"] || headers["anthropic-beta"] || /^Bearer sk-ant-/i.test(String(headers.authorization ?? "")));
  const codex = !!(headers["chatgpt-account-id"] || headers["x-codex-turn-metadata"] || headers["x-codex-window-id"]);
  if (!url.startsWith("/") || /[\r\n\\]/.test(url)) return null;
  if (url.startsWith("/__cam/routes/")) {
    const match = /^\/__cam\/routes\/([a-f0-9]{32})(\/[^]*|\?[^]*|$)/.exec(url);
    const registered = match ? readRoute(match[1], root) : null;
    if (!registered || (registered.platform === "codex" && !!headers["x-claude-code-session-id"]) || (registered.platform === "claude" && codex)) return null;
    const target = validateBaseUrl(registered.baseUrl);
    const suffix = match![2] || "/";
    const at = suffix.indexOf("?");
    const clientPath = at < 0 ? suffix : suffix.slice(0, at) || "/";
    const query = [target.search.slice(1), at < 0 ? "" : suffix.slice(at + 1)].filter(Boolean).join("&");
    const path = `${target.pathname.replace(/\/$/, "")}/${clientPath.replace(/^\//, "")}`;
    const officialClaude = registered.platform === "claude" && target.href === `https://${CLAUDE_HOST}/`;
    return { host: target.hostname.replace(/^\[|\]$/g, ""), url: path + (query ? `?${query}` : ""), platform: registered.platform, protocol: target.protocol, port: Number(target.port || (target.protocol === "https:" ? 443 : 80)), clientPath,
      ...(officialClaude ? { officialClaude } : {}) };
  }
  if ((claude || headers["x-api-key"]) && codex) return null;
  if (claude || headers["x-api-key"]) {
    if (url.startsWith("/backend-api/")) return null;
    return { host: CLAUDE_HOST, url };
  }
  if (url.startsWith("/v1/")) return null;
  if (!url.startsWith("/backend-api/")) return null;
  const apiKey = /^Bearer sk-/i.test(String(headers.authorization ?? "")) && !headers["chatgpt-account-id"];
  if (apiKey && url.startsWith(CODEX_BASE)) return { host: OPENAI_API_HOST, url: `/v1/${url.slice(CODEX_BASE.length)}` };
  return { host: UPSTREAM_HOST, url };
}

// v0.11: a platform other than Codex and Claude Code keeps every header but the engine's own (x-cam-).
export function forwardHeaders(headers: IncomingHttpHeaders, upstream = UPSTREAM_HOST, platform?: Platform): Record<string, string | string[]> {
  const out: Record<string, string | string[]> = {};
  const client = platform ?? (upstream === CLAUDE_HOST ? "claude" : "codex");
  const removed = new Set(client === "claude" ? ["chatgpt-account-id"] : client === "codex" ? ["anthropic-beta", "anthropic-version", "x-claude-code-session-id", "x-claude-code-agent-id", ...(!platform ? ["x-api-key"] : [])] : []);
  for (const [name, value] of Object.entries(headers)) if (value !== undefined && !HOP_BY_HOP.has(name) && !removed.has(name) && !name.startsWith("x-cam-")) out[name] = value;
  out.host = upstream;
  return out;
}
