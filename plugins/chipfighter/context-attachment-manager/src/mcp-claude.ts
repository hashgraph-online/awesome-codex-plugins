// Purpose: v0.13+ — Claude Code MCP host handler, loaded dynamically by plugin-server.ts only when CAM_HOST=claude.
// Serves cam_view_image (images and PDF pages) from Claude Code's session transcript and runs the Claude updater.
// Input: MCP tool calls from Claude Code. Output: tool definitions and fetched images/PDF markers.

import { claudeStartedAt, loadClaudeIndex } from "./adapters/claude/claude-index.ts";
import { claudeImageFor, type ClaudePanelOptions } from "./adapters/claude/panel.ts";
import { claudeSelection } from "./adapters/claude/selection.ts";
import { takeClaudeFetch } from "./adapters/claude/fetch-binding.ts";
import { claudePlatform } from "./adapters/claude/update.ts";
import { currentLang } from "./adapters/codex/language.ts";
import { hasRef, makeReceipt } from "./core/handoff/receipt.ts";
import type { Lang } from "./core/lang.ts";
import { langOf } from "./core/language.ts";
import { say } from "./core/messages.ts";
import { claudeSelectionDirOf, dataDir, pixelCacheDirOf } from "./core/paths.ts";
import { setPixelCache } from "./core/pixels.ts";
import { ensureAutoDefault, ensureStableIds, stableIdTimes } from "./core/selection.ts";
import { startUpdater } from "./core/update.ts";
import { recordUsage } from "./core/usage.ts";
import { claudeFetchWords, fetchedLabel, fetchWords, pdfMarker } from "./core/words.ts";
import { DEFAULT_PORT, versionOf } from "./engine.ts";
import { fetchToolFor, logMcp, type Json, type McpHost } from "./mcp-core.ts";

// v0.13 (docs/design.md §14): under Claude Code it also gets pages of an omitted PDF back.
export const claudeToolsFor = (lang: Lang) => [{
  ...fetchToolFor(lang),
  description: claudeFetchWords(lang).description,
  inputSchema: { type: "object", properties: { ids: { type: "array", items: { type: "string" }, description: claudeFetchWords(lang).ids }, pages: { type: "string", description: claudeFetchWords(lang).pages } }, required: ["ids"] },
}];

// Only this boundary accepts raw MCP arguments. A model-supplied sessionId is never trusted.
// CLAUDE_CODE_SESSION_ID identifies the service's initial session, not necessarily the current one.
export async function callReviewedClaudeTool(name: string, args: Json, options: ClaudePanelOptions, env: NodeJS.ProcessEnv, meta: Json | undefined, port: number): Promise<Json> {
  const sessionId = name === "cam_view_image" && await takeClaudeFetch(port, env.CLAUDE_CODE_SESSION_ID, meta?.["claudecode/toolUseId"], args);
  if (!sessionId) return { isError: true, content: [{ type: "text", text: say(currentLang(), "call.claudeSession") }] };
  return callClaudeTool(name, { ...args, sessionId }, options, env, meta);
}

