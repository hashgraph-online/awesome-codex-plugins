// A managed socket carries one native Codex turn. The server owns the prefix.
// A new turn must start from a full request so the ordinary CAM rules can run.
import { createHash } from "node:crypto";
import type { Duplex } from "node:stream";
import { Transform } from "node:stream";
import { setTimeout as sleep } from "node:timers/promises";
import { WsDecoder, wsFrame, wsFrameAsync } from "../../core/engine/ws-frames.ts";
import { requestLimit } from "../../core/engine/request-body.ts";
import { requestUsage, type RequestUsage } from "../../core/engine/request-usage.ts";
import { hasUnsafeInteger } from "../../core/engine/transport.ts";
import { findImages } from "../protocols/openai-responses/images.ts";
import { applyHandoff, type Offer } from "../protocols/handoff.ts";
import { groupOriginals, needsFullMedia, SAME_SIZE } from "./ws-images.ts";
import { imageSizesOf } from "./engine.ts";
import { batchFingerprint, mayDisplayImage, rewriteWsPayload, stillSelected, type WsContext, type WsPrefix } from "./ws-input.ts";
import type { WsAttempt } from "./ws-recovery.ts";

type Json = Record<string, any>;
// The synthetic test launcher may supply a transform for its own fixtures.
// The ordinary proxy only ever switches transport, never the original pixels.
// A group boundary is valid only for the final image part of a group. It
// cannot clear the guard for earlier images in the same tool output.
// A separate experimental permission applies only to neighbours INSIDE
// one verified tool output. It never separates parallel calls or frames.
type TrialResult = boolean | { ends?: WeakSet<object>; batches?: WeakSet<object> };
export type WsPreview = (body: Json, generated: WeakSet<object>, previous?: ToolImage) => TrialResult | Promise<TrialResult>;
type Context = Omit<WsContext, "turnId" | "calls" | "generated" | "featureAfterTools"> & Omit<WsAttempt, "fallback"> & {
  // Only isolated benchmarks override the normal grouping policy.
  transportTrial?: boolean;
  onUsage?: (usage: RequestUsage) => void;
  handoff?: (turnId: string, json: Json, delta: boolean, available: number) => Promise<Offer | null>;
  rebaseFirstImage?: boolean; guardToolImages?: boolean; preview?: WsPreview;
};
type ToolImage = { width: number; height: number; contentId: string };
type Completion = { id: string; calls: string[]; prefix?: WsPrefix; lastImage?: ToolImage };
type Flight = { warmup: boolean; prefix?: WsPrefix; calls: Set<string>; message: boolean; id?: string; visual?: boolean; lastImage?: ToolImage; delivered?: () => void; usage?: RequestUsage };
const id = (value: unknown): value is string => typeof value === "string" && value.length > 0 && value.length < 512;
// A reconnect can carry the entire turn. Allow the #33 eight-image input
// (21.45 MB of Base64) while still bounding both directions independently.
const INPUT_LIMIT = 32 * 1024 ** 2;
const OUTPUT_LIMIT = 16 * 1024 ** 2;

export class WsTurn {
  private streamId?: string;
  private sentImages = false;
  private completed?: Completion;
  private flight?: Flight;
  private ctx: Context;
  constructor(ctx: Context) { this.ctx = ctx; }

  // A prewarm has no task data. Only a previously submitted image can
  // require reconstruction of result boundaries during HTTP fallback.
  get imageTurn() {
    return this.sentImages ? this.completed?.prefix?.turnId : undefined;
  }

  get busy() {
    return !!(this.flight || this.completed?.prefix);
  }

  checkSelection() {
    const prefix = this.flight?.prefix;
    if (prefix && !stillSelected(this.ctx, prefix)) throw new Refusal("selection changed");
  }

  private checkStream(value: unknown) {
    if (value == null) return;
    if (!id(value) || (this.streamId && this.streamId !== value)) throw Error("unexpected stream id");
    this.streamId = value;
  }

