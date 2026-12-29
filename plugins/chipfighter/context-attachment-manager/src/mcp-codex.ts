// Purpose: v0.13+ — Codex MCP host handler, loaded dynamically by plugin-server.ts only when CAM_HOST is Codex.
// Serves the panel MCP App resource, selection/setup/binding/update tools, cam_view_image, and the Codex updater.
// Input: MCP tool calls and resource reads from Codex. Output: panel state, images, and fetched originals.

import { join } from "node:path";
import { bindThread, isUserThread, newThreads, resolveThread } from "./adapters/codex/binding.ts";
import { codexHome } from "./adapters/codex/codexconfig.ts";
import { PLUGIN_ID } from "./adapters/codex/install.ts";
import { currentLang, rememberLang } from "./adapters/codex/language.ts";
import { applySelection, imageFor, loadPanelState } from "./adapters/codex/panel.ts";
import { effectiveSelection } from "./adapters/codex/selection.ts";
import { connectDirectly, useEngine, usesEngine } from "./adapters/codex/setup.ts";
import { hasRollout, loadVerifiedThreadIndex, readThreadHistory, sessionMetaOf, sideChatOrigin, verifiedImages, type ThreadIndex } from "./adapters/codex/thread-index.ts";
import { threadTitle } from "./adapters/codex/thread-names.ts";
import { codexPlatform } from "./adapters/codex/update.ts";
import { hasRef, makeReceipt } from "./core/handoff/receipt.ts";
import type { Lang } from "./core/lang.ts";
import { langOf } from "./core/language.ts";
import { say } from "./core/messages.ts";
import { dataDir, pixelCacheDirOf, selectionDirOf } from "./core/paths.ts";
import { setPixelCache } from "./core/pixels.ts";
import { ensureAutoDefault, THREAD_ID } from "./core/selection.ts";
import { changeUpdate, startUpdater, updateView } from "./core/update.ts";
import { readUsage, recordUsage } from "./core/usage.ts";
import { fetchedLabel, fetchWords } from "./core/words.ts";
import { DEFAULT_PORT, versionOf } from "./engine.ts";
import { fetchToolFor, logMcp, type Json, type McpHost } from "./mcp-core.ts";
import { panelHtml } from "./panel/page.ts";
import type { PanelState } from "./panel/panel-state.ts";

// Kept fixed: Codex Desktop on Windows may show a blank panel after a resource URI changes (openai/codex#47512).
export const PANEL_URI = "ui://codex-attachment-manager/panel.html";
export const PANEL_MIME = "text/html;profile=mcp-app";
const APP_ONLY = { ui: { visibility: ["app"] } };

// The tool list speaks the language at the moment Codex starts this service (language.ts). Codex keeps it: desktop 26.924
// shares it between tasks for up to 30 minutes and ignores notifications that it changed, so after the user changes
// Codex's language the tab's title follows once Codex restarts.
export function toolsFor(lang: Lang) {
  const threadArg = { threadId: { type: "string", description: say(lang, "tool.threadId") } };
  const langArg = { lang: { type: "string", description: say(lang, "tool.lang") } };
  const shared = { ...threadArg, ...langArg };
  return [
    {
      name: "cam_panel",
      title: say(lang, "tool.panel.title"),
      description: say(lang, "tool.panel.description"),
      inputSchema: { type: "object", properties: { ...shared, langSource: { type: "string" }, shown: { type: "array", items: { type: "array", items: { type: "number" } }, description: say(lang, "tool.shown") } } },
      _meta: { ui: { resourceUri: PANEL_URI, visibility: ["app"] }, "openai/ui": { entrypoints: [{ type: "thread" }] } },
    },
    {
      name: "cam_set_selection",
      title: say(lang, "tool.select.title"),
      description: say(lang, "tool.select.description"),
      inputSchema: { type: "object", properties: { ...shared, uncheck: { type: "array", items: { type: "string" } }, check: { type: "array", items: { type: "string" } }, checkAll: { type: "boolean" }, auto: { type: "boolean" }, mode: { type: "string", enum: ["manual", "auto"] } } },
      _meta: APP_ONLY,
    },
    {
      name: "cam_image",
      title: say(lang, "tool.image.title"),
      description: say(lang, "tool.image.description"),
      inputSchema: { type: "object", properties: { ...shared, id: { type: "string" }, maxSide: { type: "number" } }, required: ["id"] },
      _meta: APP_ONLY,
    },
    {
      name: "cam_setup",
      title: say(lang, "tool.setup.title"),
      description: say(lang, "tool.setup.description"),
      inputSchema: { type: "object", properties: { ...shared, enable: { type: "boolean" } }, required: ["enable"] },
      _meta: APP_ONLY,
    },
    {
      name: "cam_bind",
      title: say(lang, "tool.bind.title"),
      description: say(lang, "tool.bind.description"),
      inputSchema: { type: "object", properties: { ...shared, target: { type: "string" } }, required: ["target"] },
      _meta: APP_ONLY,
    },
    // v0.13: the panel's switch for updating the plugin by itself, and the "updated" note it has shown.
    {
      name: "cam_update",
      title: say(lang, "tool.update.title"),
      description: say(lang, "tool.update.description"),
      inputSchema: { type: "object", properties: { ...shared, auto: { type: "boolean" }, seen: { type: "string" } } },
      _meta: APP_ONLY,
    },
    {
      name: "cam_stats",
      title: say(lang, "tool.stats.title"),
      description: say(lang, "tool.stats.description"),
      inputSchema: { type: "object", properties: langArg, additionalProperties: false },
      _meta: APP_ONLY,
    },
    // For the model (no app-only visibility); its words are text for the model, so they live in core/words.ts.
    fetchToolFor(lang),
  ];
}
export const TOOLS = toolsFor("zh");

