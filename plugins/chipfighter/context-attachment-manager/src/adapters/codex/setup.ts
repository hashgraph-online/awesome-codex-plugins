// Purpose: v0.1-5 — switch Codex between going through the engine and connecting directly. Shared by the command line
// (cam install / setup / uninstall), the panel's 启用 / 停用 buttons, and the engine's own check after the plugin was
// removed without 停用. Every change backs up config.toml first and replaces the file whole (write, then rename), so
// Codex never reads half a file. .env may hold credentials: it is never copied or printed.
// Input: ~/.codex/config.toml and ~/.codex/.env; the proxy variables Codex inherits; the plugin's folder in Codex's
// cache. Output: the same two files, and a backup under <data dir>/config-backup/.

import { randomUUID } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { codexHome, persistedEnv, proxyStatus, routedThroughEngine, validateCodexConfig } from "./codexconfig.ts";
import { currentText, type Replace, withConfigLock } from "./config-write.ts";
import { MARKETPLACE, PLUGIN, planInstall, planUninstall, pluginStatus, type Plan, type UserProxyEnv } from "./install.ts";
import { dataDir } from "../../core/paths.ts";
import { registerRoute, routeBaseUrl, validateBaseUrl } from "../../core/routes.ts";

export const codexFiles = () => ({ configFile: join(codexHome(), "config.toml"), envFile: join(codexHome(), ".env") });
export const readConfig = (): string => currentText(codexFiles().configFile) ?? "";
export const readEnv = (): string | null => currentText(codexFiles().envFile);

// The proxy variables Codex will start with (the Windows registry; elsewhere the current environment).
export const userProxyEnv = (): UserProxyEnv => ({ httpProxy: persistedEnv("HTTPS_PROXY") ?? persistedEnv("HTTP_PROXY") ?? persistedEnv("ALL_PROXY"), noProxy: persistedEnv("NO_PROXY") });

export function backupConfig(): void {
  const { configFile } = codexFiles();
  if (!existsSync(configFile)) return;
  const backups = join(dataDir(), "config-backup");
  mkdirSync(backups, { recursive: true });
  copyFileSync(configFile, join(backups, `config.toml.${new Date().toISOString().replaceAll(":", "-")}.${randomUUID()}`));
}

// Only called inside withConfigLock. The marketplace updater also uses this path for its ref.
export function writeConfig(replace: Replace, before: string | null, after: string, checkEnv?: () => boolean): void {
  validateCodexConfig(after);
  backupConfig();
  replace(codexFiles().configFile, before, after, checkEnv);
}

function switchEngine(replace: Replace, config: string | null, port: number | null): Plan {
  const { configFile, envFile } = codexFiles();
  const envText = readEnv();
  const input = { configText: config ?? "", envText };
  const plan = port === null ? planUninstall(input) : enginePlan(port, input, true);
  if (plan.configChanged) writeConfig(replace, config, plan.configText, () => readEnv() === envText);
  if (plan.envChanged) {
    try {
      replace(envFile, envText, plan.envText, () => currentText(configFile) === (plan.configChanged ? plan.configText : config));
    } catch (error) {
      // The second write failed. Undo only our first write, never a subsequent edit.
      if (plan.configChanged) replace(configFile, plan.configText, config);
      throw error;
    }
  }
  rememberWish(port !== null);
  return plan;
}

// The install command validates before installing the plugin. A preview registers nothing and writes nothing.
export function planEngine(port: number): Plan {
  return enginePlan(port, { configText: readConfig(), envText: readEnv() }, false);
}

function enginePlan(port: number, input: { configText: string; envText: string | null }, persistRoutes: boolean): Plan {
  return planInstall({
    ...input, env: userProxyEnv(), port,
    // Persist the upstream before any config references its local URL. Auth settings stay with the provider.
    routeBaseUrl: (baseUrl) => {
      validateBaseUrl(baseUrl, port);
      const id = persistRoutes ? registerRoute({ platform: "codex", baseUrl }).id : "0".repeat(32);
      return routeBaseUrl(port, id);
    },
  });
}