  async prepare(data: Buffer) {
    if (this.flight) throw Error("concurrent request");
    const text = data.toString("utf8");
    const j = JSON.parse(text);
    const meta = j?.client_metadata;
    if (j?.type !== "response.create" || !Array.isArray(j.input) || meta?.thread_id !== this.ctx.threadId ||
        hasUnsafeInteger(text)) throw Error("unsupported request");
    const turn = meta["x-codex-turn-metadata"] ? JSON.parse(meta["x-codex-turn-metadata"]) : {};
    if ([turn.thread_id, meta.session_id, turn.session_id].some(v => v != null && v !== this.ctx.threadId) ||
        turn.forked_from_thread_id || turn.parent_thread_id || turn.subagent_kind) throw Error("thread changed");
    this.checkStream(j.stream_id);
    const prev = this.completed;
    if (j.previous_response_id != null && (!prev || j.previous_response_id !== prev.id)) throw Error("unknown response");
    const flight: Flight = { warmup: j.generate === false, calls: new Set(), message: false };
    if (flight.warmup) {
      if (prev || j.input.length || j.previous_response_id != null) throw new Refusal("unexpected warmup");
      this.flight = flight;
      return { data, stats: { frame: "warmup" } as Json };
    }
    const turnId = meta.turn_id;
    if (!id(turnId) || !/^[\w.-]{1,128}$/.test(turnId) || (turn.turn_id && turn.turn_id !== turnId)) throw Error("missing turn");
    const delta = !!(j.previous_response_id && prev?.prefix);
    // The CLI can link its first full input to the empty prewarm response.
    const warm = !!j.previous_response_id && !delta;
    const source = warm ? { ...j, previous_response_id: undefined } : j;
    const production = !this.ctx.transportTrial;
    if (production && needsFullMedia(j.input)) throw new Refusal("media requires HTTP");
    const generated = !production && this.ctx.preview ? new WeakSet<object>() : undefined;
    const ctx = { ...this.ctx, featureAfterTools: !this.ctx.rebaseFirstImage, generated, turnId, calls: delta ? prev?.calls : undefined };
    const rewrite = () => rewriteWsPayload(source, ctx, delta ? prev?.prefix : undefined);
    let out = rewrite();
    let waited = 0;
    while (!out.ok && out.reason === "rollout pending" && waited < 400) {
      await sleep(40); waited += 40;
      out = rewrite();
    }
    if (!out.ok) {
      if (out.batch && production) {
        // A rollover and a same-size collision can coincide. Don't retry
        // a group whose originals already require the HTTP path.
        const group = groupOriginals(j.input, findImages(j.input));
        if ("reason" in group) throw new Refusal(group.reason);
        throw new Refusal(out.reason, out.batch);
      }
      throw new Refusal(out.reason);
    }
    if (!prev?.prefix && this.ctx.expectedBatch && batchFingerprint(out.prefix) !== this.ctx.expectedBatch) {
      throw new Refusal("screenshot replay mismatch");
    }
    // Only the HTTP-order control places a new feature note before the
    // current prompt. It needs a full input to insert that note safely.
    if (this.ctx.rebaseFirstImage && delta && out.report.featureAt !== undefined) {
      throw new Refusal("first image needs full input");
    }
    flight.prefix = out.prefix;
    const offer = await this.ctx.handoff?.(turnId, j, delta, Math.min(requestLimit(true), INPUT_LIMIT) - data.length);
    const transfer = offer && applyHandoff("codex", out.json.input, offer, delta ? prev!.calls : undefined);
    const sent = transfer ? { ...out.json, input: transfer.list } : out.json;
    if (transfer) out.report.handoff = { images: transfer.images };
    if (transfer && !delta) flight.delivered = offer?.delivered;
    if (warm) sent.previous_response_id = j.previous_response_id;
    const previous = delta ? prev?.lastImage : undefined;
    const preview = generated && out.report.images ? await this.ctx.preview!(sent, generated, previous) : false;
    const ends = typeof preview === "object" ? preview.ends : undefined;
    const refs = findImages(sent.input);
    let grouped = false;
    if (production) {
      const plan = groupOriginals(sent.input, refs);
      if ("reason" in plan) throw new Refusal(plan.reason);
      grouped = plan.input !== sent.input;
      sent.input = plan.input;
    } else if (this.ctx.guardToolImages) {
      // A reconnect replays the selected input from scratch. A text-only
      // continuation does not break adjacency between two tool images.
      let last = previous, lastItem = -1;
      const batches = typeof preview === "object" ? preview.batches : undefined;
      for (const ref of refs) {
        const item = sent.input[ref.item];
        if (item.type !== "function_call_output" && item.type !== "custom_tool_call_output") continue;
        const { width, height, contentId } = ref;
        if (!width || !height) throw new Refusal("unknown tool image dimensions");
        if (last && last.width === width && last.height === height && last.contentId !== contentId &&
            !(lastItem === ref.item && batches?.has(item)))
          throw new Refusal("same-size tool images require HTTP");
        lastItem = ref.item;
        last = ends && ref.part !== null && ends.has(item.output[ref.part]) ? undefined : { width, height, contentId };
      }
      flight.lastImage = last;
    }
    const encoded = out.changed || grouped || preview || transfer ? Buffer.from(JSON.stringify(sent)) : data;
    if (transfer && encoded.length > Math.min(INPUT_LIMIT, requestLimit(true))) throw new Refusal("handoff needs full input");
    const wireImages = refs.length;
    this.sentImages ||= wireImages > 0;
    flight.usage = requestUsage(out.report, data.length, encoded.length);
    this.flight = flight;
    const stats: Json = { frame: "input", turnId, delta, waited, images: out.report.images, decodedBytes: data.length,
      wireImages, ...(preview === true ? { canvas: true } : {}),
      rewrite: { ...out.report, decodedAfter: encoded.length,
        ...(preview ? { sentImageHashes: refs.map(r => r.contentId.slice(0, 16)) } : {}) },
      ...(!delta ? { imageSizes: imageSizesOf(j.input) } : {}) };
    return { data: encoded, stats };
  }

