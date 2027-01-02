// The engine is the sole index writer. The CLI may disable the feature independently.
import { createHmac, randomUUID } from "node:crypto";
import { lstatSync, readdirSync, readFileSync, realpathSync, renameSync, statSync, unlinkSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { isAbsolute, join, parse } from "node:path";
import { receiptKey } from "./receipt.ts";

export const lifetime = 7 * 86_400_000;
export type Pair = "claude" | "antigravity";
export type Host = "codex" | Pair;
export type Witness = { host: Host; session: string; turn: string; proof: string };
export type Batch = {
  origin: Witness;
  changes: Witness[];
  // Revisions the user actually saw in the other host. A query does not extend the lifetime.
  seen: Record<string, { revision: number; turn: string }>;
  at: number;
  conflict?: true;
};
export type Ledger = { profiles: string; actors: Partial<Record<Host, string>>; batches: Batch[] };

const directory = (root: string) => join(root, "state", "handoff");
const indexFile = /^[a-f0-9]{64}(?:\.review)?\.json$/;
const present = (path: string) => !!lstatSync(path, { throwIfNoEntry: false });
export const seal = (key: Buffer, ...value: unknown[]) => createHmac("sha256", key).update(JSON.stringify(value)).digest("hex");

function projectId(key: Buffer, path: string) {
  if (!isAbsolute(path) || path.startsWith("\\\\")) return null;
  const dir = realpathSync.native(path);
  if (dir === parse(dir).root || dir === realpathSync.native(homedir())) return null;
  const info = statSync(dir, { bigint: true });
  if (!info.isDirectory() || !info.ino) return null;
  return seal(key, "project", dir, String(info.dev), String(info.ino), String(info.birthtimeNs));
}

export function handoffEnabled(root: string): boolean {
  try { return !present(join(directory(root), "off")); } catch { return false; }
}

// The physical project id remains the opt-out key and the legacy Claude index.
// Index signatures, observed turns and grant revisions all bind to the pair id.
function pairId(key: Buffer, project: string, pair: Pair) {
  return pair === "claude" ? project : seal(key, "handoff-pair", project, pair);
}

function validateLedger(body: Ledger, pair: Pair) {
  const allowed = (host: string) => host === "codex" || host === pair;
  const text = (v: unknown) => typeof v === "string" && v.length > 0;
  const record = (v: unknown) => v !== null && typeof v === "object" && !Array.isArray(v);
  const witness = (w: Witness) => w && allowed(w.host) && text(w.session) && text(w.turn) && text(w.proof);
  if (!body || !text(body.profiles) || !record(body.actors) || !Array.isArray(body.batches) ||
      !Object.entries(body.actors).every(([host, actor]) => allowed(host) && text(actor)))
    throw Error("invalid handoff index");
  for (const b of body.batches) {
    if (!b || !witness(b.origin) || !Array.isArray(b.changes) || !b.changes.every(witness) ||
        !Number.isFinite(b.at) || !record(b.seen)) throw Error("invalid handoff index");
    for (const [who, seen] of Object.entries(b.seen)) {
      const colon = who.indexOf(":");
      if (colon < 1 || !allowed(who.slice(0, colon)) || colon === who.length - 1 ||
          !seen || !text(seen.turn) || !Number.isInteger(seen.revision) ||
          seen.revision < 0 || seen.revision > b.changes.length) throw Error("invalid handoff index");
    }
  }
}

export function handoffStore(root: string, project: string, pair: Pair = "claude") {
  if ((pair !== "claude" && pair !== "antigravity") || !handoffEnabled(root)) return null;
  const key = receiptKey(root);
  const physical = projectId(key, project);
  if (!physical) return null;
  const id = pairId(key, physical, pair);
  const dir = directory(root);
  const file = join(dir, id + ".json");
  const enabled = () => handoffEnabled(root) && !present(join(dir, physical + ".off"));
  if (!enabled()) return null;
  return {
    id, key, pair,
    read(): Ledger | null {
      if (!enabled()) throw Error("handoff disabled");
      const info = lstatSync(file, { throwIfNoEntry: false });
      if (!info) return null;
      if (!info.isFile() || info.size > 256 * 1024) throw Error("invalid handoff index");
      const { version, body, signature } = JSON.parse(readFileSync(file, "utf8"));
      if (version !== 1 || signature !== seal(key, "index-v1", id, body))
        throw Error("invalid handoff index");
      validateLedger(body, pair);
      return body;
    },
    save(body: Ledger) {
      if (!enabled()) throw Error("handoff disabled");
      validateLedger(body, pair);
      const data = JSON.stringify({ version: 1, body, signature: seal(key, "index-v1", id, body) });
      if (Buffer.byteLength(data) > 256 * 1024) throw Error("handoff index full");
      const temp = join(dir, randomUUID() + ".tmp");
      writeFileSync(temp, data, { flag: "wx", mode: 0o600 });
      try {
        if (!enabled()) throw Error("handoff disabled");
        renameSync(temp, file);
      } finally { if (present(temp)) unlinkSync(temp); }
    },
  };
}
export type Store = NonNullable<ReturnType<typeof handoffStore>>;

export function setHandoff(root: string, enabled: boolean, project?: string) {
  const key = receiptKey(root);
  const id = project === undefined ? null : projectId(key, project);
  if (project !== undefined && !id) throw Error("invalid project");
  const dir = directory(root);
  const flag = join(dir, id ? id + ".off" : "off");
  if (!present(flag)) {
    if (enabled) return;
    writeFileSync(flag, "", { flag: "wx", mode: 0o600 });
  }
  // Re-enable from an empty index too. Never follow a path supplied by the ledger.
  const files = id && [id + ".json", id + ".review.json", pairId(key, id, "antigravity") + ".json"];
  for (const name of readdirSync(dir)) {
    if (indexFile.test(name) && (!files || files.includes(name))) unlinkSync(join(dir, name));
  }
  if (enabled) unlinkSync(flag);
}

export function pruneHandoffs(root: string, now = Date.now()) {
  const dir = directory(root);
  if (!present(dir)) return;
  receiptKey(root);
  for (const name of readdirSync(dir)) {
    if (!indexFile.test(name)) continue;
    const file = join(dir, name);
    const stat = lstatSync(file);
    if (stat.isFile() && now - stat.mtimeMs > lifetime) unlinkSync(file);
  }
}
