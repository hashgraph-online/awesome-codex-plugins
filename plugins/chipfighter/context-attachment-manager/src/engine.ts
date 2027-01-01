// Purpose: P3-2 — lifecycle of the engine (the local proxy): one instance per machine, `ensure` starts it in the
// background when it is not running, and it exits by itself once no Codex process is left (v0.11: and no plugin service
// of any platform checks in).
// v0.1-3 — an engine reports which code it runs (build and version). After a plugin update, the new plugin's `ensure`
// asks the older engine still running to retire: it stops listening at once, finishes what is in flight, then exits,
// and an engine of the new code takes the port.
// Input: the port; the plugin's own source folder; process lists from `tasklist` on Windows and `ps` on macOS and
// Linux. Output: health checks, a detached engine process.

import { execFile, spawn } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, realpathSync, statSync, unlinkSync, utimesSync, writeFileSync } from "node:fs";
import http from "node:http";
import net from "node:net";
import { release, tmpdir } from "node:os";
import { basename, dirname, isAbsolute, join, posix, resolve } from "node:path";
import { json } from "node:stream/consumers";
import { fileURLToPath } from "node:url";
import { dataDir, proxyLogDirOf } from "./core/paths.ts";
import { gone, guardOwner, reserveEngineStart } from "./engine-restarts.ts";

export const ENGINE_SERVICE = "codex-attachment-manager";
export const DEFAULT_PORT = 17891;
const here = dirname(fileURLToPath(import.meta.url));

// build and version are missing on engines from before v0.1-3.
export type Health = { ok: true; service: string; pid: number; startedAt: string; port: number; build?: string | null; version?: string | null; routingVersion?: number; routingPort?: number; dataDirId?: string; codexMaintenance?: boolean; crashGuard?: boolean };
// v0.12: "busy", an engine holds the port but did not answer in time; it is left alone (see probeEngine).
export type EngineState = "running" | "started" | "replaced" | "failed" | "busy";
export type EngineBindFailure = { port: number; host: string; code: string };

export function isEngineHealth(value: unknown): value is Health {
  const health = value as Partial<Health> | null;
  return !!health && health.ok === true && health.service === ENGINE_SERVICE && typeof health.pid === "number" && Number.isSafeInteger(health.pid) && health.pid > 0;
}

// Resolve aliases even if the final folder has not been created yet.
function canonicalDataDir(root: string): string {
  const absolute = resolve(root);
  try { return realpathSync.native(absolute); } catch {
    const parent = dirname(absolute);
    return parent === absolute ? absolute : join(canonicalDataDir(parent), basename(absolute));
  }
}

// Health identifies the data directory without disclosing its path.
export function dataDirId(root = dataDir()): string {
  const canonical = canonicalDataDir(root);
  return createHash("sha256").update(process.platform === "win32" ? canonical.toLowerCase() : canonical).digest("hex").slice(0, 24);
}

type EngineDirectory = { id: string; allowLegacy: boolean };
function engineDirectory(root: string): EngineDirectory {
  const id = dataDirId(root);
  const standard = dataDir({ ...process.env, CAM_DATA_DIR: undefined, XDG_DATA_HOME: undefined });
  return { id, allowLegacy: id === dataDirId(standard) };
}

function sameDirectory(health: Health, directory: EngineDirectory): boolean {
  return health.dataDirId === undefined ? directory.allowLegacy : health.dataDirId === directory.id;
}

// Engine control is local even when Node's default HTTP agent and fetch use
// HTTP_PROXY. Open a direct connection and never follow redirects.
async function engineRequest(port: number, action: "health" | "retire", headers: Record<string, string>, timeoutMs: number) {
  const response = await new Promise<http.IncomingMessage>((resolve, reject) => {
    const req = http.request({
      host: "127.0.0.1", port, path: "/__cam/" + action, method: action === "health" ? "GET" : "POST",
      agent: false, headers, signal: AbortSignal.timeout(timeoutMs),
    }, resolve);
    req.once("error", reject);
    req.end();
  });
  const status = response.statusCode ?? 0;
  if (status < 200 || status >= 300) {
    response.destroy();
    return { status, body: null };
  }
  return { status, body: await json(response).catch(() => null) };
}

