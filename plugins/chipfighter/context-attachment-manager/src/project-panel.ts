// One short-lived loopback server per project. The CLI gives the browser a
// secret in the URL fragment. Neither HTTP URLs nor the static page contain it.
import { randomBytes, timingSafeEqual } from "node:crypto";
import { once } from "node:events";
import { readFileSync } from "node:fs";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { pipeline } from "node:stream/promises";
import { MAX_BLOB_BYTES } from "./core/project/blobs.ts";
import type { ProjectStore } from "./core/project/store.ts";
import { ProjectError, type Management, type View } from "./core/project/types.ts";

const loopback = "127.0.0.1";
const policy = [
  "default-src 'none'", "script-src 'self'", "style-src 'self'", "connect-src 'self'",
  "img-src blob:", "media-src blob:", "base-uri 'none'", "frame-ancestors 'none'", "form-action 'none'", "object-src 'none'",
].join("; ");

function protect(res: ServerResponse) {
  res.setHeader("Cache-Control", "private, no-store");
  res.setHeader("Content-Security-Policy", policy);
  res.setHeader("Cross-Origin-Opener-Policy", "same-origin");
  res.setHeader("Cross-Origin-Resource-Policy", "same-origin");
  res.setHeader("Referrer-Policy", "no-referrer");
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader("X-Frame-Options", "DENY");
}

class RequestError extends Error {
  readonly status: number;
  constructor(status: number, code: string) {
    super(code);
    this.status = status;
  }
}

function header(req: IncomingMessage, name: string) {
  const values = req.headersDistinct[name];
  if (values && values.length !== 1) throw new RequestError(400, "invalid");
  return values?.[0];
}

function authorize(req: IncomingMessage, host: string, bearer: Buffer, page: boolean) {
  if (header(req, "host") !== host) throw new RequestError(403, "forbidden");
  const origin = header(req, "origin"), site = header(req, "sec-fetch-site");
  // Browsers normally omit Origin on same-origin GET and HEAD.
  if (((origin !== undefined || req.method === "POST") && origin !== "http://" + host) ||
      (site !== undefined && site !== "same-origin" && !(page && site === "none"))) {
    throw new RequestError(403, "forbidden");
  }
  if (page) return;
  const auth = Buffer.from(header(req, "authorization") ?? "");
  if (auth.length !== bearer.length || !timingSafeEqual(auth, bearer)) throw new RequestError(401, "unauthorized");
}

function send(res: ServerResponse, value: unknown, status = 200) {
  const body = JSON.stringify(value);
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "Content-Length": Buffer.byteLength(body) });
  res.end(body);
}

async function readAction(req: IncomingMessage) {
  if (!/^application\/json(?:;\s*charset=utf-8)?$/i.test(header(req, "content-type") ?? "")) {
    throw new RequestError(415, "invalid");
  }
  const max = 64 * 1024;
  if (Number(req.headers["content-length"]) > max) throw new RequestError(413, "tooLarge");
  const chunks: Buffer[] = [];
  let bytes = 0;
  for await (const chunk of req.iterator({ destroyOnReturn: false })) {
    bytes += chunk.length;
    if (bytes > max) throw new RequestError(413, "tooLarge");
    chunks.push(chunk);
  }
  try {
    return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(Buffer.concat(chunks))) as unknown;
  } catch {
    throw new RequestError(400, "invalid");
  }
}

// One inclusive byte range, including suffix and open-ended requests.
function byteRange(value: string, bytes: number) {
  const match = /^bytes=(\d*)-(\d*)$/i.exec(value);
  if (!match || !(match[1] || match[2]) || !bytes) return null;
  const [first, last] = [Number(match[1]), Number(match[2])];
  if (!Number.isSafeInteger(first) || !Number.isSafeInteger(last)) return null;
  const start = match[1] ? first : Math.max(0, bytes - last);
  const end = match[1] && match[2] ? Math.min(bytes - 1, last) : bytes - 1;
  return start > end ? null : { start, end };
}

