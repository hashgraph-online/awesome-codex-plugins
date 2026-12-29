// Purpose: the engine — local proxy between Codex and the ChatGPT backend. Automatic main tasks can use
// native incremental WebSocket turns with full HTTP fallback. One instance per
// machine, exits once no Codex process is left, and keeps per-thread statistics of the latest request.
// P4: the statistics also name the images each full request carried (the panel's size baseline), and note a
// WebSocket turn that kept running after images were unchecked (it cannot be rewritten).
// v0.1-3: reports its build and version; POST /__cam/retire hands the port to a newer engine (see engine.ts).
// v0.1-11: pixel fingerprints go to the shared cache in the data directory, for the panels to reuse.
// v0.1-14: the text for the model is in the language the panel last reported (Codex's interface language).
// v0.3: automatic selection — a thread with it on leaves out the images of earlier turns that are not pinned, and a
// copy the model fetched is sent in its own turn only (spec v0.3).
// v0.4: Claude Code too. Older clients are recognized by their own headers; ambiguous legacy requests are refused.
// 2026-10-22: Codex logged in with an API key goes to api.openai.com/v1 instead (see routeOf).
// v0.9: registered providers bind the client protocol and original endpoint, with a separate listener for new routes.
// Only metadata is logged (never auth headers or conversation content).
// Input: [--port 17891] [--stay (no auto-exit)] [--force-http] [--dump-requests (synthetic test threads only)];
// the outbound proxy is taken from HTTPS_PROXY/HTTP_PROXY or the system proxy settings (Windows, macOS).
// Output: responses streamed back to Codex; <data dir>/proxy/<date>.jsonl; <data dir>/state/requests/<thread>.json.

// v0.11: this file is the engine's entry (docs/history/v0.11/plan.md): the server, routing and the order of a request's steps.
// The way to the services is core/engine/transport.ts; what is particular to Codex and to Claude Code is in
// adapters/codex/engine.ts, adapters/claude/engine.ts and adapters/claude/panel-web.ts.