  // Observe completed events without retaining the response text. Stream all
  // server frames unchanged. Close only at a completed response boundary.
  observe(data: Buffer): boolean {
    const e = JSON.parse(data.toString("utf8"));
    const f = this.flight;
    if (!f) return false;
    this.checkStream(e.stream_id);
    this.checkStream(e.response?.stream_id);
    const item = (v: Json) => {
      if ((v?.type === "custom_tool_call" || v?.type === "function_call") && id(v.call_id)) {
        f.calls.add(v.call_id);
        // End before the first likely image, while the client runs the tool.
        // The new full input then uses the same note placement as HTTP.
        // A missed prediction is handled in prepare, before any image is sent.
        if (this.ctx.rebaseFirstImage && !this.sentImages && !f.prefix?.features &&
            !f.prefix?.attemptedImage && mayDisplayImage(v)) f.visual = true;
      }
      if (v?.type === "message" && v.role === "assistant" && v.phase !== "commentary") f.message = true;
    };
    const responseId = e.response_id ?? e.response?.id;
    if (responseId != null && /^response\./.test(e.type)) {
      if (!id(responseId) || (f.id && f.id !== responseId)) throw Error("unexpected response id");
      f.id = responseId;
    }
    if (f.warmup && (e.type === "response.output_item.added" || e.type === "response.output_item.done" ||
        e.response?.output?.length)) throw Error("nonempty warmup");
    if (e.type === "response.output_item.done") item(e.item);
    if (e.type === "response.completed") {
      const r = e.response;
      if (!id(r?.id) || (f.id && f.id !== r.id) || (r.status && r.status !== "completed")) throw Error("invalid completion");
      if (Array.isArray(r.output)) r.output.forEach(item);
      f.delivered?.();
      if (f.prefix && !this.completed?.prefix) this.ctx.recovered?.();
      this.completed = { id: r.id, calls: [...f.calls], prefix: f.prefix, lastImage: f.lastImage };
      this.flight = undefined;
      if (f.usage) this.ctx.onUsage?.(f.usage);
      return !f.warmup && ((!f.calls.size && f.message) || !!f.visual);
    }
    return false;
  }
}

class Refusal extends Error {
  readonly batch?: string;
  constructor(reason: string, batch?: string) {
    super(reason);
    this.batch = batch;
  }
}