export function readResource(uri: string): Json {
  if (uri !== PANEL_URI) throw new Error(`unknown resource ${uri}`);
  const text = panelHtml();
  // The page is self-contained: images arrive as data URLs through tool calls, nothing is fetched.
  return { contents: [{ uri, mimeType: PANEL_MIME, text, _meta: { ui: { csp: { connectDomains: [], resourceDomains: [] }, prefersBorder: false } } }] };
}

// Whether this instance last found the engine running; null until the first check (and in tests).
let engineRunning: boolean | null = null;
let enginePort = Number(process.env.CAM_ENGINE_PORT ?? DEFAULT_PORT);
// v0.1-5: whether config.toml points Codex at the engine, and whether that differs from what it said when this instance
// started (about when Codex read it): only a difference waits for a restart, so 停用 then 启用 again needs none.
let setupBaseline: boolean | null = null;
export function resetSetupBaseline(): void { setupBaseline = null; }
function setupState(): { usesEngine: boolean; changed: "enabled" | "disabled" | null } {
  const now = usesEngine();
  if (setupBaseline === null) setupBaseline = now;
  return { usesEngine: now, changed: now === setupBaseline ? null : now ? "enabled" : "disabled" };
}

// Codex adds turn metadata to calls the model makes; the panel's own calls carry only the thread id.
export function fromModel(meta: Json | undefined): boolean {
  return !!meta && meta["x-codex-turn-metadata"] !== undefined;
}

export function threadOf(args: Json, meta: Json | undefined): string | null {
  return args.threadId ?? meta?.threadId ?? meta?.thread_id ?? meta?.["x-codex-turn-metadata"]?.thread_id ?? null;
}

// Only the model's own main thread can request a receipt. Neither a panel binding nor
// a tool argument can supply a missing claim. itemId identifies the response item,
// while callId can identify a nested Code Mode execution unrelated to its call_id.
function codexReceipt(args: Json, meta: Json | undefined): string | null {
  const turn = meta?.["x-codex-turn-metadata"];
  if (!meta || !turn || typeof turn !== "object" || Object.keys(args).some(key => key !== "ids") || meta.threadId !== turn.thread_id) return null;
  if ("plugin_id" in meta && meta.plugin_id !== PLUGIN_ID) return null;
  for (const source of [meta, turn]) {
    for (const key of ["threadId", "thread_id", "sessionId", "session_id"]) {
      if (key in source && source[key] !== meta.threadId) return null;
    }
    for (const key of ["turnId", "turn_id"]) if (key in source && source[key] !== turn.turn_id) return null;
    for (const key of ["forked_from_thread_id", "parent_thread_id", "subagent_kind", "x-codex-parent-thread-id", "x-openai-subagent"]) {
      if (source[key] != null) return null;
    }
  }
  return makeReceipt(dataDir(), "codex", meta.threadId, turn.turn_id, args.ids, meta.itemId);
}

const summary = (lang: Lang, state: PanelState) => say(lang, "call.summary", { images: state.totals.images, unchecked: state.totals.unchecked });

// A conflict with the user's settings comes with a message key (codexconfig.ts): said in the panel's language.
function localized(error: unknown, lang: Lang): unknown {
  const known = error as { key?: Parameters<typeof say>[1]; vars?: Record<string, string> };
  return known?.key ? new Error(say(lang, known.key, known.vars)) : error;
}

