// Purpose: v0.12 — how a request reaches its service, whatever the platform (docs/design.md#transport).
// Over HTTP/2 when the service speaks it: connections stay open and the requests to one service share them, and each
// connection sends a PING every 15 s. A proxy may end connections that carry nothing for a while: the user's ended
// them after 60 s (2026-11-22, some routes after 20 s), and an image being generated sends nothing until it is done,
// so 2 in 3 image requests were cut in a month; a conversation request thinking quietly for a minute was cut too.
// Reusing a connection also saves the TLS handshake every request used to pay (~0.3 s through that proxy).
// Over a new HTTP/1.1 connection, as before, when the service answers the HTTP/2 offer with HTTP/1.1, for plain-HTTP
// routes, and with CAM_UPSTREAM_H2=0. A request that certainly never reached the service (no connection could be
// made, or the service refused the stream) is tried once more; any other failure goes back to the client, which has
// its own retries.
// Input: where to send (host, port, TLS or not, outbound proxy) and the request (method, path, headers, whole body).
// Output: the answer's status, headers and body stream, and how it went (protocol, connection reused, setup time,
// retries).

import http from "node:http";
import http2 from "node:http2";
import type net from "node:net";
import { PassThrough, type Readable } from "node:stream";
import type tls from "node:tls";
import { connectUpstream, HOP_BY_HOP } from "./transport.ts";

export type Via = { host: string; port: number } | null;
export type Target = {
  host: string; port: number; secure: boolean; via: Via; http1Only?: boolean;
  // A recovery request can require a new handshake. After it succeeds, only
  // reuse that generation of connections or newer ones for this caller.
  h2Connection?: "fresh" | number;
};
// headers: as the engine forwards them, `host` included; body: the whole body, or null when the request has none.
export type Outgoing = { method: string; path: string; headers: Record<string, string | string[]>; body: Buffer | null;
  beforeSend?: () => void };
export type Answer = {
  status: number; headers: Record<string, string | string[]>; body: Readable;
  proto: "h2" | "http/1.1"; reused: boolean; connectMs: number; retries: number;
  // Stops the request: the client went away.
  cancel: () => void;
};

const { NGHTTP2_CANCEL, NGHTTP2_NO_ERROR, NGHTTP2_REFUSED_STREAM, HTTP2_HEADER_STATUS } = http2.constants;
const number = (value: string | undefined, fallback: number) => (Number(value) > 0 ? Number(value) : fallback);
export const H2_ENABLED = process.env.CAM_UPSTREAM_H2 !== "0";
// The shortest cut seen was 20 s of nothing; the tests set shorter times.
const PING_MS = number(process.env.CAM_H2_PING_MS, 15_000);
// A connection no request has used for this long is closed.
const IDLE_MS = number(process.env.CAM_H2_IDLE_MS, 5 * 60_000);
// No PING answered for this long while requests are open on it: the connection is dead, and its requests fail now
// instead of waiting for the operating system to notice.
const SILENT_MS = number(process.env.CAM_H2_SILENT_MS, 120_000);
const MAX_CONNECTIONS = 4;
// Requests open on one connection before another connection to the same service is opened.
const SHARE_UP_TO = 8;
// Headers HTTP/2 does not allow (RFC 9113, 8.2.2) besides the hop-by-hop ones.
const NOT_IN_H2 = new Set(["http2-settings"]);

type Pooled = {
  session: http2.ClientHttp2Session; active: number; idleSince: number; heard: number; closing: boolean;
  connectionId: number; testing?: boolean; goaway?: { goawayCode: number; goawayLastStreamId: number }; silent?: boolean;
};
let nextConnectionId = 0;
const pools = new Map<string, Pooled[]>();
// Services that answered an HTTP/2 offer with HTTP/1.1: offered again after a while.
const http1Until = new Map<string, number>();

type Retryable = Error & { retryable?: boolean };
const retryable = (error: unknown): Retryable => Object.assign(error instanceof Error ? error : new Error(String(error)), { retryable: true });

