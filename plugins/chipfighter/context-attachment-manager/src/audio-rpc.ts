// Authenticated loopback RPC. Prove the engine knows this MCP's private key
// before sending filenames or host metadata. The second POST must use the
// same socket and consumes a fresh engine nonce even on failure.
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { Agent, request, type IncomingMessage, type ServerResponse } from "node:http";
import type { Socket } from "node:net";
import { audioRpcKey, hasMediaGrants, type audioPublisher, type MediaKind } from "./adapters/codex/audio-announcement.ts";
import { PLUGIN_ID } from "./adapters/codex/install.ts";
import type { Lang } from "./core/lang.ts";
import { duplicateMedia, isMediaFeedback, mediaPrepareMs, type MediaFeedback, type MediaResult } from "./core/media/feedback.ts";
import { THREAD_ID } from "./core/selection.ts";

type Json = Record<string, any>;
type Run = (args: Json, meta: Json) => Promise<MediaResult>;
type Publisher = ReturnType<typeof audioPublisher>;
const paths = { audio: "/__cam/listen", video: "/__cam/view-clip" };
const maxRequest = 64 * 1024, maxReply = 2048, handshakeMs = 5000;
const pending = new WeakMap<Socket, { kind: MediaKind; id: string; nonce: string; until: number }>();