// Internal, after session resolution. Only this private copy carries the session.
const SESSION_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export function callClaudeTool(name: string, args: Json, options: ClaudePanelOptions = {}, env: NodeJS.ProcessEnv = process.env, meta?: Json): Json {
  const lang = langOf(args.lang) ?? currentLang();
  if (name === "cam_view_image" && hasRef(args)) {
    // The hook's session must agree with the MCP process. Only the engine can confirm
    // that the native tool_use called for these exact ids in the current main turn.
    const text = args.sessionId === env.CLAUDE_CODE_SESSION_ID && Object.keys(args).every(key => key === "ids" || key === "sessionId")
      ? makeReceipt(options.dataRoot ?? dataDir(), "claude", args.sessionId, "", args.ids, meta?.["claudecode/toolUseId"]) : null;
    return { content: [{ type: "text", text: text ?? fetchWords(lang).unavailable("REF") }], isError: !text };
  }
  const sessionId = args.sessionId;
  if (typeof sessionId !== "string" || !SESSION_ID.test(sessionId))
    return { isError: true, content: [{ type: "text", text: say(lang, "call.claudeSession") }] };
  if (name === "cam_view_image") {
    const words = fetchWords(lang);
    const ids: string[] = Array.isArray(args.ids) ? args.ids.map(String) : typeof args.id === "string" ? [args.id] : [];
    const selectionDir = claudeSelectionDirOf(options.dataRoot ?? dataDir());
    const index = loadClaudeIndex(sessionId, options.home, stableIdTimes(selectionDir));
    // v0.13: a PDF's pages come back whatever the mode: the engine puts them in place of this call's marker, in its
    // own turn (anthropic-messages/documents.ts); images only where automatic selection is on.
    const pdfId = (asked: string) => { const match = /^PDF-?(\d+)$/i.exec(asked.trim()); return match ? `PDF-${match[1].padStart(3, "0")}` : null; };
    const pages = typeof args.pages === "number" ? String(args.pages) : Array.isArray(args.pages) ? args.pages.join(",") : typeof args.pages === "string" && args.pages.trim() ? args.pages.trim() : null;
    const auto = claudeSelection(sessionId, selectionDir, claudeStartedAt(index), index.previous).auto;
    if (!auto && ids.length && ids.every((asked) => !pdfId(asked))) {
      logMcp({ event: "fetch", host: "claude", sessionId, ids, refused: "automatic selection is off" });
      return { content: [{ type: "text", text: words.off }], isError: true };
    }
    const content: Json[] = [];
    const found: string[] = [];
    let fetched = 0, afterCompaction = 0;
    for (const asked of ids) {
      const pdf = pdfId(asked) ? index.pdfs.find((candidate) => candidate.id === pdfId(asked)) : undefined;
      if (pdfId(asked)) {
        if (!pdf) { content.push({ type: "text", text: words.missing(asked) }); continue; }
        content.push({ type: "text", text: pdfMarker({ id: pdf.id, name: pdf.name, turn: pdf.turn, pages: null, textPages: null }, pages, lang) });
        found.push(pdf.id);
        continue;
      }
      if (!auto) { content.push({ type: "text", text: words.off }); continue; }
      const id = asked.trim().toUpperCase();
      const image = index.images.find((candidate) => candidate.id === id);
      if (!image) { content.push({ type: "text", text: words.missing(asked) }); continue; }
      const { dataUrl } = claudeImageFor(sessionId, id, Number.MAX_SAFE_INTEGER, options);
      const parts = dataUrl ? /^data:([^;,]+);base64,(.*)$/s.exec(dataUrl) : null;
      if (!parts) { content.push({ type: "text", text: words.unavailable(id) }); continue; }
      content.push({ type: "text", text: fetchedLabel(image, lang) }, { type: "image", data: parts[2], mimeType: parts[1] });
      found.push(id);
      fetched++;
      if (image.compacted) afterCompaction++;
    }
    recordUsage({ fetched, afterCompaction }, options.dataRoot);
    logMcp({ event: "fetch", host: "claude", sessionId, ids, found, ...(pages ? { pages } : {}) });
    return { content, isError: ids.length > 0 && !found.length };
  }
  throw new Error(`unknown tool ${name}`);
}

export function createClaudeHost(port = DEFAULT_PORT): McpHost<Promise<Json>> {
  ensureAutoDefault(claudeSelectionDirOf());
  // v0.10: ids of Claude sessions resumed after a compaction stay as they were from now on (claude-index.ts).
  ensureStableIds(claudeSelectionDirOf());
  setPixelCache(pixelCacheDirOf());
  startUpdater("claude", () => claudePlatform(), {
    running: versionOf(),
    onResult: (outcome) => { if (outcome.ran) logMcp({ event: "update", host: "claude", ...outcome.status }); },
  });
  return {
    lang: () => currentLang(),
    tools: () => claudeToolsFor(currentLang()),
    resources: () => [],
    callTool: (name, args, meta) => callReviewedClaudeTool(name, args, {}, process.env, meta, port),
  };
}