export const upstreamKey = (target: Target) => `${target.host}:${target.port}|${target.via ? `${target.via.host}:${target.via.port}` : "direct"}`;
export const authorityOf = (target: Pick<Target, "host" | "port" | "secure">) => {
  const host = target.host.includes(":") ? `[${target.host}]` : target.host;
  return target.port !== (target.secure ? 443 : 80) ? `${host}:${target.port}` : host;
};

// One fresh record per call. The proxy can log before headers, even synchronously during abort.
// A transport retry gets its own counters. Late events still belong to the first attempt.
type Diagnostics = Record<string, unknown>;
export async function sendUpstream(target: Target, out: Outgoing, signal: AbortSignal, details?: Diagnostics): Promise<Answer> {
  const aborted = () => { if (details) details.abortSource = "signal"; };
  if (signal.aborted) aborted();
  else if (details) signal.addEventListener("abort", aborted, { once: true });
  try {
    for (let retries = 0; ; retries++) {
      signal.throwIfAborted();
      const attempt = details && trackAttempt(details, out.body?.length ?? 0);
      try {
        return { ...(await sendOnce(target, out, signal, attempt)), retries };
      } catch (error) {
        if (!(error as Retryable).retryable || retries >= 1 || signal.aborted) throw error;
        await new Promise((resolve) => setTimeout(resolve, 300));
        if (!signal.aborted) attempt?.beforeRetry();
      }
    }
  } finally {
    if (details) signal.removeEventListener("abort", aborted);
  }
}

type Attempt = ReturnType<typeof trackAttempt>;
async function sendOnce(target: Target, out: Outgoing, signal: AbortSignal, attempt?: Attempt): Promise<Omit<Answer, "retries">> {
  const key = upstreamKey(target);
  const now = Date.now();
  const h1Until = http1Until.get(key) ?? 0;
  if (h1Until > 0 && h1Until <= now) http1Until.delete(key);
  const h2 = H2_ENABLED && !target.http1Only && target.secure && h1Until <= now;
  if (h2 && target.h2Connection !== "fresh") {
    const pooled = pick(key, target.h2Connection);
    if (pooled) {
      out.beforeSend?.();
      return onHttp2(pooled, target, out, signal, true, 0, attempt);
    }
  }
  const started = Date.now();
  let socket: net.Socket;
  // Nothing has been sent yet: a connection that cannot be made is tried again.
  try { socket = await connectUpstream(target.via, target.host, signal, target.port, target.secure, h2 ? ["h2", "http/1.1"] : ["http/1.1"]); }
  catch (error) {
    if (attempt) Object.assign(attempt.fields, { reused: false, connectMs: Date.now() - started });
    throw retryable(error);
  }
  const connectMs = Date.now() - started;
  // Dialing and the retry delay can outlive a permission. Never mark a
  // veto as a retryable connection failure or adopt its fresh socket.
  try { out.beforeSend?.(); }
  catch (error) { socket.destroy(); throw error; }
  if (h2 && (socket as tls.TLSSocket).alpnProtocol === "h2") return onHttp2(adopt(key, target, socket), target, out, signal, false, connectMs, attempt);
  // A scoped recovery handshake, including one enforcing a minimum
  // connection id after recovery, must never downgrade other callers.
  if (h2 && target.h2Connection === undefined) {
    if (http1Until.size >= 64) {
      const cutoff = Date.now();
      for (const [entryKey, until] of http1Until) if (until <= cutoff) http1Until.delete(entryKey);
      if (http1Until.size >= 64) http1Until.delete(http1Until.keys().next().value!);
    }
    http1Until.set(key, Date.now() + 10 * 60_000);
  }
  return onHttp1(socket, target, out, signal, connectMs, attempt);
}

const usable = (pooled: Pooled) => !pooled.closing && !pooled.session.closed && !pooled.session.destroyed;

function pick(key: string, minimum?: number): Pooled | null {
  const pool = (pools.get(key) ?? []).filter(usable);
  if (!pool.length) {
    pools.delete(key);
    return null;
  }
  pools.set(key, pool);
  // Never remove another caller's usable connections from the shared pool.
  let best: Pooled | undefined;
  for (const entry of pool) {
    if (minimum !== undefined && entry.connectionId < minimum) continue;
    if (!best || entry.active < best.active || (entry.active === best.active && entry.connectionId === minimum)) best = entry;
  }
  if (!best) return null;
  const limit = Math.min(best.session.remoteSettings?.maxConcurrentStreams ?? 100, 100);
  if (best.active >= limit || (best.active >= SHARE_UP_TO && pool.length < MAX_CONNECTIONS)) return null;
  return best;
}

