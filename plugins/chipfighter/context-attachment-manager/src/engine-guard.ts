// A small process watches only its own engine's IPC channel. It has no
// listener or startup registration. The existing MCP poll remains independent.
import { spawn, type ChildProcess } from "node:child_process";
import { randomUUID } from "node:crypto";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { isEntryPoint } from "./core/entry.ts";
import { dataDir } from "./core/paths.ts";
import { log } from "./core/engine/transport.ts";
import { routingPort } from "./core/routes.ts";
import { codexHome, proxyStatus, routedThroughEngine } from "./adapters/codex/codexconfig.ts";
import { pluginGone, readConfig, wantsEngine } from "./adapters/codex/setup.ts";
import { dataDirId, portOpen, recoverEngine } from "./engine.ts";
import { claimGuard, gone, guardOwner, ownsGuard, releaseGuard, type GuardOwner } from "./engine-restarts.ts";

const HANDSHAKE_MS = 15_000;

function enabled(port: number) {
  try {
    const text = readConfig();
    if (wantsEngine() === false || pluginGone(text) || !routedThroughEngine(text)) return false;
    const url = new URL(proxyStatus(text).url!);
    return Number(url.port || 80) === (url.pathname.startsWith("/__cam/routes/") ? routingPort(port) : port);
  } catch { return false; }
}

// A late disconnect from a generation that has already drained cannot
// revive it. Clearing ownership happens before releasing either listener.
export function engineGuard(port: number, build: string, previousWriter: () => number | undefined) {
  let child: ChildProcess | undefined, owner: GuardOwner | undefined;
  let ready = false, closed = false, failures = 0;
  let timer: NodeJS.Timeout | undefined;
  let draining: NodeJS.Timeout | undefined;
  function disarm() {
    clearTimeout(timer);
    clearInterval(draining);
    timer = undefined;
    const watching = child;
    child = undefined;
    ready = false;
    if (watching?.connected) {
      try { watching.send("stop", () => {}); } catch { /* already gone */ }
    }
  }
  function retry() {
    if (closed || timer) return;
    const wait = Math.min(60_000, 2_000 * 2 ** Math.min(5, failures++));
    timer = setTimeout(() => { timer = undefined; arm(); }, wait).unref();
  }
  function arm() {
    if (closed || timer) return;
    if (!enabled(port)) {
      if (owner) releaseGuard(dataDir(), owner);
      owner = undefined;
      disarm();
      return;
    }
    if (child) return;
    try {
      const next = { id: randomUUID(), pid: process.pid, port, build, home: dataDirId(codexHome()),
        root: dataDirId(), previousWriter: previousWriter() };
      // On Windows a regular child can be terminated along with the
      // engine. Only the IPC channel ties the guard to this generation.
      const peer = spawn(process.execPath, [fileURLToPath(import.meta.url)], {
        detached: true, windowsHide: true, stdio: ["ignore", "ignore", "ignore", "ipc"],
      });
      child = peer;
      peer.unref();
      const lost = () => {
        if (peer !== child) return;
        disarm();
        retry();
      };
      peer.once("error", lost);
      peer.once("exit", lost);
      peer.once("disconnect", lost);
      timer = setTimeout(lost, HANDSHAKE_MS).unref();
      peer.once("message", status => {
        if (peer !== child) return;
        if (status !== "watching") return lost();
        clearTimeout(timer);
        timer = undefined;
        // Keep the previous generation responsible until its successor
        // has a working guard, including a crash during the new startup.
        try { claimGuard(dataDir(), next); }
        catch { return lost(); }
        owner = next;
        if (next.previousWriter) {
          // Do not carry a stale PID into recovery if the system later
          // assigns it to an unrelated process.
          draining = setInterval(() => {
            if (previousWriter()) return;
            if (ownsGuard(dataDir(), next)) {
              try { claimGuard(dataDir(), { ...next, previousWriter: undefined }); }
              catch { return; }
            }
            clearInterval(draining);
          }, 1000).unref();
        }
        ready = true;
        failures = 0;
      });
      peer.send(next, error => { if (error) lost(); });
    } catch {
      disarm();
      retry();
    }
  }
  return {
    get ready() { return ready; },
    arm,
    resume() {
      const prior = guardOwner(dataDir(), port);
      if (!prior || prior.build !== build || prior.home !== dataDirId(codexHome()) ||
          prior.root !== dataDirId() || !gone(prior.pid)) return;
      owner = prior;
      arm();
    },
    stop() {
      closed = true;
      if (owner) releaseGuard(dataDir(), owner);
      disarm();
    },
  };
}

async function recover(owner: GuardOwner) {
  const { port, pid, build } = owner;
  // A broken IPC channel alone never proves a crash. Windows can signal
  // disconnect just before the process has actually left the process table.
  for (let n = 0; n < 40 && !gone(pid); n++) await sleep(50);
  const eligible = () => gone(pid) && ownsGuard(dataDir(), owner) && owner.root === dataDirId() &&
    owner.home === dataDirId(codexHome()) && enabled(port);
  // Short, bounded recovery for a failed startup or a stale lock. A healthy,
  // busy or unrelated listener always wins. The MCP poll can outlive us.
  const deadline = Date.now() + 60_000;
  let launches = 0;
  while (launches < 3 && Date.now() < deadline && eligible()) {
    if (await portOpen(routingPort(port))) return;
    const result = await recoverEngine(port, { build, eligible });
    if (result.retryAfterMs) {
      await sleep(result.retryAfterMs);
      continue;
    }
    launches++;
    log({ at: new Date().toISOString(), event: "engine-recovery", previousPid: pid,
      pid: result.health?.pid ?? null, state: result.state });
    if (result.bindFailure || result.state === "busy") return;
    if (result.health) {
      const end = Date.now() + HANDSHAKE_MS;
      while (ownsGuard(dataDir(), owner) && !gone(result.health.pid)) {
        if (Date.now() >= end) return;
        await sleep(100);
      }
    }
    if (ownsGuard(dataDir(), owner)) await sleep(250);
  }
}

if (isEntryPoint(import.meta.url) && process.send) {
  let owner: GuardOwner | undefined;
  const timeout = setTimeout(() => process.exit(1), HANDSHAKE_MS);
  process.on("message", message => {
    if (message === "stop") { owner = undefined; process.exit(0); }
    if (owner || !message || typeof message !== "object") return;
    const proposed = message as GuardOwner;
    if (proposed.pid !== process.ppid || !Number.isInteger(proposed.port)) return;
    clearTimeout(timeout);
    owner = proposed;
    process.send?.("watching", () => {});
  });
  process.once("disconnect", () => {
    clearTimeout(timeout);
    if (owner) void recover(owner).catch(() => { process.exitCode = 1; });
  });
}
