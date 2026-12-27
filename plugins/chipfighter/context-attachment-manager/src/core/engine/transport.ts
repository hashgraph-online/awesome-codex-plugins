// Purpose: the engine's way to the services, whatever the platform (v0.11: split from proxy.ts, docs/history/v0.11/plan.md):
// the outbound proxy (HTTPS_PROXY/HTTP_PROXY, else the system setting on Windows and macOS; NO_PROXY honoured per
// upstream host), a TLS connection through it, request bodies decoded and encoded again (zstd, gzip, br), the guard
// against integers JSON cannot carry, the log (metadata only), and whether a request comes from this machine's own
// pages.
// Output: sockets, buffers; <data dir>/proxy/<date>.jsonl.

import { execFile, execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import type { IncomingHttpHeaders } from "node:http";
import net from "node:net";
import tls from "node:tls";
import zlib from "node:zlib";
import { writeDiagnosticLog } from "../diagnostic-log.ts";
import { proxyLogDirOf } from "../paths.ts";

type Json = Record<string, any>;
export const HOP_BY_HOP = new Set(["connection", "keep-alive", "proxy-connection", "transfer-encoding", "te", "trailer", "upgrade", "host"]);

// Outbound proxy: environment first, then the system setting (Windows per-user, macOS); NO_PROXY is honoured for the
// upstream host.
export function outboundProxy(env = process.env, systemSetting = readSystemProxy, upstream = ""): { host: string; port: number } | null {
  const noProxy = (env.NO_PROXY ?? env.no_proxy ?? "").split(",").map((s) => s.trim().replace(/^\./, "")).filter(Boolean);
  if (noProxy.some((entry) => entry === "*" || upstream === entry || upstream.endsWith(`.${entry}`))) return null;
  const fromEnv = env.HTTPS_PROXY ?? env.https_proxy ?? env.HTTP_PROXY ?? env.http_proxy;
  let value = fromEnv || systemSetting();
  if (!value) return null;
  // Windows may store per-protocol entries: "http=host:port;https=host:port".
  if (value.includes("=")) value = /https=([^;]+)/.exec(value)?.[1] ?? /http=([^;]+)/.exec(value)?.[1] ?? "";
  if (!value) return null;
  const url = new URL(/^[a-z]+:\/\//i.test(value) ? value : `http://${value}`);
  return { host: url.hostname, port: Number(url.port || 80) };
}

export function readSystemProxy(): string | null {
  try {
    if (process.platform === "win32") {
      const out = execFileSync("reg", ["query", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings"], { encoding: "utf8", windowsHide: true });
      if (!/ProxyEnable\s+REG_DWORD\s+0x1/.test(out)) return null;
      return /ProxyServer\s+REG_SZ\s+(\S+)/.exec(out)?.[1] ?? null;
    }
    if (process.platform === "darwin") return macProxy(execFileSync("scutil", ["--proxy"], { encoding: "utf8" }));
  } catch { /* no setting readable: connect directly */ }
  return null;
}

export function readSystemProxyAsync(timeoutMs = 3000): Promise<string | null> {
  if (process.platform !== "win32" && process.platform !== "darwin") return Promise.resolve(null);
  const [file, args] = process.platform === "win32"
    ? ["reg", ["query", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings"]]
    : ["scutil", ["--proxy"]];
  return new Promise((resolve) => {
    execFile(file, args, { encoding: "utf8", windowsHide: true, timeout: timeoutMs }, (error, stdout) => {
      if (error) { resolve(null); return; }
      if (process.platform === "win32") {
        if (!/ProxyEnable\s+REG_DWORD\s+0x1/.test(stdout)) { resolve(null); return; }
        resolve(/ProxyServer\s+REG_SZ\s+(\S+)/.exec(stdout)?.[1] ?? null);
        return;
      }
      resolve(macProxy(stdout));
    });
  });
}

// v0.1: `scutil --proxy` lists the macOS system proxies as "Key : value" lines. Only HTTP(S) proxies are usable here
// (the engine tunnels with CONNECT); PAC files and SOCKS are not read. Linux has no system setting beyond the
// environment.
export function macProxy(scutil: string): string | null {
  const field = (key: string) => scutil.match(new RegExp(`^\\s*${key}\\s*:\\s*(\\S+)\\s*$`, "m"))?.[1] ?? null;
  for (const scheme of ["HTTPS", "HTTP"]) {
    const host = field(`${scheme}Proxy`);
    if (field(`${scheme}Enable`) === "1" && host) return `${host}:${field(`${scheme}Port`) ?? "80"}`;
  }
  return null;
}

// v0.12: a connection that is neither up nor refused after this long (an outbound proxy that accepts the connection
// and then never answers) counts as failed, so the request can be tried again instead of hanging.
export const CONNECT_TIMEOUT_MS = 20_000;
const ignore = () => {};

// A TCP connection to the upstream (through the outbound proxy's CONNECT when there is one), then TLS. `alpn`: the
// protocols offered in the TLS handshake (v0.12: ["h2", "http/1.1"] when the request may go over HTTP/2; the caller
// reads the server's choice from the socket's alpnProtocol). The signal cancels the setup only: once the connection is
// up it no longer touches it, since an HTTP/2 connection outlives the request that opened it (upstream.ts).
export function connectUpstream(via: { host: string; port: number } | null, upstream: string, signal?: AbortSignal, port = 443, secure = true, alpn: string[] = ["http/1.1"], timeoutMs = CONNECT_TIMEOUT_MS): Promise<net.Socket> {
  return new Promise((ok, fail) => {
    const sockets: net.Socket[] = [];
    let done = false;
    const onError = (error: Error) => finish(error);
    const onAbort = () => finish(new Error("upstream connection cancelled"));
    const timer = setTimeout(() => finish(new Error("upstream connection timed out")), timeoutMs);
    const finish = (error: Error | null, socket?: net.Socket) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      signal?.removeEventListener("abort", onAbort);
      // Errors after this are the caller's to handle; one listener stays so none can go unhandled in between.
      for (const each of sockets) { each.off("error", onError); each.on("error", ignore); }
      if (error) { for (const each of sockets) each.destroy(); fail(error); } else ok(socket!);
    };
    const track = <T extends net.Socket>(socket: T): T => { sockets.push(socket); socket.on("error", onError); return socket; };
    if (signal?.aborted) { onAbort(); return; }
    signal?.addEventListener("abort", onAbort, { once: true });
    const startTls = (socket?: net.Socket) => {
      if (!secure) {
        if (socket) { finish(null, socket); return; }
        const plain = track(net.connect({ host: upstream, port }, () => finish(null, plain)));
        return;
      }
      const connection = track(tls.connect({ socket, host: socket ? undefined : upstream, port, servername: net.isIP(upstream) ? undefined : upstream, ALPNProtocols: alpn }, () => finish(null, connection)));
    };
    if (!via) { startTls(); return; }
    const authority = `${upstream.includes(":") ? `[${upstream}]` : upstream}:${port}`;
    const proxy = track(net.connect({ port: via.port, host: via.host }, () => proxy.write(`CONNECT ${authority} HTTP/1.1\r\nHost: ${authority}\r\n\r\n`)));
    let buffered = Buffer.alloc(0);
    const onData = (chunk: Buffer) => {
      buffered = Buffer.concat([buffered, chunk]);
      const end = buffered.indexOf("\r\n\r\n");
      if (end < 0) return;
      proxy.off("data", onData);
      const status = buffered.toString("latin1", 0, end).split(" ")[1];
      if (status !== "200") { finish(new Error(`outbound proxy refused CONNECT (${status})`)); return; }
      startTls(proxy);
    };
    proxy.on("data", onData);
  });
}

// v0.12: a request body decoded and parsed once by the engine, handed to the rewrite so it does not do it again.
export type ParsedBody = { decoded: Buffer; text: string; json: Json };
// Default for buffered decoding (also used on responses). Managed model requests enforce a separate limit on ingress.
export const MAX_BODY_DECODE_BYTES = 128 * 1024 * 1024;
const ZLIB_CONCURRENCY = 4;
let zlibActive = 0;
const zlibQueue: Array<() => void> = [];

export function withZlibSlot<T>(work: () => Promise<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    const run = () => {
      zlibActive++;
      work().then(resolve, reject).finally(() => {
        zlibActive--;
        const next = zlibQueue.shift();
        if (next) next();
      });
    };
    if (zlibActive < ZLIB_CONCURRENCY) run();
    else zlibQueue.push(run);
  });
}

export function parseBody(body: Buffer, encoding: string | undefined, maxBytes = MAX_BODY_DECODE_BYTES): { decoded: Buffer | null; parsed: ParsedBody | null } {
  const decoded = decodeBody(body, encoding, maxBytes);
  if (!decoded) return { decoded: null, parsed: null };
  const text = decoded.toString("utf8");
  try { return { decoded, parsed: { decoded, text, json: JSON.parse(text) } }; } catch { return { decoded, parsed: null }; }
}

export async function parseBodyAsync(body: Buffer, encoding: string | undefined, maxBytes = MAX_BODY_DECODE_BYTES): Promise<{ decoded: Buffer | null; parsed: ParsedBody | null }> {
  const decoded = await decodeBodyAsync(body, encoding, maxBytes);
  if (!decoded) return { decoded: null, parsed: null };
  const text = decoded.toString("utf8");
  try { return { decoded, parsed: { decoded, text, json: JSON.parse(text) } }; } catch { return { decoded, parsed: null }; }
}

export function decodeBody(body: Buffer, encoding: string | undefined, maxBytes = MAX_BODY_DECODE_BYTES): Buffer | null {
  try {
    if (!encoding || encoding === "identity") return body.length <= maxBytes ? body : null;
    if (encoding === "zstd") return zlib.zstdDecompressSync(body, { maxOutputLength: maxBytes });
    if (encoding === "gzip") return zlib.gunzipSync(body, { maxOutputLength: maxBytes });
    if (encoding === "br") return zlib.brotliDecompressSync(body, { maxOutputLength: maxBytes });
  } catch { /* fall through */ }
  return null;
}

export function decodeBodyAsync(body: Buffer, encoding: string | undefined, maxBytes = MAX_BODY_DECODE_BYTES): Promise<Buffer | null> {
  if (!encoding || encoding === "identity") return Promise.resolve(body.length <= maxBytes ? body : null);
  if (encoding !== "zstd" && encoding !== "gzip" && encoding !== "br") return Promise.resolve(null);
  return withZlibSlot(() => new Promise((resolve) => {
    const done = (error: Error | null, out?: Buffer) => resolve(error || !out ? null : out);
    if (encoding === "zstd") zlib.zstdDecompress(body, { maxOutputLength: maxBytes }, done);
    else if (encoding === "gzip") zlib.gunzip(body, { maxOutputLength: maxBytes }, done);
    else zlib.brotliDecompress(body, { maxOutputLength: maxBytes }, done);
  }));
}

// v0.12: never throws. A log line that cannot be written (a full disk, a file another program holds) is lost; it used
// to stop the engine, and every request going through it.
export function log(entry: Json): void {
  writeDiagnosticLog(proxyLogDirOf(), "proxy", entry);
}

// P2-1 debugging aid for synthetic test threads only: the request with every inline image reduced to its hash and size.
export function redactImages(value: unknown, key = ""): unknown {
  if (typeof value === "string") {
    const inline = /^data:([^;,]+);base64,/.exec(value);
    // v0.4: an Anthropic image block keeps its base64 in source.data; a thinking block's signature is opaque too.
    const raw = inline ? value.slice(inline[0].length) : (key === "result" || key === "data" || key === "signature") && value.length > 256 ? value : null;
    if (raw === null) return value.replace(/CAM-AUDIO-[a-f0-9]{32}/g,"<audio reference>");
    const digest = createHash("sha256").update(raw).digest("hex").slice(0, 16);
    return `${inline ? `data:${inline[1]};base64,` : ""}<sha256:${digest} chars:${raw.length}>`;
  }
  if (Array.isArray(value)) return value.map((item) => redactImages(item));
  if (value && typeof value === "object") return Object.fromEntries(Object.entries(value).map(([name, child]) => [name, redactImages(child, name)]));
  return value;
}

export function encodeBody(body: Buffer, encoding: string | undefined): Buffer {
  if (encoding === "zstd") return zlib.zstdCompressSync(body);
  if (encoding === "gzip") return zlib.gzipSync(body);
  if (encoding === "br") return zlib.brotliCompressSync(body);
  return body;
}

export function encodeBodyAsync(body: Buffer, encoding: string | undefined): Promise<Buffer> {
  if (encoding !== "zstd" && encoding !== "gzip" && encoding !== "br") return Promise.resolve(body);
  return withZlibSlot(() => new Promise((resolve, reject) => {
    const done = (error: Error | null, out?: Buffer) => (error || !out ? reject(error ?? new Error("encode failed")) : resolve(out));
    if (encoding === "zstd") zlib.zstdCompress(body, done);
    else if (encoding === "gzip") zlib.gzip(body, done);
    else zlib.brotliCompress(body, done);
  }));
}

// Number tokens outside strings that JavaScript cannot represent exactly.
export function hasUnsafeInteger(json: string): boolean {
  const tokens = /"|(?<![\d.eE+-])(-?\d+)(?![.\deE])/g;
  const stringDelimiters = /["\\]/g;
  for (let token = tokens.exec(json); token; token = tokens.exec(json)) {
    if (token[0] === '"') {
      // Skip string contents without backtracking over long inline images.
      stringDelimiters.lastIndex = tokens.lastIndex;
      for (let delimiter = stringDelimiters.exec(json); delimiter; delimiter = stringDelimiters.exec(json)) {
        if (delimiter[0] === '"') break;
        stringDelimiters.lastIndex++;
      }
      tokens.lastIndex = stringDelimiters.lastIndex || json.length;
    } else if (token[1] && !Number.isSafeInteger(Number(token[1]))) {
      return true;
    }
  }
  return false;
}

const LOOPBACK_HOST = /^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/;
export function ownRequest(headers: IncomingHttpHeaders): boolean {
  const host = String(headers.host ?? "");
  if (!LOOPBACK_HOST.test(host)) return false;
  return headers.origin === undefined || headers.origin === `http://${host}`;
}