// Only a proven replacement may retire an older idle connection. When
// everyone is busy, the extra connection still serves its request once.
function retain(key: string, pooled: Pooled, minimum?: number) {
  const pool = (pools.get(key) ?? []).filter(usable);
  if (pool.length >= MAX_CONNECTIONS && minimum !== undefined) {
    const idle = pool.findIndex(entry => entry.active === 0 && entry.connectionId < minimum);
    if (idle >= 0) {
      const [old] = pool.splice(idle, 1);
      old.closing = true;
      old.session.close();
    }
  }
  if (pool.length >= MAX_CONNECTIONS) pooled.closing = true;
  else pools.set(key, [...pool, pooled]);
}

function adopt(key: string, target: Target, socket: net.Socket): Pooled {
  const session = http2.connect(`https://${authorityOf(target)}`, {
    createConnection: () => socket,
    // Large receive windows: with HTTP/2's default 64 KB a 3 MB image would take dozens of round trips to arrive.
    settings: { enablePush: false, initialWindowSize: 8 << 20 },
    maxSessionMemory: 64,
  });
  const pooled: Pooled = { session, connectionId: ++nextConnectionId, active: 0, idleSince: Date.now(), heard: Date.now(), closing: false };
  if (target.h2Connection !== undefined) pooled.testing = true;
  // A broken connection ends its requests with their own errors; the connection's error needs no handling of its own.
  session.on("error", () => {});
  session.once("connect", () => { try { session.setLocalWindowSize(32 << 20); } catch { /* the default window still works */ } });
  session.on("goaway", (goawayCode, goawayLastStreamId) => {
    pooled.closing = true;
    pooled.goaway = { goawayCode, goawayLastStreamId };
  });
  const timer = setInterval(() => {
    if (session.closed || session.destroyed || session.connecting) return;
    if (pooled.active === 0 && Date.now() - pooled.idleSince > IDLE_MS) { pooled.closing = true; session.close(); return; }
    if (pooled.active > 0 && Date.now() - pooled.heard > SILENT_MS) { pooled.silent = true; session.destroy(new Error("upstream connection went silent")); return; }
    try { session.ping((error) => { if (!error) pooled.heard = Date.now(); }); } catch { /* closing */ }
  }, PING_MS);
  timer.unref();
  session.once("close", () => {
    clearInterval(timer);
    const pool = pools.get(key);
    if (pool) {
      const remaining = pool.filter((other) => other !== pooled && usable(other));
      if (remaining.length) pools.set(key, remaining);
      else pools.delete(key);
    }
  });
  if (!pooled.testing) retain(key, pooled);
  return pooled;
}

// Count body bytes accepted by write() and completed by its callback, not bytes acknowledged
// by the service. Include the unfinished write on cancellation, reset or early rejection.
function trackAttempt(fields: Diagnostics, bytes: number) {
  let since = 0;
  let longest = 0;
  if (bytes) Object.assign(fields, { uploadTotalBytes: bytes, uploadSubmittedBytes: 0, uploadWrittenBytes: 0, uploadMaxWaitMs: 0 });
  function stop() {
    if (!since) return;
    longest = Math.max(longest, Math.round(performance.now() - since));
    attempt.fields.uploadMaxWaitMs = longest;
    since = 0;
  }
  const attempt = {
    fields,
    beforeRetry() {
      attempt.fields = { ...fields };
      for (const key of Object.keys(fields)) delete fields[key];
      Object.assign(fields, { retries: 1, firstAttempt: attempt.fields });
    },
    submitted(offset: number) { since = performance.now(); attempt.fields.uploadSubmittedBytes = offset; },
    written() {
      if (!since) return;
      stop();
      attempt.fields.uploadWrittenBytes = attempt.fields.uploadSubmittedBytes;
    },
    stop,
  };
  return attempt;
}