// What a panel on a thread without a rollout is offered: the threads the user started while the panel was on screen.
function newTasks(sessionsDir: string, shown: unknown): Json[] {
  return newThreads(sessionsDir, shown).map(({ threadId, startedAt }) => {
    let title: string | null = null;
    try { title = threadTitle(sessionsDir, threadId, readThreadHistory(sessionsDir, threadId)); } catch { /* shown by its time */ }
    return { threadId, startedAt, title };
  });
}

export function callTool(name: string, args: Json, meta: Json | undefined, sessionsDir = join(codexHome(), "sessions")): Json {
  // The panel sends the language it shows; calls without one (Codex's first call, the model's) get the remembered one.
  const lang = langOf(args.lang) ?? currentLang();
  if (name === "cam_stats") {
    // Usage spans all tasks. Require the panel's host metadata and keep it out of the ordinary panel result.
    const ids = [meta?.threadId, meta?.thread_id].filter(id => id !== undefined);
    if (fromModel(meta) || typeof ids[0] !== "string" || !THREAD_ID.test(ids[0]) ||
        ids.some(id => id !== ids[0]) || Object.keys(args).some(key => key !== "lang")) {
      throw new Error(say(lang, "call.statsDenied"));
    }
    return { content: [], _meta: { stats: readUsage() } };
  }
  if (name === "cam_view_image" && hasRef(args)) {
    const text = codexReceipt(args, meta);
    return { content: [{ type: "text", text: text ?? fetchWords(lang).unavailable("REF") }], isError: !text };
  }
  // v0.13: about the plugin, not a task.
  if (name === "cam_update") {
    if (fromModel(meta)) throw new Error(say(lang, "call.modelSetup"));
    changeUpdate("codex", { auto: typeof args.auto === "boolean" ? args.auto : undefined, seen: typeof args.seen === "string" ? args.seen : undefined });
    return { content: [{ type: "text", text: say(lang, "call.update") }], structuredContent: { update: updateView("codex", versionOf()) } };
  }
  if (name === "cam_panel" && langOf(args.lang) && !fromModel(meta)) rememberLang(lang, args.langSource === "codex" ? "codex" : "system");
  const own = threadOf(args, meta);
  if (!own) throw new Error(say(lang, "call.noThread"));
  // A panel switched to a new thread (v0.1-10) keeps sending its own thread id; its calls are about the new one.
  // The model's bare image numbers belong to its task. A panel binding is UI state.
  const threadId = name === "cam_view_image" ? own : resolveThread(own, sessionsDir);
  const options = { sessionsDir };
  const panel = (state: PanelState, extra: Json = {}) => ({ ...state, engineRunning, setup: setupState(), update: updateView("codex", versionOf()), ...(threadId === own ? {} : { switchedFrom: own }), ...extra });
  if (name === "cam_panel") {
    const state = loadPanelState(threadId, options);
    // Only the panel page says when it was on screen; Codex's own first call does not, and gets no list.
    const offer = !state.started && threadId === own && Array.isArray(args.shown) ? { newTasks: newTasks(sessionsDir, args.shown) } : {};
    return { content: [{ type: "text", text: summary(lang, state) }], structuredContent: panel(state, offer) };
  }
  if (name === "cam_set_selection") {
    if (fromModel(meta)) throw new Error(say(lang, "call.modelSelect"));
    const state = applySelection(threadId, { uncheck: args.uncheck, check: args.check, checkAll: args.checkAll, auto: typeof args.auto === "boolean" ? args.auto : undefined, mode: args.mode === "auto" ? "auto" : "manual" }, options);
    return { content: [{ type: "text", text: summary(lang, state) }], structuredContent: panel(state) };
  }
  if (name === "cam_bind") {
    if (fromModel(meta)) throw new Error(say(lang, "call.modelBind"));
    const target = String(args.target ?? "");
    if (hasRollout(sessionsDir, own)) throw new Error(say(lang, "call.started"));
    if (!isUserThread(sessionMetaOf(sessionsDir, target))) throw new Error(say(lang, "call.notUserThread"));
    bindThread(own, target);
    const state = loadPanelState(target, options);
    return { content: [{ type: "text", text: summary(lang, state) }], structuredContent: { ...state, engineRunning, setup: setupState(), switchedFrom: own } };
  }
  if (name === "cam_setup") {
    if (fromModel(meta)) throw new Error(say(lang, "call.modelSetup"));
    setupState(); // the baseline, in case this is the first call
    // A conflict with the user's own settings throws here, before anything is written.
    let plan;
    try { plan = args.enable === true ? useEngine(enginePort) : connectDirectly(); } catch (error) { throw localized(error, lang); }
    const state = loadPanelState(threadId, options);
    return { content: [{ type: "text", text: say(lang, args.enable === true ? "call.enabled" : "call.disabled") }], structuredContent: panel(state, { notes: plan.notes }) };
  }
  if (name === "cam_view_image") {
    const words = fetchWords(lang);
    const ids: string[] = Array.isArray(args.ids) ? args.ids.map(String) : typeof args.id === "string" ? [args.id] : [];
    const unavailable = () => ({ content: ids.map(id => ({ type: "text", text: words.unavailable(id) })), isError: true });
    const claims = [meta?.threadId, meta?.thread_id, meta?.["x-codex-turn-metadata"]?.thread_id].filter(id => id != null);
    if (!claims.length || claims.some(id => id !== threadId)) return unavailable();
    // v0.7: a side chat's images are those of the task it came from.
    const origin = sideChatOrigin(threadId, meta?.["x-codex-turn-metadata"]?.forked_from_thread_id, sessionsDir);
    const dir = selectionDirOf(dataDir());
    let index: ThreadIndex;
    try {
      // Only where the user switched automatic selection on; otherwise images come back only when the user checks them.
      if (!origin && !effectiveSelection(threadId, sessionsDir, dir).auto) {
        logMcp({ event: "fetch", threadId, ids, refused: "automatic selection is off" });
        return { content: [{ type: "text", text: words.off }], isError: true };
      }
      index = loadVerifiedThreadIndex(sessionsDir, origin ?? threadId);
    } catch {
      logMcp({ event: "fetch", threadId, ...(origin ? { from: origin } : {}), ids, refused: "unverified history" });
      return unavailable();
    }
    const content: Json[] = [];
    const found: string[] = [];
    let afterCompaction = 0;
    const originals = verifiedImages(index);
    for (const asked of ids) {
      const id = asked.trim().toUpperCase();
      const image = index.aliases?.get(id) ?? index.images.find((candidate) => candidate.id === id);
      if (!image) { content.push({ type: "text", text: words.missing(asked) }); continue; }
      const data = originals.data(image);
      if (!data) { content.push({ type: "text", text: words.unavailable(id) }); continue; }
      content.push({ type: "text", text: fetchedLabel(image, lang) }, { type: "image", data, mimeType: image.mime });
      found.push(id);
      if (image.compacted) afterCompaction++;
    }
    recordUsage({ fetched: found.length, afterCompaction });
    logMcp({ event: "fetch", threadId, ...(origin ? { from: origin } : {}), ids, found });
    return { content, isError: ids.length > 0 && !found.length };
  }
  if (name === "cam_image") {
    const image = imageFor(threadId, String(args.id), Number(args.maxSide ?? 160), options);
    // The image data goes in _meta, which only the panel sees.
    return { content: [{ type: "text", text: say(lang, image.dataUrl ? "call.imageOk" : "call.imageNone") }], structuredContent: { id: image.id, available: image.dataUrl !== null }, _meta: { dataUrl: image.dataUrl } };
  }
  throw new Error(`unknown tool ${name}`);
}

export function createCodexHost(port: number): { host: McpHost; setEngineRunning: (running: boolean) => void } {
  enginePort = port;
  // v0.6: the panel may read a selection before the engine has started: the same start for both (selection.ts).
  ensureAutoDefault(selectionDirOf());
  setupState(); // what Codex read when it started this session
  setPixelCache(pixelCacheDirOf());
  startUpdater("codex", () => codexPlatform(), {
    running: versionOf(),
    onResult: (outcome) => { if (outcome.ran) logMcp({ event: "update", host: "codex", ...outcome.status }); },
  });
  return {
    setEngineRunning: (running) => { engineRunning = running; },
    host: {
      lang: () => currentLang(),
      tools: () => toolsFor(currentLang()),
      resources: () => [{ uri: PANEL_URI, name: say(currentLang(), "resource.name"), mimeType: PANEL_MIME }],
      readResource,
      callTool: (name, args, meta) => callTool(name, args, meta),
      shouldLogCall: (name, meta) => ["cam_set_selection", "cam_setup", "cam_bind"].includes(name) || fromModel(meta),
      fromModel,
    },
  };
}
