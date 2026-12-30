// Native desktop launcher (.app on macOS, .lnk + hidden .vbs on Windows) and single-instance launch helper for Antigravity.
import { execFileSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { chmodSync, copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, join, resolve, win32 } from "node:path";
import type { Lang } from "../../core/lang.ts";
import { say, type MessageKey } from "../../core/messages.ts";
import { platformDirOf } from "../../core/request-index.ts";
import { macExecutable, macIconPath, windowsExecutable } from "./platform.ts";

export const LAUNCHER_BUNDLE_ID = "io.github.chipfighter.cam.antigravity-launcher";
export const LAUNCHER_APP_NAME = "Antigravity (CAM)";

export type AntigravityLauncherRecord = {
  path: string;
  helperPath?: string;
  shortcutHash?: string;
  port: number;
  routeUrl: string;
  dataDir: string;
  node: string;
  camScript: string;
  appPath: string;
  geminiHome?: string;
};

export type AntigravityRunState = "none" | "cam" | "direct";

const shQuote = (value: string) => `'${value.replaceAll("'", "'\\''")}'`;
const vbsEscape = (value: string) => value.replaceAll('"', '""');
const psQuote = (value: string) => `'${value.replaceAll("'", "''")}'`;
const trimTrailingSlash = (value: string) => value.replace(/\/+$/, "");

export function launcherRecordFile(dataDir: string): string {
  return join(platformDirOf(dataDir, "antigravity"), "launcher.json");
}

function runningRecordFile(dataDir: string): string {
  return join(platformDirOf(dataDir, "antigravity"), "running.json");
}

type RunningRecord = { pid: number; routeUrl: string };

function readRunningRecord(dataDir: string): RunningRecord | null {
  try {
    const parsed = JSON.parse(readFileSync(runningRecordFile(dataDir), "utf8"));
    if (parsed && typeof parsed.pid === "number" && Number.isSafeInteger(parsed.pid) && parsed.pid > 0 && typeof parsed.routeUrl === "string") {
      return parsed as RunningRecord;
    }
  } catch { /* missing or invalid */ }
  return null;
}

function isPidAlive(pid: number): boolean {
  try { process.kill(pid, 0); return true; } catch { return false; }
}

export function readAntigravityLauncher(dataDir: string): AntigravityLauncherRecord | null {
  try {
    const parsed = JSON.parse(readFileSync(launcherRecordFile(dataDir), "utf8"));
    if (
      parsed && typeof parsed === "object"
      && typeof parsed.path === "string"
      && typeof parsed.port === "number"
      && typeof parsed.routeUrl === "string"
      && typeof parsed.dataDir === "string"
      && typeof parsed.node === "string"
      && typeof parsed.camScript === "string"
      && typeof parsed.appPath === "string"
    ) {
      return parsed as AntigravityLauncherRecord;
    }
  } catch { /* missing or invalid */ }
  return null;
}

export function writeAntigravityLauncher(dataDir: string, record: AntigravityLauncherRecord): void {
  const file = launcherRecordFile(dataDir);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, `${JSON.stringify(record, null, 2)}\n`);
}

export function defaultLauncherDir(platform: NodeJS.Platform = process.platform, env: NodeJS.ProcessEnv = process.env): string | null {
  const custom = env.CAM_LAUNCHER_DIR?.trim();
  if (custom) return custom;
  if (platform === "darwin") return "/Applications";
  return null;
}

export function launcherPathIn(dir: string, platform: NodeJS.Platform = process.platform): string | null {
  if (platform === "darwin") return join(dir, `${LAUNCHER_APP_NAME}.app`);
  if (platform === "win32") return join(dir, `${LAUNCHER_APP_NAME}.lnk`);
  return null;
}

export function macInfoPlist(): string {
  return `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>en</string>
  <key>CFBundleDisplayName</key>
  <string>${LAUNCHER_APP_NAME}</string>
  <key>CFBundleExecutable</key>
  <string>antigravity-cam</string>
  <key>CFBundleIconFile</key>
  <string>icon.icns</string>
  <key>CFBundleIdentifier</key>
  <string>${LAUNCHER_BUNDLE_ID}</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>${LAUNCHER_APP_NAME}</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>1.0</string>
  <key>LSMinimumSystemVersion</key>
  <string>12.0</string>
  <key>LSUIElement</key>
  <true/>
</dict>
</plist>
`;
}