// Node charges queued writes against maxSessionMemory across all streams. A single end(largeBody)
// can make it reject even a sibling GET's response headers with ENHANCE_YOUR_CALM. Keep one slice
// per upload in flight. The full buffer remains available for a refused stream.
function upload(stream: http2.ClientHttp2Stream, body: Buffer, attempt?: Attempt): void {
  let offset = 0;
  const fail = (error: Error) => {
    if (attempt) attempt.fields.abortSource ??= "upload-error";
    stream.destroy(error);
  };
  const next = (error?: Error | null) => {
    if (stream.closed || stream.destroyed || stream.writableEnded) return;
    if (error) { fail(error); return; }
    attempt?.written();
    try {
      if (offset === body.length) { stream.end(); return; }
      const chunk = body.subarray(offset, offset + (64 << 10));
      offset += chunk.length;
      stream.write(chunk, next);
      attempt?.submitted(offset);
    } catch (cause) { fail(cause as Error); }
  };
  next();
}

function onHttp2(pooled: Pooled, target: Target, out: Outgoing, signal: AbortSignal, reused: boolean, connectMs: number, attempt?: Attempt): Promise<Omit<Answer, "retries">> {
  if (attempt) Object.assign(attempt.fields, { proto: "h2", reused, connectMs, connectionId: pooled.connectionId });
  const headers: http2.OutgoingHttpHeaders = { ":method": out.method, ":path": out.path, ":scheme": "https", ":authority": String(out.headers.host ?? authorityOf(target)) };
  for (const [name, value] of Object.entries(out.headers)) if (!HOP_BY_HOP.has(name) && !NOT_IN_H2.has(name)) headers[name] = value;
  let stream: http2.ClientHttp2Stream;
  // The connection would not take a new request (it is closing): nothing was sent.
  try { stream = pooled.session.request(headers, { endStream: !out.body?.length }); } catch (error) { pooled.closing = true; return Promise.reject(retryable(error)); }
  pooled.active++;
  if (attempt) {
    const ready = () => { attempt.fields.streamId = stream.id; };
    if (stream.pending) stream.once("ready", ready);
    else ready();
    stream.once("aborted", () => { attempt.fields.streamAborted = true; });
  }
  const report = () => {
    if (!attempt) return;
    attempt.stop();
    Object.assign(attempt.fields, pooled.goaway);
    if (pooled.silent) attempt.fields.abortSource ??= "session-timeout";
    if (stream.rstCode) {
      attempt.fields.rstCode = stream.rstCode;
      // Node can synthesize a CANCEL on connection loss. The code alone doesn't identify the sender.
      attempt.fields.resetSource ??= pooled.silent ? "local" : "unknown";
    }
  };
  const cancel = () => {
    if (stream.closed) return;
    if (attempt) Object.assign(attempt.fields, { abortSource: signal.aborted ? "signal" : "cancel", resetSource: "local" });
    stream.close(NGHTTP2_CANCEL);
    report();
  };
  signal.addEventListener("abort", cancel, { once: true });
  stream.on("error", report);
  stream.once("close", () => {
    report();
    signal.removeEventListener("abort", cancel);
    pooled.active--;
    pooled.idleSince = Date.now();
    if (pooled.testing) pooled.closing = true;
    if (pooled.closing && pooled.active === 0 && !pooled.session.closed) pooled.session.close();
  });
  return new Promise((resolve, reject) => {
    stream.once("response", (received) => {
      pooled.heard = Date.now();
      const back: Record<string, string | string[]> = {};
      for (const [name, value] of Object.entries(received)) if (!name.startsWith(":") && value !== undefined && !HOP_BY_HOP.has(name)) back[name] = value as string | string[];
      // When the connection under a stream dies, Node ends the stream's body as if it were complete (checked
      // 2026-11-22): the close code then says CANCEL, or NO_ERROR when the server had announced it was closing the
      // connection. What differs is that at the end of a complete answer Node still holds the stream's state, and it is
      // already gone when the connection died; with a content-length, the bytes counted say it too. So the body handed
      // on ends only for a complete answer; otherwise it breaks off, and the client sees a broken answer instead of a cut
      // one passed off as whole.
      const body = new PassThrough();
      body.on("error", () => {});
      let bytes = 0;
      let endedWithState = false;
      stream.on("data", (chunk: Buffer) => { bytes += chunk.length; });
      stream.once("end", () => {
        endedWithState = Object.keys(stream.state ?? {}).length > 0;
        // A peer can complete an error response without reading the rest of our upload. Waiting for
        // its flow-control window here would hang both sides. The checks on close still detect cuts.
        if (status >= 400 && endedWithState && !stream.writableEnded && !stream.closed) {
          attempt?.stop();
          if (attempt) attempt.fields.abortSource = "early-response";
          stream.close(NGHTTP2_NO_ERROR);
        }
      });
      stream.pipe(body, { end: false });
      const status = Number(received[HTTP2_HEADER_STATUS]);
      const declared = out.method !== "HEAD" && status !== 204 && status !== 304 && back["content-length"] !== undefined ? Number(back["content-length"]) : NaN;
      // Confirm the whole first response before the pool's close handler
      // releases a new recovery connection to unrelated requests.
      stream.prependOnceListener("close", () => {
        const whole = Number.isFinite(declared) ? bytes === declared : endedWithState;
        if (stream.rstCode === NGHTTP2_NO_ERROR && stream.readableEnded && whole) {
          if (pooled.testing && usable(pooled)) {
            pooled.testing = false;
            retain(upstreamKey(target), pooled,
              typeof target.h2Connection === "number" ? target.h2Connection : pooled.connectionId);
          }
          body.end();
        }
        else body.destroy(new Error(`upstream answer broke off (HTTP/2 code ${stream.rstCode}, ${bytes} bytes)`));
      });
      resolve({ status, headers: back, body, proto: "h2", reused, connectMs, cancel });
    });
    // A refused stream (also one past the last a closing connection accepted) never reached the service.
    const failed = (error: Error) => {
      if (stream.rstCode === NGHTTP2_CANCEL) Object.assign(error, { cancelled: true });
      reject(stream.rstCode === NGHTTP2_REFUSED_STREAM ? retryable(error) : error);
    };
    stream.once("error", failed);
    stream.once("close", () => failed(new Error(`upstream closed the request (HTTP/2 code ${stream.rstCode ?? "none"})`)));
    if (out.body?.length) upload(stream, out.body, attempt);
  });
}