export function listenDeclaration(lang: Lang) {
  return {
    name: "cam_listen",
    title: lang === "zh" ? "试听项目录音" : "Listen to project audio",
    description: lang === "zh"
      ? "试听已授权项目的单声道或立体声 PCM16 WAV。对比时用一次调用，clips 按顺序传 1 至 8 段。当前版用相对路径 file，旧版用 file 加 revision 或单独用 version。start、end 用秒，省略 end 听到结尾。Code Mode 中只输出 text(result.content[0].text)。单凭回执不能判断声音，失败后不要原样重试。"
      : "Listen to authorized mono or stereo PCM16 WAVs. Compare 1 to 8 ordered clips in one call. Set file to a relative path for current audio. For past audio use file with revision or version alone. Use seconds for start and end. Omit end to hear the rest. In Code Mode output only text(result.content[0].text). A receipt alone is not audio. Do not repeat a failed request unchanged.",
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
      ? "按顺序查看已授权项目的 1 至 4 段 MP4。file 用相对路径，start、end 用秒。默认 mode=av 提供带实际 PTS 的帧和对应原声。无音轨用 video，只听用 audio，多音轨用 track 指定流索引。省略 limit 时每段最多 8 帧，按每次 64 帧和 6400 万像素上限自动缩页。翻页仅更新 revision、offset 和 cursor，原先省略的 end、track 等继续省略。Code Mode 中只输出 text(result.content[0].text)。仅有回执不能声称看过或听过，单页不能代表全片，失败后不要原样重试。"
      : "Review 1 to 4 authorized project MP4 clips in order. Use relative file paths and start/end in seconds. Default mode av requests frames with actual PTS and matching audio. Use video for silent clips, audio to listen only. Select a stream index with track for multiple tracks. Omit limit to fit up to 8 frames per clip within 64 frames and 64 million pixels per call. To continue, change only revision, offset and cursor. Keep omitted fields such as end and track omitted. In Code Mode output only text(result.content[0].text). Report only attached coverage. Never infer content from a receipt or repeat a failed request unchanged.",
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
function validateCaller(meta?: Json): asserts meta is Json {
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
}

// These corrections describe the public input schema only. Never reflect a
// supplied value, diagnose a path or check for the existence of a recording.
function argumentIssue(kind: MediaKind, args: Json) {
  const video = kind === "video";
  const fields = video ? ["file","revision","start","end","track","mode","offset","limit","cursor"] :
    ["file","revision","version","start","end"];
  const schema = video ? "videoClips" : "audioClips";
  if (!record(args) || Object.keys(args).length !== 1 || !Array.isArray(args.clips) ||
      !args.clips.length || args.clips.length > (video ? 4 : 8)) return schema;
  for (const c of args.clips) {
    if (!record(c) || !Object.keys(c).every(k => fields.includes(k))) return schema;
    if ("file" in c) {
      check(typeof c.file === "string" && c.file.length <= 2048 && c.file.isWellFormed() &&
        (video ? /\.mp4$/i : /\.wav$/i).test(c.file) &&
        c.file.replace(/^\.[\\/]/, "").split(/[\\/]/).every((s: string) => s && s !== "." && s !== ".." && !/[:\x00-\x1f]/.test(s)));
    }
    if ("version" in c) {
      if (video || "file" in c || "revision" in c || typeof c.version !== "string" ||
          !/^AUD-[a-f0-9]{32}$/.test(c.version)) return "audioChoice";
    } else if (!("file" in c)) return video ? schema : "audioChoice";
    if ("revision" in c && (!Number.isSafeInteger(c.revision) || c.revision < 1)) return "revision";
    if (("start" in c && (!Number.isFinite(c.start) || c.start < 0)) ||
        ("end" in c && (!Number.isFinite(c.end) || c.end <= (c.start ?? 0)))) return "interval";
    if (video) {
      if (("mode" in c && !["av","video","audio"].includes(c.mode)) ||
          (c.mode === "video" && "track" in c) ||
          (c.mode === "audio" && ("offset" in c || "cursor" in c || "limit" in c))) return "videoMode";
      if ("track" in c && (!Number.isSafeInteger(c.track) || c.track < 0)) return "selectTrack";
      if ("offset" in c && (!("revision" in c) || !Number.isSafeInteger(c.offset) || c.offset < 0)) return "videoCursor";
      if (c.offset ? typeof c.cursor !== "string" || !/^[a-f0-9]{32}$/.test(c.cursor) : "cursor" in c) return "videoCursor";
      if ("limit" in c && (!Number.isInteger(c.limit) || c.limit < 1 || c.limit > 64)) return "videoLimit";
    }
  }
}

const guidance = {
  audioClips: ["仅传 clips 数组，包含 1 至 8 段，每段用 file 或 version 指定。",
    "Pass only a clips array of 1 to 8 objects. Use file or version for each clip."],
  videoClips: ["仅传 clips 数组，包含 1 至 4 段，每段用 file 指定 MP4。",
    "Pass only a clips array of 1 to 4 objects, each with an MP4 file."],
  audioChoice: ["当前版用 file，旧版用 file 加 revision 或单独用已保存的 AUD- 版本号 version。",
    "Use file for current audio. For saved audio use file with revision, or the saved AUD- identifier in version alone."],
  revision: ["revision 必须是从 1 开始的整数，读取当前版时省略。",
    "Use a positive integer for revision, starting at 1. Omit it for the current file."],
  interval: ["start 和 end 用秒数，满足 0 ≤ start < end。要读到结尾可省略 end。",
    "Use seconds with 0 <= start < end. Omit end to continue to the end of the file."],
  audioRange: ["所选区间超出录音范围或没有采样。请在录音内选取至少一个采样，或省略 start 和 end 试听整段。",
    "The range is outside the recording or contains no samples. Select at least one sample within the recording or omit start and end for the whole WAV."],
  videoMode: ["mode 可用 av、video 或 audio。video 省略 track，audio 省略 limit、offset 和 cursor。",
    "Use mode av, video or audio. Omit track for video. Omit limit, offset and cursor for audio."],
  videoLimit: ["limit 必须是 1 至 64 的整数，默认 8。", "Use an integer limit from 1 to 64. The default is 8."],
  videoCursor: ["首页省略 offset 和 cursor。翻页时沿用原片段参数，仅更新上一页给出的 revision、offset 和 cursor。",
    "Omit offset and cursor on the first page. To continue, keep the original clip arguments and update only revision, offset and cursor from the previous page."],
  noAudio: ["视频没有音轨。如需看画面，请改用 mode=video 并省略 track。",
    "There is no audio track. For frames only, use mode=video and omit track."],
  selectTrack: ["请用 track 指定有效音频流索引（非负整数）。只看画面可改用 mode=video 并省略 track。",
    "Set track to a valid audio stream index (a nonnegative integer). For frames only, use mode=video and omit track."],
  videoRange: ["请按所选轨道的实际范围调整 start 和 end，确保包含所需帧或采样。更改区间时省略 offset 和 cursor。",
    "Adjust start and end to include frames or samples within the selected tracks. Omit offset and cursor when changing the range."],
  videoPage: ["本页过大。请减小或省略 limit、缩短区间或减少片段数量。",
    "This page is too large. Lower limit or omit it for automatic sizing, shorten the range or request fewer clips."],
  duplicate: duplicateMedia,
};

function feedbackResult(kind: MediaKind, lang: Lang, issue?: MediaFeedback | ReturnType<typeof argumentIssue>) {
  const zh = lang === "zh";
  const unavailable = kind === "video" ? (zh ? "未交付视频片段。" : "No clip was delivered. ") :
    (zh ? "未交付音频，本次无法试听。" : "No audio was delivered. ");
  const correction = issue ? guidance[issue][zh ? 0 : 1] :
    (zh ? "请勿据此判断内容或原样重试。" : "Do not infer the content or repeat this request unchanged.");
  const text = issue === "duplicate" ? correction : unavailable + correction;
  return { isError: issue !== "duplicate", content: [{ type: "text", text }] };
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
    validateCaller(meta);
    check(!argumentIssue(kind, args) && hasMediaGrants(root, kind));
    const result = await run(args, meta);
    check(hasMediaGrants(root, kind));
    // A signed code cannot pass receipt validation on an older client.
    if (result && typeof result === "object") {
      const { feedback } = result;
      check(isMediaFeedback(kind, feedback));
      return reply(challenge.nonce, Buffer.from(feedback));
    }
    check(validReceipt(kind, result));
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
    validateCaller(meta);
    const lease = publisher.current();
    check(lease);
    const issue = argumentIssue(kind, args);
    if (issue) return feedbackResult(kind, lang, issue);
    const body = Buffer.from(JSON.stringify({ args, meta }));
    check(body.length <= maxRequest);
    const { id, key } = lease;
    const signal = AbortSignal.timeout(mediaPrepareMs[kind] + handshakeMs);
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
    check(publisher.current() === lease);
    if (isMediaFeedback(kind, text)) return feedbackResult(kind, lang, text);
    check(validReceipt(kind, text));
    return { isError: false, content: [{ type: "text", text }] };
  } catch {
    return feedbackResult(kind, lang);
  } finally { agent.destroy(); }
}
