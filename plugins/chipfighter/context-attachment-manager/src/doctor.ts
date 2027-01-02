// Read-only support report. Never echo config values, error details or arbitrary fields from a local listener.
import { existsSync } from "node:fs";
import { join } from "node:path";
import { codexHome, noProxyStatus, proxyStatus, routedThroughEngine, validateCodexConfig } from "./adapters/codex/codexconfig.ts";
import { MARKETPLACE, PLUGIN, PLUGIN_ID } from "./adapters/codex/install.ts";
import { readConfig, readEnv } from "./adapters/codex/setup.ts";
import type { Lang } from "./core/lang.ts";
import { say, type MessageKey } from "./core/messages.ts";
import { readRoute, routingPort } from "./core/routes.ts";
import { buildOf, probeEngine, versionOf } from "./engine.ts";

// Preview builds can share an engine with a stable client. Keep the accepted
// suffix narrow because the running version comes from a local listener.
const versionNumber = (value: unknown) => typeof value === "string" &&
  /^\d{1,5}\.\d{1,5}\.\d{1,5}(?:-preview\.\d{1,5})?$/.test(value) ? value : null;

// Only inspect local route records. Never request an endpoint found in a config file.
function proxyCheck(config: string, parsed: ReturnType<typeof validateCodexConfig>, port: number): MessageKey {
  const managed = proxyStatus(config).enabled;
  if (managed && (!routedThroughEngine(config) || parsed.features?.respect_system_proxy !== true)) return "cli.doctor.broken";
  const providers: Record<string, { base_url?: unknown }> = parsed.model_providers ?? {};
  const endpoints = [parsed.openai_base_url, ...Object.values(providers).map((p) => p?.base_url)];
  for (const value of endpoints) {
    if (typeof value !== "string") continue;
    const url = URL.parse(value);
    const route = url?.pathname.startsWith("/__cam/routes/");
    if (url?.protocol !== "http:" || !["localhost", "127.0.0.1", "[::1]"].includes(url.hostname)
        || (!route && url.pathname !== "/backend-api/codex")) {
      if (managed) return "cli.doctor.broken";
      continue;
    }
    if (!managed) return "cli.doctor.unmarked";
    if (Number(url.port || 80) !== (route ? routingPort(port) : port)) return "cli.doctor.wrongPort";
    if (route && readRoute(url.pathname.slice("/__cam/routes/".length))?.platform !== "codex") return "cli.doctor.broken";
  }
  return managed ? "cli.doctor.routed" : "cli.doctor.direct";
}

export async function doctor(port: number, lang: Lang): Promise<string> {
  if (!Number.isInteger(port) || port < 1 || port > 65534) return say(lang, "cli.doctor.port");
  const version = versionNumber(versionOf());
  const unknown = say(lang, "cli.doctor.unknown");
  const lines = [say(lang, "cli.doctor.title", { version: version ?? unknown })];
  const add = (key: MessageKey) => lines.push(say(lang, key));
  // No client name: a health check must not register a client or keep the engine alive.
  const probe = await probeEngine(port);
  if (probe.kind === "engine" && probe.health.port !== undefined && probe.health.port !== port) {
    add("cli.doctor.wrongPort");
  } else if (probe.kind === "engine") {
    const active = versionNumber(probe.health.version);
    lines.push(say(lang, "cli.doctor.running", { version: active ?? unknown }));
    const build = probe.health.build && buildOf();
    if ((version && active && version !== active) || (build && build !== probe.health.build)) add("cli.doctor.mismatch");
  } else {
    add(`cli.doctor.${probe.kind}`);
  }

  try {
    const config = readConfig();
    const parsed = validateCodexConfig(config.replace(/^\uFEFF/, ""));
    const plugin = parsed.plugins?.[PLUGIN_ID];
    const enabled = plugin && plugin.enabled !== false;
    add(!plugin ? "cli.doctor.absent" : enabled ? "cli.doctor.enabled" : "cli.doctor.disabled");
    if (enabled && version && !existsSync(join(codexHome(), "plugins", "cache", MARKETPLACE, PLUGIN, version, "src", "plugin-server.ts"))) {
      add("cli.doctor.cache");
    }
    const proxy = proxyCheck(config, parsed, port);
    if (!lines.includes(say(lang, proxy))) add(proxy);
    const leftover = noProxyStatus(readEnv() ?? "").managed && proxy === "cli.doctor.direct";
    if (leftover) add("cli.doctor.env");
    const managed = proxy !== "cli.doctor.direct" && proxy !== "cli.doctor.unmarked";
    if (managed && !enabled) add("cli.doctor.stale");
    if (enabled && proxy === "cli.doctor.routed" && probe.kind === "free") add("cli.doctor.restart");
    if (leftover || (managed && (!enabled || probe.kind === "free" || proxy === "cli.doctor.broken"))) add("cli.doctor.undo");
  } catch {
    add("cli.doctor.invalid");
  }
  return lines.join("\n");
}