import http, { type IncomingHttpHeaders } from "node:http";
import type net from "node:net";
import { existsSync, mkdirSync, readFileSync, watch, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import type { Duplex } from "node:stream";
import { setTimeout as sleep } from "node:timers/promises";
import { childOf, recordChild } from "./adapters/codex/children.ts";
import { claudeHome, loadClaudeIndex } from "./adapters/claude/claude-index.ts";
import { ProjectIdentities } from "./project-identity.ts";
import type { AppAppend } from "./project-app-audio.ts";
import { watchProjects } from "./project-watcher.ts";
import { codexProject } from "./adapters/codex/media-scope.ts";
import { Catalog } from "./core/project/database.ts";
import { CLAUDE_HOST, claudeConversationRequest, claudeIdentity, prepareClaudeImageSizes, claudeNeedsRewrite, LATE_STEP_MS, LATE_WAIT_MS, rewriteClaudeBody, thinkingRejected, type ClaudeAttempt } from "./adapters/claude/engine.ts";
import { claudePanelApi, claudePanelPage, PANEL_PAGE_CSP } from "./adapters/claude/panel-web.ts";
import { codexHome } from "./adapters/codex/codexconfig.ts";
import { AudioRelay, type AudioEdit } from "./adapters/codex/audio-relay.ts";
import { audioCompletion } from "./core/engine/audio-completion.ts";
import { handleAudioRpc, handleVideoRpc } from "./audio-rpc.ts";
import { CODEX_BASE, imageSizesOf, nativeRequest, needsRewrite, OPENAI_API_HOST, requestIdentity, rewriteBody, rewriteCodexInput, UPSTREAM_HOST, type RequestIdentity } from "./adapters/codex/engine.ts";
import { codexHistoryLimit, codexRequestReader } from "./adapters/codex/request-reader.ts";
import { HttpRewriters } from "./adapters/codex/http-pool.ts";
import { withHistoryCache } from "./adapters/codex/thread-index.ts";
import { codexSession } from "./adapters/codex/session-chain.ts";
import { reviewReadBytes } from "./core/handoff/native.ts";
import { manageSocket, type WsPreview } from "./adapters/codex/ws.ts";
import { managedThread } from "./adapters/codex/ws-input.ts";
import { WsRecovery, type WsAttempt } from "./adapters/codex/ws-recovery.ts";
import { canPause, CodexRecovery, recoveryNotice } from "./adapters/codex/recovery.ts";
import { commitReplay, ReplayPressure, replayTarget, type ReplayBudget } from "./adapters/codex/replay.ts";
import { effectiveSelection } from "./adapters/codex/selection.ts";
import { describeBody } from "./core/engine/describe-body.ts";
export { describeBody };
import { connectDirectlyIfGone, keepRouted, pluginGone, usesEngine } from "./adapters/codex/setup.ts";
import { setPixelCache } from "./core/pixels.ts";
import { pruneDiskCaches, prunePlatformOrphans } from "./core/disk-cache.ts";
import { REMEMBERED, type SentPrefix } from "./adapters/protocols/anthropic-messages/cache.ts";
import { readThinkingRecord, recordSent, writeThinkingRecord, type ThinkingRecord } from "./adapters/protocols/anthropic-messages/thinking.ts";
import { connectUpstream, decodeBodyAsync, encodeBodyAsync, hasUnsafeInteger, HOP_BY_HOP, log, outboundProxy, ownRequest, parseBodyAsync, readSystemProxyAsync, redactImages, type ParsedBody } from "./core/engine/transport.ts";
import { sendUpstream } from "./core/engine/upstream.ts";
import { BodyTooLarge, readManagedBody, requestLimit } from "./core/engine/request-body.ts";
import { isEntryPoint } from "./core/entry.ts";
import { LruCache } from "./core/memory.ts";
import { migrateDataOnce } from "./core/migrate-data.ts";
import { claudeRequestStatsDirOf, claudeSelectionDirOf, dataDir, pixelCacheDirOf, selectionDirOf } from "./core/paths.ts";
import { recordRequest } from "./core/request-stats.ts";
import { requestUsage } from "./core/engine/request-usage.ts";
import { responseUsage } from "./core/engine/response-usage.ts";
import type { Feedback, FeedbackStage } from "./core/cache-feedback.ts";
import { recordUsage } from "./core/usage.ts";
import { readRoute, registerRoute, routeBaseUrl, routingPort, validateBaseUrl, type ForwardRoute, type Platform } from "./core/routes.ts";
import { buildOf, codexRegistration, dataDirId, DEFAULT_PORT, ENGINE_SERVICE, probeEngine, startFailureFile, versionOf, watchForClients, type EngineBindFailure } from "./engine.ts";
import { currentLang } from "./adapters/codex/language.ts";
import { say } from "./core/messages.ts";
import { headerOf } from "./core/platform.ts";
import { formatOf, rewriteAntigravityStream, rewritePlatformRequest } from "./adapters/protocols/any.ts";
import { antigravityRequestReader } from "./adapters/protocols/gemini/request-reader.ts";
import { corePlatformOf, isPlatform } from "./platforms.ts";
import { ensureAutoDefault, ensureStableIds, selectionDir, stableIdTimes, THREAD_ID } from "./core/selection.ts";
import { Handoff } from "./handoff.ts";
import { profileLimit } from "./adapters/antigravity/handoff-profile.ts";
import { handoffPeer, projectPeer } from "./handoff-scope.ts";
import { pruneHandoffs } from "./core/handoff/store.ts";

type Json = Record<string, any>;

// Codex logged in with an API key keeps the base URL the plugin set and sends its key (Bearer sk-…, no
// chatgpt-account-id), which chatgpt.com does not take: those requests go to api.openai.com, /backend-api/codex/
// becoming /v1/ (2026-10-22, seen with a fake key against a local server). The request bodies are the same Responses
// requests, so they are rewritten as before.
export type { ForwardRoute };
export function routeOf(url: string, headers: IncomingHttpHeaders, root = dataDir()): ForwardRoute | null {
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
    return { host: target.hostname.replace(/^\[|\]$/g, ""), url: path + (query ? `?${query}` : ""), platform: registered.platform, protocol: target.protocol, port: Number(target.port || (target.protocol === "https:" ? 443 : 80)), clientPath };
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

// Lab launcher only. No command-line, environment or network setting can
// supply a callback to the ordinary engine.
type TransportTrial = { transportTrial: true; rebaseFirstImage: boolean; guardToolImages: boolean; preview?: WsPreview };
export async function runProxy(trial?: TransportTrial, observeInput?: (json: string) => void): Promise<void> {
  migrateDataOnce(); // v0.1-15: Windows moved the data folder
  // v0.6: tasks and sessions started from now on have automatic selection on by default (selection.ts).
  ensureAutoDefault(selectionDirOf());
  ensureAutoDefault(claudeSelectionDirOf());
  // v0.10: from now on Claude sessions resumed after a compaction keep their ids (claude-index.ts).
  ensureStableIds(claudeSelectionDirOf());
  const portIndex = process.argv.indexOf("--port");
  const port = Number(portIndex >= 0 ? process.argv[portIndex + 1] : DEFAULT_PORT);
  const providerPort = routingPort(port);
  const root = dataDir();
  const rootId = dataDirId(root);
  const waitIndex = process.argv.indexOf("--wait-pid");
  const waitPid = Number(waitIndex >= 0 ? process.argv[waitIndex + 1] : 0);
  let previousWriter = Number.isSafeInteger(waitPid) && waitPid > 0 && waitPid !== process.pid ? waitPid : null;
  const previousWriterAlive = () => {
    if (previousWriter === null) return false;
    try { process.kill(previousWriter, 0); } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ESRCH") previousWriter = null;
    }
    return previousWriter !== null;
  };
  let ready = false;
  // One engine per machine: a second start leaves the running one alone. v0.12: also one that is busy and answers
  // late (engine.ts, probeEngine), instead of trying to bind its port for a few seconds and failing.
  let running = await probeEngine(port, 800, undefined, root);
  if (running.kind === "busy") running = await probeEngine(port, 5000, undefined, root);
  if (running.kind === "conflict") {
    console.error(JSON.stringify({ port, code: "CAM_DATA_DIR_MISMATCH" }));
    process.exitCode = 1;
    return;
  }
  if (running.kind === "engine" || running.kind === "busy") {
    console.log(JSON.stringify({ alreadyRunning: true, pid: running.kind === "engine" ? running.health.pid : null, port }));
    return;
  }
  // --force-http answers every Responses WebSocket upgrade with 426, Codex's own signal to use HTTP for the session.
  const forceHttp = process.argv.includes("--force-http");
  const wsRecovery = new WsRecovery();
  const recovery = new CodexRecovery();
  const replayPressure = new ReplayPressure();
  const rewriters = new HttpRewriters();
  const dumpDir = process.argv.includes("--dump-requests") ? join(dataDir(), "p2", "requests") : null;
  const sessionsDir = join(codexHome(), "sessions");
  const homes = { codex: codexHome(), claude: claudeHome(),
    antigravity: resolve(process.env.GEMINI_HOME?.trim() || join(homedir(),".gemini")) };
  const handoff = new Handoff(root, homes);
  const projectIdentities = new ProjectIdentities(homes, handoff.google, root, () => retiredAt === null && !previousWriterAlive());
  // An unmanaged WS tunnel has no verified per-turn identity. Only a thread
  // in a participating project needs HTTP fallback for these tools.
  const projectHttp = (thread: string) => {
    if (!existsSync(join(root,"state","projects","v1"))) return false;
    try {
      const c = new Catalog(root,codexProject(homes.codex,thread).project,false);
      try { return c.config().enabled; } finally { c.db.close(); }
    } catch { return false; }
  };
  const claudeFetches = projectIdentities.claude;
  setPixelCache(pixelCacheDirOf());
  // v0.4: NO_PROXY may name one upstream host and not the other. v0.12: read again after a minute, so turning the
  // system proxy on or off (a VPN app does) reaches a running engine; it used to keep the setting it started with.
  // Refresh the OS proxy setting asynchronously in a single background flight so /__cam/health and request paths
  // never block the event loop on reg.exe / scutil.
  let systemProxy: string | null = await readSystemProxyAsync(2000);
  let systemProxyAt = Date.now();
  let refreshingSystemProxy = false;
  const vias = new Map<string, { via: ReturnType<typeof outboundProxy>; at: number }>();
  const refreshSystemProxy = () => {
    if (refreshingSystemProxy || Date.now() - systemProxyAt < 60_000) return;
    refreshingSystemProxy = true;
    void readSystemProxyAsync(3000).then((next) => {
      if (next !== systemProxy) vias.clear();
      systemProxy = next;
      systemProxyAt = Date.now();
    }).finally(() => { refreshingSystemProxy = false; });
  };
  const viaSnapshot = (upstream: string) => {
    const now = Date.now();
    const known = vias.get(upstream);
    if (known && now - known.at < 60_000) return known.via;
    if (vias.size >= 64) {
      for (const [host, entry] of vias) if (now - entry.at >= 60_000) vias.delete(host);
      if (vias.size >= 64) vias.delete(vias.keys().next().value!);
    }
    const via = outboundProxy(process.env, () => systemProxy, upstream);
    vias.set(upstream, { via, at: now });
    return via;
  };
  const viaOf = (upstream: string) => {
    refreshSystemProxy();
    return viaSnapshot(upstream);
  };
  const via = viaSnapshot(UPSTREAM_HOST);
  const startedAt = new Date().toISOString();
  // v0.12: an error nothing else caught is logged and the engine carries on: each request is on its own, and exiting
  // ended every request in flight, of every task and session, without a trace (2026-11-22: 238 engines in a month
  // ended with no log line). Many in a minute means something is badly wrong: then it exits, and a plugin service
  // starts a fresh engine.
  const unexpected: number[] = [];
  const onUnexpected = (kind: string) => (error: unknown) => {
    const now = Date.now();
    unexpected.push(now);
    while (unexpected.length && now - unexpected[0] > 60_000) unexpected.shift();
    const stack = error instanceof Error && error.stack ? error.stack.split("\n").slice(0, 8).join("\n") : null;
    log({ at: new Date(now).toISOString(), event: "engine-error", pid: process.pid, kind, error: String(error), stack });
    if (unexpected.length > 20) {
      log({ at: new Date().toISOString(), event: "engine-exit", pid: process.pid, reason: "more than 20 unexpected errors in a minute" });
      process.exit(70);
    }
  };
  process.on("uncaughtException", onUnexpected("uncaught"));
  process.on("unhandledRejection", onUnexpected("unhandled-rejection"));
  // v0.11: when a plugin service last checked in (engine.ts, watchForClients); a platform other than Codex and Claude
  // Code keeps the engine this way.
  let lastClient = 0;
  const supervised = !process.argv.includes("--stay");
  let checkCodexAtExit: (() => void) | undefined;
  // v0.1-3: which code this engine runs, so the plugin can tell when an update needs a new engine.
  const build = buildOf();
  const version = versionOf();
  let sequence = 0;
  let coreWriteGen = 0;
  // v0.7: a subagent's or side chat's request, noted under its task for the task's panel (children.ts).
  const noteChild = (identity: RequestIdentity, at: string) => {
    try {
      const found = childOf(identity, sessionsDir, at);
      if (found) recordChild(found.task, found.id, found.child);
    } catch { /* only the panel's list misses it */ }
  };
  // v0.4: per Claude Code session, whether its account refuses thinking after a changed history and what was sent
  // (anthropic-messages/thinking.ts); the latest sessions stay in memory.
  const thinkingRecords = new Map<string, ThinkingRecord>();
  const thinkingOf = (sessionId: string): ThinkingRecord => {
    const record = thinkingRecords.get(sessionId) ?? readThinkingRecord(sessionId);
    thinkingRecords.delete(sessionId);
    thinkingRecords.set(sessionId, record);
    for (const key of thinkingRecords.keys()) if (thinkingRecords.size > 50) thinkingRecords.delete(key);
    return record;
  };
  // v0.10: per session, where the conversation requests sent last had their cache marks, newest first
  // (anthropic-messages/cache.ts); memory only.
  const sentPrefixes = new LruCache<SentPrefix[]>(50, (prefixes) =>
    // Each SHA-256 hex digest has 64 characters, plus the array reference and string overhead.
    prefixes.reduce((bytes, { hashes, marks }) => bytes + hashes.length * 160 + marks.length * 64, 0),
  );
  // v0.12: per session, the contents of images that went out before the transcript had them, so without ids (the
  // report's lateContent): the next turn sends them once more for their feature lines (core/session.ts missedLine).
  // Memory only; an engine restarted in between just leaves them out.
  const missedImages = new Map<string, Set<string>>();
  const rememberMissed = (sessionId: string, contents: string[]) => {
    const kept = [...(missedImages.get(sessionId) ?? []), ...contents].slice(-50);
    missedImages.delete(sessionId);
    missedImages.set(sessionId, new Set(kept));
    for (const key of missedImages.keys()) if (missedImages.size > 50) missedImages.delete(key);
  };
  const rememberPrefix = (sessionId: string, prefix: SentPrefix) => {
    const kept = [prefix, ...(sentPrefixes.get(sessionId) ?? [])].slice(0, REMEMBERED);
    sentPrefixes.set(sessionId, kept);
  };
  log({ at: startedAt, event: "engine-start", pid: process.pid, port, build, version });
  // Open WebSocket connections per thread. A transparent connection cannot revise server-held history,
  // so a thread with unchecked images must move to HTTP: its idle connections are closed, and its next upgrade gets 426.
  type Live = { client: Duplex; socket: net.Socket; last: number; closedForSelection: boolean; activeWhileUnchecked: boolean; path: string; identity: Json; managed?: boolean; busy?: () => boolean };
  const live = new Map<string, Set<Live>>();
  // v0.1-3: a newer plugin's engine takes over. This one stops listening at once, lets idle connections go (Codex
  // reconnects to the new engine), keeps serving requests and WebSocket turns already under way, then exits.
  const servers: http.Server[] = [];
  const sockets = new Set<Live>();
  let inFlight = 0;
  let upgrading = 0;
  const hasWork = () => inFlight > 0 || upgrading > 0 || sockets.size > 0;
  let retiredAt: number | null = null;
  let stopWatch: (() => void) | undefined;
  const audio = new AudioRelay(root, codexHome(), () => retiredAt === null && !previousWriterAlive());
  const retire = (by: string) => {
    if (retiredAt !== null) return;
    retiredAt = Date.now();
    stopWatch?.();
    log({ at: new Date().toISOString(), event: "engine-retire", pid: process.pid, build, by: by || null });
    for (const server of servers) { server.close(); server.closeIdleConnections(); }
    setInterval(() => {
      for (const connection of sockets) {
        // A managed request may be waiting for the model, decoding an
        // upload or draining the final response. Let it finish normally.
        if (connection.busy?.() || Date.now() - connection.last < 1500) continue;
        connection.socket.destroy();
        connection.client.destroy();
      }
      for (const server of servers) server.closeIdleConnections();
      const done = !hasWork();
      if (!done && Date.now() - retiredAt! < 10 * 60_000) return;
      log({ at: new Date().toISOString(), event: "engine-exit", pid: process.pid, reason: done ? "replaced by a newer engine" : "replaced by a newer engine; connections still open after 10 minutes were dropped" });
      process.exit(0);
    }, 250);
  };
  setInterval(() => {
    for (const [threadId, connections] of live) {
      const forkedFrom = [...connections][0]?.identity.forkedFrom ?? null;
      if (!needsRewrite(threadId, selectionDir, sessionsDir, forkedFrom)) continue;
      for (const connection of connections) {
        if (connection.managed) continue; // Each delta checks the selection before it is forwarded.
        if (Date.now() - connection.last < 1500) {
          // A turn still running here keeps the images the server already holds; noted once so the panel can say so.
          if (!connection.activeWhileUnchecked) {
            connection.activeWhileUnchecked = true;
            recordRequest(threadId, { at: new Date().toISOString(), transport: "websocket", event: "active-while-unchecked", path: connection.path, ...connection.identity });
          }
          continue;
        }
        connection.closedForSelection = true;
        connection.socket.destroy();
        connection.client.destroy();
      }
    }
  }, 500).unref();

  const onRequest = (req: http.IncomingMessage, res: http.ServerResponse) => {
    if (req.url === "/__cam/health") {
      if (!ready) { res.writeHead(503).end(); return; }
      const clientRoot = req.headers["x-cam-data-dir-id"];
      const client = req.headers["x-cam-client"];
      if (client && (clientRoot === undefined || clientRoot === rootId)) lastClient = Date.now();
      if (supervised && !checkCodexAtExit && retiredAt === null && client === "codex" && clientRoot === rootId && ownRequest(req.headers) && req.headers.origin === undefined) {
        const { file, record } = codexRegistration(root, codexHome(), port, process.pid, startedAt);
        let registered = false;
        try { registered = readFileSync(file, "utf8") === record; } catch { /* Codex has not registered yet */ }
        if (registered) checkCodexAtExit = superviseCodex();
      }
      res.writeHead(200, { "content-type": "application/json" });
      const now = viaSnapshot(UPSTREAM_HOST);
      res.end(JSON.stringify({ ok: true, service: ENGINE_SERVICE, pid: process.pid, startedAt, port, build, version, dataDirId: rootId, codexMaintenance: supervised ? !!checkCodexAtExit : undefined, routingVersion: 1, routingPort: providerPort, upstream: UPSTREAM_HOST, upstreams: [UPSTREAM_HOST, CLAUDE_HOST, OPENAI_API_HOST], via: now ? `${now.host}:${now.port}` : "direct" }));
      return;
    }
    if (req.url === "/__cam/listen" || req.url === "/__cam/view-clip") {
      if (req.method !== "POST" || !ownRequest(req.headers) || req.headers.origin !== undefined ||
          retiredAt !== null || previousWriterAlive()) {
        req.resume(); res.writeHead(403).end(); return;
      }
      const rpc = req.url==="/__cam/view-clip"
        ? handleVideoRpc(req,res,root,(args,meta)=>audio.viewClip(args,meta))
        : handleAudioRpc(req,res,root,(args,meta)=>audio.listen(args,meta));
      void rpc.catch(()=>res.destroy());
      return;
    }
    if (req.url === "/__cam/project-identity") {
      if (req.method !== "POST" || !ownRequest(req.headers) || req.headers.origin !== undefined ||
          retiredAt !== null || previousWriterAlive()) {
        req.resume(); res.writeHead(403).end(); return;
      }
      void projectIdentities.handle(req, res).catch(() => res.destroy());
      return;
    }
    if (req.url === "/__cam/handoff") {
      if (req.method !== "POST" || !ownRequest(req.headers) || req.headers.origin !== undefined ||
          req.headers["x-cam-panel"] !== "1" || req.headers["content-type"] !== "application/json") {
        req.resume(); res.writeHead(403); res.end(); return;
      }
      let body = "";
      req.setEncoding("utf8");
      req.on("data", (part: string) => { if (body.length <= 1024) body += part; });
      req.on("end", () => {
        let accepted = false;
        try {
          const input = JSON.parse(body);
          accepted = retiredAt === null && !previousWriterAlive() && body.length <= 1024 && handoff.event(input);
          if (accepted) projectIdentities.event(input);
        } catch { /* host will skip this turn */ }
        res.writeHead(accepted ? 204 : 400); res.end();
      });
      return;
    }
    if (req.url === "/__cam/routes") {
      if (req.method !== "POST" || !ownRequest(req.headers) || req.headers.origin !== undefined || req.headers["x-cam-panel"] !== "1") {
        req.resume(); res.writeHead(403, { "content-type": "application/json" }); res.end(JSON.stringify({ error: "forbidden" })); return;
      }
      const chunks: Buffer[] = [];
      let size = 0;
      req.on("data", (chunk: Buffer) => { size += chunk.length; if (size <= 8192) chunks.push(chunk); });
      req.on("end", () => {
        try {
          if (size > 8192) { res.writeHead(413); res.end(); return; }
          const input = JSON.parse(Buffer.concat(chunks).toString("utf8"));
          if (!isPlatform(input.platform)) throw new Error("unknown platform");
          validateBaseUrl(input.baseUrl, port);
          const route = registerRoute(input);
          res.writeHead(200, { "content-type": "application/json", "cache-control": "no-store" });
          res.end(JSON.stringify({ id: route.id, baseUrl: routeBaseUrl(port, route.id).replace("localhost", "127.0.0.1"), handoffVersion: 1 }));
        } catch { res.writeHead(400, { "content-type": "application/json" }); res.end(JSON.stringify({ error: say(currentLang(), "proxy.invalidRoute") })); }
      });
      return;
    }
    if (req.url === "/__cam/retire" && req.method === "POST") {
      const expectedPid = req.headers["x-cam-expected-pid"];
      const expectedRoot = req.headers["x-cam-data-dir-id"];
      if ((expectedPid !== undefined && expectedPid !== String(process.pid)) || (expectedRoot !== undefined && expectedRoot !== rootId)) {
        req.resume();
        res.writeHead(409, { "content-type": "application/json" });
        res.end(JSON.stringify({ retiring: false }));
        return;
      }
      res.writeHead(200, { "content-type": "application/json", connection: "close" });
      res.end(JSON.stringify({ retiring: true, pid: process.pid }));
      retire(String(req.headers["x-cam-build"] ?? ""));
      return;
    }
    // v0.4: a Claude Code session's panel: the page (panel.html as in Codex, with panel-web.js), and its API.
    if (req.method === "GET" && (req.url ?? "").split("?")[0] === "/__cam/panel") {
      if (!ownRequest(req.headers)) { res.writeHead(403, { "content-type": "text/plain" }); res.end("forbidden"); return; }
      let page: string;
      try {
        page = claudePanelPage();
      } catch (error) {
        res.writeHead(500, { "content-type": "text/plain" });
        res.end(String(error));
        return;
      }
      res.writeHead(200, { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "content-security-policy": PANEL_PAGE_CSP, "x-content-type-options": "nosniff", "referrer-policy": "no-referrer" });
      res.end(page);
      return;
    }
    if ((req.url ?? "").startsWith("/__cam/claude/")) {
      const fetchCall = req.url === "/__cam/claude/fetch";
      if (fetchCall && (req.method !== "POST" || !ownRequest(req.headers) || req.headers.origin !== undefined ||
          req.headers["x-cam-panel"] !== "1" || req.headers["content-type"] !== "application/json")) {
        req.resume(); res.writeHead(403).end(); return;
      }
      const chunks: Buffer[] = [];
      let size = 0;
      req.on("data", (chunk: Buffer) => { size += chunk.length; if (size <= 64 * 1024) chunks.push(chunk); });
      req.on("end", async () => {
        const body = size <= 64 * 1024 ? Buffer.concat(chunks).toString("utf8") : null;
        let answer;
        if (fetchCall) {
          if (!body || retiredAt !== null) { res.writeHead(400).end(); return; }
          try {
            const input = JSON.parse(body);
            answer = claudeFetches.handle(input);
            if (answer.status === 200 && input.op === "end")
              projectIdentities.event({session:input.session,event:"clear"});
          }
          catch { res.writeHead(400).end(); return; }
        } else if (req.url?.split("?")[0] === "/__cam/claude/project") {
          try { answer = await projectIdentities.panel.request(req.method ?? "GET", req.url, req.headers, body); }
          catch { res.writeHead(403).end(); return; }
        } else {
          answer = claudePanelApi(req.method ?? "GET", req.url ?? "/", req.headers, body, { version });
        }
        res.writeHead(answer.status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
        res.end(JSON.stringify(answer.body));
      });
      return;
    }
    inFlight++;
    res.on("close", () => { inFlight--; });
    // Once retired, no connection stays open for a next request.
    if (retiredAt !== null) res.shouldKeepAlive = false;
    const id = ++sequence;
    const started = Date.now();
    const route = routeOf(req.url ?? "/", req.headers);
    if (!route) {
      req.resume(); res.writeHead(421, { "content-type": "text/plain; charset=utf-8" }); res.end(say(currentLang(), "proxy.unknownRoute"));
      log({ at: new Date(started).toISOString(), id, transport: "http", status: 421, reason: "unrecognized or conflicting provider route" });
      return;
    }
    const path = route.clientPath ?? (req.url ?? "/").split("?")[0];
    if (req.method === "POST" && (formatOf(path) !== null || /\/(responses\/compact|images\/(generations|edits))$/.test(path))) lastClient = Date.now();
    const upstream = route.host;
    const platform = route.platform ?? (upstream === CLAUDE_HOST ? "claude" : "codex");
    const identity = requestIdentity(req.headers);
    let peer = req.method === "POST" ? handoffPeer(route, req.headers) : null;
    // A composer header alone does not require synchronous grant callbacks.
    // Keep incomplete, unrelated or oversized sessions on the ordinary HTTP
    // worker path. Project tools authenticate separately below.
    if (peer?.host === "codex" && identity.turnTrigger === "composer") {
      try {
        const { pages } = codexSession(homes.codex, peer.session);
        const owner = pages[0].header.payload;
        if (!owner.creator_user_id || owner.creator_account_id !== peer.account ||
            pages.reduce((n, page) => n + page.end, 0) > reviewReadBytes) peer = null;
      } catch { peer = null; }
    }
    if (platform === "codex" && req.method === "POST" && path === CODEX_BASE + "responses" &&
        identity.threadId && identity.turnId && retiredAt === null && !previousWriterAlive()) {
      projectIdentities.observe(projectPeer(route,req.headers) ??
        {host:"codex",session:identity.threadId,turn:identity.turnId},{});
    }
    const appProfile = req.method === "POST" && platform === "antigravity" ? handoff.google.bootstrap(route,req.headers) : null;
    let projectAudio: AppAppend | null = null;
    let appDecoded: Buffer | undefined;
    const prepareHandoff = (json: Json, available: number, bufferedText?: string) => {
      const sender = peer ?? (platform === "antigravity" && req.method === "POST" ? handoff.google.peer(route,req.headers,json,bufferedText) : null);
      if (retiredAt !== null || previousWriterAlive()) return null;
      if (platform !== "codex") projectIdentities.observe(sender, json);
      if (sender?.host === "antigravity") projectAudio = projectIdentities.prepareAudio(sender,json);
      return sender ? handoff.prepare(sender,json,false,available) : null;
    };
    const rewrite = platform === "codex" && req.method === "POST" && /\/responses(\/compact)?$/.test(path) && needsRewrite(identity.threadId, selectionDir, sessionsDir, identity.forkedFrom);
    const native = rewrite && nativeRequest(req.headers, identity);
    const main = native && upstream === UPSTREAM_HOST && !route.platform && path === CODEX_BASE + "responses" &&
      typeof identity.threadId === "string" && THREAD_ID.test(identity.threadId) ? identity.threadId : undefined;
    const incident = main ? recovery.active(main) : undefined;
    const pendingNotice = main ? recovery.pending(main) : undefined;
    const resumeGroups = rewrite && !!identity.threadId && !!identity.turnId && !identity.forkedFrom &&
      route.host === UPSTREAM_HOST && !route.platform && path === CODEX_BASE + "responses" &&
      wsRecovery.imageTurn(identity.threadId) === identity.turnId;
    // v0.4: a Claude Code request of a session's main conversation (a subagent's loop has its own); rewritten like a
    // Codex thread's once something is unchecked there.
    const claude = platform === "claude" ? claudeIdentity(req.headers) : null;
    const claudeSession = claude?.sessionId && !claude.agentId && req.method === "POST" && path === "/v1/messages" ? claude.sessionId : null;
    // Once the engine has sent the session a changed history, every request of it is looked at, even with nothing left
    // out now: thinking made after a changed history no longer fits the history as it was.
    const thinking = claudeSession ? thinkingOf(claudeSession) : null;
    const claudeRewrite = claudeNeedsRewrite(claudeSession) || !!thinking?.edited || !!(claudeSession && peer?.host === "claude");
    const claudeFields = claude ? { claudeSessionId: claude.sessionId, claudeAgentId: claude.agentId } : {};
    // v0.11: a platform using the core alone (platforms.ts): every model request but its side requests, automatic
    // selection always on (adapters/protocols/any.ts).
    const core = corePlatformOf(route.platform);
    const coreRewrite = !!core && req.method === "POST" && formatOf(path) !== null && !core.sideRequest?.(req.headers);
    const coreSession = core ? core.sessionOf?.(req.headers) ?? headerOf(req.headers, "x-cam-session") : null;
    const coreFields = core ? { platform: core.name } : {};
    let requestBytes = 0;
    let responseBytes = 0;
    let status = 0;
    let finished = false;
    let extra: Json = {};
    let transport: Json = {};
    let workerStatus: ((bytes?: number) => void) | undefined;
    let workerNote: Uint8Array | null | undefined;
    // A transport callback can run before an overdue timer fires. Include
    // the last interval when the request finishes, too.
    let tick = performance.now(), worstDelay = 0;
    const sample = () => {
      const now = performance.now();
      worstDelay = Math.max(worstDelay, now - tick - 100);
      tick = now;
    };
    const timer = setInterval(sample, 100).unref();
    if (incident) extra.recovery = "isolated connection";
    let notice = false;
    const settleNotice = (sent: boolean) => {
      if (!notice || !pendingNotice) return;
      notice = false;
      pendingNotice.notice = sent ? "sent" : "pending";
    };
    const dumpName = (suffix: string) => join(dumpDir!, `${new Date(started).toISOString().replaceAll(":", "-")}-${id}${suffix}`);
    let decodedBytes: number | null = null;
    let details: Json = {};
    let imageSizes: Record<string, number> | null = null;
    let resolveSizes: ReturnType<typeof prepareClaudeImageSizes> | undefined;
    let claudeRetryThrough: number | undefined;
    // Keep only the counters and image references needed when the response ends.
    const measure = (bytes: number | null, json: Json | null) => {
      decodedBytes = bytes;
      if (bytes === null) return;
      try {
        if (!json) throw new Error("unparsed");
        details = describeBody(path, json);
        if (/\/responses$/.test(path) && Array.isArray(json.input)) imageSizes = imageSizesOf(json.input);
        if (claudeSession && Array.isArray(json.messages)) resolveSizes = prepareClaudeImageSizes(json.messages);
        if (dumpDir && (/\/responses$/.test(path) || path === "/v1/messages")) {
          mkdirSync(dumpDir, { recursive: true });
          const headers = Object.fromEntries(Object.entries(req.headers).filter(([name]) => /^(x-codex|session_id|conversation_id|openai-beta|content-|anthropic-(beta|version)|x-claude-code-|user-agent)/.test(name)));
          writeFileSync(dumpName(".json"), JSON.stringify({ path, headers, body: redactImages(json) }, null, 2));
        }
      } catch { details = { kind: "unparsed" }; }
    };
    const finish = (error?: string) => {
      if (finished) return;
      finished = true;
      clearInterval(timer);
      sample();
      workerStatus?.();
      if (worstDelay >= 10) extra.loopDelayMs = Math.round(worstDelay);
      if (error || status >= 400) Object.assign(extra, transport);
      else for (const key of ["connectionId","streamId","uploadMaxWaitMs","uploadWrittenBytes"]) {
        if (transport[key] !== undefined) extra[key] = transport[key];
      }
      try {
        if (resolveSizes && claudeSession) {
          try { imageSizes = resolveSizes(loadClaudeIndex(claudeSession, claudeHome(), stableIdTimes(claudeSelectionDirOf())), claudeRetryThrough); }
          catch { /* A missing transcript only loses the per-image breakdown. */ }
        }
        const entry = { at: new Date(started).toISOString(), id, transport: "http", method: req.method, path, ...(upstream === OPENAI_API_HOST ? { upstream } : {}), status, requestBytes, decodedBytes, contentEncoding: req.headers["content-encoding"] ?? null, responseBytes, ms: Date.now() - started, ...identity, ...claudeFields, ...coreFields, ...details, ...extra, error: error ?? null };
        log(entry);
        // Image keys go to the per-thread statistics only, not to the log.
        if (/\/responses$/.test(path)) {
          recordRequest(identity.threadId, imageSizes ? { ...entry, imageSizes } : entry);
          noteChild(identity, entry.at);
        }
        if (claudeSession && (claudeConversationRequest(details) || extra.rewrite?.blocked)) recordRequest(claudeSession, imageSizes ? { ...entry, imageSizes } : entry, claudeRequestStatsDirOf());
      } catch { /* lost: this request's log line and statistics */ }
    };
    // What to send, in order: body null streams the request through unchanged. v0.4: Anthropic refusing an attempt's
    // thinking after the changed history (thinkingRejected) moves on to the next one (see ClaudeAttempt), the last being
    // the original as Claude Code built it; the statistics say which went out (the panel shows a fallback).
    type Attempt =
      | { kind: "claude"; attempt: ClaudeAttempt; waited: number }
      | { kind: "plain"; body: Buffer | null; raw?: Buffer; report: Json | null; edited: boolean; prefix?: SentPrefix; audio?: AudioEdit };
    const connecting = new AbortController();
    res.once("close", () => {
      if (!res.writableFinished) { settleNotice(false); connecting.abort(); finish("client closed before the response ended"); }
    });
    // Finish selection before contacting the provider. Only the outgoing body needs to stay
    // available for retries (upstream.ts), so large Codex histories can release the original as they stream in.
    const hasBody = req.headers["content-length"] !== undefined || req.headers["transfer-encoding"] !== undefined;
    const coding = req.headers["content-encoding"]?.trim().toLowerCase();
    const encoding = coding === "x-gzip" ? "gzip" : coding;
    let withoutTransfer: (() => Attempt[]) | undefined;
    let validTransfer: (() => boolean) | undefined;
    let deliveredTransfer: (() => void) | undefined;
    let confirmReplay: (() => void) | undefined;
    let pendingFeedback: Feedback | undefined;
    // Only direct Claude conversations can calibrate the placement of cache marks.
    const directClaude = claudeSession && upstream === CLAUDE_HOST && !route.platform &&
      (!route.protocol || route.protocol === "https:") && (!route.port || route.port === 443);
    const stageFeedback: FeedbackStage | undefined = directClaude ? commit => { pendingFeedback = commit; } : undefined;
    const send = async (attempts: Attempt[], fallbackBody: Buffer | null, at = 0): Promise<void> => {
      if (res.destroyed) { attempts.length = 0; return; }
      const entry = attempts[at];
      let completeAudio: AudioEdit["complete"];
      let body: Buffer | null;
      let raw: Buffer | undefined;
      let report: Json | null;
      let edited: boolean;
      let prefix: SentPrefix | undefined;
      let meta: Pick<ClaudeAttempt, "history" | "sent" | "made" | "sure"> | null = null;
      try {
        if (entry.kind === "claude") {
          const built = entry.attempt.materialize(true);
          body = built.body;
          raw = built.raw;
          report = entry.waited ? { ...built.report, waitedMs: entry.waited } : built.report;
          edited = built.edited;
          prefix = built.prefix;
          meta = { history: entry.attempt.history, sent: entry.attempt.sent, made: entry.attempt.made, sure: entry.attempt.sure };
        } else {
          body = entry.body;
          raw = entry.raw;
          report = entry.report;
          edited = entry.edited;
          prefix = entry.prefix;
        }
        if (entry.kind === "plain" && entry.audio) {
          // Retain the ordinary rewrite for a revocation or encode failure.
          try {
            const encoded = await encodeBodyAsync(entry.audio.raw, encoding);
            if (res.destroyed) return;
            if (encoded.length <= limit && entry.audio.commit()) {
              completeAudio = entry.audio.complete;
              raw = entry.audio.raw; body = encoded; edited = true;
              report = { ...report, audio: entry.audio.counts, decodedAfter: raw.length, encodedAfter: body.length };
            }
          } catch { /* the ordinary response still describes a reference only */ }
          entry.audio=undefined;
        }
        if (raw && !report?.audio) {
          body = await encodeBodyAsync(raw, encoding);
          if (report) report = { ...report, encodedAfter: body.length };
        }
      } catch (error) {
        pendingFeedback=undefined;
        if (fallbackBody === null && hasBody && entry.kind === "plain" && entry.raw) throw error;
        body = hasBody ? fallbackBody : null;
        raw = undefined;
        report = { skipped: `rewrite failed: ${String(error)}` };
        edited = false;
        prefix = undefined;
        meta = null;
        attempts.length = 0;
      }
      if (res.destroyed) { attempts.length = 0; return; }
      // Encoding a large request or retrying Claude's signed thinking may take
      // long enough for /clear, opt-out or another edit. Rebuild the ordinary
      // single-session request, including all manual exclusions, in that case.
      if (edited && report?.handoff && validTransfer && withoutTransfer &&
          (retiredAt !== null || previousWriterAlive() || !validTransfer() || (raw && raw.length > limit))) {
        const rebuilt = withoutTransfer();
        withoutTransfer = validTransfer = undefined;
        attempts.length = 0;
        return send(rebuilt, fallbackBody);
      }
      // An outstanding notice can outlive the pause, or be delivered alongside a
      // mandatory size reduction. Never replace the selected body with the original.
      if (!notice && main && pendingNotice && replayBudget && body && !report?.skipped &&
          !report?.handoff && !completeAudio && !report?.recovery && pendingNotice.notice === "pending" &&
          (raw?.length ?? decodedBytes ?? Infinity) <= replayBudget.limit && canPause(main, sessionsDir, selectionDir)) {
        try {
          const parsed = workerNote === undefined ? (await parseBodyAsync(raw ?? body, raw ? undefined : encoding)).parsed : null;
          const note = workerNote ? Buffer.from(workerNote.buffer, workerNote.byteOffset, workerNote.byteLength) :
            parsed && recoveryNotice(parsed, main, identity.turnId!, sessionsDir, currentLang(), replayBudget.limit);
          if (note) {
            const encoded = await encodeBodyAsync(note, encoding);
            if (encoded.length <= limit && !res.destroyed && recovery.pending(main) === pendingNotice &&
                canPause(main, sessionsDir, selectionDir)) {
              raw = note; body = encoded; edited = true;
              report = { ...report, decodedAfter: note.length, encodedAfter: encoded.length };
              pendingNotice.notice = "sending";
              extra.recoveryNotice = notice = true;
            }
          }
        } catch { /* Optional. Keep the exact prepared request. */ }
        if (res.destroyed) return;
      }
      if (projectAudio && (raw || appDecoded) && !report?.skipped && !report?.handoff) {
        try {
          const delivery = await projectAudio((raw ?? appDecoded)!,limit);
          if (delivery) {
            const encoded = await encodeBodyAsync(delivery.raw,encoding);
            if (res.destroyed) return;
            if (encoded.length <= limit && retiredAt === null && !previousWriterAlive() && delivery.valid()) {
              raw = delivery.raw;
              body = encoded;
              edited = true;
              report = {...report,projectAudio:true,decodedAfter:raw.length,encodedAfter:body.length};
            }
          }
        } catch { /* No delivery. The original tool result says it is pending. */ }
      }
      const outgoing = forwardHeaders(req.headers, upstream, route.platform);
      if (notice) outgoing["accept-encoding"] = "identity";
      const hostname = upstream.includes(":") ? `[${upstream}]` : upstream;
      outgoing.host = route.port && route.port !== (route.protocol === "http:" ? 80 : 443) ? `${hostname}:${route.port}` : hostname;
      if (body) outgoing["content-length"] = String(body.length);
      const beta = report?.experiment?.beta;
      if (beta) outgoing["anthropic-beta"] = [String(outgoing["anthropic-beta"] ?? ""), beta].filter(Boolean).join(",");
      if (report) extra = { ...extra, rewrite: report };
      if (dumpDir && edited && (raw || body) && (/\/responses$/.test(path) || path === "/v1/messages")) {
        try {
          const sentJson = raw ? JSON.parse(raw.toString("utf8")) : (await parseBodyAsync(body!, encoding)).parsed?.json;
          if (sentJson) writeFileSync(dumpName(".sent.json"), JSON.stringify({ path, body: redactImages(sentJson) }, null, 2));
        } catch { /* optional diagnostics */ }
      }
      if (observeInput && body && rewrite && /\/responses$/.test(path)) {
        const json = raw?.toString("utf8") ?? JSON.stringify((await parseBodyAsync(body, encoding)).parsed?.json);
        if (json) observeInput(json);
      }
      // A streamed handoff can be withdrawn and rebuilt without size fields
      // on its report. The final uncompressed buffer is still available here.
      const outboundBytes = edited ? raw?.length ?? report?.decodedAfter : decodedBytes;
      const usage = requestUsage(report, decodedBytes, outboundBytes);
      const feedback=at===0&&!report?.handoff&&!report?.skipped?pendingFeedback:undefined;
      pendingFeedback=undefined;
      raw = undefined;
      if (res.destroyed) { attempts.length = 0; return; }
      const target = { host: upstream, port: route.port ?? (route.protocol === "http:" ? 80 : 443), secure: route.protocol !== "http:", via: viaOf(upstream),
        ...(incident ? { http1Only: true } : {}) };
      const link = main && !incident ? recovery.connection(main, target) : undefined;
      if (link) {
        Object.assign(target, link.options);
        if (link.options.http1Only) extra.recovery = "protocol fallback";
        if (link.options.h2Connection === "fresh") {
          extra.recovery = "fresh connection";
          res.once("close", () => { if (!res.writableFinished) link.finish("cancel", transport); });
        }
      }
      sendUpstream(target, { method: req.method ?? "GET", path: route.url, headers: outgoing, body }, connecting.signal, transport = {}).then((answer) => {
        if(feedback&&(answer.status!==200||answer.retries||res.destroyed))feedback();
        // The client can cancel while the request is on its way.
        if (res.destroyed) { attempts.length = 0; answer.cancel(); return; }
        status = answer.status;
        link?.headers();
        if (link && (link.options.http1Only || link.options.h2Connection === "fresh")) {
          answer.body.once("error", () => link.finish("cut", transport));
          res.once("finish", () => link.finish(answer.body.readableEnded ? "complete" : "cut", transport));
        }
        if (status !== 200) settleNotice(false);
        if (incident && status === 413 && report?.recovery) incident.keepSelection = true;
        if (status === 413 && report?.auto && !report.audio && !report.handoff && !report.unknown && !report.locked?.length) {
          if (workerStatus) workerStatus(outboundBytes);
          else replayBudget?.pressure?.reject(outboundBytes);
        }
        workerStatus?.();
        if (status >= 200 && status < 300 && edited && report?.handoff) deliveredTransfer?.();
        if (status !== 400) withoutTransfer = validTransfer = deliveredTransfer = undefined;
        // v0.12: how the request went out, for diagnosing (connectMs is 0 on a connection already open).
        extra = { ...extra, proto: answer.proto, reused: answer.reused, connectMs: answer.connectMs, ttfbMs: Date.now() - started, ...(answer.retries ? { retries: answer.retries } : {}) };
        const headers = answer.headers;
        const stream = answer.body;
        if (at < attempts.length - 1 && status === 400) {
          const parts: Buffer[] = [];
          stream.on("data", (chunk: Buffer) => parts.push(chunk));
          stream.on("error", (error) => { attempts.length = 0; finish(String(error)); res.destroy(error); });
          stream.on("end", () => {
            void (async () => {
              if (res.destroyed) { attempts.length = 0; return; }
              const rawError = Buffer.concat(parts);
              const text = (await decodeBodyAsync(rawError, headers["content-encoding"] as string | undefined))?.toString("utf8") ?? "";
              if (res.destroyed) { attempts.length = 0; return; }
              if (thinkingRejected(status, text)) {
                extra = { ...extra, rejected: [...(extra.rejected ?? []), status] };
                if (dumpDir) { try { writeFileSync(dumpName(`.rejected-${at}.json`), text); } catch { /* experiments only */ } }
                // The account checks thinking: from now on the session's rewrites leave out what no longer fits. Refused
                // although the record said it all fits, the record misses what went out (a lost file, old entries): only
                // what goes out from now on counts.
                if (thinking && claudeSession && meta?.history) {
                  thinking.strict = true;
                  if (meta.sure) thinking.sent.clear();
                  try { writeThinkingRecord(claudeSession, thinking); } catch { /* kept in memory */ }
                }
                answer.cancel();
                void send(attempts, fallbackBody, at + 1);
                return;
              }
              attempts.length = 0;
              if (!writeHead(status, headers)) return;
              responseBytes += rawError.length;
              res.end(rawError);
              finish();
            })().catch((error) => { attempts.length = 0; finish(String(error)); res.destroy(error as Error); });
          });
          return;
        }
        attempts.length = 0;
        body = null;
        fallbackBody = null;
        // The thinking the model makes now comes after what this attempt sent.
        if (status >= 200 && status < 300 && claudeSession && prefix) rememberPrefix(claudeSession, prefix);
        if (status >= 200 && status < 300 && thinking && claudeSession && meta?.history && meta.sent && recordSent(thinking, meta.history, meta.sent, meta.made ?? [])) {
          try { writeThinkingRecord(claudeSession, thinking); } catch { /* kept in memory */ }
        }
        if (!writeHead(status, headers)) { settleNotice(false); answer.cancel(); return; }
        // Only the final successful attempt can finish the client response.
        if (usage && status >= 200 && status < 300) res.once("finish", () => recordUsage(usage, root));
        if (edited && (report?.replayOmitted || report?.omittedLogs || report?.foldedCopies) && confirmReplay && status >= 200 && status < 300)
          res.once("finish", confirmReplay);
        const meter=feedback&&status===200&&!answer.retries?responseUsage(path,headers):undefined;
        if(feedback&&status===200&&!answer.retries) {
          res.once("finish",()=>feedback(meter?.finish()));
          res.once("close",()=>{
            if(!res.writableFinished){meter?.abort();feedback();}
          });
        }
        if ((completeAudio || notice) && status === 200) {
          const confirm = completeAudio;
          const observer = audioCompletion(headers["content-type"] as string, headers["content-encoding"] as string);
          stream.on("data", (chunk: Buffer) => observer.push(chunk));
          stream.once("error", () => { observer.abort(); settleNotice(false); });
          res.once("close", () => { if (!res.writableFinished) observer.abort(); });
          res.once("finish", () => {
            if (!stream.readableEnded) { settleNotice(false); return observer.abort(); }
            void observer.finish().then(result => {
              settleNotice(result.ok);
              if (result.ok) confirm?.();
            }).catch(() => { settleNotice(false); observer.abort(); });
          });
        }
        // Experiments only (--dump-requests): the response too, for its usage and what Anthropic changed.
        const captured: Buffer[] = [];
        stream.on("data", (chunk: Buffer) => {
          responseBytes += chunk.length;
          if (appProfile ? responseBytes <= profileLimit : dumpDir && claudeSession && responseBytes <= 8 * 1024 * 1024) captured.push(chunk);
        });
        stream.pipe(res);
        if(meter)stream.on("data",(chunk:Buffer)=>meter.push(chunk));
        stream.on("end", () => {
          if (appProfile) {
            if (responseBytes <= profileLimit) appProfile(status,Buffer.concat(captured),headers["content-encoding"] as string | undefined);
            finish();
            return;
          }
          if (captured.length) {
            const rawResponse = Buffer.concat(captured);
            void decodeBodyAsync(rawResponse, headers["content-encoding"] as string | undefined)
              .then((decodedResponse) => { writeFileSync(dumpName(".response.txt"), decodedResponse ?? rawResponse); })
              .catch(() => { /* experiments only */ })
              .finally(() => finish());
            return;
          }
          finish();
        });
        // A partial response cannot be ended as if it were complete: propagate the broken stream to Codex.
        stream.on("error", (error) => { finish(String(error)); res.destroy(error); });
        // Log once, and release the upstream stream when the client no longer consumes it.
        res.on("close", () => {
          if (!res.writableFinished) answer.cancel();
          finish(res.writableFinished ? undefined : "client closed before the response ended");
        });
      }, (error) => {
        feedback?.();
        attempts.length = 0;
        settleNotice(false);
        if (!res.destroyed) {
          // Node can synthesize CANCEL on connection loss. Only a local
          // abort should immediately release a probe without a cooldown.
          const result = connecting.signal.aborted ? "cancel" : error?.cancelled ? "unknown-cancel" : "failure";
          if (link?.finish(result, transport))
            extra.recovery = "started";
          if (!res.headersSent) res.writeHead(502, { "content-type": "text/plain" });
          const reason = error?.code === "ERR_HTTP2_STREAM_ERROR" ? "HTTP/2 stream reset while forwarding to" : "cannot reach";
          res.end(`codex-attachment-manager proxy: ${reason} ${upstream}`);
        }
        finish(String(error));
      });
    };
    // v0.12: a header value Node will not send (an upstream's odd character) ends this request, not the engine.
    const writeHead = (code: number, headers: Record<string, string | string[]>): boolean => {
      try { res.writeHead(code, headers); return true; } catch (error) {
        if (!res.headersSent) { try { res.writeHead(502, { "content-type": "text/plain" }); } catch { /* already gone */ } }
        res.end();
        finish(`unusable response headers: ${String(error)}`);
        return false;
      }
    };
    const antigravity = coreRewrite && core?.name === "antigravity" && formatOf(path) === "gemini";
    const limit = requestLimit(rewrite || antigravity);
    const replayBudget: ReplayBudget | undefined = rewrite && identity.turnId && !identity.forkedFrom &&
      !identity.subagentKind && !identity.parentThreadId && !route.platform && path === CODEX_BASE + "responses" &&
      route.host === UPSTREAM_HOST ? { dir: selectionDir, limit: Math.min(limit, replayTarget()), pressure: replayPressure.open(),
        stage: confirm => { confirmReplay = confirm; } } : undefined;
    const block = (error: unknown) => {
      if (res.destroyed || res.headersSent) return;
      const large = error instanceof BodyTooLarge;
      const limitBytes = large ? error.limit ?? limit : limit;
      status = large ? 413 : 400;
      extra = { rewrite: { blocked: true, skipped: large ? "body too large" : "body processing failed", limitBytes } };
      const message = large ? say(currentLang(), "proxy.bodyTooLarge", { limit: limitBytes / 1024 ** 2 }) : say(currentLang(), "proxy.bodyProcessingFailed");
      const body = JSON.stringify({ error: { message, type: "invalid_request_error", code: large ? "cam_body_too_large" : "cam_body_processing_failed" } });
      res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
      responseBytes = Buffer.byteLength(body);
      res.end(body);
      finish();
    };
    req.on("error", () => {});
    // Only a fresh, bounded, complete request can take this path. Larger histories
    // still need the ordinary size reductions and proof of every deferred omission.
    const recover = async (parsed: Pick<ParsedBody, "text" | "json">, original?: Buffer) => {
      if (!incident || incident.keepSelection || !main || !replayBudget || decodedBytes === null || decodedBytes > replayBudget.limit ||
          !Array.isArray(parsed.json?.input) || parsed.json.previous_response_id || hasUnsafeInteger(parsed.text) ||
          !canPause(main, sessionsDir, selectionDir)) return false;
      const note = pendingNotice === incident && incident.notice === "pending" ?
        recoveryNotice(parsed, main, identity.turnId!, sessionsDir, currentLang(), replayBudget.limit) : undefined;
      let body: Buffer;
      try {
        if (note || !original) {
          const raw = note ?? Buffer.from(JSON.stringify(parsed.json));
          if (raw.length > replayBudget.limit) return false;
          body = await encodeBodyAsync(raw, encoding);
        } else body = original;
      } catch { return false; }
      if (res.destroyed) return true;
      if (incident.keepSelection || body.length > limit || recovery.active(main) !== incident || !canPause(main, sessionsDir, selectionDir) ||
          (note && incident.notice !== "pending")) return false;
      if (note) { incident.notice = "sending"; notice = true; }
      extra.recovery = "automatic processing paused";
      extra.recoveryNotice = notice;
      await send([{ kind: "plain", body, edited: false, report: { recovery: true, decodedAfter: note?.length ?? decodedBytes } }], null);
      return true;
    };
    const handleBody = async () => {
      // A live handoff or project-media peer owns synchronous grant callbacks
      // in this isolate. Ordinary Codex requests (including composer turns)
      // can move the entire streaming reader and rewrite to a worker.
      if (rewrite && !peer && !dumpDir && identity.threadId) {
        const startedWork = performance.now();
        const { value, status: settle } = await rewriters.prepare(req, {
          thread: identity.threadId, turn: identity.turnId, fork: identity.forkedFrom,
          sessions: sessionsDir, dir: selectionDir, path, encoding, limit, native, resumeGroups,
          replayLimit: replayBudget?.limit, pause: !!incident && !incident.keepSelection,
          notice: !!pendingNotice && pendingNotice.notice === "pending",
          historyLimit: identity.turnId && !identity.forkedFrom && !identity.parentThreadId && !identity.subagentKind
            ? codexHistoryLimit(limit) : 0,
        }, connecting.signal, bytes => { requestBytes = bytes; }, withNote => {
          if (!main || !incident || incident.keepSelection || recovery.active(main) !== incident ||
              !canPause(main, sessionsDir, selectionDir) || (withNote && incident.notice !== "pending")) return false;
          if (withNote) { incident.notice = "sending"; notice = true; }
          extra.recovery = "automatic processing paused";
          extra.recoveryNotice = notice;
          return true;
        });
        if (res.destroyed || finished) { settle(); settleNotice(false); return; }
        workerStatus = settle;
        workerNote = value.note ?? null;
        extra.workerMs = Math.round(performance.now() - startedWork);
        extra.rewriteMs = value.rewriteMs;
        details = value.details;
        decodedBytes = value.decodedBytes;
        imageSizes = value.imageSizes ?? null;
        const receipt = value.receipt;
        if (receipt) confirmReplay = () => commitReplay(receipt);
        const wrap = (data: Uint8Array) => Buffer.from(data.buffer, data.byteOffset, data.byteLength);
        const body = wrap(value.body);
        await send([{ kind: "plain", body, raw: value.edited ? body : undefined,
          edited: value.edited, report: value.report }], value.fallback ? wrap(value.fallback) : null);
        return;
      }
      const needsMeasure = req.method === "POST" && (
        (platform === "codex" && (/\/responses$/.test(path) || /\/images\/(generations|edits)$/.test(path))) ||
        (platform === "claude" && path === "/v1/messages")
      );
      const managed = rewrite || claudeRewrite || coreRewrite;
      let original: Buffer, decoded: Buffer | null, parsed: ParsedBody | null;
      if (managed) {
        let gemini: ReturnType<typeof antigravityRequestReader> | undefined;
        let codex: ReturnType<typeof codexRequestReader> | undefined;
        const historyLimit = rewrite && identity.turnId && !identity.forkedFrom &&
          !identity.parentThreadId && !identity.subagentKind ? codexHistoryLimit(limit) : 0;
        const incoming = await readManagedBody(req, encoding, limit, bytes => { requestBytes = bytes; },
          rewrite ? () => (codex = codexRequestReader(sessionsDir, identity.threadId!, identity.forkedFrom, historyLimit>0))
            : antigravity ? () => (gemini = antigravityRequestReader()) : undefined,historyLimit);
        if (res.destroyed) return;
        if (incoming.streamed) {
          if (!incoming.historyRequired) measure(incoming.decodedBytes, incoming.parsed.json);
          let raw: Buffer, report: Json, sound: AudioEdit | undefined;
          if (gemini) {
            const offer = await prepareHandoff(incoming.parsed.json, limit - incoming.decodedBytes);
            if (res.destroyed) return;
            if (retiredAt !== null || previousWriterAlive()) throw new Error("core index writer unavailable");
            coreWriteGen++;
            const reader = gemini;
            ({ raw, report } = rewriteAntigravityStream(reader, incoming.parsed, coreSession, root, currentLang(), limit, offer));
            if (offer && report.handoff) {
              validTransfer = offer.valid;
              deliveredTransfer = offer.delivered;
              withoutTransfer = () => {
                if (retiredAt !== null || previousWriterAlive()) throw Error("core index writer unavailable");
                coreWriteGen++;
                const ordinary = rewriteAntigravityStream(reader, incoming.parsed, coreSession, root, currentLang(), limit);
                reader.payloads.clear();
                return [{ kind:"plain", body:ordinary.raw, raw:ordinary.raw, report:ordinary.report, edited:true }];
              };
            } else reader.payloads.clear();
          } else {
            if (incident && !incoming.historyRequired && await recover(incoming.parsed)) return;
            const originalInput = incoming.parsed.json.input;
            const check = incoming.historyRequired ? codex!.check(originalInput,incoming.historyRequired) : null;
            const stage = !check && replayBudget ? await audio.start(peer,incoming.parsed.json) : undefined;
            const offer = check ? null : await prepareHandoff(incoming.parsed.json, limit - incoming.decodedBytes);
            ({ report } = rewriteCodexInput(incoming.parsed, identity.threadId!, sessionsDir, selectionDir,
              identity.turnId, identity.forkedFrom, undefined, resumeGroups, offer,check?.verify,replayBudget,native));
            check?.assertApproved();
            if (report.skipped) throw new Error("unsafe rewrite");
            raw = Buffer.from(JSON.stringify(incoming.parsed.json));
            if (stage) sound=stage(incoming.parsed.json,report,raw.length,limit,replayBudget!.limit);
            if (check) {
              if (raw.length>limit) throw new BodyTooLarge(limit);
              // Do not walk unverified deferred getters for metrics or
              // diagnostic dumps. Count the original, not the reduced input.
              measure(incoming.decodedBytes,{...incoming.parsed.json,input:originalInput});
            }
            if (offer && report.handoff) {
              validTransfer = offer.valid;
              deliveredTransfer = offer.delivered;
              withoutTransfer = () => {
                incoming.parsed.json.input = originalInput;
                confirmReplay = undefined;
                const fallback = rewriteCodexInput(incoming.parsed, identity.threadId!, sessionsDir, selectionDir,
                  identity.turnId, identity.forkedFrom, undefined, resumeGroups, undefined, undefined, replayBudget, native);
                if (fallback.report.skipped) throw Error("unsafe rewrite");
                const ordinary = Buffer.from(JSON.stringify(incoming.parsed.json));
                return [{ kind: "plain", body: ordinary, raw: ordinary, report: fallback.report, edited: true }];
              };
            }
          }
          const sizes = { decodedBefore: incoming.decodedBytes, decodedAfter: raw.length, encodedBefore: requestBytes };
          void send([{ kind: "plain", body:raw, raw, audio:sound, report: { ...report, ...sizes }, edited: true }], null).catch(block);
          return;
        }
        ({ original, decoded, parsed } = incoming);
      } else {
        const chunks: Buffer[] = [];
        for await (const chunk of req) { chunks.push(chunk); requestBytes += chunk.length; }
        original = chunks.length === 1 ? chunks[0] : Buffer.concat(chunks, requestBytes);
        ({ decoded, parsed } = needsMeasure ? await parseBodyAsync(original, encoding) : { decoded: null, parsed: null });
      }
      if (res.destroyed) return;
      if (managed || needsMeasure) measure(decoded?.length ?? null, parsed?.json ?? null);
      if (incident && parsed && await recover(parsed, original)) return;
      if (!managed) {
        void send([{ kind: "plain", body: hasBody ? original : null, report: null, edited: false }], null);
        return;
      }
      if (coreRewrite && (retiredAt !== null || previousWriterAlive())) {
        void send([{ kind: "plain", body: hasBody ? original : null, report: { skipped: "core index writer is retiring" }, edited: false }], null);
        return;
      }
      if (!parsed) {
        void send([{ kind: "plain", body: hasBody ? original : null, report: { skipped: decoded === null ? "undecodable body" : "unparsable body" }, edited: false }], null);
        return;
      }
      // Reuse the already-decoded body on retries (late images, below), re-parsing a fresh JSON object without re-decompressing.
      const stage = replayBudget ? await audio.start(peer,parsed.json) : undefined;
      let offer = await prepareHandoff(parsed.json, limit - parsed.decoded.length, parsed.text);
      if (projectAudio) appDecoded = parsed.decoded;
      if (res.destroyed) return;
      let pre: ParsedBody | undefined = parsed;
      const nextParsed = (): ParsedBody => {
        if (pre) { const given = pre; pre = undefined; return given; }
        return { decoded: parsed.decoded, text: parsed.text, json: JSON.parse(parsed.text) };
      };
      const rewriteNow = (): { body: Buffer; raw?: Buffer; report: Json; attempts?: ClaudeAttempt[]; prefix?: SentPrefix } => {
        pendingFeedback=undefined;
        const given = nextParsed();
        // An open request can finish uploading after retire() has handed the listeners over. Only the
        // current engine may publish an index. Older engines might still write until they exit.
        if (coreRewrite && (retiredAt !== null || previousWriterAlive())) return { body: original, report: { skipped: "core index writer is retiring" } };
        try {
          if (coreRewrite) {
            coreWriteGen++;
            return rewritePlatformRequest(core!.name, path, original, encoding, coreSession, root, currentLang(), given, true, offer);
          }
          if (claudeRewrite) {
            const result = rewriteClaudeBody(original, encoding, claudeSession!, undefined, undefined, undefined, thinking, sentPrefixes.get(claudeSession!) ?? [], currentLang(), missedImages.get(claudeSession!), given, true, offer,
              stageFeedback);
            claudeRetryThrough = result.retryThrough;
            return result;
          }
          confirmReplay = undefined;
          return rewriteBody(original, encoding, identity.threadId!, sessionsDir, selectionDir, identity.turnId, identity.forkedFrom, given, { deferEncode: true, resumeGroups, handoff: offer, replayBudget, native });
        } catch (error) {
          return { body: original, report: { skipped: `rewrite failed: ${String(error)}` } };
        }
      };
      let out = rewriteNow();
      // v0.10: the newest images not in the transcript yet (core/plan.ts, late): read it again for a moment, so
      // they go out with their ids now and the model can note them in this reply.
      let waited = 0;
      for (; claudeRewrite && out.report?.late && waited < LATE_WAIT_MS; waited += LATE_STEP_MS) {
        await sleep(LATE_STEP_MS);
        if (res.destroyed) return;
        out = rewriteNow();
      }
      // v0.12: still not there: they go out without ids, and the next turn sends them once more for their lines.
      if (claudeRewrite && Array.isArray(out.report?.lateContent) && out.report.lateContent.length) rememberMissed(claudeSession!, out.report.lateContent);
      const withWait = (report: Json) => (waited ? { ...report, waitedMs: waited } : report);
      const buildAttempts = (result: typeof out): Attempt[] => result.attempts?.length
        ? result.attempts.map((attempt) => ({ kind: "claude", attempt, waited }))
        : [{ kind: "plain", body: result.body, raw: result.raw, report: withWait(result.report), edited: result.body !== original || !!result.raw, prefix: result.prefix }];
      if (offer && out.report.handoff) {
        validTransfer = offer.valid;
        deliveredTransfer = offer.delivered;
        withoutTransfer = () => { offer = null; return buildAttempts(rewriteNow()); };
      }
      const attempts=buildAttempts(out);
      if (stage && attempts[0].kind==="plain")
        attempts[0].audio=stage(parsed.json,out.report,out.raw?.length ?? parsed.decoded.length,limit,replayBudget!.limit);
      void send(attempts, original).catch(block);
    };
    void (rewrite && peer ? withHistoryCache(handleBody) : handleBody()).catch(block);
  };

  const onUpgrade = (req: http.IncomingMessage, client: Duplex, head: Buffer) => {
    const id = ++sequence;
    const started = Date.now();
    const route = routeOf(req.url ?? "/", req.headers);
    const path = route?.clientPath ?? (req.url ?? "/").split("?")[0];
    const identity = requestIdentity(req.headers);
    // Node takes its own 'error' listener off an upgraded socket. Without one, a client resetting the connection (Codex
    // can, right after a 426) throws and stops the engine (2026-10-19: four probe engines at once).
    client.on("error", () => {});
    if (!route) {
      client.end("HTTP/1.1 421 Misdirected Request\r\nConnection: close\r\nContent-Length: 0\r\n\r\n");
      log({ at: new Date(started).toISOString(), id, transport: "websocket", declined: 421, reason: "unrecognized or conflicting provider route" });
      return;
    }
    // A retired engine takes no new WebSocket; Codex opens it again, on the new engine.
    if (retiredAt !== null) {
      client.end("HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 0\r\n\r\n");
      return;
    }
    if (formatOf(path) !== null) lastClient = Date.now();
    const thread = identity.threadId;
    const recovering = () => !!thread && route.host === UPSTREAM_HOST && !route.platform &&
      path === CODEX_BASE + "responses" && !!recovery.active(thread);
    const required = /\/responses$/.test(path) && needsRewrite(thread, selectionDir, sessionsDir, identity.forkedFrom);
    let attempt: WsAttempt | undefined;
    if (required && !forceHttp && !recovering() && thread && route.host === UPSTREAM_HOST && !route.platform &&
        req.method === "GET" && req.headers["sec-websocket-version"] === "13" && req.headers.upgrade?.toLowerCase() === "websocket" &&
        path === CODEX_BASE + "responses" && !identity.parentThreadId && !identity.forkedFrom && !identity.subagentKind &&
        typeof req.headers["sec-websocket-key"] === "string") {
      try {
        // Prewarm can precede session_meta. Confirm the main thread again on
        // the first non-empty request, before sending any conversation data.
        const meta = JSON.parse(String(req.headers["x-codex-turn-metadata"]));
        const consistent = [meta.session_id, req.headers["thread-id"]].every(v => v == null || v === thread);
        if (consistent && managedThread(sessionsDir, thread) !== false &&
            effectiveSelection(thread, sessionsDir, selectionDir).auto === true) attempt = wsRecovery.open(thread, started);
      } catch { /* no proof */ }
    }
    const managed = !!attempt;
    const projectFallback = !managed && !required && thread && projectPeer(route,req.headers,true) && projectHttp(thread);
    if (/\/responses$/.test(path) && (forceHttp || (required && !managed) || projectFallback)) {
      client.end("HTTP/1.1 426 Upgrade Required\r\nConnection: close\r\nContent-Length: 0\r\n\r\n");
      log({ at: new Date(started).toISOString(), id, transport: "websocket", path, declined: 426, reason: forceHttp ? "--force-http" : "thread needs its requests rewritten", ...identity });
      return;
    }
    let up = managed ? 0 : head.length;
    let down = 0;
    let upstreamStatus: string | null = null;
    upgrading++;
    connectUpstream(viaOf(route.host), route.host, undefined, route.port, route.protocol !== "http:").then((socket) => {
      upgrading--;
      // The client went away while the upstream connected: its close has passed, nothing would close this one.
      if (client.destroyed) { socket.destroy(); return; }
      const connection: Live = { client, socket, last: Date.now(), closedForSelection: false, activeWhileUnchecked: false, path, identity, managed };
      sockets.add(connection);
      if (identity.threadId) {
        if (!live.has(identity.threadId)) live.set(identity.threadId, new Set());
        live.get(identity.threadId)!.add(connection);
      }
      // Logged at open as well: a connection that dies with the engine would otherwise leave no trace.
      const opened = { at: new Date(started).toISOString(), id, transport: "websocket", event: "open", path, ...identity };
      log(opened);
      recordRequest(identity.threadId, opened);
      noteChild(identity, opened.at);
      const lines = [`${req.method} ${route.url} HTTP/1.1`];
      const outgoing = forwardHeaders(req.headers, route.host, route.platform);
      const hostname = route.host.includes(":") ? `[${route.host}]` : route.host;
      outgoing.host = route.port && route.port !== (route.protocol === "http:" ? 80 : 443) ? `${hostname}:${route.port}` : hostname;
      outgoing.connection = "Upgrade";
      outgoing.upgrade = String(req.headers.upgrade ?? "websocket");
      for (const [name, value] of Object.entries(outgoing)) for (const entry of Array.isArray(value) ? value : [value]) lines.push(`${name}: ${entry}`);
      socket.write(`${lines.join("\r\n")}\r\n\r\n`);
      if (head.length && !managed) socket.write(head);
      socket.once("data", (chunk: Buffer) => { upstreamStatus = chunk.toString("latin1", 0, Math.min(chunk.length, 40)).split("\r\n")[0]; });
      socket.on("data", (chunk: Buffer) => { down += chunk.length; connection.last = Date.now(); });
      if (attempt && thread) {
        const peer = handoffPeer(route, req.headers, true);
        const project = projectPeer(route,req.headers,true);
        connection.busy = manageSocket(client, socket, head, {
          key: String(req.headers["sec-websocket-key"]), offer: String(req.headers["sec-websocket-extensions"] ?? ""),
          threadId: thread, sessionsDir, dir: selectionDir, native: nativeRequest(req.headers, identity),
          recovering,
          projectTurn: turn => {
            if (retiredAt === null && !previousWriterAlive())
              projectIdentities.observe({host:"codex",session:thread,account:project?.account,turn},{});
          },
          audioHttp: peer ? (turn,json) => audio.requiresHttp(peer,turn,json) : undefined,
          audioWs: peer ? audio.websocket(peer) : undefined,
          onUsage: usage => recordUsage(usage, root),
          handoff: peer ? async (turn, json, delta, available) => retiredAt === null && !previousWriterAlive()
            ? handoff.prepare({ ...peer, turn }, json, delta, available) : null : undefined,
          ...trial, observeInput, ...attempt,
          log({ imageSizes, ...stats }) {
            up += stats.upBytes ?? 0;
            connection.last = Date.now();
            const row = { at: new Date().toISOString(), id, transport: "websocket", path, managed: true, ...identity, ...stats };
            log(row);
            if (stats.frame === "input" && !stats.delta) recordRequest(thread, { ...row, imageSizes });
          },
        });
      } else {
        client.on("data", (chunk: Buffer) => { up += chunk.length; connection.last = Date.now(); });
        socket.pipe(client);
        client.pipe(socket);
      }
      watchWebSocketClose(client, socket, managed, () => {
        sockets.delete(connection);
        if (identity.threadId) {
          const connections = live.get(identity.threadId);
          if (connections?.delete(connection) && connections.size === 0) live.delete(identity.threadId);
        }
        const entry = { at: new Date(started).toISOString(), id, transport: "websocket", path, ...(route.host === OPENAI_API_HOST ? { upstream: route.host } : {}), upstreamStatus, upBytes: up, downBytes: down, ms: Date.now() - started, closedForSelection: connection.closedForSelection, activeWhileUnchecked: connection.activeWhileUnchecked, ...identity };
        log(entry);
        recordRequest(identity.threadId, entry);
      });
    }, (error) => {
      upgrading--;
      client.end("HTTP/1.1 502 Bad Gateway\r\n\r\n");
      log({ at: new Date(started).toISOString(), id, transport: "websocket", path, error: String(error), ...requestIdentity(req.headers) });
    });
  };

  // Codex may resolve "localhost" to either loopback address, so listen on both (and only on loopback), one after the
  // other: an engine that loses a start race never holds half of the port. A busy port is tried again for a few
  // seconds, since an engine retiring for this one may still be letting go of it.
  const listen = (host: string, listenPort: number, attempt = 0): Promise<EngineBindFailure | null> => new Promise((resolve) => {
    const allowed = (url: string) => url === "/__cam/health" || url.startsWith("/__cam/routes/") === (listenPort === providerPort);
    const server = http.createServer((req, res) => {
      if (allowed(req.url ?? "/")) { onRequest(req, res); return; }
      req.resume(); res.writeHead(421, { "content-type": "text/plain; charset=utf-8" }); res.end(say(currentLang(), "proxy.isolatedRoute"));
    });
    server.on("upgrade", (req, client, head) => {
      if (allowed(req.url ?? "/") && req.url !== "/__cam/health") { onUpgrade(req, client, head); return; }
      client.on("error", () => {});
      client.end("HTTP/1.1 421 Misdirected Request\r\nConnection: close\r\nContent-Length: 0\r\n\r\n");
    });
    server.requestTimeout = 0;
    server.once("error", (error: NodeJS.ErrnoException) => {
      if (error.code === "EADDRINUSE" && attempt < 20) { setTimeout(() => resolve(listen(host, listenPort, attempt + 1)), 150); return; }
      console.error(JSON.stringify({ host, error: String(error) }));
      // Loopback IPv6 may be missing; that is fine. A port another program holds is not.
      const code = error.code ?? "UNKNOWN";
      resolve(host === "::1" && ["EAFNOSUPPORT", "EADDRNOTAVAIL"].includes(code) ? null : { port: listenPort, host, code });
    });
    server.listen(listenPort, host, () => {
      servers.push(server);
      server.on("error", (error) => console.error(JSON.stringify({ host, error: String(error) })));
      console.log(JSON.stringify({ listening: `http://${host.includes(":") ? `[${host}]` : host}:${listenPort}/${listenPort === providerPort ? "__cam/routes" : "backend-api/codex"}`, upstream: UPSTREAM_HOST, via: via ? `${via.host}:${via.port}` : "direct" }));
      resolve(null);
    });
  });
  // Bind the provider listener before advertising readiness on the legacy port. Older plugin copies never start
  // this listener, so they cannot misroute the persisted provider URLs after a mixed-version restart.
  const bindListeners = async () => {
    for (const listenPort of [providerPort, port]) for (const host of ["127.0.0.1", "::1"]) {
      const failure = await listen(host, listenPort);
      if (failure) return failure;
    }
    return null;
  };
  const failure = await bindListeners();
  if (!failure) stopWatch = watchProjects(root,()=>retiredAt === null && !previousWriterAlive());
  if (failure) {
    log({ at: new Date().toISOString(), event: "engine-exit", pid: process.pid, reason: `port ${failure.port} unavailable on ${failure.host}`, code: failure.code });
    // v0.12: an engine started through WMI (engine.ts) has no channel back: the reason goes into a file too.
    try {
      mkdirSync(join(dataDir(), "state"), { recursive: true });
      writeFileSync(startFailureFile(), JSON.stringify({ pid: process.pid, ...failure, at: new Date().toISOString() }));
    } catch { /* the plugin service says only that the engine did not start */ }
    if (process.send && process.connected) process.send(failure, () => process.exit(1));
    else process.exit(1);
    return;
  }
  ready = true;
  let sweepingDisk = false;
  const sweepDisk = async () => {
    if (!ready || sweepingDisk) return;
    sweepingDisk = true;
    try {
      try { await pruneDiskCaches(root); } catch { /* a cache maintenance failure does not interrupt the proxy */ }
      try { if (retiredAt === null && !previousWriterAlive()) pruneHandoffs(root); } catch { /* best effort */ }
      try {
        await prunePlatformOrphans(root, {
          canWrite: () => retiredAt === null && !previousWriterAlive(),
          writeGeneration: () => coreWriteGen,
        });
      } catch { /* orphan sweep failure does not interrupt the proxy */ }
    } finally { sweepingDisk = false; }
  };
  void sweepDisk();
  setInterval(sweepDisk, 60_000).unref();
  if (supervised) {
    watchForClients(() => {
      if (retiredAt !== null) return;
      checkCodexAtExit?.();
      log({ at: new Date().toISOString(), event: "engine-exit", pid: process.pid, reason: "no Codex or Claude Code process left, and no plugin service checked in" });
      process.exit(0);
    }, { lastClient: () => lastClient, isActive: hasWork });
  }

  // A different platform may have started the engine first. Only Codex can register its own configuration.
  function superviseCodex() {
    // v0.1-5: a plugin removed or turned off without 停用 leaves Codex pointed at an engine nothing will start again.
    // Seen in two checks in a row (or once more as the engine exits, when Codex is gone and cannot be mid-write), Codex
    // goes back to connecting directly from its next start; until then this engine keeps serving. On Windows the engine
    // usually ends together with the plugin's MCP server, so there the panel's 停用 or the uninstall command does it.
    let gone = 0;
    const checkPlugin = (final: boolean) => {
      if (retiredAt !== null) return;
      try {
        const state = pluginGone();
        gone = state ? gone + 1 : 0;
        if (!state || (!final && gone < 2) || !usesEngine()) return;
        if (!connectDirectlyIfGone()) return;
        log({ at: new Date().toISOString(), event: "connect-directly", pid: process.pid, reason: `plugin ${state}` });
      } catch (error) {
        log({ at: new Date().toISOString(), event: "plugin-check-failed", pid: process.pid, error: String(error) });
      }
    };
    // v0.11: a provider switcher (cc-switch) wrote its provider over the engine's address: Codex is pointed at the engine
    // again, with a route to the provider the user picked (adapters/codex/setup.ts, keepRouted). Checked as soon as
    // config.toml changes, at start, and with the plugin check.
    const rerouted: number[] = [];
    let lastRerouteError = "";
    const reroute = (why: string) => {
      if (retiredAt !== null) return;
      const result = keepRouted(port, rerouted);
      if (result.rerouted) log({ at: new Date().toISOString(), event: "codex-reroute", pid: process.pid, why });
      if (result.error && result.error !== lastRerouteError) log({ at: new Date().toISOString(), event: "codex-reroute-failed", pid: process.pid, why, error: result.error });
      lastRerouteError = result.error ?? "";
    };
    reroute("start");
    let settling: NodeJS.Timeout | null = null;
    try {
      watch(codexHome(), (_event, name) => {
        if (name !== "config.toml") return;
        if (settling) clearTimeout(settling);
        settling = setTimeout(() => { settling = null; reroute("config changed"); }, 1000);
      }).unref();
    } catch { /* no folder to watch yet: the periodic check still runs */ }
    setInterval(() => { checkPlugin(false); reroute("check"); }, 15_000).unref();
    return () => checkPlugin(true);
  }
}

export function watchWebSocketClose(client: Duplex, socket: Duplex, managed: boolean, onClose: () => void) {
  let closed = false;
  let deadline: NodeJS.Timeout | undefined;
  const close = () => {
    if (closed) return;
    closed = true;
    clearTimeout(deadline);
    socket.destroy();
    client.destroy();
    onClose();
  };
  socket.once("close", (hadError?: boolean) => {
    if (closed || !managed || hadError || !socket.readableEnded || client.destroyed || client.writableFinished) return close();
    // On normal upstream EOF the managed transform may still have the final
    // response and close queued behind a slow client. Let pipe end the client.
    client.once("finish", close);
    deadline = setTimeout(close, 30_000).unref();
  });
  client.on("close", close);
  socket.on("error", close);
  client.on("error", close);
}

if (isEntryPoint(import.meta.url)) await runProxy();
