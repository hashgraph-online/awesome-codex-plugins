// Purpose: v0.13+ — Codex MCP host handler, loaded dynamically by plugin-server.ts only when CAM_HOST is Codex.
// Serves the panel MCP App resource, selection/setup/binding/update tools, cam_view_image, and the Codex updater.
// Input: MCP tool calls and resource reads from Codex. Output: panel state, images, and fetched originals.

import { join } from "node:path";
import { audioPublisher } from "./adapters/codex/audio-announcement.ts";
import { callListen, listenDeclaration, callViewClip, viewClipDeclaration } from "./audio-rpc.ts";
import { videoAvailable } from "./core/media/enabled.ts";
import { panelVideoAsync, videoPanelDeclaration } from "./adapters/codex/video-panel.ts";
import { projectPanelDeclaration } from "./adapters/codex/project-panel.ts";
import { bindThread, isUserThread, newThreads, resolveThread } from "./adapters/codex/binding.ts";
import { codexHome } from "./adapters/codex/codexconfig.ts";
import { PLUGIN_ID } from "./adapters/codex/install.ts";
import { currentLang, rememberLang } from "./adapters/codex/language.ts";
import { applySelection, imageFor, loadPanelState } from "./adapters/codex/panel.ts";
import { effectiveSelection, sideChatSelection } from "./adapters/codex/selection.ts";
import { loadFetchIndex } from "./adapters/codex/request-index.ts";
import { imageBatchPlan } from "./adapters/codex/image-batch.ts";
import { repeatedRead } from "./adapters/codex/read-guard.ts";
import { announceReaders } from "./adapters/codex/history-readers.ts";
import { logToolFor, readLog } from "./adapters/codex/tool-logs.ts";
import { nativeToolFor } from "./adapters/codex/native-reader.ts";
import { nativeOwner, readNativeAudio } from "./adapters/codex/native-audio.ts";
import { sideChatIndex } from "./adapters/codex/side-chat.ts";
import { connectDirectly, useEngine, usesEngine } from "./adapters/codex/setup.ts";
import { hasRollout, readThreadHistory, sessionMetaOf, sideChatOrigin, verifiedImages, type ThreadIndex } from "./adapters/codex/thread-index.ts";
import { setPanelCacheProducer } from "./adapters/codex/panel-cache.ts";
import { threadTitle } from "./adapters/codex/thread-names.ts";
import { codexPlatform } from "./adapters/codex/update.ts";
import { hasRef, makeReceipt } from "./core/handoff/receipt.ts";
import type { Lang } from "./core/lang.ts";
import { langOf } from "./core/language.ts";
import { say } from "./core/messages.ts";
import { dataDir, pixelCacheDirOf, selectionDirOf } from "./core/paths.ts";
import { setPixelCache } from "./core/pixels.ts";
import { ensureAutoDefault, THREAD_ID, type Selection } from "./core/selection.ts";
import { changeUpdate, startUpdater, updateView } from "./core/update.ts";
import { readUsage, recordUsage } from "./core/usage.ts";
import { fetchedLabel, fetchWords } from "./core/words.ts";
import { DEFAULT_PORT, versionOf } from "./engine.ts";
import { fetchToolFor, logMcp, type Json, type McpHost } from "./mcp-core.ts";
import { codexImageResultBudget } from "./core/mcp-line.ts";
import { panelHtml } from "./panel/page.ts";
import type { PanelState } from "./panel/panel-state.ts";

// Kept fixed: Codex Desktop on Windows may show a blank panel after a resource URI changes (openai/codex#47512).
export const PANEL_URI = "ui://codex-attachment-manager/panel.html";
export const PANEL_MIME = "text/html;profile=mcp-app";
const APP_ONLY = { ui: { visibility: ["app"] } };

