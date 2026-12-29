// Recovery is local to one interactive ChatGPT thread in this engine. No changes to the
// user's endpoint, plugin settings or transcript. Keep neither request data nor errors.
import { constants } from "node:http2";
import { LruCache } from "../../core/memory.ts";
import { upstreamKey, type Target } from "../../core/engine/upstream.ts";

type Incident = { until: number };
type Failures = { since: number; count: number; incident?: Incident };
const WINDOW = 5 * 60_000;
const ISOLATION_MS = 2 * 60_000;

type Link =
  | { mode: "normal"; minimum?: number; until?: number }
  | { mode: "fresh" | "probe"; until: number }
  | { mode: "http1"; until: number; wait: number; probeAt?: number };
type Result = "failure" | "cancel" | "unknown-cancel" | "complete" | "cut";
const COOLDOWN = 30_000;
const MAX_COOLDOWN = 120_000;
const MAX_ISOLATION = 5 * 60_000;

export class CodexRecovery {
  private threads = new LruCache<Failures>(128);
  private links = new LruCache<Link>(128);

  // Decide at dispatch, after request preparation. Only a new client request
  // can test a connection. A protocol reset never disables attachment selection.
  connection(thread: string, target: Target, now = Date.now()) {
    const key = thread + "|" + upstreamKey(target);
    let link = this.links.get(key);
    if (!link || (link.until !== undefined && now >= link.until)) {
      link = { mode: "normal" };
      this.links.set(key, link);
    }
    // Claim the probe synchronously. Other requests can continue over HTTP/1
    // but neither their results nor results from older generations can win.
    const current = link;
    const probe = current.mode === "fresh" ||
      (current.mode === "http1" && current.probeAt !== undefined && now >= current.probeAt);
    const owner: Link = probe ? { mode: "probe", until: current.until } : current;
    if (probe) this.links.set(key, owner);
    const options: Pick<Target, "http1Only" | "h2Connection"> = current.mode === "normal" ? { h2Connection: current.minimum }
      : probe ? { h2Connection: "fresh" } : { http1Only: true };
    let settled = false, receivedHeaders = false;
    const headers = (at = Date.now()) => {
      receivedHeaders = true;
      if (!settled && current.mode !== "probe" && this.links.get(key) === owner) this.record(thread, false, at);
    };
    const finish = (result: Result, details: Record<string, unknown>, at = Date.now()) => {
      if (settled || current.mode === "probe" || this.links.get(key) !== owner) return;
      settled = true;
      if (probe) this.links.set(key, current);
      const reset = result === "failure" && details.proto === "h2" &&
        details.rstCode === constants.NGHTTP2_PROTOCOL_ERROR && details.resetSource !== "local";
      if (current.mode === "http1" && !probe) {
        // Start cooling down only after a full transfer. Successes never
        // extend the deadline. An unusable fallback merits an earlier probe.
        if (result === "complete") current.probeAt ??= at + current.wait;
        if (result === "failure" || result === "cut") current.probeAt = Math.min(current.probeAt ?? Infinity, at + 5000);
      } else if (result === "complete" && current.mode !== "normal" &&
          details.proto === "h2" && typeof details.connectionId === "number") {
        this.links.set(key, { mode: "normal", minimum: details.connectionId, until: at + MAX_ISOLATION });
      } else if (result === "complete" && current.mode !== "normal" && details.proto === "http/1.1") {
        // The new handshake did not negotiate H2. Keep this result local.
        this.links.set(key, { mode: "http1", until: current.until, wait: COOLDOWN, probeAt: at + COOLDOWN });
      } else if (current.mode === "http1") {
        const wait = result === "cancel" ? current.wait : Math.min(MAX_COOLDOWN, current.wait * 2);
        this.links.set(key, { mode: "http1", until: current.until, wait,
          probeAt: result === "cancel" ? at : undefined });
      } else if (reset || (current.mode === "fresh" && result === "unknown-cancel") ||
          (result === "cut" && receivedHeaders && details.proto === "h2" && details.resetSource !== "local")) {
        this.record(thread, false, at);
        this.links.set(key, current.mode === "normal"
          ? { mode: "fresh", until: at + MAX_ISOLATION }
          : { mode: "http1", until: at + MAX_ISOLATION, wait: COOLDOWN });
      } else if (result === "failure" && this.record(thread, true, at)) {
        this.links.delete(key);
        return true;
      }
    };
    return { options, headers, finish };
  }

  active(thread: string, now = Date.now()) {
    const entry = this.threads.get(thread);
    if (entry?.incident && now >= entry.incident.until) {
      this.threads.delete(thread);
      return;
    }
    return entry?.incident;
  }

  // Count terminal failures of distinct client requests, never the transport's internal
  // attempts. A valid HTTP response, even a provider error, breaks the streak.
  record(thread: string, failed: boolean, now = Date.now()) {
    if (this.active(thread, now)) return;
    if (!failed) { this.threads.delete(thread); return; }
    let entry = this.threads.get(thread);
    if (!entry || now - entry.since > WINDOW) {
      entry = { since: now, count: 0 };
      this.threads.set(thread, entry);
    }
    if (++entry.count === 3) {
      entry.incident = { until: now + ISOLATION_MS };
      return true;
    }
  }
}
