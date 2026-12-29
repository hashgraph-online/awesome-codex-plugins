// Prove the engine has the same private CAM root before sending any tool
// input. Each challenge is consumed on its issuing socket, even on failure.
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { Agent, request, type IncomingMessage, type ServerResponse } from "node:http";
import type { Socket } from "node:net";
import { receiptKey } from "./core/handoff/receipt.ts";
import type { ProjectIdentity } from "./core/project/types.ts";

const path = "/__cam/project-identity", limit = 64 * 1024, timeout = 5000;
const fresh = () => randomBytes(16).toString("hex");
type Json = Record<string, any>;
type Challenge = { nonce: string; until: number };

function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Project identity unavailable");
}

function mac(key: Buffer, phase: string, nonce: string, data: Buffer) {
  return createHmac("sha256", key).update("CAM_PROJECT_IDENTITY_V1\n" + phase + "\n" + nonce + "\n")
    .update(data).digest("hex");
}
function verify(proof: unknown, expected: string) {
  check(typeof proof === "string" && /^[a-f0-9]{64}$/.test(proof) &&
    timingSafeEqual(Buffer.from(proof), Buffer.from(expected)));
}
async function receive(message: IncomingMessage) {
  const size = Number(message.headers["content-length"]);
  check(Number.isSafeInteger(size) && size >= 0 && size <= limit && !message.headers["transfer-encoding"]);
  const parts: Buffer[] = [];
  let n = 0;
  for await (const part of message) {
    n += part.length;
    check(n <= size);
    parts.push(part);
  }
  check(n === size && message.complete);
  return Buffer.concat(parts);
}

export function identityHandler(root: string, resolve: (input: Json) => ProjectIdentity | Promise<ProjectIdentity>) {
  const pending = new WeakMap<Socket, Challenge>();
  return async (req: IncomingMessage, res: ServerResponse) => {
    const challenge = pending.get(req.socket);
    pending.delete(req.socket);
    const timer = setTimeout(() => req.destroy(), timeout).unref();
    try {
      const h = req.headers;
      check(req.method === "POST" && req.url === path && req.socket.remoteAddress === "127.0.0.1" &&
        h.host === "127.0.0.1:" + req.socket.localPort && !("origin" in h) && !("sec-fetch-site" in h) &&
        h["content-type"] === "application/json");
      const body = await receive(req);
      const nonce = body.length ? challenge?.nonce : h["x-cam-hello"];
      check(typeof nonce === "string");
      if (body.length) check(challenge && Date.now() <= challenge.until && !("x-cam-hello" in h));
      else check(/^\d{13}-[0-9a-f]{32}$/.test(nonce) && Math.abs(Date.now() - Number(nonce.slice(0, 13))) <= timeout);
      const key = receiptKey(root);
      verify(h["x-cam-proof"], mac(key, body.length ? "invoke" : "hello", nonce, body));
      let reply: Buffer;
      if (body.length) {
        const identity = await resolve(JSON.parse(body.toString()));
        check(!res.destroyed && receiptKey(root).equals(key));
        reply = Buffer.from(JSON.stringify(identity));
      } else {
        const token = fresh();
        pending.set(req.socket, { nonce: token, until: Date.now() + timeout });
        reply = Buffer.from(token);
      }
      res.writeHead(200, { "content-length": reply.length, "cache-control": "no-store",
        "x-cam-proof": mac(key, "reply", nonce, reply) });
      res.end(reply);
    } catch {
      req.resume();
      if (!res.headersSent) res.writeHead(403, { connection: "close", "content-length": 0 });
      res.end();
    } finally { clearTimeout(timer); }
  };
}

export async function projectIdentity(port: number, root: string, host: "codex" | "claude" | "antigravity",
    name: string, args: Json, meta: Json | undefined): Promise<ProjectIdentity | null> {
  if (!meta) return null;
  const agent = new Agent({ keepAlive: true, maxSockets: 1 });
  try {
    const owner = host === "claude" ? process.env.CLAUDE_CODE_SESSION_ID : undefined;
    const body = Buffer.from(JSON.stringify({ host, name, args, meta, owner }));
    check(body.length <= limit);
    const key = receiptKey(root), signal = AbortSignal.timeout(timeout);
    let peer: Socket | undefined;
    async function send(nonce: string, bytes: Buffer) {
      const response = await new Promise<IncomingMessage>((accept, reject) => {
        const req = request({ host: "127.0.0.1", port, method: "POST", path, agent, signal, headers: {
          "content-type": "application/json", "content-length": bytes.length,
          ...(!bytes.length && { "x-cam-hello": nonce }),
          "x-cam-proof": mac(key, bytes.length ? "invoke" : "hello", nonce, bytes),
        } }, accept);
        req.on("error", reject);
        req.once("socket", socket => {
          if (peer && peer !== socket) return req.destroy(Error());
          peer = socket;
          req.end(bytes);
        });
      });
      check(response.statusCode === 200);
      const received = await receive(response);
      verify(response.headers["x-cam-proof"], mac(key, "reply", nonce, received));
      return received.toString();
    }
    const nonce = await send(Date.now() + "-" + fresh(), Buffer.alloc(0));
    check(/^[a-f0-9]{32}$/.test(nonce));
    const identity = JSON.parse(await send(nonce, body));
    check(identity.host === host && receiptKey(root).equals(key));
    return identity;
  } catch { return null; }
  finally { agent.destroy(); }
}
