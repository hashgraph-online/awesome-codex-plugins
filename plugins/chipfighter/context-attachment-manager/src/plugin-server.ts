// Purpose: P3-3 — the plugin's MCP server entry point. Keeps the single shared engine (local proxy) running — at start
// and every 3 seconds, so a crashed engine comes back and older engines are replaced — and dynamically loads ONLY the
// handler needed for the active CAM_HOST (codex, claude, or a core-only platform).
// Core-only hosts never import Codex, Claude, the panel, SQLite, pixel hashing, or the auto-updater.
// Input: MCP JSON-RPC over stdio. Env: CAM_ENGINE_PORT (default 17891), CAM_NO_ENGINE=1 (tests), CAM_DATA_DIR,
// CAM_HOST, CAM_SESSION_ID, CAM_AUTO_UPDATE=0 (no updates). Output: tool results; <data dir>/plugin-server.jsonl.

import { createInterface } from "node:readline";
import { isEntryPoint } from "./core/entry.ts";
import { migrateDataOnce } from "./core/migrate-data.ts";
import { DEFAULT_PORT, ensureEngine } from "./engine.ts";
import { callPlatformTool, createCoreHost, logMcp, platformToolsFor, serverInfo, type Json, type McpHost } from "./mcp-core.ts";
import { corePlatformOf } from "./platforms.ts";

export { callPlatformTool, platformToolsFor, serverInfo };

export const HOST: string = corePlatformOf(process.env.CAM_HOST) ? process.env.CAM_HOST! : process.env.CAM_HOST === "claude" ? "claude" : "codex";

const SLOW_MS = 300;
const enginePort = Number(process.env.CAM_ENGINE_PORT ?? DEFAULT_PORT);

async function loadHost(host: string): Promise<{ handler: McpHost<Json | Promise<Json>>; setEngineRunning?: (running: boolean) => void }> {
  if (host === "codex") {
    const mod = await import("./mcp-codex.ts");
    const created = mod.createCodexHost(enginePort);
    return { handler: created.host, setEngineRunning: created.setEngineRunning };
  }
  if (host === "claude") {
    const mod = await import("./mcp-claude.ts");
    return { handler: mod.createClaudeHost(enginePort) };
  }
  return { handler: createCoreHost(host) };
}

async function main(): Promise<void> {
  // Hold stdin while loading the host module so an early initialize message is never dropped.
  process.stdin.pause();
  migrateDataOnce(); // v0.1-15: Windows moved the data folder
  const send = (message: Json) => process.stdout.write(`${JSON.stringify({ jsonrpc: "2.0", ...message })}\n`);
  logMcp({ event: "start", ppid: process.ppid, host: HOST });
  const { handler, setEngineRunning } = await loadHost(HOST);
  let engineState = "";
  // v0.12: one check at a time: starting an engine can take longer than the 3 s between checks (a WMI start takes a
  // second, engine.ts), and a second check meanwhile would start another.
  let supervising = false;
  const supervise = async () => {
    if (process.env.CAM_NO_ENGINE === "1" || supervising) return;
    supervising = true;
    try { await superviseOnce(); } finally { supervising = false; }
  };
  const superviseOnce = async () => {
    const result = await ensureEngine({ port: enginePort, client: HOST });
    const replaced = result.replaced ? { replacedPid: result.replaced.pid, replacedBuild: result.replaced.build ?? null } : {};
    // v0.12: a busy engine (engine.ts, probeEngine) is noted once, not every round while it lasts.
    const unchanged = (result.state === "running" || result.state === "busy") && result.state === engineState;
    // v0.12: with how it was started, when this service started it (engine.ts, StartNote).
    if (!unchanged) logMcp({ event: "engine", host: HOST, state: result.state, enginePid: result.health?.pid ?? null, build: result.health?.build ?? null, ...replaced, ...(result.start ? { start: result.start } : {}) });
    engineState = result.state;
    setEngineRunning?.(result.state !== "failed");
  };
  // Codex starts several instances at once; a little jitter keeps them from racing to start the engine.
  setTimeout(supervise, Math.floor(Math.random() * 400));
  // Short enough that a crashed engine is back within Codex's own retry window.
  setInterval(supervise, 3000);
  process.stdin.on("close", () => { logMcp({ event: "stdin-closed" }); process.exit(0); });
  createInterface({ input: process.stdin, crlfDelay: Infinity }).on("line", async (line) => {
    if (!line.trim()) return;
    let message: Json;
    try { message = JSON.parse(line); } catch { return; }
    const { id, method, params = {} } = message;
    if (method === "initialize") {
      send({ id, result: { protocolVersion: params.protocolVersion ?? "2025-06-18", capabilities: { tools: {}, resources: {} }, serverInfo: serverInfo(handler.lang()) } });
    } else if (method === "tools/list") {
      send({ id, result: { tools: handler.tools() } });
    } else if (method === "resources/list") {
      send({ id, result: { resources: handler.resources() } });
    } else if (method === "resources/templates/list") {
      send({ id, result: { resourceTemplates: [] } });
    } else if (method === "resources/read") {
      try {
        if (!handler.readResource) throw new Error(`unknown resource ${params.uri}`);
        send({ id, result: handler.readResource(params.uri) });
        logMcp({ event: "resources/read" });
      } catch (error) {
        send({ id, error: { code: -32002, message: error instanceof Error ? error.message : String(error) } });
      }
    } else if (method === "tools/call") {
      const started = performance.now();
      const fromModel = handler.fromModel?.(params._meta) ?? false;
      try {
        const call = handler.callTool(params.name, params.arguments ?? {}, params._meta);
        const result = call instanceof Promise ? await call : call;
        const ms = Math.round(performance.now() - started);
        // The open panel reads its state every few seconds and loads each image once; only changes, and slow calls
        // (v0.1-11), are worth a line.
        if (handler.shouldLogCall?.(params.name, params._meta)) logMcp({ event: "tools/call", name: params.name, fromModel, ms });
        else if (ms >= SLOW_MS) logMcp({ event: "slow", name: params.name, ms });
        send({ id, result });
      } catch (error) {
        logMcp({ event: "tools/call", name: params.name, fromModel, error: String(error) });
        send({ id, result: { isError: true, content: [{ type: "text", text: error instanceof Error ? error.message : String(error) }] } });
      }
    } else if (method === "ping") {
      send({ id, result: {} });
    } else if (id !== undefined) {
      send({ id, error: { code: -32601, message: `unsupported: ${method}` } });
    }
  });
  process.stdin.resume();
}

if (isEntryPoint(import.meta.url)) await main();