// The tool list speaks the language at the moment Codex starts this service (language.ts). Codex keeps it: desktop 26.924
// shares it between tasks for up to 30 minutes and ignores notifications that it changed, so after the user changes
// Codex's language the tab's title follows once Codex restarts.
export function toolsFor(lang: Lang, audio = false, videoPanel = false, video = false) {
  // Codex already puts full usage instructions next to the first image.
  // Keep discovery useful on hosts that inline every function declaration.
  const images=fetchToolFor(lang);
  images.description=lang==="zh"?"按顺序一次取回本轮需要的图，如 IMG-004。IMG 与 REF 分批。超限时未附图，按 structuredContent.steps 顺序逐组用 ids 续取，标明并跳过 tooLarge 单项。Code Mode 按原顺序转发每个 text 和 image 块，保留编号及缺项。":
    "Fetch omitted images together in order for this turn. Keep IMG and REF batches separate. Oversized replies contain no images. Follow structuredContent.steps in order, calling again for each ids group. Report and skip tooLarge items. In Code Mode forward every text and image block in order, including IDs and missing items.";
  delete images.inputSchema.properties.ids.description;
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
    projectPanelDeclaration(lang === "zh"),
    images,
    logToolFor(lang),
    nativeToolFor(lang),
    ...(audio ? [listenDeclaration(lang)] : []),
    ...(videoPanel ? [videoPanelDeclaration(lang==="zh")] : []),
    ...(video ? [viewClipDeclaration(lang)] : []),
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

// Codex assigns each spawned agent a thread but shares the root session across
// generations. Verify that association locally. Never use the session as a lookup target.
function sharesSpawnSession(sessionsDir: string, threadId: string, turn: Json): boolean {
  if (turn.thread_id !== threadId || typeof turn.session_id !== "string" || !THREAD_ID.test(turn.session_id) ||
      (turn.subagent_kind != null && turn.subagent_kind !== "thread_spawn")) return false;
  const local = sessionMetaOf(sessionsDir, threadId);
  const parent = local?.source?.subagent?.thread_spawn?.parent_thread_id;
  return local?.id === threadId && local.session_id === turn.session_id &&
    typeof parent === "string" && THREAD_ID.test(parent) && parent !== threadId &&
    (local.parent_thread_id == null || local.parent_thread_id === parent) &&
    (turn.parent_thread_id == null || turn.parent_thread_id === parent);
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

// A reader is scoped to the model's own turn. Panel bindings and arguments
// cannot select a different thread. Older clients omit optional aliases.
function readerThread(sessionsDir: string, meta: Json, turn: Json, audio: boolean): string | undefined {
  const thread = turn?.thread_id;
  if (typeof thread !== "string" || !THREAD_ID.test(thread) || typeof turn.turn_id !== "string" || !turn.turn_id ||
      meta.threadId !== thread || ("plugin_id" in meta && meta.plugin_id !== PLUGIN_ID)) return;
  const local = sessionMetaOf(sessionsDir, thread);
  if (!local || !isUserThread(local) || sideChatOrigin(thread, null, sessionsDir)) return;
  if (audio && (local.id !== thread || ![meta, turn, local].every(source => nativeOwner(thread, source)))) return;
  for (const source of [meta, turn]) {
    if (["threadId", "thread_id", "sessionId", "session_id"].some(k => source[k] != null && source[k] !== thread) ||
        ["forked_from_thread_id", "parent_thread_id", "subagent_kind", "x-codex-parent-thread-id", "x-openai-subagent"]
          .some(k => source[k] != null)) return;
    if (["turnId", "turn_id"].some(k => source[k] != null && source[k] !== turn.turn_id)) return;
    if (audio && (["pluginId", "plugin_id"].some(k => k in source && source[k] !== PLUGIN_ID) ||
        ["itemId", "item_id"].some(k => k in source && source[k] !== meta.itemId) ||
        ["callId", "call_id"].some(k => k in source && source[k] !== meta.callId) ||
        (source.root_turn_id != null && source.root_turn_id !== turn.turn_id))) return;
  }
  return thread;
}

function duplicateRead(lang: Lang) {
  return lang === "zh" ? "本轮已多次返回相同内容，本次未重复附加。" :
    "This content was returned multiple times this turn. No additional copy attached.";
}
const statusResult = (text: string) => ({ isError: false, content: [{ type: "text", text }] });

export function callTool(name: string, args: Json, meta: Json | undefined, sessionsDir = join(codexHome(), "sessions"), resultBytes?: number): Json {
  if (name === "cam_read_log" || name === "cam_read_audio") {
    const audio = name === "cam_read_audio";
    const text = audio ? "Audio or requested range unavailable." : "Log or requested range unavailable.";
    const unavailable = { isError:true,content:[{type:"text",text}] };
    try {
      const turn = meta?.["x-codex-turn-metadata"];
      if (!meta || !turn || (audio && Object.keys(args).some(k=>!["id","startMs","endMs"].includes(k)))) return unavailable;
      const thread = readerThread(sessionsDir,meta,turn,audio);
      if (!thread) return unavailable;
      const dir=selectionDirOf(dataDir()), selection=effectiveSelection(thread,sessionsDir,dir);
      if (selection.threadId!==thread) return unavailable;
      if (audio) {
        const clip=readNativeAudio(sessionsDir,dir,selection,turn.turn_id,args,meta.itemId,meta.callId);
        if (!clip) return unavailable;
        const content = [{type:"audio",data:clip.data,mimeType:clip.mime}];
        const status = duplicateRead(currentLang());
        if (repeatedRead(clip.index,selection,sessionsDir,meta.callId,[name,clip.query],content,status,clip.source))
          return statusResult(status);
        return {isError:false,content};
      }
      const read=readLog(sessionsDir,dir,selection,turn.turn_id,args,meta.itemId,meta.callId);
      if (!read) return unavailable;
      const content = [{type:"text",text:JSON.stringify(read.page)}];
      const status = JSON.stringify({id:args.id,repeated:true,text:"",next:null});
      if (repeatedRead(read.index,selection,sessionsDir,meta.callId,
          [name,args.id,args.start,args.count,args.offset??0,args.find],content,status))
        return statusResult(status);
      return {isError:false,content};
    } catch { return unavailable; }
  }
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
  const panel = (state: PanelState, extra: Json = {}) => ({ ...state, engineRunning, setup: setupState(), update: updateView("codex", versionOf()),
    ...(threadId===own && !fromModel(meta) && videoAvailable(dataDir()) ? {videoPanel:true}:{}),
    ...(threadId === own ? {} : { switchedFrom: own }), ...extra });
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
    if (!ids.length) return { content: [{ type: "text", text: words.empty }], isError: true };
    const unavailable = () => ({ content: ids.map(id => ({ type: "text", text: words.unavailable(id) })), isError: true });
    const turn = meta?.["x-codex-turn-metadata"];
    const claims = [meta?.threadId, meta?.thread_id, turn?.thread_id].filter(id => id != null);
    if (!claims.length || claims.some(id => id !== threadId)) return unavailable();
    const turns = [turn?.turn_id, turn?.turnId, meta?.turn_id, meta?.turnId].filter(id => id != null);
    if (turns.some(id => typeof id !== "string" || !id || id !== turns[0])) return unavailable();
    // v0.7: a side chat's images are those of the task it came from.
    const origin = sideChatOrigin(threadId, turn?.forked_from_thread_id, sessionsDir);
    const dir = selectionDirOf(dataDir());
    let index: ThreadIndex, selection: Selection;
    try {
      if (turn?.session_id != null && turn.session_id !== threadId && !sharesSpawnSession(sessionsDir, threadId, turn))
        return unavailable();
      // Only where the user switched automatic selection on; otherwise images come back only when the user checks them.
      selection = origin ? sideChatSelection(origin, sessionsDir, dir) : effectiveSelection(threadId, sessionsDir, dir);
      if (!selection.auto) {
        logMcp({ event: "fetch", threadId, ids, refused: "automatic selection is off" });
        return { content: [{ type: "text", text: words.off }], isError: true };
      }
      index = origin ? sideChatIndex(sessionsDir, dir, threadId, origin)
        : loadFetchIndex(sessionsDir, threadId, turns[0], meta?.itemId, meta?.callId);
    } catch {
      logMcp({ event: "fetch", threadId, ...(origin ? { from: origin } : {}), ids, refused: "unverified history" });
      return unavailable();
    }
    const entries = ids.map(asked => {
      const id = asked.trim().toUpperCase();
      const image = index.aliases?.get(id) ?? index.images.find((candidate) => candidate.id === id);
      if (!image) return { id: asked, label: words.missing(asked) };
      if (!image.mime || !image.base64Chars || index.nativeVideoKeys?.has(image.key))
        return { id, label: words.unavailable(id) };
      return { id, image, label: fetchedLabel(image, lang) };
    });
    const plan = imageBatchPlan(entries, resultBytes ?? codexImageResultBudget(), lang);
    if (plan) {
      logMcp({ event: "fetch", threadId, asked: ids.length, found: [], refused: "reply too large" });
      return plan;
    }
    const content: Json[] = [];
    const found: string[] = [];
    let afterCompaction = 0;
    const originals = verifiedImages(index);
    for (const { id, image, label } of entries) {
      if (!image) { content.push({ type: "text", text: label }); continue; }
      const data = originals.data(image);
      if (!data) { content.push({ type: "text", text: words.unavailable(id) }); continue; }
      content.push({ type: "text", text: label }, { type: "image", data, mimeType: image.mime });
      found.push(image.id);
      if (image.compacted) afterCompaction++;
    }
    const status = duplicateRead(lang);
    if (found.length === ids.length && repeatedRead(index,selection,sessionsDir,meta?.callId,[name,found],content,status))
      return statusResult(status);
    recordUsage({ fetched: found.length, afterCompaction });
    logMcp({ event: "fetch", threadId, ...(origin ? { from: origin } : {}), ids, found });
    return { content, isError: ids.length > 0 && !found.length };
  }
  if (name === "cam_image") {
    const image = imageFor(threadId, String(args.id), Number(args.maxSide ?? 160), options);
    // The image data goes in _meta, which only the panel sees.
    return { content: [{ type: "text", text: say(lang, image.dataUrl ? "call.imageOk" : "call.imageNone") }], structuredContent: { id: image.id, available: image.dataUrl !== null },
      _meta: { dataUrl: image.dataUrl, threadId: image.threadId, revision: image.revision } };
  }
  throw new Error(`unknown tool ${name}`);
}

export function createCodexHost(port: number): { host: McpHost<Json | Promise<Json>>; setEngineRunning: (running: boolean) => void; codexHome: () => string } {
  let listed=false;
  const audio = audioPublisher(dataDir());
  const video = audioPublisher(dataDir(),"video");
  enginePort = port;
  // v0.6: the panel may read a selection before the engine has started: the same start for both (selection.ts).
  ensureAutoDefault(selectionDirOf());
  setupState(); // what Codex read when it started this session
  setPixelCache(pixelCacheDirOf());
  setPanelCacheProducer(dataDir());
  startUpdater("codex", () => codexPlatform(), {
    running: versionOf(),
    onResult: (outcome) => { if (outcome.ran) logMcp({ event: "update", host: "codex", ...outcome.status }); },
  });
  return {
    codexHome,
    setEngineRunning: (running) => { engineRunning = running; },
    host: {
      lang: () => currentLang(),
      tools: () => {
        const tools = toolsFor(currentLang(), audio.list(),videoAvailable(dataDir()),video.list());
        if(!listed) { announceReaders(selectionDirOf()); listed=true; }
        return tools;
      },
      resources: () => [{ uri: PANEL_URI, name: say(currentLang(), "resource.name"), mimeType: PANEL_MIME }],
      readResource,
      callTool: (name, args, meta, resultBytes) => {
        if (name === "cam_panel_project") return import("./project-host-panel.ts").then(
          ({ codexProjectPanel }) => codexProjectPanel(dataDir(), codexHome(), args, meta));
        if(name==="cam_video_panel")return panelVideoAsync(dataDir(),codexHome(),args,meta);
        if(name==="cam_view_clip")return callViewClip(port,video,currentLang(),args,meta);
        if(name==="cam_listen")return callListen(port,audio,currentLang(),args,meta);
        return callTool(name, args, meta, undefined, resultBytes);
      },
      shouldLogCall: (name, meta) => ["cam_set_selection", "cam_setup", "cam_bind"].includes(name) || fromModel(meta),
      fromModel,
    },
  };
}