async function requestHealth(port: number, timeoutMs: number, client?: string, directory?: EngineDirectory): Promise<{ busy: boolean; health: Health | null }> {
  const headers: Record<string, string> = {};
  if (client) headers["x-cam-client"] = client;
  if (directory) headers["x-cam-data-dir-id"] = directory.id;
  const { status, body } = await engineRequest(port, "health", headers, timeoutMs);
  // An engine answers 503 until both its ports are bound.
  return { busy: status === 503, health: isEngineHealth(body) ? body : null };
}

// A bare check can inspect a port. A caller checking its own engine passes its data directory or client name.
export async function engineHealth(port = DEFAULT_PORT, timeoutMs = 800, client?: string, root?: string): Promise<Health | null> {
  const directory = root !== undefined || client ? engineDirectory(root ?? dataDir()) : undefined;
  try {
    const { health } = await requestHealth(port, timeoutMs, client, directory);
    return health && (!directory || sameDirectory(health, directory)) ? health : null;
  } catch {
    return null;
  }
}

// v0.12: what answers on the port. A health check that times out does not prove the engine is gone: one busy for a
// second (a large request being rewritten, a machine under load, or the asking process itself busy) answers late.
// Starting another engine then only fails to bind (2026-11-22: about 1,800 such starts in a month, 574 of them ending
// "port unavailable", several at once each time). "busy": the port takes connections (the system accepts them even
// while the engine's own work holds it up) but no answer came in time, or the engine is still starting; "other":
// something else answers there; "free": nothing listens.
export type Probe = { kind: "engine"; health: Health } | { kind: "busy" } | { kind: "other" } | { kind: "free" } | { kind: "conflict" };
export function probeEngine(port = DEFAULT_PORT, timeoutMs = 800, client?: string, root = dataDir()): Promise<Probe> {
  return scopedProbe(port, timeoutMs, client, engineDirectory(root));
}

async function scopedProbe(port: number, timeoutMs: number, client: string | undefined, directory: EngineDirectory): Promise<Probe> {
  try {
    const { busy, health } = await requestHealth(port, timeoutMs, client, directory);
    if (busy) return { kind: "busy" };
    if (!health) return { kind: "other" };
    return sameDirectory(health, directory) ? { kind: "engine", health } : { kind: "conflict" };
  } catch {
    return (await portOpen(port, 300)) ? { kind: "busy" } : { kind: "free" };
  }
}

export function portOpen(port: number, timeoutMs = 300): Promise<boolean> {
  return new Promise((resolve) => {
    const socket = net.connect({ host: "127.0.0.1", port });
    const done = (open: boolean) => { clearTimeout(timer); socket.destroy(); resolve(open); };
    const timer = setTimeout(() => done(false), timeoutMs);
    socket.once("connect", () => done(true));
    socket.once("error", () => done(false));
  });
}

// Which code a runtime folder holds: a hash of its .ts and .js files, subfolders included, line endings normalised (a
// copy made from a Windows checkout has CRLF). A flat folder hashes as before. null when the folder is gone, e.g. a
// plugin version Codex has removed.
export function buildOf(dir = here): string | null {
  try {
    const hash = createHash("sha256");
    const names = readdirSync(dir, { recursive: true, encoding: "utf8" }).map((name) => name.replaceAll("\\", "/"));
    for (const name of names.filter((file) => /\.(ts|js)$/.test(file)).sort()) {
      hash.update(`${name}\0${readFileSync(join(dir, name), "utf8").replaceAll("\r\n", "\n")}\0`);
    }
    return hash.digest("hex").slice(0, 12);
  } catch {
    return null;
  }
}

// The plugin's version, from the manifest next to the runtime folder.
export function versionOf(dir = here): string | null {
  try {
    return JSON.parse(readFileSync(join(dir, "..", ".codex-plugin", "plugin.json"), "utf8")).version ?? null;
  } catch {
    return null;
  }
}

