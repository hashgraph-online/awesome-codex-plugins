// A transport can be restored without granting access to Codex settings.
// Maintenance requires a local registration for this exact engine and home.
import { readFileSync, watch, type FSWatcher } from "node:fs";
import { codexHome } from "./adapters/codex/codexconfig.ts";
import { connectDirectlyIfGone, keepRouted, pluginGone, usesEngine } from "./adapters/codex/setup.ts";
import { log, ownRequest } from "./core/engine/transport.ts";
import { codexRegistration } from "./engine.ts";
import { engineGuard } from "./engine-guard.ts";
import { clearEngineStarts } from "./engine-restarts.ts";
import type { IncomingHttpHeaders } from "node:http";

type Options = {
  port: number; root: string; rootId: string; startedAt: string; guardedBuild?: string;
  previousWriter: () => number | undefined;
};

export function codexSupervision({ port, root, rootId, startedAt, guardedBuild, previousWriter }: Options) {
  const guard = guardedBuild ? engineGuard(port, guardedBuild, previousWriter) : undefined;
  let registered = false, stopped = false, gone = 0;
  let watcher: FSWatcher | undefined;
  let settling: NodeJS.Timeout | undefined, periodic: NodeJS.Timeout | undefined;
  const rerouted: number[] = [];
  let lastRerouteError = "";

  // An explicit removal can leave a managed endpoint with no plugin to
  // start it. Require two checks or a final check after the clients exit.
  function checkPlugin(final: boolean) {
    try {
      const state = pluginGone();
      gone = state ? gone + 1 : 0;
      if (!state || (!final && gone < 2) || !usesEngine() || !connectDirectlyIfGone()) return;
      log({ at: new Date().toISOString(), event: "connect-directly", pid: process.pid, reason: `plugin ${state}` });
    } catch (error) {
      log({ at: new Date().toISOString(), event: "plugin-check-failed", pid: process.pid, error: String(error) });
    }
  }

  function reroute(why: string) {
    if (stopped) return;
    const result = keepRouted(port, rerouted);
    guard?.arm();
    if (result.rerouted) log({ at: new Date().toISOString(), event: "codex-reroute", pid: process.pid, why });
    if (result.error && result.error !== lastRerouteError)
      log({ at: new Date().toISOString(), event: "codex-reroute-failed", pid: process.pid, why, error: result.error });
    lastRerouteError = result.error ?? "";
  }

  function register(headers: IncomingHttpHeaders) {
    if (registered || stopped || headers["x-cam-client"] !== "codex" || headers["x-cam-data-dir-id"] !== rootId ||
        !ownRequest(headers) || headers.origin !== undefined) return;
    const { file, record } = codexRegistration(root, codexHome(), port, process.pid, startedAt);
    try { if (readFileSync(file, "utf8") !== record) return; }
    catch { return; }
    registered = true;
    reroute("start");
    // Provider switchers can change the endpoint while Codex is open.
    // A failed filesystem watch only delays this check until the next poll.
    try {
      watcher = watch(codexHome(), (_event, name) => {
        if (stopped || name !== "config.toml") return;
        clearTimeout(settling);
        settling = setTimeout(() => reroute("config changed"), 1000).unref();
      });
      watcher.on("error", () => watcher?.close());
      watcher.unref();
    } catch { /* the periodic check still runs */ }
    periodic = setInterval(() => {
      if (stopped) return;
      checkPlugin(false);
      reroute("check");
    }, 15_000).unref();
  }

  return {
    register,
    get registered() { return registered; },
    get guarded() { return guard?.ready; },
    resume() { guard?.resume(); },
    stop(reason: "retire" | "idle") {
      if (stopped) return;
      stopped = true;
      clearInterval(periodic);
      clearTimeout(settling);
      watcher?.close();
      guard?.stop();
      clearEngineStarts(root, port);
      if (registered && reason === "idle") checkPlugin(true);
    },
  };
}