function onHttp1(socket: net.Socket, target: Target, out: Outgoing, signal: AbortSignal, connectMs: number, attempt?: Attempt): Promise<Omit<Answer, "retries">> {
  if (attempt) Object.assign(attempt.fields, { proto: "http/1.1", reused: false, connectMs, connectionId: ++nextConnectionId });
  return new Promise((resolve, reject) => {
    // No `agent` option: with agent:false Node ignores createConnection and dials the host directly.
    const outbound = http.request({ host: target.host, method: out.method, path: out.path, headers: out.headers, createConnection: () => socket }, (answer) => {
      const back: Record<string, string | string[]> = {};
      for (const [name, value] of Object.entries(answer.headers)) if (value !== undefined && !HOP_BY_HOP.has(name)) back[name] = value;
      answer.on("error", () => {});
      if (attempt) answer.once("end", attempt.stop);
      resolve({ status: answer.statusCode ?? 0, headers: back, body: answer, proto: "http/1.1", reused: false, connectMs, cancel });
    });
    outbound.on("error", error => { attempt?.stop(); reject(error); });
    const cancel = () => {
      attempt?.stop();
      if (attempt) attempt.fields.abortSource = signal.aborted ? "signal" : "cancel";
      outbound.destroy();
    };
    signal.addEventListener("abort", cancel, { once: true });
    outbound.once("close", () => signal.removeEventListener("abort", cancel));
    if (attempt) outbound.once("finish", attempt.written);
    outbound.end(out.body ?? undefined);
    if (out.body?.length) attempt?.submitted(out.body.length);
  });
}

// Close pooled connections after an isolated transport run.
export function closeConnections(): void {
  for (const pool of pools.values()) for (const pooled of pool) pooled.session.destroy();
  pools.clear();
  http1Until.clear();
}