// x.y.z order; anything after the numbers (a pre-release tag) is ignored.
export function compareVersions(a: string, b: string): number {
  const parts = (version: string) => version.split(/[^0-9.]/)[0].split(".").map((part) => Number(part) || 0);
  const [x, y] = [parts(a), parts(b)];
  for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] ?? 0) !== (y[i] ?? 0)) return (x[i] ?? 0) - (y[i] ?? 0);
  return 0;
}

// Only different code of a newer version replaces a running engine on its own; the same version with other code only
// when installing (`force`, cam install). A plugin server left over from before an update either finds its folder
// replaced (then it reads the new code, the same as the new engine's) or gone (no build), or it is an older version:
// none of them pushes the new engine out.
// v0.4: Codex and Claude Code each keep their own copy of the plugin, and both start this engine. Two copies of the
// same version with different code (one updated, the other not yet) would otherwise push each other's engine out over
// and over; until both are the same, the engine already running stays.
export function shouldReplace(running: Health, own: { build: string | null; version: string | null }, force = false): boolean {
  if (!own.build || running.build === own.build) return false;
  const newer = compareVersions(own.version ?? "0.0.0", running.version ?? "0.0.0");
  return newer > 0 || (force && newer === 0) || !running.build;
}

// v0.12: Node's diagnostic report when the engine dies of something no handler can catch (out of memory, a native
// crash), so such an end leaves a trace: in <data>/proxy/reports, without the environment (it may hold keys) and
// network details. Only flags this Node knows, so an older one still starts the engine.
export function reportFlags(root = dataDir()): string[] {
  const known = process.allowedNodeEnvironmentFlags;
  const wanted = ["--report-on-fatalerror", "--report-compact", "--report-exclude-env", "--report-exclude-network"];
  if (!wanted.every((flag) => known.has(flag)) || !known.has("--report-directory")) return [];
  return [...wanted, `--report-directory=${join(proxyLogDirOf(root), "reports")}`];
}

