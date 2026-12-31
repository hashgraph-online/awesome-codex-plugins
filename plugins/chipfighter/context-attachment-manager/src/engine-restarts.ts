// The engine guardian and all MCPs share a single startup window. The caller
// already owns the engine start lock and has confirmed an empty listener.
import { mkdirSync, readFileSync, renameSync, unlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { randomUUID } from "node:crypto";

const WINDOW = 60_000;
const DELAYS = [0, 0, 1_000, 3_000, 10_000, 30_000];
const file = (root: string, port: number) => join(root, "state", `engine-starts-${port}.json`);
type Launch = { build: string; at: number };

function replace(path: string, value: unknown) {
  const temp = path + "." + randomUUID();
  writeFileSync(temp, JSON.stringify(value), { flag: "wx", mode: 0o600 });
  try { renameSync(temp, path); }
  catch (error) {
    try { unlinkSync(temp); } catch { /* no partial record */ }
    throw error;
  }
}

// Return the remaining delay in ms. Repeated probes do not consume a slot.
// Fresh builds and an explicit install must never inherit a crash loop.
export function reserveEngineStart(root: string, port: number, build: string, now = Date.now()) {
  const path = file(root, port);
  let starts: Launch[] = [];
  try {
    const previous = JSON.parse(readFileSync(path, "utf8"));
    if (Array.isArray(previous)) starts = previous.slice(-16).filter((v: Launch) =>
      typeof v?.build === "string" && Number.isSafeInteger(v.at) && v.at > now - WINDOW && v.at <= now);
  } catch { /* A missing or damaged diagnostic cannot strand the client. */ }
  // Two installed copies can alternate. They cannot reset each other's
  // history or collectively make more than a short burst on one port.
  const own = starts.filter(v => v.build === build);
  const wait = Math.max((own.at(-1)?.at ?? now) + DELAYS[Math.min(own.length, DELAYS.length - 1)],
    starts.length >= 6 ? starts.at(-1)!.at + 10_000 : now) - now;
  if (wait > 0) return wait;
  try { replace(path, [...starts, { build, at: now }].slice(-16)); }
  catch { /* The startup lock still serializes launches. */ }
  return 0;
}

// Called only by a still-bound engine as it begins a normal shutdown.
export function clearEngineStarts(root: string, port: number) {
  try { unlinkSync(file(root, port)); } catch { /* expires on its own */ }
}

// This small generation record is shared with a racing MCP start. A
// replacement must keep waiting for the same draining writer even when
// the engine which originally took over from it has died.
export type GuardOwner = {
  id: string; pid: number; port: number; build: string; home: string; root: string; previousWriter?: number;
};
const marker = (root: string, port: number) => join(root, "state", `engine-guard-${port}.json`);
const pidOf = (value: number) => Number.isSafeInteger(value) && value > 1;
export function gone(pid: number) {
  if (!pidOf(pid)) return false;
  try { process.kill(pid, 0); return false; }
  catch (error) { return (error as NodeJS.ErrnoException).code === "ESRCH"; }
}
export function guardOwner(root: string, port: number): GuardOwner | undefined {
  try {
    const v = JSON.parse(readFileSync(marker(root, port), "utf8"));
    if (v?.port === port && pidOf(v.pid) && typeof v.id === "string" &&
        typeof v.build === "string" && typeof v.root === "string" && typeof v.home === "string" &&
        (v.previousWriter === undefined || pidOf(v.previousWriter))) return v;
  } catch { /* A missing guard is handled by the ordinary MCP poll. */ }
}
export function ownsGuard(root: string, owner: GuardOwner) {
  const current = guardOwner(root, owner.port);
  // The draining predecessor can finish while this generation serves.
  // Only that field may disappear without changing ownership.
  return current?.id === owner.id && current.pid === owner.pid && current.build === owner.build &&
    current.home === owner.home && current.root === owner.root &&
    (current.previousWriter === owner.previousWriter || current.previousWriter === undefined);
}
export function claimGuard(root: string, owner: GuardOwner) {
  mkdirSync(join(root, "state"), { recursive: true });
  replace(marker(root, owner.port), owner);
}
export function releaseGuard(root: string, owner: GuardOwner) {
  if (ownsGuard(root, owner)) {
    try { unlinkSync(marker(root, owner.port)); } catch { /* also stop via IPC */ }
  }
}
