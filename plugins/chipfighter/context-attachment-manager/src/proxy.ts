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

import http from "node:http";
import type net from "node:net";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { Readable, type Duplex } from "node:stream";
import { setTimeout as sleep } from "node:timers/promises";
import { childOf, recordChild } from "./adapters/codex/children.ts";
import { claudeHome, loadClaudeIndex } from "./adapters/claude/claude-index.ts";
import { ProjectIdentities } from "./project-identity.ts";
import type { AppAppend } from "./project-app-audio.ts";
import { watchProjects } from "./project-watcher.ts";
import { codexProject } from "./adapters/codex/media-scope.ts";
import { Catalog } from "./core/project/database.ts";
import { CLAUDE_HOST, claudeCacheKeys, claudeConversationRequest, claudeIdentity, prepareClaudeImageSizes, claudeNeedsRewrite, LATE_STEP_MS, LATE_WAIT_MS, rewriteClaudeBody, thinkingRejected, type ClaudeAttempt } from "./adapters/claude/engine.ts";
import { claudePanelApi, claudePanelPage, PANEL_PAGE_CSP } from "./adapters/claude/panel-web.ts";
import { codexHome } from "./adapters/codex/codexconfig.ts";
import { AudioRelay, type AudioEdit } from "./adapters/codex/audio-relay.ts";
import { audioCompletion } from "./core/engine/audio-completion.ts";
import { handleAudioRpc, handleVideoRpc } from "./audio-rpc.ts";
import { assertOriginalAllowed, CODEX_BASE, imageSizesOf, nativeRequest, needsRewrite, OPENAI_API_HOST, requestIdentity, rewriteBody, UPSTREAM_HOST, type RequestIdentity } from "./adapters/codex/engine.ts";
import { rewriteCodexStream } from "./adapters/codex/http-stream.ts";
import { checkForkPost } from "./adapters/codex/fork-http.ts";
import { codexHistoryLimit, codexRequestReader } from "./adapters/codex/request-reader.ts";
import { HttpRewriters, WorkerStartFailed, WorkerUnavailable } from "./adapters/codex/http-pool.ts";
import { smallOpening, withHistoryCache } from "./adapters/codex/thread-index.ts";
import { setPanelCacheProducer } from "./adapters/codex/panel-cache.ts";
import { codexSession } from "./adapters/codex/session-chain.ts";
import { reviewReadBytes } from "./core/handoff/native.ts";
import { manageSocket, type WsPreview } from "./adapters/codex/ws.ts";
import { retryForkOpening, wsUpgrade } from "./adapters/codex/ws-input.ts";
import { ForkReplayHints } from "./adapters/codex/fork-replay.ts";
import { WsRecovery } from "./adapters/codex/ws-recovery.ts";
import { CodexRecovery } from "./adapters/codex/recovery.ts";
import { commitReplay, ReplayPressure, replayTarget, type ReplayBudget } from "./adapters/codex/replay.ts";
import { SelectionUnavailable } from "./adapters/codex/selection.ts";
import { describeBody } from "./core/engine/describe-body.ts";
export { describeBody };
import { setPixelCache } from "./core/pixels.ts";
import { pruneDiskCaches, prunePlatformOrphans } from "./core/disk-cache.ts";
import type { SentPrefix } from "./adapters/protocols/anthropic-messages/cache.ts";
import { readThinkingRecord, recordSent, writeThinkingRecord, type ThinkingRecord } from "./adapters/protocols/anthropic-messages/thinking.ts";
import { connectUpstream, decodeBodyAsync, encodeBodyAsync, log, outboundProxy, ownRequest, parseBodyAsync, readSystemProxyAsync, redactImages, type ParsedBody } from "./core/engine/transport.ts";
import { sendUpstream } from "./core/engine/upstream.ts";
import { BodyTooLarge, readManagedBody, requestLimit } from "./core/engine/request-body.ts";
import { checkedAttempts, requestHistory, type HistoryProof } from "./request-history.ts";
import { isEntryPoint } from "./core/entry.ts";
import { migrateDataOnce } from "./core/migrate-data.ts";
import { claudeRequestStatsDirOf, claudeSelectionDirOf, dataDir, pixelCacheDirOf, selectionDirOf } from "./core/paths.ts";
import { recordRequest } from "./core/request-stats.ts";
import { requestUsage } from "./core/engine/request-usage.ts";
import { deliveredPrefixes, observeCache } from "./proxy-cache.ts";
import type { Feedback, FeedbackStage } from "./core/cache-feedback.ts";
import { recordUsage } from "./core/usage.ts";
import { registerRoute, routeBaseUrl, routingPort, validateBaseUrl } from "./core/routes.ts";
import { routeOf, forwardHeaders } from "./proxy-routing.ts";
import { buildOf, dataDirId, DEFAULT_PORT, ENGINE_SERVICE, probeEngine, startFailureFile, versionOf, watchForClients, type EngineBindFailure } from "./engine.ts";
import { codexSupervision } from "./engine-codex.ts";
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

export { routeOf, forwardHeaders, type ForwardRoute } from "./proxy-routing.ts";

