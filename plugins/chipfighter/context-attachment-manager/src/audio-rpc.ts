// Authenticated loopback RPC. Prove the engine knows this MCP's private key
// before sending filenames or host metadata. The second POST must use the
// same socket and consumes a fresh engine nonce even on failure.
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { Agent, request, type IncomingMessage, type ServerResponse } from "node:http";
import type { Socket } from "node:net";
import { audioRpcKey, hasMediaGrants, type audioPublisher, type MediaKind } from "./adapters/codex/audio-announcement.ts";
import { PLUGIN_ID } from "./adapters/codex/install.ts";
import type { Lang } from "./core/lang.ts";
import { THREAD_ID } from "./core/selection.ts";

type Json = Record<string, any>;
type Run = (args: Json, meta: Json) => Promise<string | null>;
type Publisher = ReturnType<typeof audioPublisher>;
const paths = { audio: "/__cam/listen", video: "/__cam/view-clip" };
const maxRequest = 64 * 1024, maxReply = 2048, handshakeMs = 5000;
const pending = new WeakMap<Socket, { kind: MediaKind; id: string; nonce: string; until: number }>();

export function listenDeclaration(lang: Lang) {
  return {
    name: "cam_listen",
    title: lang === "zh" ? "试听项目录音" : "Listen to project audio",
    description: lang === "zh"
      ? "试听已授权项目的 WAV。对比时按顺序一次传入所有片段。file 为当前相对路径，旧版用 file 加 revision 或仅用 version。start、end 单位为秒。Code Mode 中只输出 text(result.content[0].text)。单凭回执不能判断声音。"
      : "Listen to authorized project WAVs. Compare clips in order in one call. Use a relative file for current audio, file with revision or version alone for past audio. start and end are seconds. In Code Mode output only text(result.content[0].text). A receipt alone is not audio.",
    inputSchema: { type: "object", additionalProperties: false, required: ["clips"], properties: {
      clips: { type: "array", minItems: 1, maxItems: 8, items: {
        type: "object", additionalProperties: false,
        properties: {
          file: { type: "string", maxLength: 2048 }, revision: { type: "integer", minimum: 1 },
          version: { type: "string", pattern: "^AUD-[a-f0-9]{32}$" },
          start: { type: "number", minimum: 0 }, end: { type: "number", exclusiveMinimum: 0 },
        },
      } },
    } },
    annotations: { readOnlyHint: true },
  };
}

export function viewClipDeclaration(lang: Lang) {
  return {
    name: "cam_view_clip",
    title: lang === "zh" ? "查看项目视频片段" : "Review project video clips",
    description: lang === "zh"
      ? "一次按顺序查看已授权项目的 MP4。file 用相对路径，start、end 用秒。默认 av 提供带实际 PTS 的帧及对应原声。无声用 video，只听用 audio，多音轨用 track 指定流索引。limit 默认每段 8 帧，一次调用共最多 64 帧。翻页保留原区间和轨道，带上 revision、下一页 offset 和 cursor。Code Mode 中只输出 text(result.content[0].text)。仅有回执不能声称看过或听过，单页不能代表全片。"
      : "Review authorized project MP4s together in order. Use relative file paths and start/end in seconds. Default av requests frames with actual PTS and matching original audio. Use video for silent clips, audio to listen only. Select a stream index with track for multiple audio tracks. The limit defaults to 8 frames per clip, with at most 64 frames per call. Keep the interval and track, and pass revision, next offset and cursor to continue. In Code Mode output only text(result.content[0].text). Never claim to see or hear anything from a receipt alone. Report only the coverage received.",
    inputSchema: { type: "object", additionalProperties: false, required: ["clips"], properties: {
      clips: { type: "array", minItems: 1, maxItems: 4, items: {
        type: "object", additionalProperties: false, required: ["file"],
        properties: {
          file: { type: "string", maxLength: 2048 }, revision: { type: "integer", minimum: 1 },
          start: { type: "number", minimum: 0 }, end: { type: "number", exclusiveMinimum: 0 },
          track: { type: "integer", minimum: 0 }, mode: { type: "string", enum: ["av","video","audio"] },
          offset: { type: "integer", minimum: 0 }, limit: { type: "integer", minimum: 1, maximum: 64 },
          cursor: { type: "string", pattern: "^[a-f0-9]{32}$" },
        },
      } },
    } },
    annotations: { readOnlyHint: true },
  };
}

function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Media unavailable");
}
const record = (v: unknown): v is Json => !!v && typeof v === "object" && !Array.isArray(v);
const token = (v: unknown) => typeof v === "string" && /^[\w.:@-]{1,256}$/.test(v);

