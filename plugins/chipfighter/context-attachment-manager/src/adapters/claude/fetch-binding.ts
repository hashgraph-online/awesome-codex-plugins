// Claude's MCP process can survive /clear, /resume and a fork. The host supplies the same
// tool_use_id to PreToolUse and MCP. Match them without editing reviewed tool input (#35).
import { createHash } from "node:crypto";
import http from "node:http";

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const validSession = (v: unknown): v is string => typeof v === "string" && uuid.test(v);
const validCall = (v: unknown): v is string => typeof v === "string" && /^[A-Za-z0-9_.:-]{1,256}$/.test(v);
type Entry = { expires: number; session: string | null; selection: string };
type Answer = { status: number; body: { session?: string } };
const rejected: Answer = { status: 400, body: {} };
const ok: Answer = { status: 200, body: {} };

// Per engine, never persisted. Leave a tombstone until expiry on any consumption, collision
// or session change so that a delayed request cannot claim a second binding for the same call.
export class ClaudeFetchBindings {
  private entries = new Map<string, Entry>();
  private now: () => number;
  constructor(now = Date.now) { this.now = now; }

  handle(input: unknown): Answer {
    if (!input || typeof input !== "object" || Array.isArray(input)) return rejected;
    const { op, owner, session, call, ids, pages } = input as Record<string, unknown>;
    if (!validSession(owner)) return rejected;
    const now = this.now();
    for (const [key, entry] of this.entries) {
      if (entry.expires > now) break;
      this.entries.delete(key);
    }
    if (op === "end" && validSession(session)) {
      for (const [key, entry] of this.entries) {
        if (key.startsWith(owner + "/") && entry.session === session) entry.session = null;
      }
      return ok;
    }
    if (!validCall(call) || (op !== "bind" && op !== "take")) return rejected;
    const key = owner + "/" + call;
    const entry = this.entries.get(key);
    const bound = entry?.session;
    if (entry) entry.session = null;
    if (!Array.isArray(ids) || !ids.length || !ids.every(id => typeof id === "string") ||
        (pages !== undefined && typeof pages !== "string")) return rejected;
    const selection = createHash("sha256").update(JSON.stringify([ids, pages])).digest("hex");
    if (op === "take") {
      return bound && selection === entry?.selection ? { status: 200, body: { session: bound } } : rejected;
    }
    if (entry || !validSession(session) || this.entries.size >= 4096) return rejected;
    this.entries.set(key, { expires: now + 120_000, session, selection });
    return ok;
  }
}

// Never use the configured provider proxy. We send only the call and image identifiers
// and page selection. A missing engine, session switch or mismatched input cannot fall
// back to reading the initial session.
export async function takeClaudeFetch(port: number, owner: unknown, call: unknown, args: Record<string, unknown>): Promise<string | null> {
  if (!validSession(owner) || !validCall(call) || !Array.isArray(args.ids) ||
      !Object.keys(args).every(key => key === "ids" || key === "pages")) return null;
  const body = JSON.stringify({ op: "take", owner, call, ids: args.ids, pages: args.pages });
  if (Buffer.byteLength(body) > 64 * 1024) return null;
  try {
    const response = await new Promise<http.IncomingMessage>((resolve, reject) => {
      const req = http.request({
        host: "127.0.0.1", port, path: "/__cam/claude/fetch", method: "POST", agent: false,
        headers: { "content-type": "application/json", "x-cam-panel": "1" }, signal: AbortSignal.timeout(2500),
      }, resolve);
      req.once("error", reject);
      req.end(body);
    });
    if (response.statusCode !== 200) { response.destroy(); return null; }
    let raw = "";
    for await (const part of response) {
      raw += part;
      if (raw.length > 128) return null;
    }
    const session = JSON.parse(raw)?.session;
    return validSession(session) ? session : null;
  } catch { return null; }
}