// A connection or transport retry can outlive an already encoded grant.
// Recheck only the additions present in this particular outgoing body.
// Never re-consume a receipt, commit an audio edit or acknowledge delivery.
export function beforeMediaSend(report: Json | null, live: () => boolean,
    handoff?: () => boolean, audio?: () => boolean, confirmFork?: () => void) {
  const transfer = !!report?.handoff, projectAudio = !!report?.projectAudio;
  if (!transfer && !projectAudio) return confirmFork;
  return () => {
    confirmFork?.();
    try {
      if (live() && (!transfer || handoff?.() === true) && (!projectAudio || audio?.() === true)) return;
    } catch { /* An unreadable source cannot authorize a send. */ }
    throw new SelectionUnavailable();
  };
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
  const forkReplays = new ForkReplayHints();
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
  setPanelCacheProducer(root);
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
  // The request sequence restarts at one. Two engines can write diagnostics
  // concurrently while an old generation drains its remaining responses.
  const engineId = process.pid + "-" + Date.parse(startedAt);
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
  // v0.1-3: which code this engine runs, so the plugin can tell when an update needs a new engine.
  const build = buildOf();
  const version = versionOf();
  const codexClient = supervised ? codexSupervision({
    port, root, rootId, startedAt, previousWriter: () => previousWriterAlive() ? previousWriter ?? undefined : undefined,
    guardedBuild: !trial && !dumpDir && !forceHttp && process.env.CAM_NO_ENGINE !== "1" ? build ?? undefined : undefined,
  }) : undefined;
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
  const sentPrefixes = deliveredPrefixes();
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
  log({ at: startedAt, event: "engine-start", pid: process.pid, engineId, port, build, version });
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
  let drainProgress = 0;
  let stopWatch: (() => void) | undefined;
  const audio = new AudioRelay(root, codexHome(), () => retiredAt === null && !previousWriterAlive());
  const retire = (by: string) => {
    if (retiredAt !== null) return;
    retiredAt = Date.now();
    drainProgress = retiredAt;
    codexClient?.stop("retire");
    stopWatch?.();
    log({ at: new Date().toISOString(), event: "engine-retire", pid: process.pid, build, by: by || null });
    for (const server of servers) { server.close(); server.closeIdleConnections(); }
    setInterval(() => {
      for (const connection of sockets) {
        // A managed request may be waiting for the model, decoding an
        // upload or draining the final response. Let it finish normally.
        if (connection.busy?.()) {
          drainProgress = Math.max(drainProgress, connection.last);
          continue;
        }
        if (Date.now() - connection.last < 1500) continue;
        connection.socket.destroy();
        connection.client.destroy();
      }
      for (const server of servers) server.closeIdleConnections();
      const done = !hasWork();
      // Long responses can keep delivering tokens well beyond ten minutes.
      // Bound a stalled drain, not the lifetime of a progressing transfer.
      if (!done && Date.now() - drainProgress < 10 * 60_000) return;
      log({ at: new Date().toISOString(), event: "engine-exit", pid: process.pid, reason: done ? "replaced by a newer engine" : "replaced by a newer engine; no transfer progress for 10 minutes" });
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
      codexClient?.register(req.headers);
      res.writeHead(200, { "content-type": "application/json" });
      const now = viaSnapshot(UPSTREAM_HOST);
      res.end(JSON.stringify({ ok: true, service: ENGINE_SERVICE, pid: process.pid, startedAt, port, build, version, dataDirId: rootId, codexMaintenance: codexClient?.registered, crashGuard: codexClient?.guarded, routingVersion: 1, routingPort: providerPort, upstream: UPSTREAM_HOST, upstreams: [UPSTREAM_HOST, CLAUDE_HOST, OPENAI_API_HOST], via: now ? `${now.host}:${now.port}` : "direct" }));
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
    const startedAtMs = performance.now();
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
      return sender ? handoff.prepare(sender,json,false,available).catch(() => null) : null;
    };
    const rewrite = platform === "codex" && req.method === "POST" && /\/responses(\/compact)?$/.test(path) && needsRewrite(identity.threadId, selectionDir, sessionsDir, identity.forkedFrom);
    const native = rewrite && nativeRequest(req.headers, identity);
    const forkHint = upstream === UPSTREAM_HOST && !route.platform && req.method === "POST" &&
      (path === CODEX_BASE + "responses" || path === CODEX_BASE + "responses/compact")
      ? forkReplays.begin(identity) : undefined;
    const main = native && upstream === UPSTREAM_HOST && !route.platform && path === CODEX_BASE + "responses" &&
      typeof identity.threadId === "string" && THREAD_ID.test(identity.threadId) ? identity.threadId : undefined;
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
    // Wall time to first upstream dispatch only. 'end' is when Node
    // finished delivering the request body, including any backpressure.
    // Read, inflate, parse and worker scheduling overlap. Never sum them.
    const managed = rewrite || claudeRewrite || coreRewrite;
    const preparation: Record<string, number> | undefined = managed ? { encodes: 0, encodeMs: 0 } : undefined;
    if (preparation) req.once("end", () => { preparation.ingressMs = performance.now() - startedAtMs; });
    let requestBytes = 0;
    const received = (bytes: number) => {
      requestBytes = bytes;
      if (retiredAt !== null) drainProgress = Date.now();
    };
    let responseBytes = 0;
    let status = 0;
    let finished = false;
    let extra: Json = {};
    let transport: Json = {};
    let workerStatus: ((bytes?: number) => void) | undefined;
    let confirmForkPost: (() => void) | undefined;
    let ownRolloutForStats = false;
    // A transport callback can run before an overdue timer fires. Include
    // the last interval when the request finishes, too.
    let tick = performance.now(), worstDelay = 0;
    const sample = () => {
      const now = performance.now();
      worstDelay = Math.max(worstDelay, now - tick - 100);
      tick = now;
    };
    const timer = setInterval(sample, 100).unref();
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
        const diagnostic = managed || main || (claudeSession && claudeConversationRequest(details)) ? { ...entry, engineId } : entry;
        if (preparation?.readyMs !== undefined) {
          for (const name of Object.keys(preparation)) preparation[name] = Math.round(preparation[name] * 100) / 100;
          log({ ...diagnostic, preparation });
        } else log(diagnostic);
        // Image keys go to the per-thread statistics only, not to the log.
        if (/\/responses$/.test(path)) {
          recordRequest(identity.threadId, imageSizes ? { ...entry, imageSizes } : entry);
          // Avoid synchronously reopening a known user rollout on
          // the listener while the host starts its next upload.
          if (!ownRolloutForStats && !confirmForkPost) noteChild(identity, entry.at);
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
      if (!res.writableFinished) { connecting.abort(); finish("client closed before the response ended"); }
    });
    // Finish selection before contacting the provider. Only the outgoing body needs to stay
    // available for retries (upstream.ts), so large Codex histories can release the original as they stream in.
    const hasBody = req.headers["content-length"] !== undefined || req.headers["transfer-encoding"] !== undefined;
    const coding = req.headers["content-encoding"]?.trim().toLowerCase();
    const encoding = coding === "x-gzip" ? "gzip" : coding;
    const encode = async (raw: Buffer) => {
      if (!preparation || preparation.readyMs !== undefined || !encoding || encoding === "identity")
        return encodeBodyAsync(raw, encoding);
      const start = performance.now();
      preparation.encodes++;
      try { return await encodeBodyAsync(raw, encoding); }
      finally { preparation.encodeMs += performance.now() - start; }
    };
    let withoutTransfer: (() => Attempt[]) | undefined;
    let validTransfer: (() => boolean) | undefined;
    let deliveredTransfer: (() => void) | undefined;
    let confirmReplay: (() => void) | undefined;
    let pendingFeedback: Feedback | undefined;
    // The stock plugin registers even the official origin. Require the
    // verified signed-in main session for that path. Keep legacy direct
    // calibration separate and leave compatible relays on static placement.
    let cacheKeys: ReturnType<typeof claudeCacheKeys> | undefined;
    const directClaude = claudeSession && upstream === CLAUDE_HOST &&
      (!route.platform || (route.officialClaude && peer?.host === "claude")) &&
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
      let uncompressed = false;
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
            const encoded = await encode(entry.audio.raw);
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
          try { body = await encode(raw); }
          catch (error) {
            // Keep the fully selected bytes, including manual exclusions.
            // Never send a compressed original in place of a failed edit.
            if (!edited || !encoding || encoding === "identity") throw error;
            body = raw;
            uncompressed = true;
          }
          if (report) report = { ...report, encodedBefore: requestBytes, encodedAfter: body.length };
        }
      } catch (error) {
        pendingFeedback=undefined;
        if (error instanceof BodyTooLarge) throw error;
        if (fallbackBody === null && hasBody) throw error;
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
      const liveWriter = () => retiredAt === null && !previousWriterAlive();
      const transferStillAllowed = () => {
        try { return liveWriter() && !!validTransfer?.(); }
        catch { return false; }
      };
      if (edited && report?.handoff && withoutTransfer &&
          ((raw && raw.length > limit) || !transferStillAllowed())) {
        const rebuilt = withoutTransfer();
        withoutTransfer = validTransfer = undefined;
        attempts.length = 0;
        return send(rebuilt, fallbackBody);
      }
      if (uncompressed && body && body.length > limit) throw new BodyTooLarge(limit);
      if (rewrite && !edited && report?.skipped)
        assertOriginalAllowed(identity.threadId!, sessionsDir, selectionDir, identity.forkedFrom);
      let validProjectAudio: (() => boolean) | undefined;
      if (!uncompressed && projectAudio && (raw || appDecoded) && !report?.skipped && !report?.imagesSkipped && !report?.handoff) {
        try {
          const delivery = await projectAudio((raw ?? appDecoded)!,limit);
          if (delivery) {
            const encoded = await encode(delivery.raw);
            if (res.destroyed) return;
            if (encoded.length <= limit && liveWriter() && delivery.valid()) {
              validProjectAudio = delivery.valid;
              raw = delivery.raw;
              body = encoded;
              edited = true;
              report = {...report,projectAudio:true,decodedAfter:raw.length,encodedAfter:body.length};
            }
          }
        } catch { /* No delivery. The original tool result says it is pending. */ }
      }
      const outgoing = forwardHeaders(req.headers, upstream, route.platform);
      if (uncompressed) {
        delete outgoing["content-encoding"];
        extra.encodingFallback = true;
      }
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
      // A long upload can outlive an incident. Isolation affects only the connection.
      confirmForkPost?.();
      const incident = main ? recovery.active(main) : undefined;
      if (incident) extra.recovery = "isolated connection";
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
      const remember = prefix && cacheKeys ? sentPrefixes.stage(cacheKeys.prefix, prefix) : undefined;
      if (preparation) preparation.readyMs ??= performance.now() - startedAtMs;
      sendUpstream(target, { method: req.method ?? "GET", path: route.url, headers: outgoing, body,
        beforeSend: beforeMediaSend(report, liveWriter, validTransfer, validProjectAudio, confirmForkPost) },
        connecting.signal, transport = {}).then((answer) => {
        if(feedback&&(answer.status!==200||answer.retries||res.destroyed))feedback();
        // The client can cancel while the request is on its way.
        if (res.destroyed) { attempts.length = 0; answer.cancel(); return; }
        status = answer.status;
        link?.headers();
        if (link && (answer.proto === "h2" || link.options.http1Only || link.options.h2Connection === "fresh")) {
          answer.body.once("error", () => link.finish(res.destroyed || connecting.signal.aborted ? "cancel" : "cut", transport));
          res.once("finish", () => link.finish(answer.body.readableEnded ? "complete" : "cut", transport));
        }
        if (status === 413 && report?.auto && !report.audio && !report.handoff && !report.unknown && !report.locked?.length) {
          if (workerStatus) workerStatus(outboundBytes);
          else replayBudget?.pressure?.reject(outboundBytes);
        }
        // A long response can still be streaming when the worker would
        // otherwise expire. Keep the existing status port alive until
        // finish() on success. It holds no body and does not reserve the
        // worker. Rejections must reach replay pressure before a retry.
        if (status < 200 || status >= 300) workerStatus?.();
        if (status >= 200 && status < 300 && edited && report?.handoff) {
          try { deliveredTransfer?.(); } catch { /* A receipt failure cannot interrupt the accepted response. */ }
        }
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
                void send(attempts, fallbackBody, at + 1).catch(block);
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
        if (status >= 200 && status < 300 && thinking && claudeSession && meta?.history && meta.sent && recordSent(thinking, meta.history, meta.sent, meta.made ?? [])) {
          try { writeThinkingRecord(claudeSession, thinking); } catch { /* kept in memory */ }
        }
        if (!writeHead(status, headers)) { answer.cancel(); return; }
        // Only the final successful attempt can finish the client response.
        if (usage && status >= 200 && status < 300) res.once("finish", () => recordUsage(usage, root));
        if (forkHint && edited && report && path === CODEX_BASE + "responses" && !completeAudio &&
            status >= 200 && status < 300 && !answer.retries) {
          const selection = report;
          res.once("finish", () => forkHint(decodedBytes, selection));
        }
        if (edited && (report?.replayOmitted || report?.omittedLogs || report?.foldedCopies) && confirmReplay && status >= 200 && status < 300)
          res.once("finish", confirmReplay);
        // The ordinary request log can precede client finish. Correlate a
        // separate observation without updating selection, receipts or stats.
        const measureCodex = main && at === 0 && details.inputItems > 0 && report &&
          !report.skipped && !report.historyUnavailable && !report.sideChatOf && !report.handoff &&
          !report.audio && !report.nativeAudio && !completeAudio;
        // A registered core adapter identifies the client and wire format, not
        // the underlying model vendor. Never log the provider URL or route key.
        const format = formatOf(path);
        const measurePlatform = at === 0 && format && report && !report.skipped && !report.imagesSkipped &&
          !report.handoff && !report.projectAudio && (
            (coreRewrite && report.auto && report.format === format) ||
            (directClaude && prefix && claudeConversationRequest(details) && !report.retry &&
              !report.fallback && !report.thinking && !report.experiment && !report.locked?.length && !report.unknown));
        const meter = observeCache(res, answer, {
          engineId, id, path, feedback, remember,
          source: measureCodex ? { event: "codex-usage" } :
            measurePlatform && format ? { event: "platform-usage", platform, format } : undefined,
        });
        if (completeAudio && status === 200) {
          const confirm = completeAudio;
          const observer = audioCompletion(headers["content-type"] as string, headers["content-encoding"] as string);
          stream.on("data", (chunk: Buffer) => observer.push(chunk));
          stream.once("error", () => observer.abort());
          res.once("close", () => { if (!res.writableFinished) observer.abort(); });
          res.once("finish", () => {
            if (!stream.readableEnded) return observer.abort();
            void observer.finish().then(result => {
              if (result.ok) confirm();
            }).catch(() => observer.abort());
          });
        }
        // Experiments only (--dump-requests): the response too, for its usage and what Anthropic changed.
        const captured: Buffer[] = [];
        stream.on("data", (chunk: Buffer) => {
          responseBytes += chunk.length;
          if (retiredAt !== null) drainProgress = Date.now();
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
        if (error instanceof SelectionUnavailable || (confirmForkPost && error instanceof BodyTooLarge)) {
          link?.finish("cancel", transport);
          return block(error);
        }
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
      route.host === UPSTREAM_HOST ? { dir: selectionDir, limit: Math.min(limit, replayTarget()), ingressLimit: limit, pressure: replayPressure.open(),
        stage: confirm => { confirmReplay = confirm; } } : undefined;
    const block = (error: unknown) => {
      if (res.destroyed || res.headersSent) return;
      if (error instanceof WorkerUnavailable || error instanceof SelectionUnavailable) {
        const selection = error instanceof SelectionUnavailable;
        status = 503;
        extra = { rewrite: { blocked: true, skipped: selection ? "selection unavailable" : "worker unavailable" } };
        const body = JSON.stringify({ error: { message: say(currentLang(), "proxy.workerUnavailable"),
          type: "server_error", code: selection ? "cam_selection_unavailable" : "cam_worker_unavailable" } });
        res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "retry-after": "1" });
        responseBytes = Buffer.byteLength(body);
        res.end(body);
        finish();
        return;
      }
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
    let upload: Readable = req;
    const handleBody = async (local = false): Promise<void> => {
      // A live handoff or project-media peer owns synchronous grant callbacks
      // in this isolate. Ordinary Codex requests (including composer turns)
      // can move the entire streaming reader and rewrite to a worker.
      if (rewrite && !local && !peer && !dumpDir && identity.threadId) {
        // Avoid charging a small opening prompt for a full worker
        // startup. Bound both representations. Never trust Content-Length
        // as a decoded size. Replay the original through the usual paths.
        const length = Number(req.headers["content-length"]);
        if (rewriters.cold && native && !resumeGroups && identity.turnId && !req.headers["transfer-encoding"] &&
            Number.isSafeInteger(length) && length>0 && length<=128*1024 && path.endsWith("/responses") &&
            (!encoding || encoding==="identity" || encoding==="zstd")) {
          const probeAt = performance.now();
          const original = Buffer.allocUnsafe(length);
          let size = 0;
          for await (const chunk of req) {
            if (size+chunk.length>length) throw new BodyTooLarge();
            size+=chunk.copy(original,size);
            received(size);
          }
          if (size!==length || res.destroyed || connecting.signal.aborted) throw Error("incomplete request");
          upload = Readable.from([original]);
          const {parsed} = await parseBodyAsync(original,encoding,192*1024);
          const small = parsed && smallOpening(sessionsDir,identity.threadId,identity.turnId,parsed.json?.input);
          preparation!.probeMs = performance.now()-probeAt;
          if (small) {
            extra.inlineOpening = true;
            // Overlap loading with the response instead of starting after
            // the client gets it. Larger uploads stay on the worker.
            if (retiredAt===null) rewriters.warm();
            return withHistoryCache(()=>handleBody(true));
          }
        }
        const startedWork = performance.now();
        const header=req.headers["x-codex-turn-metadata"];
        const forkHeader = identity.forkedFrom && identity.turnId && !identity.parentThreadId && !identity.subagentKind &&
          !trial && !projectAudio && !resumeGroups && !native && path.endsWith("/responses") &&
          req.headers["x-openai-subagent"] == null && req.headers["x-codex-parent-thread-id"] == null &&
          (req.headers["thread-id"] == null || req.headers["thread-id"] === identity.threadId) &&
          typeof header==="string" && header.length<=16*1024 ? header : undefined;
        const { value, status: settle, timing } = await rewriters.prepare(upload, {
          thread: identity.threadId, turn: identity.turnId, fork: identity.forkedFrom,
          sessions: sessionsDir, dir: selectionDir, path, encoding, limit, native, resumeGroups,
          replayLimit: replayBudget?.limit,
          forkHeader,
          // Scheduling hint only. Actual decoded bytes and verified
          // omissions alone determine whether the request fits.
          largeForkHint: !!forkHeader && length >= limit * 0.75,
          historyLimit: identity.turnId && (!identity.forkedFrom || forkHeader) && !identity.parentThreadId && !identity.subagentKind
            ? codexHistoryLimit(limit) : 0,
        }, connecting.signal, received);
        if (res.destroyed || finished) { settle(); return; }
        workerStatus = settle;
        const proof=value.forkProof;
        if (proof) confirmForkPost=()=>{
          try { checkForkPost(proof,sessionsDir,selectionDir,identity.threadId!,identity.forkedFrom!); }
          catch { throw new BodyTooLarge(limit); }
        };
        ownRolloutForStats = !identity.parentThreadId && !identity.subagentKind &&
          (identity.forkedFrom ? value.directForkForStats === true : value.standaloneForStats === true);
        extra.workerMs = Math.round(performance.now() - startedWork);
        extra.rewriteMs = value.rewriteMs;
        Object.assign(preparation!, timing);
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
      let original: Buffer, decoded: Buffer | null, parsed: ParsedBody | null;
      let proof: HistoryProof | undefined;
      const canPublish = () => !res.destroyed && retiredAt === null && !previousWriterAlive();
      if (managed) {
        let gemini: ReturnType<typeof antigravityRequestReader> | undefined;
        let codex: ReturnType<typeof codexRequestReader> | undefined;
        const historyLimit = rewrite && identity.turnId && !identity.forkedFrom &&
          !identity.parentThreadId && !identity.subagentKind ? codexHistoryLimit(limit) : 0;
        const history = coreRewrite ? requestHistory(limit, root, {
          platform: core!.name, format: formatOf(path)!, named: coreSession, payloads: () => gemini?.payloads,
        }) : claudeRewrite && claudeSession ? requestHistory(limit, root, { claude: claudeSession }) : undefined;
        const timing = { inflateMs: 0, parseMs: 0 };
        const readingAt = performance.now();
        const incoming = await readManagedBody(upload, encoding, limit, received,
          rewrite ? () => (codex = codexRequestReader(sessionsDir, identity.threadId!, identity.forkedFrom, historyLimit>0))
            : antigravity ? () => (gemini = antigravityRequestReader()) : undefined, history ?? historyLimit, timing);
        const readAt = performance.now();
        Object.assign(preparation!, timing, { readMs: readAt - readingAt, readTailMs: readAt - startedAtMs - preparation!.ingressMs });
        if (res.destroyed) return;
        if (incoming.historyRequired && !rewrite) {
          if (!history || !incoming.parsed || retiredAt !== null || previousWriterAlive()) throw new BodyTooLarge();
          proof = history.check(incoming.parsed, incoming.historyRequired);
        }
        if (incoming.streamed) {
          if (!incoming.historyRequired) measure(incoming.decodedBytes, incoming.parsed.json);
          let raw: Buffer, report: Json, sound: AudioEdit | undefined;
          if (gemini) {
            const offer = proof ? null : await prepareHandoff(incoming.parsed.json, limit - incoming.decodedBytes);
            if (res.destroyed) return;
            const reader = gemini;
            const build = (transfer: typeof offer) => {
              // The completed Gemini reader retains every original inline payload.
              // Recheck ownership even when rebuilding a revoked handoff.
              if (retiredAt !== null || previousWriterAlive()) return {
                raw: reader.materialize(incoming.parsed.text, limit),
                report: { skipped: "core index writer is retiring" },
              };
              coreWriteGen++;
              return rewriteAntigravityStream(reader, incoming.parsed, coreSession, root, currentLang(), limit, transfer, proof?.known);
            };
            ({ raw, report } = build(offer));
            if (proof) {
              proof.verify(raw, report, canPublish);
              measure(incoming.decodedBytes, incoming.parsed.json);
            }
            if (offer && report.handoff) {
              validTransfer = offer.valid;
              deliveredTransfer = offer.delivered;
              withoutTransfer = () => {
                const ordinary = build(null);
                reader.payloads.clear();
                return [{ kind:"plain", body:ordinary.raw, raw:ordinary.raw, report:ordinary.report, edited:true }];
              };
            } else reader.payloads.clear();
          } else {
            const originalInput = incoming.parsed.json.input;
            const check = incoming.historyRequired ? codex!.check(originalInput,incoming.historyRequired) : null;
            const stage = !check && replayBudget ? await audio.start(peer,incoming.parsed.json) : undefined;
            const offer = check ? null : await prepareHandoff(incoming.parsed.json, limit - incoming.decodedBytes);
            const stream = {
              parsed: incoming.parsed, thread: identity.threadId!, turn: identity.turnId, fork: identity.forkedFrom,
              sessions: sessionsDir, dir: selectionDir, resumeGroups, native, limit, check, budget: replayBudget,
            };
            ({ raw, report } = rewriteCodexStream({ ...stream, handoff: offer }));
            if (stage) {
              try { sound=stage(incoming.parsed.json,report,raw.length,limit,replayBudget!.limit); }
              catch { report.projectMediaUnavailable = true; }
            }
            if (check) {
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
                const ordinary = rewriteCodexStream(stream);
                return [{ kind: "plain", body: ordinary.raw, raw: ordinary.raw, report: ordinary.report, edited: true }];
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
        for await (const chunk of req) { chunks.push(chunk); received(requestBytes + chunk.length); }
        original = chunks.length === 1 ? chunks[0] : Buffer.concat(chunks, requestBytes);
        ({ decoded, parsed } = needsMeasure ? await parseBodyAsync(original, encoding) : { decoded: null, parsed: null });
      }
      if (res.destroyed) return;
      if (managed || needsMeasure) measure(decoded?.length ?? null, parsed?.json ?? null);
      if (!managed) {
        void send([{ kind: "plain", body: hasBody ? original : null, report: null, edited: false }], null);
        return;
      }
      if (coreRewrite && (retiredAt !== null || previousWriterAlive())) {
        if (proof) throw new BodyTooLarge();
        void send([{ kind: "plain", body: hasBody ? original : null, report: { skipped: "core index writer is retiring" }, edited: false }], null);
        return;
      }
      if (!parsed) {
        await send([{ kind: "plain", body: hasBody ? original : null, report: { skipped: decoded === null ? "undecodable body" : "unparsable body" }, edited: false }], null);
        return;
      }
      // Reuse the already-decoded body on retries (late images, below), re-parsing a fresh JSON object without re-decompressing.
      const stage = replayBudget ? await audio.start(peer,parsed.json) : undefined;
      let offer = proof ? null : await prepareHandoff(parsed.json, limit - parsed.decoded.length, parsed.text);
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
            return rewritePlatformRequest(core!.name, path, original, encoding, coreSession, root, currentLang(), given, true, offer, proof?.known);
          }
          if (claudeRewrite) {
            if (!cacheKeys) {
              try { cacheKeys = claudeCacheKeys(claudeSession!, req.url!, req.headers, given.json); }
              catch { /* An unhashable request must not disable attachment selection. */ }
            }
            const previous = cacheKeys ? sentPrefixes.get(cacheKeys.prefix) : undefined;
            const result = rewriteClaudeBody(original, encoding, claudeSession!, undefined, undefined, undefined, thinking, previous ?? [], currentLang(), missedImages.get(claudeSession!), given, true, offer,
              cacheKeys ? stageFeedback : undefined, cacheKeys);
            claudeRetryThrough = result.retryThrough;
            return result;
          }
          confirmReplay = undefined;
          return rewriteBody(original, encoding, identity.threadId!, sessionsDir, selectionDir, identity.turnId, identity.forkedFrom, given, { deferEncode: true, resumeGroups, handoff: offer, replayBudget, native });
        } catch (error) {
          if (error instanceof SelectionUnavailable) throw error;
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
      if (proof) {
        if (claudeRewrite) out.attempts = checkedAttempts(out.attempts ?? [], proof);
        else proof.verify(out.raw, out.report, canPublish);
      }
      const attempts=buildAttempts(out);
      if (stage && attempts[0].kind==="plain") {
        try { attempts[0].audio=stage(parsed.json,out.report,out.raw?.length ?? parsed.decoded.length,limit,replayBudget!.limit); }
        catch { out.report.projectMediaUnavailable = true; }
      }
      void send(attempts, proof ? null : original).catch(block);
    };
    void (rewrite && peer ? withHistoryCache(handleBody) : handleBody()).catch(error => {
      // A construction failure before the first upload byte leaves the
      // original stream untouched. Run the same managed HTTP path locally.
      if (!(error instanceof WorkerStartFailed) || res.destroyed || connecting.signal.aborted) throw error;
      extra.workerStartFailed = true;
      return withHistoryCache(() => handleBody(true));
    }).catch(block);
  };

  const onUpgrade = async (req: http.IncomingMessage, client: Duplex, head: Buffer) => {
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
      log({ at: new Date(started).toISOString(), engineId, id, transport: "websocket", event: "decline",
        declined: 421, wsReason: "invalid-route", reason: "unrecognized or conflicting provider route" });
      return;
    }
    // A retired engine takes no new WebSocket; Codex opens it again, on the new engine.
    if (retiredAt !== null) {
      client.end("HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 0\r\n\r\n");
      log({ at: new Date(started).toISOString(), engineId, id, transport: "websocket", event: "decline",
        declined: 503, wsReason: "retired" });
      return;
    }
    if (formatOf(path) !== null) lastClient = Date.now();
    const thread = identity.threadId;
    const recovering = () => !!thread && route.host === UPSTREAM_HOST && !route.platform &&
      path === CODEX_BASE + "responses" && !!recovery.active(thread);
    const required = /\/responses$/.test(path) && needsRewrite(thread, selectionDir, sessionsDir, identity.forkedFrom);
    const probe = ():ReturnType<typeof wsUpgrade> => required && !forceHttp ? wsUpgrade(req, identity, {
      sessionsDir, dir: selectionDir, recovering,
      allowFork: !trial && !dumpDir && !process.env.CAM_MAX_BODY_MIB?.trim() && forkReplays.eligible(identity),
      allowForkPrewarm: !trial && !dumpDir && !process.env.CAM_MAX_BODY_MIB?.trim(),
      allowLargeFork: !trial && !dumpDir && !process.env.CAM_MAX_BODY_MIB?.trim(),
      allowForkResume: !trial && !dumpDir && !process.env.CAM_MAX_BODY_MIB?.trim(),
      official: route.host === UPSTREAM_HOST && !route.platform && path === CODEX_BASE + "responses",
      open: thread => wsRecovery.open(thread, started),
    }) : {};
    let opened=probe();
    if (opened.wsReason==="fork-pending") {
      upgrading++;
      const cancelled=()=>client.destroyed || client.readableEnded || retiredAt!==null;
      try { opened=await retryForkOpening(probe,cancelled); }
      finally { upgrading--; }
      if (cancelled()) { client.destroy(); return; }
    }
    const {attempt,wsReason}=opened;
    const managed = !!attempt;
    const projectFallback = !managed && !required && thread && projectPeer(route,req.headers,true) && projectHttp(thread);
    const decline = (wsReason: string, reason: string, error?: unknown) => {
      client.end("HTTP/1.1 426 Upgrade Required\r\nConnection: close\r\nContent-Length: 0\r\n\r\n");
      if (required && !dumpDir && retiredAt === null) rewriters.warm();
      log({ at: new Date(started).toISOString(), engineId, id, transport: "websocket", event: "decline",
        path, declined: 426, wsReason, reason, ...identity,
        ...(error ? { error: String(error) } : {}) });
    };
    if (/\/responses$/.test(path) && (forceHttp || (required && !managed) || projectFallback)) {
      const cause = forceHttp ? "force-http" : projectFallback ? "requires-http" : wsReason ?? "unverified";
      return decline(cause, forceHttp ? "--force-http" : "thread needs its requests rewritten");
    }
    let up = managed ? 0 : head.length;
    let down = 0;
    let upstreamStatus: string | null = null;
    const dial = managed ? new AbortController() : undefined;
    const cancel = () => dial?.abort();
    if (dial) client.once("close", cancel).once("end", cancel);
    const finishDial = () => {
      upgrading--;
      if (!dial) return;
      client.off("close", cancel).off("end", cancel);
      if (dial.signal.aborted) client.destroy();
    };
    upgrading++;
    const worker = attempt?.workerFork;
    const connect = () => connectUpstream(viaOf(route.host), route.host, dial?.signal, route.port, route.protocol !== "http:");
    // Prove the fork and reserve capacity before upgrading either side.
    // While waiting we do not own a response ID or any retry of this input.
    let admission = !!worker;
    if (worker) client.once("close", () => worker.close());
    const connected = !worker ? connect() : worker.open().then(() => {
      if (client.destroyed || dial?.signal.aborted || retiredAt !== null || recovering()) throw Error("fork unavailable");
      admission = false;
      return connect();
    });
    connected.then((socket) => {
      finishDial();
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
      log({ ...opened, engineId, managed });
      recordRequest(identity.threadId, opened);
      if (!attempt?.verifiedFork && !worker) noteChild(identity, opened.at);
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
          warmHttp: () => {
            if (!trial && !dumpDir && retiredAt === null) rewriters.warm();
          },
          projectTurn: turn => {
            if (retiredAt === null && !previousWriterAlive())
              projectIdentities.observe({host:"codex",session:thread,account:project?.account,turn},{});
          },
          audioHttp: peer ? (turn,json) => audio.requiresHttp(peer,turn,json) : undefined,
          audioWs: peer ? audio.websocket(peer) : undefined,
          onUsage: usage => recordUsage(usage, root),
          onResponseUsage: (inputSeq, counts) => log({ at: new Date().toISOString(), engineId, id,
            event: "codex-usage", transport: "websocket", inputSeq, ...counts }),
          handoff: peer ? async (turn, json, delta, available) => retiredAt === null && !previousWriterAlive()
            ? handoff.prepare({ ...peer, turn }, json, delta, available) : null : undefined,
          handoffLive: () => retiredAt === null && !previousWriterAlive(),
          ...trial, observeInput, ...attempt,
          log({ imageSizes, inputSeq, ...stats }) {
            up += stats.upBytes ?? 0;
            connection.last = Date.now();
            const row = { at: new Date().toISOString(), id, transport: "websocket", path, managed: true, ...identity, ...stats };
            log({ ...row, engineId, inputSeq });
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
        log({ ...entry, engineId, managed, event: "close" });
        recordRequest(identity.threadId, entry);
      }, () => {
        // Only the Upgrade was sent. Codex still owns the first task frame.
        if (!attempt || !thread || retiredAt !== null || down || up) return false;
        attempt.fallback(wsRecovery.imageTurn(thread));
        decline("upstream-no-reply", "upstream closed before the upgrade response");
        return true;
      });
    }, (error) => {
      finishDial();
      worker?.close();
      if (client.destroyed) return;
      // No Upgrade or frame has been sent. Codex owns the full HTTP attempt.
      if (attempt && thread) {
        attempt.fallback(wsRecovery.imageTurn(thread));
        if (admission) return decline("unverified", "fork needs a complete request");
        return decline("upstream-connect", "upstream connection failed", error);
      }
      client.end("HTTP/1.1 502 Bad Gateway\r\n\r\n");
      log({ at: new Date(started).toISOString(), engineId, id, transport: "websocket", path, event: "decline",
        declined: 502, wsReason: "upstream-connect", error: String(error), ...identity });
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
      if (allowed(req.url ?? "/") && req.url !== "/__cam/health") {
        void onUpgrade(req, client, head).catch(()=>client.destroy());
        return;
      }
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
  if (codexClient) {
    // A recovered listener can keep watching for this Codex route. Only a
    // new, verified MCP registration may resume configuration maintenance.
    if (process.argv.includes("--resume-codex")) codexClient.resume();
    watchForClients(() => {
      if (retiredAt !== null) return;
      codexClient.stop("idle");
      log({ at: new Date().toISOString(), event: "engine-exit", pid: process.pid, reason: "no Codex or Claude Code process left, and no plugin service checked in" });
      process.exit(0);
    }, { lastClient: () => lastClient, isActive: hasWork });
  }
}

export function watchWebSocketClose(client: Duplex, socket: Duplex, managed: boolean, onClose: () => void,
  unanswered?: () => boolean) {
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
  const drain = () => {
    client.once("finish", close);
    deadline = setTimeout(close, 30_000).unref();
  };
  const missingReply = () => {
    if (closed || deadline || !managed || client.readableEnded || !client.writable) return;
    if (unanswered?.()) drain();
  };
  if (managed && unanswered) {
    // Even partial headers rule out a synthetic refusal. The managed
    // handshake keeps watching for a client FIN until all headers arrive.
    socket.once("data", () => { unanswered = undefined; });
    // Run before pipe ends the client. An error or close without EOF can
    // reach the same path, but may never interrupt a 426 already draining.
    socket.prependOnceListener("end", missingReply);
  }
  socket.once("close", (hadError?: boolean) => {
    missingReply();
    if (closed || deadline) return;
    if (!managed || hadError || !socket.readableEnded || client.destroyed || client.writableFinished) return close();
    // On normal upstream EOF the managed transform may still have the final
    // response and close queued behind a slow client. Let pipe end the client.
    drain();
  });
  client.on("close", close);
  socket.on("error", () => { missingReply(); if (!deadline) close(); });
  client.on("error", close);
}

if (isEntryPoint(import.meta.url)) await runProxy();