// Reject ambiguous claims before forwarding. Only the engine can verify
// these against the official route, active rollout and outer tool item.
function validate(kind: MediaKind, args: Json, meta?: Json): asserts meta is Json {
  const turn = meta?.["x-codex-turn-metadata"];
  check(record(meta) && record(turn) && meta.plugin_id === PLUGIN_ID &&
    typeof meta.threadId === "string" && THREAD_ID.test(meta.threadId) &&
    turn.thread_id === meta.threadId && turn.session_id === meta.threadId &&
    token(turn.turn_id) && token(meta.callId) && token(meta.itemId));
  for (const p of [meta, turn]) {
    for (const key of ["forked_from_id", "forked_from_thread_id", "parent_thread_id", "parent_turn_id",
      "subagent_kind", "x-codex-parent-thread-id", "x-openai-subagent", "initiating_agent_path", "turn_trigger",
      "agent_id", "agent_path", "history_base"]) check(p[key] == null);
    for (const key of ["threadId", "thread_id", "sessionId", "session_id"]) check(!(key in p) || p[key] === meta.threadId);
    for (const [key, value] of Object.entries({ turnId: turn.turn_id, turn_id: turn.turn_id, callId: meta.callId,
      call_id: meta.callId, itemId: meta.itemId, item_id: meta.itemId, pluginId: PLUGIN_ID, plugin_id: PLUGIN_ID }))
      check(!(key in p) || p[key] === value);
    check(p.root_turn_id == null || p.root_turn_id === turn.turn_id);
  }
  const video = kind === "video";
  const fields = video ? ["file","revision","start","end","track","mode","offset","limit","cursor"] :
    ["file","revision","version","start","end"];
  check(record(args) && Object.keys(args).length === 1 && Array.isArray(args.clips) &&
    args.clips.length > 0 && args.clips.length <= (video ? 4 : 8));
  for (const c of args.clips) {
    check(record(c) && Object.keys(c).every(k => fields.includes(k)));
    if ("version" in c) {
      check(!("file" in c) && !("revision" in c) && typeof c.version === "string" && /^AUD-[a-f0-9]{32}$/.test(c.version));
    } else {
      check(typeof c.file === "string" && c.file.length <= 2048 && c.file.isWellFormed() &&
        (video ? /\.mp4$/i : /\.wav$/i).test(c.file) &&
        c.file.replace(/^\.[\\/]/, "").split(/[\\/]/).every((s: string) => s && s !== "." && s !== ".." && !/[:\x00-\x1f]/.test(s)));
      check(!("revision" in c) || (Number.isSafeInteger(c.revision) && c.revision >= 1));
    }
    check(!("start" in c) || (Number.isFinite(c.start) && c.start >= 0));
    check(!("end" in c) || (Number.isFinite(c.end) && c.end > (c.start ?? 0)));
    if (video) {
      check(!("mode" in c) || ["av","video","audio"].includes(c.mode));
      check(!("track" in c) || (c.mode !== "video" && Number.isSafeInteger(c.track) && c.track >= 0));
      check(!("offset" in c) || (c.mode !== "audio" && "revision" in c && Number.isSafeInteger(c.offset) && c.offset >= 0));
      check(c.offset ? typeof c.cursor==="string" && /^[a-f0-9]{32}$/.test(c.cursor) : !("cursor" in c));
      check(!("limit" in c) || (c.mode !== "audio" && Number.isInteger(c.limit) && c.limit >= 1 && c.limit <= 64));
    }
  }
}

function mac(kind: MediaKind, key: Buffer, phase: string, nonce: string, body: Buffer) {
  const domain = kind === "video" ? "CAM_VIEW_CLIP_V1" : "CAM_LISTEN_V1";
  return createHmac("sha256", key).update(domain + "\n" + phase + "\n" + nonce + "\n").update(body).digest();
}
function verify(proof: unknown, expected: Buffer) {
  check(typeof proof === "string" && /^[a-f0-9]{64}$/.test(proof) && timingSafeEqual(Buffer.from(proof, "hex"), expected));
}
async function bounded(message: IncomingMessage, limit: number) {
  const size = Number(message.headers["content-length"]);
  check(Number.isSafeInteger(size) && size >= 0 && size <= limit && !message.headers["transfer-encoding"]);
  const chunks: Buffer[] = [];
  let n = 0;
  for await (const chunk of message) {
    n += chunk.length;
    check(n <= size);
    chunks.push(chunk);
  }
  check(n === size && message.complete);
  return Buffer.concat(chunks);
}