async function download(project: ProjectStore, id: string, req: IncomingMessage, res: ServerResponse) {
  const range = header(req, "range");
  const { version, file } = await project.download(id);
  try {
    const { bytes, mime, title } = version;
    const slice = range === undefined ? null : byteRange(range, bytes);
    res.setHeader("Accept-Ranges", "bytes");
    if (range !== undefined && !slice) {
      res.setHeader("Content-Range", "bytes */" + bytes);
      throw new RequestError(416, "range");
    }
    if (slice) res.setHeader("Content-Range", "bytes " + slice.start + "-" + slice.end + "/" + bytes);
    const safe = /^(image\/(png|jpeg|webp|gif)|audio\/(wav|mpeg|mp4)|video\/mp4|text\/plain|application\/pdf)$/i;
    const name = encodeURIComponent(title.replace(/[\\/\x00-\x1f:]/g, "_")).replace(/['()*]/g,
      c => "%" + c.charCodeAt(0).toString(16));
    res.writeHead(slice ? 206 : 200, {
      "Content-Disposition": "attachment; filename*=UTF-8''" + name,
      "Content-Type": safe.test(mime) ? mime : "application/octet-stream",
      "Content-Length": slice ? slice.end - slice.start + 1 : bytes,
    });
    if (req.method === "HEAD" || !bytes) res.end();
    else await pipeline(file.createReadStream(slice ?? { start: 0, end: bytes - 1 }), res);
  } finally {
    await file.close();
  }
}

function uploadField(req: IncomingMessage, key: string) {
  const value = header(req, "x-cam-" + key);
  if (value === undefined) return;
  try {
    return decodeURIComponent(value);
  } catch {
    throw new RequestError(400, "invalid");
  }
}

async function upload(project: ProjectStore, req: IncomingMessage) {
  if (header(req, "content-type") !== "application/octet-stream") throw new RequestError(415, "invalid");
  const name = uploadField(req, "name");
  if (!name?.trim() || name === "." || name === ".." || /[\\/\x00-\x1f:]/.test(name)) throw new RequestError(400, "invalid");
  if (Number(req.headers["content-length"]) > MAX_BLOB_BYTES) throw new RequestError(413, "tooLarge");
  // The store also enforces its byte limit while consuming chunked uploads.
  // Keep the socket alive on an early rejection so the browser gets the error.
  return project.upload(name, req.iterator({ destroyOnReturn: false }), {
    title: uploadField(req, "title"), asset: uploadField(req, "asset"),
  });
}

function pages() {
  const asset = (name: string, mime: string) => ({
    body: readFileSync(join(import.meta.dirname, "panel", name)), type: mime + "; charset=utf-8",
  });
  return new Map([
    ["/", asset("project.html", "text/html")],
    ["/project.js", asset("project.js", "text/javascript")],
    ["/project-preview.js", asset("project-preview.js", "text/javascript")],
    ["/project.css", asset("project.css", "text/css")],
  ]);
}

const errors = new Map([
  ["invalid", 400], ["conflict", 409], ["missing", 404], ["disabled", 403],
  ["access", 403], ["quota", 413], ["unavailable", 503],
]);

function failure(req: IncomingMessage, res: ServerResponse, error: unknown) {
  if (res.destroyed || res.writableEnded) return;
  if (res.headersSent) { res.destroy(); return; }
  if (!req.complete) res.setHeader("Connection", "close");
  if (error instanceof ProjectError) {
    send(res, { code: error.code, error: error.message }, errors.get(error.code) ?? 400);
  } else {
    // Filesystem and decoder exceptions may include local paths or content.
    const known = error instanceof RequestError;
    const code = known ? error.message : "unavailable";
    send(res, { code, error: code }, known ? error.status : 500);
  }
}

export async function startProjectPanel(project: ProjectStore, options: { idleMs?: number } = {}) {
  const token = randomBytes(32).toString("base64url");
  const bearer = Buffer.from("Bearer " + token);
  const assets = pages();
  const server = createServer({ headersTimeout: 10_000, requestTimeout: 30 * 60_000 });
  server.setTimeout(60_000);
  server.maxConnections = 32;
  server.listen(0, loopback);
  await once(server, "listening");
  const host = loopback + ":" + (server.address() as AddressInfo).port;
  const active = new Set<Promise<void>>();
  const closed = once(server, "close").then(async () => {
    // In particular, allow failed uploads to finish cleaning up their staging files.
    await Promise.allSettled(active);
  });
  const close = () => {
    clearTimeout(idle);
    if (server.listening) {
      server.close();
      server.closeAllConnections();
    }
    return closed;
  };
  const idle = setTimeout(close, options.idleMs ?? 30 * 60_000);

  async function serve(req: IncomingMessage, res: ServerResponse) {
    protect(res);
    const read = req.method === "GET" || req.method === "HEAD";
    const path = req.url ?? "", asset = read ? assets.get(path) : undefined;
    authorize(req, host, bearer, !!asset);
    if (req.headers["content-encoding"]) throw new RequestError(415, "invalid");
    if (asset) {
      res.writeHead(200, { "Content-Type": asset.type, "Content-Length": asset.body.length });
      res.end(asset.body);
      return;
    }
    idle.refresh();
    if (read) {
      if (path === "/api/state") return send(res, project.state());
      const file = /^\/api\/file\/([\w-]+)$/.exec(path);
      if (file) return download(project, file[1], req, res);
    } else if (req.method === "POST") {
      if (path === "/api/upload") return send(res, await upload(project, req));
      if (path === "/api/action" || path === "/api/preview") {
        const data = await readAction(req);
        if (!data || typeof data !== "object" || Array.isArray(data)) throw new RequestError(400, "invalid");
        // The store validates every field and the allowed operations. There is
        // no project, peer identity or filesystem root parameter on this API.
        if (path === "/api/action") return send(res, project.manage(data as Management));
        const { id, view, shared = false } = data as { id?: unknown; view?: View; shared?: boolean };
        if (typeof id !== "string" || typeof shared !== "boolean" || Object.keys(data).some(k => !["id","view","shared"].includes(k))) {
          throw new RequestError(400, "invalid");
        }
        return send(res, await project.preview(id, view, shared));
      }
    }
    throw new RequestError(404, "missing");
  }
  server.on("request", (req, res) => {
    const task = serve(req, res).catch(error => failure(req, res, error));
    active.add(task);
    void task.finally(() => active.delete(task));
  });
  return { url: "http://" + host + "/#" + token, close, closed };
}