// The client's compressor and our encoder have different histories. Decode
// every data message once and always remask on the hop to the provider.
export function negotiation(header: string, key: string, offer = "") {
  const lines = header.split("\r\n");
  const values = (name: string) => lines.filter(l => l.toLowerCase().startsWith(name + ":")).map(l => l.slice(name.length + 1).trim());
  const expected = createHash("sha1").update(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest("base64");
  if (values("sec-websocket-accept").join() !== expected || values("upgrade").join().toLowerCase() !== "websocket" ||
      !values("connection").join().toLowerCase().split(",").some(v => v.trim() === "upgrade")) throw Error("bad handshake");
  const extensions = values("sec-websocket-extensions").join(",").toLowerCase();
  const [name, ...params] = extensions.split(";").map(v => v.trim());
  const pmd = offer.toLowerCase().split(",").find(v => v.split(";")[0].trim() === "permessage-deflate");
  if (extensions && (!pmd || name !== "permessage-deflate")) throw Error("unsupported extension");
  const attrs = new Map<string,string>();
  for (const p of params) {
    if (!/^(client|server)_(no_context_takeover|max_window_bits=(?:9|1[0-5]))$/.test(p)) throw Error("unsupported compression");
    const [k,v] = p.split("=");
    if (attrs.has(k)) throw Error("duplicate parameter");
    attrs.set(k,v ?? "");
  }
  if (attrs.has("client_max_window_bits") && !pmd?.includes("client_max_window_bits")) throw Error("unoffered window");
  const direction = (side: string) => ({ deflate: !!extensions, windowBits: Number(attrs.get(side + "_max_window_bits") ?? 15),
    noContext: attrs.has(side + "_no_context_takeover"), masked: side === "client", maxBytes: side === "client" ? Math.min(requestLimit(true), INPUT_LIMIT) : OUTPUT_LIMIT });
  return { client: direction("client"), server: direction("server") };
}

type Bridge = Context & WsAttempt & { observeInput?: (json: string) => void; key: string; offer?: string; log: (stats: Json) => void };
export function manageSocket(client: Duplex, socket: Duplex, head: Buffer, ctx: Bridge) {
  const turn = new WsTurn(ctx);
  let header = Buffer.alloc(0) as Buffer;
  let down: WsDecoder | undefined;
  let ended = false, passthrough = false, cannotExtend = false, closePending = false;
  let up: Transform | undefined;
  let partialUpload = head.length > 0;
  const stop = (error: unknown) => {
    if (ended) return;
    ended = true;
    ctx.log({ frame: "fallback", reason: error instanceof Refusal ? error.message : "unsupported websocket" });
    ctx.fallback(error instanceof Refusal && error.message === SAME_SIZE ? turn.imageTurn : undefined,
      error instanceof Refusal ? error.batch : undefined);
    socket.destroy();
    client.destroy();
  };
  const start = (negotiated: ReturnType<typeof negotiation>) => {
    const decoder = new WsDecoder(negotiated.client);
    down = new WsDecoder(negotiated.server);
    const forward = async (stream: Transform, chunk: Buffer) => {
      const messages = await decoder.pushAsync(chunk);
      partialUpload = !decoder.atBoundary;
      for (const m of messages) {
        if (ended || client.destroyed || socket.destroyed) return;
        if (m.opcode >= 8) {
          const frame = wsFrame(m.opcode, m.data, { masked: true });
          ctx.log({ frame: "control", upBytes: frame.length });
          stream.push(frame);
          continue;
        }
        if (cannotExtend || closePending) throw new Refusal("full restart required");
        if (m.opcode !== 1) throw Error("not text");
        const { data, stats } = await turn.prepare(m.data);
        if (ended || client.destroyed || socket.destroyed) return;
        if (data.length > negotiated.client.maxBytes) throw Error("oversize");
        const out = await wsFrameAsync(1, data, { masked: true, deflate: m.compressed, windowBits: negotiated.client.windowBits });
        if (ended || client.destroyed || socket.destroyed) return;
        if (cannotExtend || closePending) throw new Refusal("full restart required");
        // Selection can change while a large image waits in the zlib queue.
        turn.checkSelection();
        if (stats.frame === "input") ctx.observeInput?.(data.toString("utf8"));
        ctx.log({ ...stats, requestBytes: m.bytes, upBytes: out.length });
        stream.push(out);
      }
    };
    up = new Transform({ transform(chunk, _, done) {
      forward(this, chunk).then(() => done(), done);
    }});
    up.on("error", stop);
    if (head.length) client.unshift(head);
    client.pipe(up).pipe(socket);
  };
  const response = new Transform({ transform(chunk: Buffer, _, done) {
    if (passthrough) return done(null, chunk);
    if (ended) return done();
    try {
      if (!down) {
        header = Buffer.concat([header, chunk]);
        const at = header.indexOf("\r\n\r\n");
        if (at > 65536 || (at < 0 && header.length > 65536)) throw Error("bad headers");
        if (at < 0) return done();
        const status = header.toString("latin1", 0, at);
        if (!/^HTTP\/1\.1 101\b/.test(status)) { passthrough = true; return done(null, header); }
        start(negotiation(status, ctx.key, ctx.offer));
        this.push(header.subarray(0, at + 4));
        chunk = header.subarray(at + 4);
        header = Buffer.alloc(0);
      }
      // Never cut off provider output if its format changes. Disable new
      // requests on this connection, so the next attempt can use full HTTP.
      try {
        for (const m of down!.push(chunk)) {
          if (m.opcode === 8) { passthrough = true; cannotExtend = true; break; }
          if (m.opcode === 1 && turn.observe(m.data)) closePending = true;
        }
      } catch {
        ctx.fallback();
        cannotExtend = passthrough = true;
        ctx.log({ frame: "observe-fallback", reason: "unsupported response" });
      }
      if (chunk.length) this.push(chunk);
      if (closePending && !passthrough && down!.atBoundary) {
        ended = true;
        ctx.log({ frame: "complete" });
        const close = Buffer.from([3, 232]); // 1000, normal closure
        this.push(wsFrame(8, close, { masked: false }));
        up?.unpipe(socket);
        socket.end(wsFrame(8, close, { masked: true }));
        setTimeout(() => { if (!socket.destroyed) socket.destroy(); }, 3000).unref();
      }
      done();
    } catch (e) { done(e as Error); }
  }});
  response.on("error", stop);
  client.once("close", () => { up?.destroy(); response.destroy(); });
  socket.pipe(response).pipe(client);
  // During engine replacement, an idle prewarm may be closed. Protect
  // uploads, active tool chains, time spent waiting for a model and EOF drain.
  return () => !!(partialUpload || up?.writableLength || turn.busy ||
    (down && !down.atBoundary) || client.writableLength || response.readableLength);
}