// A Windows command line from arguments (the rules CommandLineToArgvW reads back).
export const windowsCommandLine = (args: string[]): string => args.map((arg) => (arg && !/[\s"]/.test(arg) ? arg : `"${arg.replace(/(\\*)"/g, "$1$1\\\"").replace(/(\\+)$/, "$1$1")}"`)).join(" ");

// A started engine: its process id when known, whether it has already failed to start, and why it could not bind.
type Started = { pid: number | null; failed: () => boolean; bindFailure: () => EngineBindFailure | undefined; release: () => void };

// Hidden, and its working folder is not the plugin's: Windows will not delete a folder a running process works in, and
// Codex replaces the plugin's folder on every update and removes it on uninstall.
// v0.12, Windows: started through WMI (Win32_Process.Create), so the engine is not in the job of the process that
// asked for it. Codex and Claude run each plugin service in a job that ends everything in it with the service, and the
// engine one service started ended with it, cutting the requests in flight of every task and session (2026-11-22: 238
// engines in a month ended that way or crashed, median life 4 minutes; the running one was in a job, its parent a
// Codex plugin service). Outside the job, the engine ends as designed: when no Codex or Claude Code is left
// (watchForClients). Where WMI cannot start it (no PowerShell, a security policy), it starts as before.
// CAM_ENGINE_START=child: always as before. Elsewhere: detached, so it outlives whoever asked for it.
async function startEngine(port: number, extraArgs: string[], dir: string, root: string, fromGuard = false): Promise<Started> {
  const args = [...reportFlags(root), join(dir, "proxy.ts"), "--port", String(port), ...extraArgs];
  // Explicit or relative overrides must point to the same folder after switching cwd. Keep the default implicit so
  // Windows' original data migration still runs.
  const env = { ...process.env };
  if (env.CAM_DATA_DIR?.trim() || !isAbsolute(dataDir(env))) env.CAM_DATA_DIR = root;
  if (env.CODEX_HOME?.trim()) env.CODEX_HOME = resolve(env.CODEX_HOME.trim());
  // The exit guard already belongs to the detached engine's process tree.
  if (!fromGuard && process.platform === "win32" && process.env.CAM_ENGINE_START !== "child" && !wmiFailed) {
    const pid = await startOutsideJob([process.execPath, ...args], tmpdir(), env);
    if (pid !== null) {
      const alive = () => { try { process.kill(pid, 0); return true; } catch { return false; } };
      return { pid, failed: () => !alive(), bindFailure: () => readStartFailure(pid, root), release: () => {} };
    }
  }
  const child = spawn(process.execPath, args, { cwd: tmpdir(), env, detached: true, stdio: ["ignore", "ignore", "ignore", "ipc"], windowsHide: true });
  child.unref();
  let spawnFailed = false;
  let bindFailure: EngineBindFailure | undefined;
  child.on("error", () => { spawnFailed = true; });
  child.once("exit", () => { spawnFailed = true; });
  child.on("message", (message) => { bindFailure = message as EngineBindFailure; });
  return { pid: child.pid ?? null, failed: () => spawnFailed, bindFailure: () => bindFailure, release: () => { if (child.connected) child.disconnect(); } };
}

// Set once a WMI start did not give an engine (or could not run): this process starts engines the old way from then on.
let wmiFailed = false;
// The longest a start through WMI may take. Usually about a second, but PowerShell's first call on a freshly started
// machine can take several (Windows CI, 2026-11-22).
const WMI_START_MS = 10_000;
// v0.12: how an engine was started, for the plugin service's log: through WMI or as a child; how long the WMI start took,
// and why it gave no engine when it did not (PowerShell would not start, it took too long, Win32_Process.Create's
// return value, or the stage PowerShell failed at). Never log the launch payload or raw shell errors.
export type StartNote = { via: "wmi" | "child"; wmiMs?: number; wmiError?: string };
let lastWmiStart: { ms: number; error?: string } | null = null;

// The new process gets this process's environment explicitly (WMI would give it the user's default one), on stdin, not
// on a command line. Resolves with its process id, or null when it could not be started this way.
// v0.13.3: and no console at all (DETACHED_PROCESS, as a detached child gets): ShowWindow = 0 alone left a visible
// node.exe console on Windows 10 (issue #24); WMI refuses CREATE_NO_WINDOW. What the engine starts itself is
// started with windowsHide, so it opens no console of its own either.
// Windows PowerShell 5.1 can truncate a long line of commands on stdin (#24). It also runs
// subsequent lines after a failed command, which could start a process without the startup flags.
// Use one fixed command and reserve the pipe for a UTF-8 document, independent of the console code page.
const wmiStart = `
$ErrorActionPreference = 'Stop'
$stage = 'input'
try {
  $reader = [IO.StreamReader]::new([Console]::OpenStandardInput(), [Text.UTF8Encoding]::new($false, $true))
  $request = ConvertFrom-Json -InputObject $reader.ReadToEnd()
  $stage = 'startup'
  $startup = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{
    ShowWindow = [uint16]0
    CreateFlags = [uint32]8
    EnvironmentVariables = [string[]]$request.vars
  }
  if ($null -eq $startup -or $startup.CreateFlags -ne 8 -or $startup.ShowWindow -ne 0) { throw 'invalid startup' }
  $stage = 'create'
  $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine = $request.commandLine
    CurrentDirectory = $request.cwd
    ProcessStartupInformation = $startup
  }
  [Console]::WriteLine(('started {0} {1}' -f $r.ReturnValue, $r.ProcessId))
} catch {
  [Console]::WriteLine('failed ' + $stage)
  exit 1
}
`;

export function startOutsideJob(commandLine: string[], cwd: string, env: NodeJS.ProcessEnv = process.env): Promise<number | null> {
  const vars = Object.entries(env).filter(([, value]) => value !== undefined).map(([name, value]) => `${name}=${value}`);
  const input = JSON.stringify({ commandLine: windowsCommandLine(commandLine), cwd, vars });
  return new Promise((resolve) => {
    const begun = Date.now();
    let out = "";
    let settled = false;
    const done = (pid: number | null, error = "no process id") => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (pid === null) wmiFailed = true;
      lastWmiStart = { ms: Date.now() - begun, ...(pid === null ? { error } : {}) };
      resolve(pid);
    };
    const shell = spawn("powershell.exe", ["-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", wmiStart], { windowsHide: true, stdio: ["pipe", "pipe", "ignore"] });
    const timer = setTimeout(() => { shell.kill(); done(null, "timed out"); }, WMI_START_MS);
    shell.on("error", (error) => done(null, `powershell: ${error.message}`));
    shell.stdout.on("data", (chunk) => { out += chunk; });
    shell.on("close", (code) => {
      const result = out.trim();
      const match = /^started (\d+) (\d*)$/.exec(result);
      const pid = Number(match?.[2]);
      if (code === 0 && match?.[1] === "0" && Number.isInteger(pid) && pid > 0 && pid <= 0xffffffff) {
        done(pid);
        return;
      }
      if (/^failed (input|startup|create)$/.test(result)) done(null, `powershell: ${result}`);
      else if (match && match[1] !== "0") done(null, `Win32_Process.Create returned ${match[1]}`);
      else done(null, "no valid process id");
    });
    shell.stdin.on("error", () => {});
    shell.stdin.end(input, "utf8");
  });
}

// v0.12: an engine started through WMI has no channel back; when it cannot bind its port it leaves the reason here
// (proxy.ts), for `cam install` to say.
export const startFailureFile = (root = dataDir()) => join(root, "state", "engine-start-failure.json");
function readStartFailure(pid: number, root: string): EngineBindFailure | undefined {
  try {
    const failure = JSON.parse(readFileSync(startFailureFile(root), "utf8"));
    return failure?.pid === pid ? { port: failure.port, host: failure.host, code: failure.code } : undefined;
  } catch { return undefined; }
}

// The engine is shared by plugin services from different versions. Refresh the file so older services also
// keep respecting this lock during a slow replacement. Give live legacy owners extra time, but cap it in case
// their PID has since been reused by another process.
function takeStartLock(root: string): (() => void) | null {
  const file = join(root, "state", "engine-start.lock");
  const owner = `${process.pid}\n${randomUUID()}`;
  const acquire = () => {
    writeFileSync(file, owner, { flag: "wx" });
    const refresh = setInterval(() => {
      try {
        const now = new Date();
        if (readFileSync(file, "utf8") === owner) utimesSync(file, now, now);
      } catch { /* the lock file went away */ }
    }, 5000).unref();
    return () => {
      clearInterval(refresh);
      try { if (readFileSync(file, "utf8") === owner) unlinkSync(file); } catch { /* gone */ }
    };
  };
  try { mkdirSync(dirname(file), { recursive: true }); return acquire(); } catch {
    try {
      const idleMs = Date.now() - statSync(file).mtimeMs;
      if (idleMs <= 20_000) return null;
      const stale = readFileSync(file, "utf8");
      const pid = Number(stale.split("\n", 1)[0]);
      if (idleMs <= 120_000 && Number.isSafeInteger(pid) && pid > 0) {
        try { process.kill(pid, 0); return null; } catch (error) {
          if ((error as NodeJS.ErrnoException).code !== "ESRCH") return null;
        }
      }
      if (readFileSync(file, "utf8") !== stale || Date.now() - statSync(file).mtimeMs <= 20_000) return null;
      unlinkSync(file);
      return acquire();
    } catch { /* another process took it */ }
    return null;
  }
}

// Engines from v0.1-3 on drain their open requests. A lost acknowledgement does not establish that an engine
// lacks this endpoint. Only the original health format predates retirement and needs a signal.
export async function retireEngine(port: number, running: Health, by: string | null): Promise<boolean> {
  if (!running.build && !running.version && running.routingVersion === undefined && running.dataDirId === undefined) {
    try { return process.kill(running.pid); } catch { return false; }
  }
  try {
    const headers: Record<string, string> = { "x-cam-build": by ?? "", "x-cam-expected-pid": String(running.pid) };
    if (running.dataDirId) headers["x-cam-data-dir-id"] = running.dataDirId;
    const { body } = await engineRequest(port, "retire", headers, 2000);
    const answer = body as { retiring?: boolean; pid?: number } | null;
    return answer?.retiring === true && answer.pid === running.pid;
  } catch { return false; }
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
// The build of each runtime folder, read again once for every different build a running engine reports.
const knownBuilds = new Map<string, { build: string | null; against: string | null | undefined }>();

// Only a Codex client sharing this engine's data directory and Codex home may turn on config maintenance.
// The record expires with the process. A health request by itself cannot grant access.
export function codexRegistration(root: string, home: string, port: number, pid: number, startedAt: string) {
  return { file: join(root, "state", `codex-client-${port}.json`), record: JSON.stringify({ pid, startedAt, home: dataDirId(home) }) };
}

type EngineOptions = { port?: number; waitMs?: number; extraArgs?: string[]; dir?: string; force?: boolean; client?: string; patienceMs?: number; codexHome?: () => string; automatic?: boolean };

type Recovery = { build: string; eligible: () => boolean };
type EngineResult = { state: EngineState; health: Health | null; replaced?: Health; bindFailure?: EngineBindFailure; start?: StartNote; retryAfterMs?: number };

// The guardian can fill an empty slot, never retire a listener, claim
// configuration maintenance, or renew a plugin client's activity lease.
export function recoverEngine(port: number, recovery: Recovery) {
  return ensureProcess({ port, automatic: true }, recovery);
}

// Loading the module tree across a WSL drive mount can take over 10 s.
// Only extend the startup deadline. A healthy listener still returns at once.
export function engineStartupMs(dir = here, platform = process.platform, kernel = release()) {
  return platform === "linux" && /microsoft/i.test(kernel) && /^\/mnt\/[a-z](?:\/|$)/i.test(dir) ? 20_000 : 8_000;
}

export async function ensureEngine(options: EngineOptions = {}) {
  const result = await ensureProcess(options);
  const health = result.health;
  if (options.client === "codex" && health?.codexMaintenance === false) {
    const port = options.port ?? DEFAULT_PORT;
    const root = dataDir();
    if (health.port !== port || health.dataDirId !== dataDirId(root)) return result;
    // A live Codex MCP can outlast its cache directory. Reuse its loaded resolver
    // when a new engine asks for registration after the old files are gone.
    const codexHome = options.codexHome ?? (await import("./adapters/codex/codexconfig.ts")).codexHome;
    const { file, record } = codexRegistration(root, codexHome(), port, health.pid, health.startedAt);
    try {
      mkdirSync(dirname(file), { recursive: true });
      writeFileSync(file, record);
      // Wake the engine now. The regular supervision probe retries if this notification is lost.
      const next = await engineHealth(port, 5000, "codex", root);
      if (next?.pid === health.pid) result.health = next;
    } catch { /* keep requests flowing even if the registration must wait until the next check */ }
  }
  return result;
}

async function ensureProcess(options: EngineOptions, recovery?: Recovery): Promise<EngineResult> {
  const port = options.port ?? DEFAULT_PORT;
  const dir = options.dir ?? here;
  const root = canonicalDataDir(dataDir());
  const directory = engineDirectory(root);
  const probe = (timeout: number) => scopedProbe(port, timeout, options.client, directory);
  const mismatch = () => ({ state: "failed" as const, health: null, bindFailure: { port, host: "127.0.0.1", code: "CAM_DATA_DIR_MISMATCH" } });
  const occupied = () => ({ state: "failed" as const, health: null, bindFailure: { port, host: "127.0.0.1", code: "EADDRINUSE" } });
  const check = async () => {
    const current = await probe(800);
    return current.kind === "busy" ? probe(options.patienceMs ?? 5000) : current;
  };
  const replacementBuild = (existing: Health) => {
    if (recovery) return null;
    const known = knownBuilds.get(dir);
    if (!known || (known.build !== existing.build && known.against !== existing.build)) knownBuilds.set(dir, { build: buildOf(dir), against: existing.build });
    const build = knownBuilds.get(dir)!.build;
    if (!build || build === existing.build) return null;
    return shouldReplace(existing, { build, version: versionOf(dir) }, options.force) ? build : null;
  };
  const initial = await check();
  if (recovery && initial.kind !== "free") return { state: "busy", health: null };
  if (initial.kind === "other") return occupied();
  if (initial.kind === "conflict") return mismatch();
  if (initial.kind === "busy") return { state: "busy", health: null };
  if (initial.kind === "engine" && !replacementBuild(initial.health)) return { state: "running", health: initial.health };

  const waitMs = options.waitMs ?? engineStartupMs(dir);
  let unlock = takeStartLock(root);
  if (!unlock) {
    const deadline = Date.now() + WMI_START_MS + waitMs;
    while (!unlock && Date.now() < deadline) {
      await sleep(250);
      const current = await probe(800);
      if (current.kind === "conflict") return mismatch();
      if (current.kind === "engine" && !replacementBuild(current.health)) return { state: "running", health: current.health };
      if (Date.now() < deadline) unlock = takeStartLock(root);
    }
    if (!unlock) return { state: "failed", health: null };
  }
  let replaced: Health | undefined;
  let started: Started | null = null;
  lastWmiStart = null;
  try {
    // The earlier probe can be stale by the time we take the lock. Decide and replace under the same lock.
    const current = await check();
    if (recovery && (current.kind !== "free" || !recovery.eligible() || buildOf(dir) !== recovery.build))
      return { state: "busy", health: null };
    if (current.kind === "conflict") return mismatch();
    if (current.kind === "busy") return { state: "busy", health: null };
    if (current.kind === "other") return occupied();
    // An older MCP may still be polling while an upgrade removes its runtime.
    // Never retire a working engine or launch a missing script from that copy.
    if (!existsSync(join(dir, "proxy.ts"))) {
      return current.kind === "engine" ? { state: "running", health: current.health } : { state: "failed", health: null };
    }
    if (current.kind === "engine") {
      const build = replacementBuild(current.health);
      if (!build) return { state: "running", health: current.health };
      const old = current.health;
      const acknowledged = await retireEngine(port, old, build);
      let latest = await probe(300);
      for (let i = 0; acknowledged && i < 20 && (latest.kind === "busy" || (latest.kind === "engine" && latest.health.pid === old.pid)); i++) {
        await sleep(150);
        latest = await probe(300);
      }
      if (latest.kind === "conflict") return mismatch();
      if (latest.kind === "other") return occupied();
      if (latest.kind === "engine" && latest.health.pid !== old.pid && !replacementBuild(latest.health)) return { state: "running", health: latest.health };
      if (latest.kind !== "free") return { state: "busy", health: null };
      replaced = old;
    }
    let previous = replaced?.pid;
    let resume = false;
    if (options.automatic && !options.force && current.kind === "free") {
      const build = recovery?.build ?? buildOf(dir);
      const retryAfterMs = build && reserveEngineStart(root, port, build);
      if (retryAfterMs) return { state: "failed", health: null, retryAfterMs };
      const prior = guardOwner(root, port);
      if (prior && prior.root === directory.id && gone(prior.pid)) {
        if (prior.previousWriter && !gone(prior.previousWriter)) previous = prior.previousWriter;
        resume = prior.build === build;
      }
    }
    const extraArgs = [...(options.extraArgs ?? []), ...(previous ? ["--wait-pid", String(previous)] : []),
      ...(resume ? ["--resume-codex"] : [])];
    started = await startEngine(port, extraArgs, dir, root, !!recovery);
    // v0.12: the wait for the engine counts from here, once it is started. Counted from before, a slow start through
    // WMI used up most of it, and the start was reported as failed while the engine was still coming up (Windows CI,
    // 2026-11-22); `cam install` reports that as an engine that is not ready.
    const deadline = Date.now() + waitMs;
    let viaWmi = !recovery && process.platform === "win32" && started.pid !== null && !wmiFailed && process.env.CAM_ENGINE_START !== "child";
    const note = (): StartNote => ({ via: viaWmi ? "wmi" : "child", ...(lastWmiStart ? { wmiMs: lastWmiStart.ms, ...(lastWmiStart.error ? { wmiError: lastWmiStart.error } : {}) } : {}) });
    while (Date.now() < deadline) {
      await sleep(150);
      const latest = await probe(800);
      if (latest.kind === "conflict") return mismatch();
      if (latest.kind === "engine" && latest.health.pid !== replaced?.pid && !replacementBuild(latest.health)) return { state: replaced ? "replaced" : "started", health: latest.health, replaced, start: note() };
      if (started.bindFailure() || started.failed()) {
        // An engine WMI started that died at once (a policy ending it): this process starts them as before from now on.
        if (viaWmi && !started.bindFailure()) {
          wmiFailed = true;
          viaWmi = false;
          lastWmiStart = { ms: note().wmiMs ?? 0, error: "the engine it started ended at once" };
          started.release();
          started = await startEngine(port, extraArgs, dir, root);
          continue;
        }
        break;
      }
    }
    return { state: "failed", health: null, replaced, bindFailure: started.bindFailure(), start: note() };
  } finally {
    started?.release();
    unlock();
  }
}

// `tasklist /FO CSV /NH` prints one quoted CSV row per process, or an INFO line when nothing matches.
export function countCodexProcesses(tasklistCsv: string): number {
  return tasklistCsv.split(/\r?\n/).filter((line) => /^"codex\.exe",/i.test(line.trim())).length;
}

// v0.1: `ps -A -o comm=` prints one executable per line: the bare name on Linux, the full path on macOS. Codex's
// command line and the app-server inside the desktop app are both named `codex`.
export function countCodexInPs(psOutput: string): number {
  return psOutput.split(/\r?\n/).filter((line) => posix.basename(line.trim()) === "codex").length;
}

// v0.4: Claude Code uses the engine too. Its command line and the desktop app are both `claude.exe` on Windows;
// `claude` (the command line) and `Claude` (the desktop app) on macOS and Linux.
export function countClaudeProcesses(tasklistCsv: string): number {
  return tasklistCsv.split(/\r?\n/).filter((line) => /^"claude\.exe",/i.test(line.trim())).length;
}

export function countClaudeInPs(psOutput: string): number {
  return psOutput.split(/\r?\n/).filter((line) => ["claude", "Claude"].includes(posix.basename(line.trim()))).length;
}

// The processes that may use the engine: Codex's and, since v0.4, Claude Code's.
export function listCodexProcesses(): Promise<number> {
  const windows = process.platform === "win32";
  const [file, args] = windows ? ["tasklist", ["/FO", "CSV", "/NH"]] : ["ps", ["-A", "-o", "comm="]];
  return new Promise((resolve) => {
    execFile(file, args, { windowsHide: true, maxBuffer: 16 * 1024 * 1024, timeout: 10_000 }, (error, stdout) => {
      // If the check itself fails, assume Codex is still there rather than shutting down under it.
      resolve(error ? 1 : windows ? countCodexProcesses(stdout) + countClaudeProcesses(stdout) : countCodexInPs(stdout) + countClaudeInPs(stdout));
    });
  });
}

// v0.11: a plugin service of any platform checks the engine every few seconds while its platform runs (plugin-server.ts);
// one checked within this long counts as a client still there.
export const CLIENT_SEEN_MS = 60_000;

// Exit only after `misses` checks in a row found no Codex (v0.4: and no Claude Code; v0.11: and no plugin service of
// another platform checking in, `lastClient`), so a restart does not stop the engine.
export function watchForClients(onGone: () => void, options: { intervalMs?: number; misses?: number; count?: () => Promise<number>; lastClient?: () => number; isActive?: () => boolean } = {}): () => void {
  const processes = options.count ?? listCodexProcesses;
  const lastClient = options.lastClient ?? (() => 0);
  const active = () => options.isActive?.() || Date.now() - lastClient() < CLIENT_SEEN_MS;
  const needed = options.misses ?? 2;
  let missed = 0;
  let checking = false;
  let stopped = false;
  const stop = () => { stopped = true; clearInterval(timer); };
  const timer = setInterval(async () => {
    if (stopped || checking) return;
    checking = true;
    try {
      const found = active() ? 1 : await processes().catch(() => 1);
      if (stopped) return;
      missed = found > 0 || active() ? 0 : missed + 1;
      if (missed >= needed) { stop(); onGone(); }
    } finally { checking = false; }
  }, options.intervalMs ?? 15_000);
  timer.unref();
  return stop;
}