function validReceipt(kind: MediaKind, result: unknown): result is string {
  if (typeof result !== "string" || Buffer.byteLength(result) > maxReply) return false;
  if (kind === "audio") return !/[\\/\x00-\x1f]|\.wav\b/i.test(result) &&
    result.match(/CAM-AUDIO-[0-9a-f]{32}\b/g)?.length === 1;
  // No filenames, paths, control characters or additional references.
  const marker = /\bCAM-VIDEO-[0-9a-f]{32}\b/;
  const details = result.replace(marker, "");
  // Very short intervals can format as e.g. 1e-7 seconds.
  return details !== result && !/[^a-zA-Z0-9 #,\[\]().]|\.(?! |$|\d)/.test(details.replace(/\de-\d+/g, "0"));
}

export function handleAudioRpc(req: IncomingMessage, res: ServerResponse, root: string, run: Run) {
  return handleRpc("audio", req, res, root, run);
}
export function handleVideoRpc(req: IncomingMessage, res: ServerResponse, root: string, run: Run) {
  return handleRpc("video", req, res, root, run);
}
async function handleRpc(kind: MediaKind, req: IncomingMessage, res: ServerResponse, root: string, run: Run): Promise<void> {
  const challenge = pending.get(req.socket);
  pending.delete(req.socket);
  try {
    const h = req.headers, id = h["x-cam-listener"];
    check(req.method === "POST" && req.url === paths[kind] && req.socket.remoteAddress === "127.0.0.1" &&
      h.host === "127.0.0.1:" + req.socket.localPort && h.origin === undefined && h["sec-fetch-site"] === undefined &&
      h["content-type"] === "application/json" && typeof id === "string");
    const timer = setTimeout(() => req.destroy(), handshakeMs).unref();
    let body: Buffer;
    try { body = await bounded(req, maxRequest); } finally { clearTimeout(timer); }
    const key = audioRpcKey(root, id, kind);
    const reply = (nonce: string, bytes: Buffer) => {
      res.writeHead(200, { "content-length": bytes.length, "cache-control": "no-store",
        "x-cam-proof": mac(kind, key, "reply", nonce, bytes).toString("hex") });
      res.end(bytes);
    };
    if (!body.length) {
      const hello = h["x-cam-hello"];
      check(typeof hello === "string" && /^\d{13}-[0-9a-f]{32}$/.test(hello) &&
        Math.abs(Date.now() - Number(hello.slice(0, 13))) <= handshakeMs);
      verify(h["x-cam-proof"], mac(kind, key, "hello", hello, body));
      check(kind === "audio" || hasMediaGrants(root, kind));
      const nonce = randomBytes(16).toString("hex");
      pending.set(req.socket, { kind, id, nonce, until: Date.now() + handshakeMs });
      return reply(hello, Buffer.from(nonce));
    }
    check(challenge && challenge.kind === kind && challenge.id === id && challenge.until >= Date.now());
    verify(h["x-cam-proof"], mac(kind, key, "invoke", challenge.nonce, body));
    const { args, meta } = JSON.parse(body.toString());
    validate(kind, args, meta);
    check(hasMediaGrants(root, kind));
    const result = await run(args, meta);
    check(validReceipt(kind, result) && hasMediaGrants(root, kind));
    reply(challenge.nonce, Buffer.from(result));
  } catch {
    req.resume();
    if (!res.headersSent) res.writeHead(403, { connection: "close", "content-length": 0 });
    res.end();
  }
}

export function callListen(port: number, publisher: Publisher, lang: Lang, args: Json, meta?: Json) {
  return callRpc("audio", port, publisher, lang, args, meta);
}
export function callViewClip(port: number, publisher: Publisher, lang: Lang, args: Json, meta?: Json) {
  return callRpc("video", port, publisher, lang, args, meta);
}
async function callRpc(kind: MediaKind, port: number, publisher: Publisher, lang: Lang,
    args: Json, meta?: Json): Promise<Json> {
  const agent = new Agent({ keepAlive: true, maxSockets: 1 });
  try {
    check(publisher.kind === kind);
    validate(kind, args, meta);
    const body = Buffer.from(JSON.stringify({ args, meta }));
    check(body.length <= maxRequest);
    const lease = publisher.current();
    check(lease);
    const { id, key } = lease;
    const signal = AbortSignal.timeout(25_000);
    let peer: Socket | undefined;
    async function send(nonce: string, data: Buffer) {
      const response = await new Promise<IncomingMessage>((resolve, reject) => {
        const req = request({ host: "127.0.0.1", port, method: "POST", path: paths[kind], agent, signal, headers: {
          "content-type": "application/json", "content-length": data.length, "x-cam-listener": id,
          ...(!data.length && { "x-cam-hello": nonce }),
          "x-cam-proof": mac(kind, key, data.length ? "invoke" : "hello", nonce, data).toString("hex"),
        } }, resolve);
        req.on("error", reject);
        req.once("socket", socket => {
          if (peer && peer !== socket) { req.destroy(Error()); return; }
          peer = socket;
          req.end(data);
        });
      });
      check(response.statusCode === 200);
      const bytes = await bounded(response, maxReply);
      verify(response.headers["x-cam-proof"], mac(kind, key, "reply", nonce, bytes));
      return bytes.toString();
    }
    const nonce = await send(Date.now() + "-" + randomBytes(16).toString("hex"), Buffer.alloc(0));
    check(/^[a-f0-9]{32}$/.test(nonce) && publisher.current() === lease);
    const text = await send(nonce, body);
    check(validReceipt(kind, text) && publisher.current() === lease);
    return { isError: false, content: [{ type: "text", text }] };
  } catch {
    const text = kind === "video" ? (lang === "zh" ? "未交付视频片段。请勿据此判断画面或声音。" :
      "No clip was delivered. Do not infer what it shows or sounds like.") :
      lang === "zh" ? "未交付音频，本次无法试听。请勿据此判断声音。" :
      "No audio was delivered. Listening is unavailable. Do not infer how it sounds.";
    return { isError: true, content: [{ type: "text", text }] };
  } finally { agent.destroy(); }
}
