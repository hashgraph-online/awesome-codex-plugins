// A registered local marketplace is a live update source. Never point it at a Git checkout:
// a checkout or a manifest edit could replace the cache underneath another running client.
import { createHash } from "node:crypto";
import { cpSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, isAbsolute, join, relative, resolve, sep } from "node:path";
import { isDeepStrictEqual } from "node:util";
import { dataDir } from "../../core/paths.ts";
import { codexHome, validateCodexConfig } from "./codexconfig.ts";
import { withConfigLock } from "./config-write.ts";
import { MARKETPLACE, PLUGIN, PLUGIN_ID } from "./install.ts";
import { matchesPluginCache, preservingPluginCache } from "./plugin-cache.ts";
import { backupConfig, readConfig, writeConfig } from "./setup.ts";

const catalog = join(".agents", "plugins", "marketplace.json");
const cacheRoot = () => join(codexHome(), "plugins", "cache", MARKETPLACE, PLUGIN);
const canonical = (path: string) => process.platform === "win32" ? resolve(path.replace(/^\\\\\?\\/, "")).toLowerCase() : resolve(path);
const snapshots = (repo: string) => resolve(dataDir(), "codex-marketplaces", createHash("sha256").update(canonical(repo)).digest("hex").slice(0, 16));
const versionPattern = /^\d+\.\d+\.\d+(?:-[\w-]+(?:\.[\w-]+)*)?$/;

// Codex gives its "local" cache priority, then selects the highest SemVer directory.
// Preserving a newer active version during a downgrade would keep triggering refreshes.
function newerThan(current: string, version: string) {
  const a = current.replace(/-/, ".").split(".");
  const b = version.replace(/-/, ".").split(".");
  for (let i = 0; i < Math.min(a.length, b.length); i++) {
    if (a[i] === b[i]) continue;
    const left = /^\d+$/.test(a[i]), right = /^\d+$/.test(b[i]);
    if (left !== right) return right;
    return left ? BigInt(a[i]) > BigInt(b[i]) : a[i] > b[i];
  }
  if (a.length === 3 || b.length === 3) return a.length < b.length;
  return a.length > b.length;
}

function checkTarget(version: string) {
  if (!versionPattern.test(version)) throw new Error("Invalid CAM plugin version.");
  if (!existsSync(cacheRoot())) return;
  for (const entry of readdirSync(cacheRoot(), { withFileTypes: true })) {
    if (!entry.isDirectory() || entry.name === version) continue;
    if (!versionPattern.test(entry.name)) throw new Error("Use an isolated CODEX_HOME for a CAM development install.");
    if (newerThan(entry.name, version)) {
      throw new Error("A newer CAM plugin is installed. Use an isolated CODEX_HOME to test an older version.");
    }
  }
}

function registered(text: string, repo: string) {
  const config = validateCodexConfig(text);
  const market = (config.marketplaces as Record<string, { source_type?: string; source?: string }> | undefined)?.[MARKETPLACE];
  const plugin = (config.plugins as Record<string, { enabled?: boolean }> | undefined)?.[PLUGIN_ID];
  if (market === undefined) return { source: null, enabled: false };
  const source = market.source;
  if (market.source_type !== "local" || typeof source !== "string" || !isAbsolute(source) ||
      (canonical(source) !== canonical(repo) && !(canonical(dirname(source)) === canonical(snapshots(repo)) && /^[a-f0-9]{64}$/.test(basename(source))))) {
    throw new Error("CAM is registered from a different marketplace source. Its settings were left unchanged.");
  }
  return { source, enabled: !!plugin && plugin.enabled !== false };
}

