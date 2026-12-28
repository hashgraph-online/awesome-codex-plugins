// Only a single current, unsegmented native session may establish a host identity.
import { lstatSync, readdirSync, realpathSync } from "node:fs";
import { isAbsolute, join, relative, resolve } from "node:path";
import { LruCache } from "../memory.ts";

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
function check(ok: unknown): asserts ok {
  if (!ok) throw new Error("unverified native session");
}

// Cache directory entries under their directory identity and change time.
// Recheck each folder, including archives, so a second file disables the first.
type Listing = { key: string; folders: string[]; byId: Map<string, string[]>; weight: number };
const listings = new LruCache<Listing>(2048, listing => listing.weight);
function listing(dir: string) {
  const stat = lstatSync(dir, { bigint: true });
  check(stat.isDirectory());
  const key = [stat.dev, stat.ino, stat.mtimeNs, stat.ctimeNs].join(":");
  const cached = listings.get(dir);
  // Rapid Windows writes can share timestamps. Do not reuse a listing while
  // it is still within a filesystem timestamp tick of a possible change.
  if (cached?.key === key && Date.now() - Number(stat.mtimeMs) > 2_000) return cached;
  const result: Listing = { key, folders: [], byId: new Map(), weight: 512 };
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const name = entry.name;
    check(!entry.isSymbolicLink());
    if (entry.isDirectory()) result.folders.push(name);
    else if (/^rollout-.*\.jsonl(?:\.zst)?$/i.test(name)) {
      const ids = name.toLowerCase().match(/[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}/g);
      for (const id of ids ?? []) {
        const names = result.byId.get(id) ?? [];
        names.push(name);
        result.byId.set(id, names);
      }
    } else continue;
    result.weight += name.length * 2 + 512;
  }
  listings.set(dir, result);
  return result;
}

export function locateNativeSession(host: "codex" | "claude", session: string, home: string) {
  check(UUID.test(session) && isAbsolute(home) && relative(resolve(home), realpathSync.native(home)) === "");
  let file = "";
  let visited = 0;
  function scan(dir: string, depth: number, archived = false) {
    check(++visited <= 8192);
    const { folders, byId } = listing(dir);
    if (host === "codex") for (const name of byId.get(session) ?? []) {
      check(!archived && !file && name.endsWith("-" + session + ".jsonl") &&
        /^rollout-[\dT:-]+-[a-f\d-]{36}\.jsonl$/.test(name));
      file = join(dir, name);
    }
    if (!depth) return;
    for (const name of folders) {
      const path = join(dir, name);
      if (host === "claude") {
        const candidate = join(path, session + ".jsonl");
        if (lstatSync(candidate, { throwIfNoEntry: false })) {
          check(!file);
          file = candidate;
        }
      } else scan(path, depth - 1, archived);
    }
  }
  if (host === "codex") {
    const archive = join(home, "archived_sessions");
    if (lstatSync(archive, { throwIfNoEntry: false })) scan(archive, 3, true);
    scan(join(home, "sessions"), 3);
  } else {
    check(host === "claude");
    scan(join(home, "projects"), 1);
  }
  check(file && relative(file, realpathSync.native(file)) === "");
  return file;
}
