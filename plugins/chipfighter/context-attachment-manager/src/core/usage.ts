// Daily totals shared by the local engine and MCP processes. No transcript, identifiers or
// request logs are needed. A stats failure must never prevent a request or image fetch.
import { closeSync, lstatSync, mkdirSync, openSync, readFileSync, readdirSync, renameSync, unlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { dataDir } from "./paths.ts";

const empty = () => ({ requests: 0, images: 0, omitted: 0, bytesReduced: 0, fetched: 0, afterCompaction: 0, handoffImages: 0 });
export type UsageCounts = ReturnType<typeof empty>;
export type Usage = { daily: (UsageCounts & { date: string })[]; totals: UsageCounts; partial: boolean };
const keys = Object.keys(empty()) as (keyof UsageCounts)[];
const fileName = /^(\d{4}-\d\d-\d\d)(?:(?:\.(?:[1-9]|1[0-5]))?\.json(\.tmp)?|\.partial)$/;
const day = (now: Date, offset = 0) => {
  const date = new Date(now.getFullYear(), now.getMonth(), now.getDate() + offset, 12);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
};
function sum(a: UsageCounts, b: Partial<UsageCounts>, complete = false): UsageCounts {
  const result = empty();
  for (const key of keys) {
    const n = b[key] === undefined && !complete ? 0 : b[key]!;
    if (!Number.isSafeInteger(n) || (key !== "bytesReduced" && n < 0) || !Number.isSafeInteger(a[key] + n)) throw Error("invalid count");
    result[key] = a[key] + n;
  }
  if (result.afterCompaction > result.fetched) throw Error("invalid subset");
  return result;
}
function load(file: string): UsageCounts {
  const info = lstatSync(file, { throwIfNoEntry: false });
  if (!info) return empty();
  if (!info.isFile() || info.nlink !== 1 || info.size > 1024) throw Error("invalid file");
  return sum(empty(), JSON.parse(readFileSync(file, "utf8")), true);
}
function folder(root: string, create: boolean) {
  const parent = join(root, "state");
  const base = lstatSync(root, { throwIfNoEntry: false });
  if (base && !base.isDirectory() && !base.isSymbolicLink()) throw Error("invalid root");
  const state = lstatSync(parent, { throwIfNoEntry: false });
  if (state && !state.isDirectory()) throw Error("invalid state");
  const dir = join(parent, "usage");
  if (create) mkdirSync(dir, { recursive: true, mode: 0o700 });
  const stat = lstatSync(dir, { throwIfNoEntry: false });
  if (stat && !stat.isDirectory()) throw Error("invalid folder");
  return stat ? dir : null;
}
let lastSweep = "";
function prune(dir: string, date: string, now: Date) {
  if (lastSweep === dir + date) return;
  const earliest = day(now, -29);
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const match = fileName.exec(entry.name);
    if (match && match[1] < earliest && entry.isFile()) {
      try { unlinkSync(join(dir, entry.name)); } catch { /* another writer may also prune */ }
    }
  }
  lastSweep = dir + date;
}

export function recordUsage(delta: Partial<UsageCounts>, root = dataDir(), now = new Date()): void {
  try {
    const counts = sum(empty(), delta);
    if (!keys.some(key => counts[key])) return;
    const dir = folder(root, true)!;
    const date = day(now);
    // The exclusive staging file owns this slot until the atomic rename. Concurrent
    // writers (or a crash leaving a temp file) use a different slot without waiting.
    for (let i = 0; i < 16; i++) {
      const file = join(dir, date + (i ? "." + i : "") + ".json");
      const tmp = file + ".tmp";
      let fd: number;
      try { fd = openSync(tmp, "wx", 0o600); }
      catch (e) { if ((e as NodeJS.ErrnoException).code === "EEXIST") continue; return; }
      try {
        try { writeFileSync(fd, JSON.stringify(sum(load(file), counts))); }
        finally { closeSync(fd); }
        renameSync(tmp, file);
      } catch {
        try { unlinkSync(tmp); } catch { /* locked or no longer writable */ }
        continue;
      }
      prune(dir, date, now);
      return;
    }
    // If every slot was busy or unreadable, make that day visibly incomplete.
    writeFileSync(join(dir, date + ".partial"), "", { flag: "wx", mode: 0o600 });
  } catch { /* local counters are best effort */ }
}

export function readUsage(root = dataDir(), now = new Date(), days = 30): Usage {
  if (!Number.isInteger(days) || days < 1 || days > 30) throw RangeError("days");
  const daily = Array.from({ length: days }, (_, i) => ({ date: day(now, i + 1 - days), ...empty() }));
  let totals = empty();
  let partial = false;
  try {
    const dir = folder(root, false);
    for (const name of dir ? readdirSync(dir) : []) {
      const match = fileName.exec(name);
      if (!dir || !match || match[2]) continue;
      const row = daily.find(item => item.date === match[1]);
      if (!row) continue;
      if (name.endsWith(".partial")) { partial = true; continue; }
      try {
        const counts = load(join(dir, name));
        const updated = sum(row, counts);
        totals = sum(totals, counts);
        Object.assign(row, updated);
      } catch { partial = true; }
    }
  } catch { partial = true; }
  return { daily, totals, partial };
}