// Change a single string in the CLI's generated table. Verify the complete parsed result so a
// lookalike inside a multiline string or an unsupported TOML layout can never change another key.
function switchSource(repo: string, before: string, after: string) {
  withConfigLock(replace => {
    const text = readConfig();
    if (registered(text, repo).source !== before) throw new Error("The CAM marketplace changed during installation.");
    const expected = validateCodexConfig(text);
    (expected.marketplaces as Record<string, { source: string }>)[MARKETPLACE].source = after;
    const value = /['\r\n]/.test(after) ? JSON.stringify(after) : "'" + after + "'";
    let inside = false;
    const next = text.split(/(?<=\n)/).map(line => {
      if (/^\s*\[/.test(line)) inside = /^\s*\[\s*marketplaces\s*\.\s*(["']?)codex-attachment-manager\1\s*\]\s*(?:#.*)?\s*$/.test(line);
      return inside ? line.replace(/^(\s*source\s*=\s*)(?:"(?:[^"\\]|\\.)*"|'[^']*')/, (_, prefix) => prefix + value) : line;
    }).join("");
    if (!isDeepStrictEqual(expected, validateCodexConfig(next))) throw new Error("Cannot safely change the CAM marketplace source.");
    writeConfig(replace, text, next);
  });
}

function fingerprint(plugin: string, manifest: Buffer): string {
  const hash = createHash("sha256").update(manifest);
  if (!lstatSync(plugin).isDirectory()) throw new Error("Expected a CAM plugin directory.");
  for (const file of readdirSync(plugin, { recursive: true, encoding: "utf8" }).sort()) {
    const path = join(plugin, file);
    const stat = lstatSync(path);
    if (stat.isFile()) hash.update(JSON.stringify([file, stat.size, stat.mode & 0o111])).update(readFileSync(path));
    else if (!stat.isDirectory()) throw new Error("Unexpected link in CAM plugin.");
  }
  return hash.digest("hex");
}

function snapshot(repo: string, plugin: string, version: string): string {
  const manifest = readFileSync(join(repo, catalog));
  const market = JSON.parse(manifest.toString("utf8"));
  const entry = market.plugins?.[0];
  const pkg = JSON.parse(readFileSync(join(plugin, ".codex-plugin", "plugin.json"), "utf8"));
  if (market.name !== MARKETPLACE || market.plugins?.length !== 1 || entry?.name !== PLUGIN ||
      entry.source?.source !== "local" || entry.source.path !== "./plugin" || pkg.name !== PLUGIN || pkg.version !== version) {
    throw new Error("Unexpected CAM marketplace or plugin manifest.");
  }
  const root = snapshots(repo);
  const path = relative(plugin, root);
  if (!path.startsWith(".." + sep) && !isAbsolute(path)) throw new Error("CAM data must be outside the plugin.");
  const digest = fingerprint(plugin, manifest);
  const target = join(root, digest);
  if (existsSync(target)) {
    if (!lstatSync(target).isDirectory() || !manifest.equals(readFileSync(join(target, catalog))) ||
        !matchesPluginCache(plugin, join(target, "plugin"))) throw new Error("The existing CAM snapshot is incomplete.");
    return target;
  }
  mkdirSync(root, { recursive: true, mode: 0o700 });
  const staging = mkdtempSync(join(root, ".stage-"));
  try {
    mkdirSync(dirname(join(staging, catalog)), { recursive: true });
    writeFileSync(join(staging, catalog), manifest);
    cpSync(plugin, join(staging, "plugin"), { recursive: true });
    if (digest !== fingerprint(join(staging, "plugin"), manifest) || !manifest.equals(readFileSync(join(repo, catalog)))) throw new Error("CAM changed while staging the snapshot.");
    renameSync(staging, target);
    return target;
  } finally {
    rmSync(staging, { recursive: true, force: true });
  }
}

// A one-time migration can pin the installed copy even if the checkout has since changed.
// This operation never launches Codex, reinstalls a plugin, or touches the proxy or engine.
export function pinInstalledMarketplace(repo: string, version: string): string {
  const { source, enabled } = registered(readConfig(), repo);
  if (!enabled || !source || canonical(source) !== canonical(repo) || !existsSync(join(repo, ".git"))) {
    throw new Error("Expected an installed CAM plugin from this checkout.");
  }
  checkTarget(version);
  const installed = join(cacheRoot(), version);
  for (const file of [".mcp.json", "src/plugin-server.ts", "src/cam.ts", "scripts/launch", "scripts/launch.cmd"]) {
    if (!lstatSync(join(installed, file), { throwIfNoEntry: false })?.isFile()) throw new Error("The installed CAM plugin is incomplete.");
  }
  const target = snapshot(repo, installed, version);
  switchSource(repo, source, target);
  return target;
}

export function installLocalMarketplace(repo: string, version: string, codex: (args: string[]) => void) {
  const { source, enabled } = registered(readConfig(), repo);
  checkTarget(version);
  const target = snapshot(repo, join(repo, "plugin"), version);
  const installed = join(cacheRoot(), version);
  const changed = source && canonical(source) !== canonical(target);
  const matches = () => matchesPluginCache(join(target, "plugin"), installed);
  // No CLI calls (even list can refresh plugins) before the backup. An equivalent migration
  // needs only a settings edit, including on Windows where a live cache cannot be renamed.
  if (enabled && matches()) {
    if (changed) switchSource(repo, source, target);
    return { reuse: true };
  }
  preservingPluginCache(cacheRoot(), version, () => {
    if (registered(readConfig(), repo).source !== source) throw new Error("The CAM marketplace changed during installation.");
    if (source && changed) switchSource(repo, source, target);
    else backupConfig();
    if (!source) codex(["plugin", "marketplace", "add", target]);
    try {
      codex(["plugin", "add", PLUGIN_ID]);
      if (!matches()) throw new Error("Codex did not install the expected CAM package.");
    } catch (error) {
      if (changed && source) switchSource(repo, target, source);
      throw error;
    }
  });
  return { reuse: false };
}