export function macLauncherScript(record: AntigravityLauncherRecord): string {
  const logFile = join(record.dataDir, "antigravity-launcher.log");
  const envVars = [
    `CAM_DATA_DIR=${shQuote(record.dataDir)}`,
    ...(record.geminiHome ? [`GEMINI_HOME=${shQuote(record.geminiHome)}`] : []),
  ].join(" ");
  return `#!/bin/sh
LOG=${shQuote(logFile)}
mkdir -p ${shQuote(record.dataDir)}
${envVars} ${shQuote(record.node)} ${shQuote(record.camScript)} launch antigravity --port ${record.port} --gui >>"$LOG" 2>&1
STATUS=$?
if [ "$STATUS" -ne 0 ] && [ "$STATUS" -ne 2 ]; then
  /usr/bin/osascript -e 'on run argv' -e 'display alert "Antigravity (CAM)" message (item 1 of argv) as critical' -e 'end run' -- "Failed to launch Antigravity (CAM) (exit $STATUS). Log: $LOG" >/dev/null 2>&1 || true
  exit "$STATUS"
fi
exit "$STATUS"
`;
}

export function windowsVbsContent(record: AntigravityLauncherRecord): string {
  const lines = [
    'Set shell = CreateObject("WScript.Shell")',
    'Set env = shell.Environment("Process")',
    `env("CAM_DATA_DIR") = "${vbsEscape(record.dataDir)}"`,
  ];
  if (record.geminiHome) lines.push(`env("GEMINI_HOME") = "${vbsEscape(record.geminiHome)}"`);
  const cmd = `""${vbsEscape(record.node)}"" ""${vbsEscape(record.camScript)}"" launch antigravity --port ${record.port} --gui`;
  lines.push(`shell.Run "${cmd}", 0, False`, "");
  return lines.join("\r\n");
}

export function windowsShortcutPsScript(lnkPath: string, vbsPath: string, iconPath: string, workDir: string): string {
  return [
    "$shell = New-Object -ComObject WScript.Shell",
    `$sc = $shell.CreateShortcut(${psQuote(lnkPath)})`,
    "$sc.TargetPath = 'wscript.exe'",
    `$sc.Arguments = ${psQuote(`"${vbsPath}"`)}`,
    `$sc.WorkingDirectory = ${psQuote(workDir)}`,
    "$sc.Description = 'Launch Antigravity with Context Attachment Manager'",
    `$sc.IconLocation = ${psQuote(`${iconPath},0`)}`,
    "$sc.Save()",
  ].join("; ");
}

function wrapPermissionError(error: unknown, targetPath: string, home: string): never {
  const code = (error as NodeJS.ErrnoException | null)?.code;
  if (code === "EACCES" || code === "EPERM" || code === "EROFS") {
    throw Object.assign(new Error(`Permission denied writing launcher at ${targetPath}`), {
      key: "cli.antigravity.launcherPermission" as MessageKey,
      vars: { path: targetPath, fallback: join(home, "Applications") },
    });
  }
  throw error;
}

export function installMacAppBundle(record: AntigravityLauncherRecord, iconSource?: string | null, home = homedir()): void {
  const contents = join(record.path, "Contents");
  const macOs = join(contents, "MacOS");
  const resources = join(contents, "Resources");
  const executable = join(macOs, "antigravity-cam");
  try {
    mkdirSync(macOs, { recursive: true });
    mkdirSync(resources, { recursive: true });
    writeFileSync(join(contents, "Info.plist"), macInfoPlist(), "utf8");
    writeFileSync(executable, macLauncherScript(record), "utf8");
    chmodSync(executable, 0o755);
    const icon = iconSource === undefined ? macIconPath(home) : iconSource;
    if (icon && existsSync(icon)) copyFileSync(icon, join(resources, "icon.icns"));
    const now = new Date();
    try { utimesSync(record.path, now, now); } catch { /* ignore */ }
  } catch (error) {
    wrapPermissionError(error, record.path, home);
  }
}

export function installWindowsShortcut(record: AntigravityLauncherRecord, runPowerShell = true, home = homedir()): string {
  const helperPath = join(platformDirOf(record.dataDir, "antigravity"), "launch.vbs");
  try {
    mkdirSync(dirname(helperPath), { recursive: true });
    mkdirSync(dirname(record.path), { recursive: true });
    writeFileSync(helperPath, "\uFEFF" + windowsVbsContent(record), "utf16le");
    if (runPowerShell) {
      const workDir = win32.dirname(record.appPath);
      const script = windowsShortcutPsScript(record.path, helperPath, record.appPath, workDir);
      execFileSync("powershell.exe", ["-NoProfile", "-NonInteractive", "-EncodedCommand", encodePs(script)], {
        windowsHide: true,
        encoding: "utf8",
      });
    }
  } catch (error) {
    wrapPermissionError(error, record.path, home);
  }
  return helperPath;
}

