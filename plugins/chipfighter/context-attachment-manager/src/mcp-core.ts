// Purpose: v0.13+ — the lightweight MCP core shared by every host, and the complete runtime for core-only platforms
// (docs/history/v0.11/plan.md 3.8): exposes only cam_view_image and engine supervision, without importing Codex, Claude, the
// panel, SQLite, pixel hashing, or the auto-updater.
// Input: MCP tool calls and arguments. Output: tool definitions, cam_view_image results, plugin-server.jsonl entries.

import { writeDiagnosticLog } from "./core/diagnostic-log.ts";
import { hasRef, makeReceipt } from "./core/handoff/receipt.ts";
import { CORE_FETCH_ID } from "./core/images.ts";
import type { Lang } from "./core/lang.ts";
import { currentLang as coreCurrentLang, langOf } from "./core/language.ts";
import { say } from "./core/messages.ts";
import { dataDir } from "./core/paths.ts";
import { recordUsage } from "./core/usage.ts";
import { CORE_FETCH_REF_MARKER, hasRequestIndex, namedRequestSession, openRequestIndex, referencedImage, seenImage, type RequestIndex } from "./core/request-index.ts";
import { fetchedLabel, fetchWords } from "./core/words.ts";
import { versionOf } from "./engine.ts";

export type Json = Record<string, any>;

export type McpHost<Result extends Json | Promise<Json> = Json> = {
  lang: () => Lang;
  tools: () => Json[];
  resources: () => Json[];
  readResource?: (uri: string) => Json;
  callTool: (name: string, args: Json, meta: Json | undefined, resultBytes?: number) => Result;
  shouldLogCall?: (name: string, meta: Json | undefined) => boolean;
  fromModel?: (meta: Json | undefined) => boolean;
};

// A stack of pictures, drawn for light and dark themes (Codex takes https or data URLs only).
const ICON_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="14" height="14" rx="2.5"/><path d="M7 3h10.5A3.5 3.5 0 0 1 21 6.5V16"/><circle cx="8" cy="11" r="1.5"/><path d="m3.5 18 4.5-4.5 3 3 2-2 3.5 3.5"/></svg>';
const icon = (theme: "light" | "dark", color: string) => ({
  src: `data:image/svg+xml;base64,${Buffer.from(ICON_SVG.replace("currentColor", color)).toString("base64")}`,
  mimeType: "image/svg+xml", sizes: ["any"], theme,
});

export const serverInfo = (lang: Lang) => ({
  name: "codex-attachment-manager",
  title: say(lang, "server.title"),
  version: versionOf() ?? "unknown",
  icons: [icon("light", "#5d5d5d"), icon("dark", "#cdcdcd")],
});

export function logMcp(entry: Json): void {
  const now = new Date();
  writeDiagnosticLog(dataDir(), "plugin-server", { at: now.toISOString(), pid: process.pid, ...entry }, now);
}

// The base fetch tool definition shared by Codex, Claude, and core-only platforms.
export function fetchToolFor(lang: Lang, ids = fetchWords(lang).ids): Json {
  const words = fetchWords(lang);
  return {
    name: "cam_view_image",
    title: words.title,
    description: words.description,
    inputSchema: { type: "object", properties: { ids: { type: "array", minItems: 1, items: { type: "string" }, description: ids } }, required: ["ids"] },
    annotations: { readOnlyHint: true },
  };
}

export const platformToolsFor = (lang: Lang) => {
  const tool = fetchToolFor(lang, lang === "zh"
    ? '按顺序一次传入占位文字里的完整编号，保留后缀，例如 ["IMG-004-0123456789ABCDEF01234567"]。'
    : 'Copy the full IDs from the placeholders, including each suffix, e.g. ["IMG-004-0123456789ABCDEF01234567"]. Send them together in order.');
  const description = lang === "zh"
    ? "仅在已有信息不足以回答时取回省略的图片。复制占位文字里的完整编号，包括后缀。取回的原图仅本轮可见。"
    : "Fetch omitted images only when prior observations are insufficient. Copy the complete ID from each placeholder, including its suffix. Originals are attached for this turn only.";
  tool.description = `${description} ${CORE_FETCH_REF_MARKER}`;
  return [tool];
};

// The engine's references resolve without sharing session state across clients. Bare ids require trusted binding.
export function callPlatformTool(platform: string, name: string, args: Json, root = dataDir(), meta?: Json, env: NodeJS.ProcessEnv = process.env): Json {
  const lang = langOf(args.lang) ?? coreCurrentLang();
  if (hasRef(args)) {
    // The App supplies a conversation pair, but no call id. A progressToken
    // identifies progress notifications and cannot authenticate a tool call.
    const session = meta?.["antigravity.google/conversation_id"];
    const text = platform === "antigravity" && name === "cam_view_image"
      && typeof session === "string" && session === meta?.["antigravity.google/root_conversation_id"]
      && Object.keys(args).length === 1 && Object.hasOwn(args, "ids")
      ? makeReceipt(root, platform, session, "", args.ids, name) : null;
    return { content: [{ type: "text", text: text ?? say(lang, "call.imageNone") }], isError: !text };
  }
  if (name !== "cam_view_image") throw new Error(`unknown tool ${name}`);
  const words = fetchWords(lang);
  const ids: string[] = Array.isArray(args.ids) ? args.ids.map(String) : typeof args.id === "string" ? [args.id] : [];
  if (!ids.length) return { content: [{ type: "text", text: words.empty }], isError: true };
  const openCodeSession = platform === "opencode" ? meta?.["ai.opencode/sessionID"] : null;
  const hostClaim = typeof openCodeSession === "string" && openCodeSession ? namedRequestSession(platform, openCodeSession) : null;
  // OpenCode's identity only binds bare ids once it has also reached the provider request.
  const bound = env.CAM_SESSION_ID ? namedRequestSession(platform, env.CAM_SESSION_ID)
    : hostClaim && hasRequestIndex(platform, hostClaim, root) ? hostClaim : null;
  let index: RequestIndex | undefined;
  const content: Json[] = [];
  let found = 0;
  for (const asked of ids) {
    const [full, id, ref] = CORE_FETCH_ID.exec(asked.trim().toUpperCase()) ?? [];
    if (id && !ref && !bound) {
      const text = lang === "zh" ? `无法单凭 ${id} 定位图片。请从占位文字复制含后缀的完整编号。`
        : `${id} alone cannot identify the image. Copy the full ID including its suffix from the placeholder.`;
      content.push({ type: "text", text });
      continue;
    }
    const image = ref ? referencedImage(platform, id, ref, root, bound, hostClaim)
      : id && bound ? seenImage(index ??= openRequestIndex(platform, bound, root), id, root) : null;
    if (!full || !image) { content.push({ type: "text", text: words.missing(asked) }); continue; }
    if (!image.data) { content.push({ type: "text", text: words.unavailable(full) }); continue; }
    const { seen } = image;
    content.push({ type: "text", text: fetchedLabel({ id: full, name: null, label: null, kind: seen.kind, turn: seen.turn, width: seen.width, height: seen.height }, lang) }, { type: "image", data: image.data, mimeType: seen.mime ?? "image/png" });
    found++;
  }
  recordUsage({ fetched: found }, root);
  logMcp({ event: "fetch", host: platform, session: bound, asked: ids.length, found });
  return { content, isError: !found };
}

export function createCoreHost(platform: string): McpHost {
  return {
    lang: () => coreCurrentLang(),
    tools: () => platformToolsFor(coreCurrentLang()),
    resources: () => [],
    callTool: (name, args, meta) => callPlatformTool(platform, name, args, dataDir(), meta),
  };
}