// v0.11: whether the user wants Codex to go through the engine (enabled in the panel or by cam install, and not disabled
// since), kept apart from config.toml, which a provider switcher may rewrite (keepRouted).
const intentFile = () => join(dataDir(), "codex-engine.json");
export function wantsEngine(): boolean | null {
  try { const on = JSON.parse(readFileSync(intentFile(), "utf8")).on; return typeof on === "boolean" ? on : null; } catch { return null; }
}
function rememberWish(on: boolean): void {
  try { mkdirSync(dataDir(), { recursive: true }); writeFileSync(intentFile(), JSON.stringify({ on, at: new Date().toISOString() })); } catch { /* the next enable writes it again */ }
}

// Codex goes through the engine from its next start. Throws, changing nothing, when the user's own settings conflict.
export function useEngine(port: number): Plan {
  return withConfigLock((replace) => switchEngine(replace, currentText(codexFiles().configFile), port));
}

// Codex connects directly again from its next start; only what this tool wrote is removed.
export function connectDirectly(): Plan {
  return withConfigLock((replace) => switchEngine(replace, currentText(codexFiles().configFile), null));
}

// A plugin reinstalled between the engine's periodic check and lock acquisition must stay enabled.
export function connectDirectlyIfGone(): boolean {
  return withConfigLock((replace) => {
    const current = readConfig();
    if (!pluginGone(current) || !proxyStatus(current).enabled) return false;
    switchEngine(replace, current, null);
    return true;
  }, () => false);
}

export const usesEngine = (): boolean => proxyStatus(readConfig()).enabled;

// v0.11 (user 2026-11-02: switching models with a tool such as cc-switch must keep working, and so must the plugin): a
// switcher writes the new provider's address over ours. Codex is then pointed at the engine again, with a route to the
// provider the user just picked, so the switch stands and its requests still go through the engine. Only where the user
// wants the engine and the plugin is still there; a config that keeps changing back stops it (`recent`, the times it was
// done here lately: three in ten minutes).
export function shouldReroute(state: { wants: boolean | null; gone: string | null; routed: boolean; recent: number[] }, now = Date.now()): boolean {
  if (state.wants !== true || state.gone || state.routed) return false;
  return state.recent.filter((at) => now - at < 10 * 60_000).length < 3;
}
export function keepRouted(port: number, recent: number[]): { rerouted: boolean; error?: string } {
  const needed = (config: string, wants: boolean | null) => shouldReroute({ wants, gone: pluginGone(config), routed: routedThroughEngine(config), recent });
  try {
    // The normal periodic check stays read-only. Recheck the decision under the same lock as the write.
    const config = readConfig();
    const wants = wantsEngine();
    if (!(wants === null && proxyStatus(config).enabled) && !needed(config, wants)) return { rerouted: false };
    return withConfigLock((replace) => {
      const current = currentText(codexFiles().configFile);
      // An install from before v0.11 has no wish written: one routed now counts as wanted.
      if (wantsEngine() === null && proxyStatus(current ?? "").enabled) rememberWish(true);
      if (!needed(current ?? "", wantsEngine())) return { rerouted: false };
      recent.push(Date.now());
      switchEngine(replace, current, port);
      return { rerouted: true };
    }, () => ({ rerouted: false }));
  } catch (error) { return { rerouted: false, error: String(error) }; }
}

// Whether Codex no longer runs the plugin, judged only from clear signs: its folder in Codex's cache is gone
// (uninstalled), or config.toml turns it off. An entry Codex may some day write differently is not taken as a removal.
export function pluginGone(config = readConfig()): "removed" | "disabled" | null {
  const root = join(codexHome(), "plugins", "cache", MARKETPLACE, PLUGIN);
  if (!existsSync(root) || !readdirSync(root).length) return "removed";
  const status = pluginStatus(config);
  return status.installed && !status.enabled ? "disabled" : null;
}