export type InstallLauncherOptions = {
  dataDir: string;
  port: number;
  routeUrl: string;
  node: string;
  camScript: string;
  geminiHome?: string;
  launcherDir?: string | null;
  platform?: NodeJS.Platform;
  home?: string;
  env?: NodeJS.ProcessEnv;
  iconSource?: string | null;
};

export function installAntigravityLauncher(options: InstallLauncherOptions): AntigravityLauncherRecord {
  const platform = options.platform ?? process.platform;
  const home = options.home ?? homedir();
  const env = options.env ?? process.env;
  const previous = readAntigravityLauncher(options.dataDir);
  const dir = options.launcherDir === undefined
    ? (previous?.path ? dirname(previous.path) : defaultLauncherDir(platform, env)) : options.launcherDir;
  const launcherPath = dir ? launcherPathIn(resolve(dir), platform) : null;
  const appPath = platform === "win32" ? windowsExecutable(env, home) : platform === "darwin" ? macExecutable(home) : "antigravity";
  const record: AntigravityLauncherRecord = {
    path: launcherPath ?? "",
    port: options.port,
    routeUrl: options.routeUrl,
    dataDir: options.dataDir,
    node: options.node,
    camScript: options.camScript,
    appPath,
    ...(options.geminiHome ? { geminiHome: options.geminiHome } : {}),
  };
  if (launcherPath && existsSync(launcherPath) && !(platform === "darwin" ? isOwnedMacBundle(launcherPath)
    : previous?.path === launcherPath && ownsShortcut(previous))) {
    throw Object.assign(new Error("Launcher already exists"), { key: "cli.antigravity.launcherConflict", vars: { path: launcherPath } });
  }
  if (launcherPath && platform === "darwin") {
    installMacAppBundle(record, options.iconSource, home);
  } else if (launcherPath && platform === "win32") {
    record.helperPath = installWindowsShortcut(record, process.platform === "win32", home);
    if (existsSync(launcherPath)) record.shortcutHash = shortcutHash(launcherPath);
  }
  if (previous?.path && previous.path !== record.path) removeLauncherFiles(previous, options.dataDir, record.helperPath);
  writeAntigravityLauncher(options.dataDir, record);
  return record;
}

function isOwnedMacBundle(appPath: string): boolean {
  try {
    const plist = readFileSync(join(appPath, "Contents", "Info.plist"), "utf8");
    return plist.includes(LAUNCHER_BUNDLE_ID);
  } catch {
    return false;
  }
}

const shortcutHash = (path: string) => createHash("sha256").update(readFileSync(path)).digest("hex");
const ownsShortcut = (record: AntigravityLauncherRecord) => basename(record.path) === LAUNCHER_APP_NAME + ".lnk"
  && existsSync(record.path) && record.shortcutHash === shortcutHash(record.path);

function removeLauncherFiles(record: AntigravityLauncherRecord, dataDir: string, keepHelper?: string): string[] {
  const removed: string[] = [];
  if (basename(record.path) === LAUNCHER_APP_NAME + ".app" && isOwnedMacBundle(record.path)) {
    rmSync(record.path, { recursive: true, force: true });
    removed.push(record.path);
  } else if (ownsShortcut(record)) {
    rmSync(record.path, { force: true });
    removed.push(record.path);
  }
  if (record.helperPath && record.helperPath !== keepHelper && record.helperPath === join(platformDirOf(dataDir, "antigravity"), "launch.vbs")) {
    rmSync(record.helperPath, { force: true });
  }
  return removed;
}

export function removeAntigravityLauncher(dataDir: string): { removed: string[] } {
  const record = readAntigravityLauncher(dataDir);
  const removed = record ? removeLauncherFiles(record, dataDir) : [];
  const metaFile = launcherRecordFile(dataDir);
  if (existsSync(metaFile)) rmSync(metaFile, { force: true });
  const runFile = runningRecordFile(dataDir);
  if (existsSync(runFile)) rmSync(runFile, { force: true });
  return { removed };
}

function isAntigravityLine(line: string, platform: NodeJS.Platform): { isLangServer: boolean; isMainApp: boolean } {
  const isLangServer = /(?:^|[/\\" ])language_server(?:_[\w-]+)?(?:\.exe)?(?=["\s]|$)/i.test(line);
  const isMainApp = (platform === "darwin" && /\/Antigravity\.app\/Contents\/MacOS\//.test(line))
    || (platform === "win32" && /(?:^|[\\/])Antigravity\.exe(?:\s|"|$)/i.test(line))
    || /--override_ide_name(?:=|\s+)antigravity(?:\s|$)/i.test(line);
  return { isLangServer, isMainApp };
}

export function classifyAntigravityProcesses(processOutput: string, expectedRouteUrl: string, platform: NodeJS.Platform = process.platform): AntigravityRunState {
  const expected = trimTrailingSlash(expectedRouteUrl.trim());
  let sawDirect = false;
  for (const rawLine of processOutput.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    const { isLangServer, isMainApp } = isAntigravityLine(line, platform);
    if (!isLangServer && !isMainApp) continue;

    const envMatch = /(?:^|\s)CLOUD_CODE_URL=(?:"([^"]+)"|'([^']+)'|(\S+))/.exec(line);
    if (envMatch) {
      const actual = trimTrailingSlash(envMatch[1] ?? envMatch[2] ?? envMatch[3] ?? "");
      if (actual === expected) return "cam";
      sawDirect = true;
      continue;
    }

    const endpointMatch = /--cloud_code_endpoint(?:=|\s+)(?:"([^"]+)"|'([^']+)'|(\S+))/i.exec(line);
    if (isLangServer && endpointMatch) {
      const actual = trimTrailingSlash(endpointMatch[1] ?? endpointMatch[2] ?? endpointMatch[3] ?? "");
      if (actual === expected) return "cam";
      sawDirect = true;
      continue;
    }
    sawDirect = true;
  }
  return sawDirect ? "direct" : "none";
}

function listProcessesOutput(): string {
  if (process.platform === "win32") {
    return execFileSync("powershell.exe", [
      "-NoProfile", "-NonInteractive", "-Command",
      "Get-CimInstance Win32_Process -Filter \"Name = 'Antigravity.exe' OR Name LIKE 'language_server%'\" | ForEach-Object { $_.CommandLine }",
    ], { encoding: "utf8", windowsHide: true, timeout: 5000 });
  }
  const plain = execFileSync("ps", ["-axo", "pid=,command="], { encoding: "utf8", timeout: 5000 });
  const pids: string[] = [];
  const enriched: string[] = [];
  for (const rawLine of plain.split(/\r?\n/)) {
    const match = /^\s*(\d+)\s+(.+)$/.exec(rawLine);
    if (!match) continue;
    const [, pid, cmd] = match;
    const { isLangServer, isMainApp } = isAntigravityLine(cmd, process.platform);
    if (!isLangServer && !isMainApp) continue;
    pids.push(pid);
    if (process.platform === "linux") {
      let extra = "";
      try {
        const envVars = readFileSync(`/proc/${pid}/environ`, "utf8").split("\0");
        const found = envVars.find((entry) => entry.startsWith("CLOUD_CODE_URL="));
        if (found) extra = ` ${found}`;
      } catch { /* unreadable */ }
      enriched.push(`${pid} ${cmd}${extra}`);
    }
  }
  if (process.platform === "darwin" && pids.length > 0) {
    try {
      return execFileSync("ps", ["eww", "-o", "pid=,command=", "-p", pids.join(",")], {
        encoding: "utf8",
        timeout: 5000,
        maxBuffer: 4 * 1024 * 1024,
      });
    } catch { /* fall back to plain ps output */ }
  }
  return process.platform === "linux" && enriched.length > 0 ? enriched.join("\n") : plain;
}

export function detectAntigravityState(expectedRouteUrl: string, dataDir?: string): AntigravityRunState {
  try {
    const state = classifyAntigravityProcesses(listProcessesOutput(), expectedRouteUrl, process.platform);
    if (state === "direct" && dataDir) {
      const tracked = readRunningRecord(dataDir);
      if (tracked && trimTrailingSlash(tracked.routeUrl) === trimTrailingSlash(expectedRouteUrl) && isPidAlive(tracked.pid)) {
        return "cam";
      }
    }
    return state;
  } catch {
    return "none";
  }
}

export function focusAntigravity(): void {
  try {
    if (process.platform === "darwin") {
      execFileSync("osascript", ["-e", 'tell application "Antigravity" to activate'], { stdio: "ignore", timeout: 5000 });
    } else if (process.platform === "win32") {
      execFileSync("powershell.exe", [
        "-NoProfile", "-NonInteractive", "-Command",
        "$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('Antigravity')",
      ], { windowsHide: true, stdio: "ignore", timeout: 5000 });
    }
  } catch { /* best effort */ }
}

const encodePs = (script: string) => Buffer.from(script, "utf16le").toString("base64");

export function parseAppleScriptDialogResult(stdout: string, confirmButton: string): boolean {
  return stdout.trim() === `button returned:${confirmButton}`;
}

export function confirmAntigravityRelaunch(lang: Lang, gui: boolean): boolean {
  const title = say(lang, "cli.antigravity.relaunchTitle");
  const body = say(lang, "cli.antigravity.relaunchBody");
  const confirm = say(lang, "cli.antigravity.relaunchConfirm");
  const cancel = say(lang, "cli.antigravity.relaunchCancel");
  if (!gui && !process.stdin.isTTY && process.platform !== "darwin" && process.platform !== "win32") return false;
  if (process.platform === "darwin") {
    try {
      const out = execFileSync("osascript", [
        "-e", "on run argv",
        "-e", "display dialog (item 2 of argv) with title (item 1 of argv) buttons {item 4 of argv, item 3 of argv} default button (item 3 of argv) cancel button (item 4 of argv) with icon caution",
        "-e", "end run",
        "--", title, body, confirm, cancel,
      ], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
      return parseAppleScriptDialogResult(out, confirm);
    } catch {
      return false;
    }
  }
  if (process.platform === "win32") {
    try {
      const ps = [
        "Add-Type -AssemblyName System.Windows.Forms",
        `$r = [System.Windows.Forms.MessageBox]::Show(${psQuote(body)}, ${psQuote(title)}, 'YesNo', 'Warning')`,
        "if ($r -eq 'Yes') { exit 0 } else { exit 1 }",
      ].join("; ");
      execFileSync("powershell.exe", ["-NoProfile", "-NonInteractive", "-EncodedCommand", encodePs(ps)], {
        windowsHide: true,
        stdio: "ignore",
      });
      return true;
    } catch {
      return false;
    }
  }
  return false;
}

export function showLauncherError(lang: Lang, detail: string, gui: boolean): void {
  const msg = say(lang, "cli.antigravity.launchFailed", { detail });
  console.error(msg);
  if (!gui) return;
  try {
    if (process.platform === "darwin") {
      execFileSync("osascript", [
        "-e", "on run argv",
        "-e", 'display alert "Antigravity (CAM)" message (item 1 of argv) as critical',
        "-e", "end run",
        "--", msg,
      ], { stdio: "ignore", timeout: 10_000 });
    } else if (process.platform === "win32") {
      const ps = [
        "Add-Type -AssemblyName System.Windows.Forms",
        `[System.Windows.Forms.MessageBox]::Show(${psQuote(msg)}, 'Antigravity (CAM)', 'OK', 'Error') | Out-Null`,
      ].join("; ");
      execFileSync("powershell.exe", ["-NoProfile", "-NonInteractive", "-EncodedCommand", encodePs(ps)], {
        windowsHide: true,
        stdio: "ignore",
        timeout: 10_000,
      });
    }
  } catch { /* ignore dialog failure */ }
}

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

export async function quitAntigravityGracefully(expectedRouteUrl: string, timeoutMs = 10_000, dataDir?: string): Promise<boolean> {
  try {
    if (process.platform === "darwin") {
      execFileSync("osascript", ["-e", 'tell application "Antigravity" to quit'], { stdio: "ignore", timeout: 5000 });
    } else if (process.platform === "win32") {
      execFileSync("powershell.exe", [
        "-NoProfile", "-NonInteractive", "-Command",
        "Get-Process Antigravity -ErrorAction SilentlyContinue | ForEach-Object { $_.CloseMainWindow() | Out-Null }",
      ], { windowsHide: true, stdio: "ignore", timeout: 5000 });
    }
  } catch { /* continue polling */ }
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (detectAntigravityState(expectedRouteUrl, dataDir) === "none") return true;
    await delay(250);
  }
  return detectAntigravityState(expectedRouteUrl, dataDir) === "none";
}

export async function spawnAntigravityWithCam(record: AntigravityLauncherRecord): Promise<void> {
  const child = spawn(record.appPath, [], {
    detached: true,
    stdio: "ignore",
    windowsHide: false,
    env: {
      ...process.env,
      CLOUD_CODE_URL: record.routeUrl,
      ...(record.geminiHome ? { GEMINI_HOME: record.geminiHome } : {}),
    },
  });
  await new Promise<void>((ok, fail) => { child.once("spawn", ok); child.once("error", fail); });
  if (typeof child.pid === "number" && child.pid > 0 && record.dataDir) {
    try {
      const file = runningRecordFile(record.dataDir);
      mkdirSync(dirname(file), { recursive: true });
      writeFileSync(file, `${JSON.stringify({ pid: child.pid, routeUrl: record.routeUrl })}\n`);
    } catch { /* best effort */ }
  }
  child.unref();
}
