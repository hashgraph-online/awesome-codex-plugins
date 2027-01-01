// The server owns this socket's prefix. Only a verified text exchange
// can cross a user turn without a full replay.
import { isCompactionItem } from "../protocols/openai-responses/compaction.ts";
import { createHash } from "node:crypto";
import type { Duplex } from "node:stream";
import { Transform, Writable } from "node:stream";
import { setTimeout as sleep } from "node:timers/promises";
import { isMainThread } from "node:worker_threads";
import { WsDecoder, wsFrame, wsFrameAsync } from "../../core/engine/ws-frames.ts";
import { requestLimit } from "../../core/engine/request-body.ts";
import { requestUsage, type RequestUsage } from "../../core/engine/request-usage.ts";
import { completedResponse, completedUsage, observeResponseBody, parseResponseObject, type ResponseUsage } from "../../core/engine/response-usage.ts";
import { callProof, type AudioPrefix, type WsAudio, type WsAudioEdit } from "./audio-ws.ts";
import { hasUnsafeInteger } from "../../core/engine/transport.ts";
import { findImages } from "../protocols/openai-responses/images.ts";
import { applyHandoff, type Offer } from "../protocols/handoff.ts";
import { groupOriginals, needsFullMedia, SAME_SIZE } from "./ws-images.ts";
import { imageSizesOf } from "./engine.ts";
import { directOwner, nativeOwner } from "./native-boundary.ts";
import { batchFingerprint, mayDisplayImage, rewriteWsPayload, sameSelection, stillReadable, stillSelected, textAnswer, type WsContext, type WsPrefix } from "./ws-input.ts";
import type { ForkChannel, ForkOpening } from "./fork-channel.ts";
import type { WsAttempt } from "./ws-recovery.ts";
import { forkBase, forkItem, rememberForkBase, type ForkDigest } from "./ws-fork.ts";
import { replayTarget, WS_INPUT_LIMIT as INPUT_LIMIT } from "./replay.ts";
import { readLargeReplay } from "./request-reader.ts";
import { withHistoryCache } from "./thread-index.ts";
import { ActiveRollout } from "./active-rollout.ts";

type Json = Record<string, any>;
function audioReceipts(input: Json[]) {
  const hash = createHash("sha256");
  for (const item of input) if (Array.isArray(item.output)) {
    item.output.forEach((p: Json, pos: number) => {
      if (p?.type === "input_audio") hash.update(JSON.stringify([item.id, item.call_id, pos, p]));
    });
  }
  return hash.digest("hex");
}
// The synthetic test launcher may supply a transform for its own fixtures.
// The ordinary proxy only ever switches transport, never the original pixels.
// A group boundary is valid only for the final image part of a group. It
// cannot clear the guard for earlier images in the same tool output.
// A separate experimental permission applies only to neighbours INSIDE
// one verified tool output. It never separates parallel calls or frames.
type TrialResult = boolean | { ends?: WeakSet<object>; batches?: WeakSet<object> };
export type WsPreview = (body: Json, generated: WeakSet<object>, previous?: ToolImage) => TrialResult | Promise<TrialResult>;
type Context = Omit<WsContext, "turnId" | "calls" | "forkOutput" | "generated" | "featureAfterTools"> & Omit<WsAttempt, "fallback"> & {
  // Only isolated benchmarks override the normal grouping policy.
  transportTrial?: boolean;
  workerFork?: ForkChannel;
  recovering?: () => boolean;
  onUsage?: (usage: RequestUsage) => void;
  onResponseUsage?: (inputSeq: number, usage: ResponseUsage) => void;
  audioHttp?: (turnId: string, request: Json) => boolean | Promise<boolean>;
  audioWs?: WsAudio;
  audioUsage?: (counts: { inputTokens: number | null; cachedTokens: number | null }) => void;
  projectTurn?: (turnId: string) => void;
  handoff?: (turnId: string, json: Json, delta: boolean, available: number) => Promise<Offer | null>;
  handoffLive?: () => boolean;
  rebaseFirstImage?: boolean; guardToolImages?: boolean; preview?: WsPreview;
};
type ToolImage = { width: number; height: number; contentId: string };
type Completion = { id: string; calls: string[]; prefix?: WsPrefix; lastImage?: ToolImage; audio?: AudioPrefix; forkOutput?: ForkDigest };
type Flight = { warmup: boolean; prefix?: WsPrefix; calls: Set<string>; message: boolean; id?: string; visual?: boolean; lastImage?: ToolImage; delivered?: () => void; usage?: RequestUsage; answer?:string;
  handoff?: Pick<Offer, "valid">;
  meter?: { inputSeq?: number; created?: boolean };
  forkDone?: ForkDigest;
  baseInstructionDigest?: string;
  audio?:Omit<WsAudioEdit,"raw"|"counts"|"commit"> & {commit?:()=>boolean; pending?:boolean; created?:boolean; doneCall?:string} };
const id = (value: unknown): value is string => typeof value === "string" && value.length > 0 && value.length < 512;

// Recent Codex versions prime a socket with the model's developer
// instructions. No conversation item, tool output or attachment may
// bypass the full request checks through a generate:false prewarm.
function baseInstructions(input: Json[], turn: Json, meta: Json) {
  if (input.length !== 1 || turn.request_kind !== "prewarm" || turn.turn_id !== "" || meta.turn_id !== "") return false;
  return baseInstruction(input[0]);
}

function baseInstruction(item: Json) {
  const tag=item?.internal_chat_message_metadata_passthrough;
  const part=item?.content?.[0];
  return item?.type==="message" && item.role==="developer" && id(item.id) &&
    Object.keys(item).length===5 && Array.isArray(item.content) && item.content.length===1 &&
    part?.type==="input_text" && typeof part.text==="string" && part.text.length<=128*1024 &&
    Object.keys(part).length===2 && tag && Object.keys(tag).length===1 &&
    Array.isArray(tag.content_item_kinds) && tag.content_item_kinds.length===1 &&
    tag.content_item_kinds[0]==="model.base_instructions";
}

function invalidResponseEvent(e: Json) {
  const completed = e.type === "response.completed";
  return typeof e.type !== "string" || /(?:^|\.)(?:failed|incomplete|cancelled|canceled|error)$/.test(e.type) ||
    e.error != null || e.incomplete_details != null || e.response?.error != null ||
    e.response?.incomplete_details != null || (e.response_id != null && e.response?.id != null &&
    e.response_id !== e.response.id) || [e.status, e.response?.status].some(status => status != null &&
    (completed ? status !== "completed" : status !== "in_progress" && status !== "queued"));
}

// Only the terminal event needs strict UTF-8, duplicate-key and numeric
// checks. Apply the HTTP JSON bound to the already decoded WS frame.
function frameUsage(data: Buffer) {
  const meter = observeResponseBody("application/json", {
    accept() {}, json: event => completedUsage(event.response), finish: () => undefined,
  }, String(data.length));
  meter?.push(data);
  return meter?.finish();
}

// A reconnect can carry the entire turn. Allow the #33 eight-image input
// (21.45 MB of Base64) while still bounding both directions independently.
const OUTPUT_LIMIT = 16 * 1024 ** 2;

// Keep the ordinary limit on every upstream frame. For a managed client
// only, allow one extra input budget pending proof of matching omissions.
function historyCeiling(limit: number, trial?: boolean) {
  return !trial && limit === INPUT_LIMIT && !process.env.CAM_MAX_BODY_MIB?.trim() ? limit * 2 : limit;
}

const forkOpeningLimit = () => Math.min(requestLimit(true),256 * 1024 ** 2);

export class WsTurn {
  private readonly page: ActiveRollout;
  private readonly channel?: ForkChannel;
  close() { this.page.close(); this.channel?.close(); }
  private streamId?: string;
  private sentImages = false;
  private completed?: Completion;
  private flight?: Flight;
  private audioFailed = false;
  private audioIds = new Set<string>();
  private forkIds?: Set<string>;
  private ctx: Context;
  constructor(ctx: Context) {
    this.ctx = ctx;
    this.page = ctx.verifiedFork || ctx.workerFork ? new ActiveRollout() : ActiveRollout.forSession(ctx.sessionsDir,ctx.threadId);
    this.channel=ctx.workerFork;
  }

  // A prewarm has no task data. Only a previously submitted image can
  // require reconstruction of result boundaries during HTTP fallback.
  get imageTurn() {
    return this.sentImages ? this.completed?.prefix?.turnId : undefined;
  }

  get busy() {
    return !!(this.flight || (this.completed?.prefix && !this.completed.prefix.text?.answer));
  }

  checkSelection() {
    if (this.channel) {
      if (!this.flight?.prefix) return;
      const prefix=this.flight.prefix;
      return this.channel.check().then(()=>{
        if (this.flight?.prefix !== prefix || !sameSelection(this.ctx,prefix)) throw new Refusal("selection changed");
      });
    }
    // Revalidate in a fresh request scope after encoding. The read-only
    // handle can be reused, never the snapshot from prepareInput.
    return withHistoryCache(() => this.verifySelection(), this.page);
  }

  private verifySelection() {
    const prefix = this.flight?.prefix;
    if (prefix && !stillSelected(this.ctx, prefix)) throw new Refusal("selection changed");
    if (prefix && !stillReadable(this.ctx, prefix)) throw new Refusal("image reader changed");
    const flight = this.flight;
    if (flight?.handoff) {
      // A source decision can change while the compressor is busy even
      // though the receiving session and its local selection are unchanged.
      if (this.ctx.handoffLive?.() === false || flight.handoff.valid?.() !== true)
        throw new Refusal("handoff changed");
      delete flight.handoff;
    }
    const audio = this.flight?.audio;
    if (audio?.commit) {
      if (!audio.commit()) throw new Refusal("audio permission changed");
      delete audio.commit;
    }
  }

  private checkStream(value: unknown) {
    if (value == null) return;
    if (!id(value) || (this.streamId && this.streamId !== value)) throw Error("unexpected stream id");
    this.streamId = value;
  }

  async prepare(data: Buffer | null) {
    // Null denotes one complete large text message held by this socket's
    // verified worker. No raw history or deferred JSON crosses back.
    const base=Math.min(INPUT_LIMIT,requestLimit(true));
    if (data===null || (this.channel && data.length>base)) {
      if (!this.channel || this.flight || this.audioFailed || this.completed?.prefix ||
          this.ctx.transportTrial || base!==INPUT_LIMIT || (data && data.length>forkOpeningLimit()))
        throw new Refusal("fork requires HTTP");
      await this.channel.open();
      const result=await this.channel.prepareOpening({warmId:this.completed?.id,streamId:this.streamId,
        limit:forkOpeningLimit(),fullLimit:Math.min(this.ctx.fullLimit ?? replayTarget(),base),
        expectedBatch:this.ctx.expectedBatch},data ?? undefined);
      if (this.flight || this.audioFailed || this.completed?.prefix || result.data.length>base)
        throw new Refusal("fork requires HTTP");
      this.checkStream(result.streamId);
      this.flight={warmup:false,calls:new Set(),message:false,prefix:result.prefix,
        baseInstructionDigest:result.baseInstructionDigest,usage:result.usage};
      return {data:result.data,stats:result.stats};
    }
    return withHistoryCache(() => this.prepareInput(data,false),this.page);
  }

  // Called only in the worker. Reuse the ordinary connection state machine
  // for the first task, including its link to a completed empty prewarm.
  static async prepareForkOpening(data:Buffer, ctx:Required<Pick<Context,"threadId"|"sessionsDir"|"dir"|"verifiedFork">>,
      options:ForkOpening, parsed:ReturnType<typeof readLargeReplay>) {
    if (isMainThread || !ctx.verifiedFork.compactedThrough || !ctx.verifiedFork.multiTurn ||
        data.length<=INPUT_LIMIT || data.length>Math.min(options.limit,forkOpeningLimit()))
      throw new Refusal("fork requires HTTP");
    const turn=new WsTurn({...ctx,native:false,fullLimit:options.fullLimit,expectedBatch:options.expectedBatch});
    try {
      if (options.warmId) turn.completed={id:options.warmId,calls:[]};
      turn.streamId=options.streamId;
      const output=await turn.prepareInput(data,false,parsed);
      const f=turn.flight;
      if (!f?.prefix || f.warmup || turn.sentImages || f.audio || f.handoff ||
          output.stats.delta || output.data.length>INPUT_LIMIT) throw new Refusal("fork requires HTTP");
      return {...output,streamId:turn.streamId,prefix:f.prefix,usage:f.usage,baseInstructionDigest:f.baseInstructionDigest};
    } finally { turn.close(); }
  }

  private async prepareInput(data: Buffer, price: boolean, opening?:ReturnType<typeof readLargeReplay>): Promise<{data:Buffer;stats:Json}> {
    if (this.audioFailed) throw new Refusal("audio requires HTTP");
    if (this.flight) throw Error("concurrent request");
    const base = Math.min(INPUT_LIMIT, requestLimit(true));
    const fork = this.ctx.verifiedFork ?? this.ctx.workerFork;
    if (fork && ((!opening && data.length > base) || this.ctx.transportTrial)) throw new Refusal("fork requires HTTP");
    if (!opening && data.length > historyCeiling(base,this.ctx.transportTrial)) throw new Refusal("client request too large");
    const large = opening ?? (data.length > base ? readLargeReplay(data,this.ctx.sessionsDir,this.ctx.threadId,base) : undefined);
    const text = large?.text ?? data.toString("utf8");
    const j = large?.json ?? (fork ? parseResponseObject(text) : JSON.parse(text));
    const meta = j?.client_metadata;
    if (j?.type !== "response.create" || !Array.isArray(j.input)) throw Error("unsupported request");
    if (meta?.thread_id !== this.ctx.threadId) throw new WsFailure("unsupported request", "frame-identity");
    if (hasUnsafeInteger(text)) throw Error("unsupported request");
    const details = meta["x-codex-turn-metadata"];
    const turn = details ? (fork || j.generate === false ? parseResponseObject(details) : JSON.parse(details)) : {};
    if ([turn.thread_id, meta.session_id, turn.session_id].some(v => v != null && v !== this.ctx.threadId))
      throw new WsFailure("thread changed", "frame-identity");
    const control=j.input[0]?.type==="compaction_trigger";
    if (control && !fork) parseResponseObject(text);
    if (fork ? (this.ctx.verifiedFork && !this.ctx.verifiedFork.frame(meta, turn,control)) : turn.forked_from_thread_id || turn.parent_thread_id || turn.subagent_kind)
      throw new WsFailure("thread changed", turn.forked_from_thread_id ? "frame-fork" : "frame-identity");
    this.checkStream(j.stream_id);
    const prev = this.completed;
    if (j.previous_response_id != null && (!prev || j.previous_response_id !== prev.id)) throw Error("unknown response");
    const flight: Flight = { warmup: j.generate === false, calls: new Set(), message: false };
    if (flight.warmup) {
      if (large || prev || (j.input.length && !baseInstructions(j.input,turn,meta)) || j.previous_response_id != null)
        throw new Refusal("unexpected warmup");
      if (!fork) parseResponseObject(text); // Reject duplicate keys before forwarding unchanged bytes.
      if (this.channel) {
        await this.channel.open();
        await this.channel.warm(meta,turn);
      }
      if (j.input.length) flight.baseInstructionDigest=forkItem(undefined,j.input[0]).digest;
      this.flight = flight;
      return { data, stats: { frame: "warmup" } as Json };
    }
    const turnId = meta.turn_id;
    if (!id(turnId) || !/^[\w.-]{1,128}$/.test(turnId) || (turn.turn_id && turn.turn_id !== turnId)) throw Error("missing turn");
    const delta = !!(j.previous_response_id && prev?.prefix);
    const nextTurn = delta && prev!.prefix!.turnId !== turnId;
    if (fork && prev?.prefix && (!delta || (nextTurn && (!fork.multiTurn || !prev.prefix.toolContinuation))))
      throw new Refusal("fork requires HTTP");
    if (large && delta) throw new Refusal("incremental request too large");
    // The CLI can link its first full input to the empty prewarm response.
    const warm = !!j.previous_response_id && !delta;
    const source = warm ? { ...j, previous_response_id: undefined } : j;
    const production = !this.ctx.transportTrial;
    const direct = !fork && directOwner(this.ctx.threadId, meta, turnId) && directOwner(this.ctx.threadId, turn, turnId);
    const openingBase=!!(fork?.multiTurn && !fork.firstTurn && !prev && !delta && j.input.length>1 && baseInstruction(j.input[0]));
    if (openingBase) flight.baseInstructionDigest=forkItem(undefined,j.input[0]).digest;
    if (control && (prev?.audio || !nextTurn || this.sentImages || price)) throw new Refusal("compression requires full input");
    const matchedBase = direct && !prev && !delta && j.input.length>1 && baseInstruction(j.input[0]) &&
      forkBase(this.ctx.sessionsDir,this.ctx.dir,this.ctx.threadId,"")===forkItem(undefined,j.input[0]).digest;
    if (!direct && delta && prev?.audio) throw new Refusal("audio requires HTTP");
    // A large fork can contain audio from an earlier, completed tool
    // exchange. The exact same-turn proof must bind it to the original
    // record and the serialized input must carry it without any changes.
    const historicalAudio = opening && fork ? new Set<Json>() : undefined;
    if (production && needsFullMedia(j.input, historicalAudio)) throw new Refusal("media requires HTTP");
    const sound = historicalAudio?.size ? audioReceipts(j.input) : undefined;
    // A tool receipt can look like ordinary text. Decide on the original
    // frame once, before any rewrite, handoff or upstream write. Codex owns
    // the full HTTP retry and that request must prove access independently.
    if (direct && production && !price && !this.ctx.audioWs && this.ctx.audioHttp && await this.ctx.audioHttp(turnId, j))
      throw new Refusal("audio requires HTTP");
    const generated = !production && this.ctx.preview ? new WeakSet<object>() : undefined;
    const fullLimit = production ? Math.min(this.ctx.fullLimit ?? replayTarget(), base) : undefined;
    // A small compaction marker can expand into many restored originals.
    const confirmedOnly = !price && !delta && fullLimit !== undefined && data.length <= fullLimit &&
      !j.input.some(isCompactionItem);
    const warmBytes = warm ? Buffer.byteLength(JSON.stringify({ previous_response_id: j.previous_response_id })) - 1 : 0;
    let confirm: (() => void) | undefined;
    const ctx = { ...this.ctx, featureAfterTools: !this.ctx.rebaseFirstImage, generated, turnId, calls: delta ? prev?.calls : undefined,
      openingBase, matchedBase, directControl:control && direct,
      forkOutput: delta ? prev?.forkOutput : undefined,
      native: !fork && this.ctx.native !== false && nativeOwner(this.ctx.threadId, meta, turnId) && nativeOwner(this.ctx.threadId, turn, turnId),
      fullLimit: fullLimit === undefined ? undefined : fullLimit - warmBytes,
      stageReplay: (save: () => void) => { confirm = save; },
      confirmedOnly, checkOmissions: large?.check.verify, replayLimit: production ? base : undefined };
    if (!fork && !price && nativeOwner(this.ctx.threadId,meta,turnId) && nativeOwner(this.ctx.threadId,turn,turnId))
      this.ctx.projectTurn?.(turnId);
    const prior=delta ? prev?.prefix : undefined;
    const remote = this.channel;
    if (remote) await remote.open();
    const started = performance.now();
    let waited = 0;
    let out = remote ? await remote.prepare(source,turn,ctx,prior) : rewriteWsPayload(source,ctx,prior);
    while (!remote && !out.ok && out.reason === "rollout pending" && performance.now()-started < 400) {
      const before = performance.now();
      await sleep(40);
      waited += Math.round(performance.now()-before);
      out = rewriteWsPayload(source,ctx,prior);
    }
    if (!out.ok) {
      if (out.batch && production) {
        // A rollover and a same-size collision can coincide. Don't retry
        // a group whose originals already require the HTTP path.
        const group = groupOriginals(j.input, findImages(j.input));
        if ("reason" in group) throw new Refusal(group.reason);
        throw new Refusal(out.reason, out.batch);
      }
      throw new Refusal(out.reason, undefined, out.wsReason);
    }
    if (!prev?.prefix && this.ctx.expectedBatch && batchFingerprint(out.prefix) !== this.ctx.expectedBatch) {
      throw new Refusal("screenshot replay mismatch");
    }
    large?.check.assertApproved();
    // Only the HTTP-order control places a new feature note before the
    // current prompt. It needs a full input to insert that note safely.
    if (this.ctx.rebaseFirstImage && delta && out.report.featureAt !== undefined) {
      throw new Refusal("first image needs full input");
    }
    flight.prefix = out.prefix;
    // A new user prompt must still go through the ordinary handoff check.
    // If it needs a transfer, leave the server prefix alone and retry full.
    const offer = !direct || large || price || control || out.prefix.disabled ? null : await this.ctx.handoff?.(turnId, j, delta && !nextTurn, base - data.length);
    if (offer && nextTurn) throw new Refusal("handoff needs full input");
    const transfer = offer && applyHandoff("codex", out.json.input, offer, delta ? prev!.calls : undefined);
    const sent = transfer ? { ...out.json, input: transfer.list } : out.json;
    if (sound && (!out.prefix.forkTextOnly || sound !== audioReceipts(sent.input)))
      throw new Refusal("audio requires HTTP");
    if (transfer) out.report.handoff = { images: transfer.images };
    if (transfer) flight.handoff = { valid: offer?.valid };
    if (transfer && !delta) flight.delivered = offer?.delivered;
    if (warm) sent.previous_response_id = j.previous_response_id;
    const previous = delta ? prev?.lastImage : undefined;
    const preview = !out.prefix.disabled && generated && out.report.images ? await this.ctx.preview!(sent, generated, previous) : false;
    const ends = typeof preview === "object" ? preview.ends : undefined;
    const refs = findImages(sent.input);
    if (opening && (refs.length || !out.changed)) throw new Refusal("fork media requires HTTP");
    let grouped = false;
    if (production) {
      const plan = groupOriginals(sent.input, refs);
      if ("reason" in plan) throw new Refusal(plan.reason);
      grouped = plan.input !== sent.input;
      // Empty transport separators preserve the original image groups even
      // when this turn cannot use CAM's tools or add any attachment labels.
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
    let encoded = out.changed || grouped || preview || transfer ? Buffer.from(JSON.stringify(sent)) : data;
    if (transfer && encoded.length > base) throw new Refusal("handoff needs full input");
    if (!delta && fullLimit !== undefined && encoded.length > fullLimit) {
      // The ordinary full path pays for a single render. Retry selection
      // locally only at the exact byte boundary, before publishing a flight.
      if (confirmedOnly && !transfer) return this.prepareInput(data,true);
      throw new Refusal("full replay exceeds limit");
    }
    if (direct && production && this.ctx.audioWs && !control && !out.prefix.disabled) {
      // Refuse before writing a changed frame. Existing native media and
      // verified-history loans never pass through the experimental path.
      if (large && await this.ctx.audioHttp?.(turnId,j)) throw new Refusal("audio requires HTTP");
      const staged = large ? undefined : await this.ctx.audioWs(turnId,j,sent,
        delta ? base : fullLimit!,delta,delta ? prev?.audio : undefined);
      if (staged === false || (delta && prev?.audio && !staged)) throw new Refusal("audio requires HTTP");
      if (staged) {
        if (transfer || nextTurn) throw new Refusal("audio requires HTTP");
        encoded = staged.raw;
        flight.audio = { next: staged.next, commit: staged.commit, complete: staged.complete };
        out.report.audio = staged.counts;
      }
    }
    if (production && !delta) {
      // Account for the actual envelope, tool definitions, uploads, pins,
      // recalled copies and restored originals when deciding whether to
      // break a healthy connection later. Retain counts, never the body.
      const movable = new Set(out.prefix.screenshots.flat());
      const variable = refs.reduce((n,r) => n + (movable.has(r.key) ? r.base64Chars : 0), 0);
      out.prefix.fixedBytes = Math.max(out.prefix.fixedBytes, encoded.length - warmBytes - variable);
      out.prefix.replayBytes = Math.max(out.prefix.replayBytes, data.length - warmBytes);
    }
    if (confirm && (out.report.replayOmitted||out.report.omittedLogs||out.report.foldedCopies)) {
      const receipt = confirm, prior = flight.delivered;
      flight.delivered = () => { receipt(); prior?.(); };
    }
    const wireImages = refs.length;
    this.sentImages ||= wireImages > 0;
    if (!production || offer || (out.changed && !flight.prefix.text?.omittedLanguage) || grouped ||
        this.sentImages || flight.audio || (delta && !nextTurn && !flight.prefix.toolContinuation)) {
      delete flight.prefix.text;
      delete flight.prefix.toolContinuation;
    }
    flight.usage = requestUsage(out.report, data.length, encoded.length);
    if (this.ctx.onResponseUsage && production && ctx.native && !transfer && !flight.audio && !out.report.nativeAudio)
      flight.meter = {};
    this.flight = flight;
    const stats: Json = { frame: "input", turnId, delta, waited, images: out.report.images, decodedBytes: data.length,
      wireImages, ...(preview === true ? { canvas: true } : {}),
      ...(large ? { verifiedHistory: data.length - base } : {}),
      rewrite: { ...out.report, decodedAfter: encoded.length,
        ...(preview ? { sentImageHashes: refs.map(r => r.contentId.slice(0, 16)) } : {}) },
      ...(!delta ? { imageSizes: imageSizesOf(j.input) } : {}) };
    return { data: encoded, stats };
  }

  // A prepared input may still fail its final checks before forwarding.
  sent(inputSeq: number) {
    const meter = this.flight?.meter;
    if (meter) meter.inputSeq = inputSeq;
  }

  invalidateAudio() {
    if (this.flight) delete this.flight.meter;
    if (this.flight?.audio || this.completed?.audio) this.audioFailed = true;
  }

  // Observe completed events without retaining the response text. Stream all
  // server frames unchanged. Close only at a completed response boundary.
  observe(data: Buffer, defer?: (publish: () => void) => void): boolean {
    try { return this.observeFrame(data,defer); }
    catch (error) { this.invalidateAudio(); throw error; }
  }

  private observeFrame(data: Buffer, defer?: (publish: () => void) => void): boolean {
    const f = this.flight;
    const fork = this.ctx.verifiedFork ?? this.ctx.workerFork;
    const e = f?.audio || fork ? parseResponseObject(data.toString("utf8")) : JSON.parse(data.toString("utf8"));
    if (fork && (invalidResponseEvent(e) || (!f && e.type === "response.output_item.done") ||
        (e.type === "response.completed" && (!f || !completedResponse(e.response) || !Array.isArray(e.response.output)))))
      throw Error("unverified fork response");
    if (this.audioFailed || (!f && this.completed?.audio && e.type === "response.completed"))
      throw Error("stale audio response");
    if (!f) return false;
    if (f.handoff && e.type === "response.completed") throw Error("unconfirmed handoff response");
    if (f.meter) {
      if (!f.meter.inputSeq || invalidResponseEvent(e)) delete f.meter;
      else if (e.type === "response.created") {
        if (f.meter.created || !id(e.response?.id)) delete f.meter;
        else f.meter.created = true;
      }
    }
    if (f.audio) {
      if (f.audio.commit || f.audio.pending || invalidResponseEvent(e) || !e.type.startsWith("response."))
        throw Error("unconfirmed audio response");
      if (e.type === "response.created") {
        if (f.audio.created || !id(e.response?.id)) throw Error("invalid audio opening");
        f.audio.created = true;
      }
      if (e.type === "response.output_item.done" && e.item?.type === "custom_tool_call") {
        const proof = callProof(e.item);
        if (f.audio.doneCall || !proof) throw Error("ambiguous audio call");
        f.audio.doneCall = proof;
      }
    }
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
    if (f.prefix && invalidResponseEvent(e)) {
      delete f.prefix.text;
      delete f.prefix.toolContinuation;
    }
    if (f.prefix?.text) {
      if (e.type === "response.output_item.done") {
        const answer = textAnswer(e.item);
        if (!answer || f.answer) delete f.prefix.text;
        else f.answer = answer;
      } else if (e.type === "response.output_item.added" && (e.item?.type !== "message" || e.item.role !== "assistant"))
        delete f.prefix.text;
    }
    if (e.type === "response.output_item.done") {
      if (fork || f.prefix?.toolContinuation) {
        try {
          if (e.output_index != null && e.output_index !== (f.forkDone?.count ?? 0)) throw Error("out of order fork output");
          if (!fork && e.item?.type !== "function_call") {
            if (!textAnswer(e.item)) delete f.prefix!.toolContinuation;
          } else f.forkDone = forkItem(f.forkDone, e.item);
        } catch (error) {
          if (fork) throw error;
          delete f.prefix!.toolContinuation;
        }
      }
      item(e.item);
    }
    if (e.type === "response.completed") {
      const r = e.response;
      if (!id(r?.id) || (f.id && f.id !== r.id) || (r.status && r.status !== "completed")) throw Error("invalid completion");
      if (f.audio) {
        if (!completedResponse(r) || !Array.isArray(r.output) || needsFullMedia(r.output) || this.audioIds.has(r.id) ||
            this.audioIds.size >= 512 || this.completed?.id === r.id) throw Error("unverified audio completion");
        const calls = r.output.filter((p:Json) => p.type==="custom_tool_call"||p.type==="function_call");
        const proof = calls.length===1 ? callProof(calls[0]) : undefined;
        if ((f.audio.doneCall && f.audio.doneCall!==proof) ||
            (calls.some((p:Json)=>p.type==="custom_tool_call") && !proof)) throw Error("changed audio call");
        f.audio.next.call = proof;
        f.audio.pending = true;
      }
      if (Array.isArray(r.output)) r.output.forEach(item);
      let forkOutput: ForkDigest | undefined;
      if (!fork && f.prefix?.toolContinuation && f.calls.size) {
        try {
          if (!completedResponse(r) || !Array.isArray(r.output) || r.output.length !== f.calls.size ||
              r.output.some((v:Json)=>v.type!=="function_call" || !f.calls.has(v.call_id)))
            throw Error("mixed tool response");
          for (const value of r.output) forkOutput = forkItem(forkOutput, value);
          if (f.forkDone && f.forkDone.digest !== forkOutput?.digest) throw Error("changed tool response");
        } catch {
          forkOutput = undefined;
          delete f.prefix.toolContinuation;
        }
      }
      if (fork) {
        const seen = this.forkIds ??= new Set<string>();
        const key = createHash("sha256").update(r.id).digest("hex");
        if (seen.has(key) || seen.size >= 512) throw Error("stale fork response");
        seen.add(key);
        for (const value of r.output) forkOutput = forkItem(forkOutput, value);
        if (f.forkDone && (f.forkDone.count !== forkOutput?.count || f.forkDone.digest !== forkOutput.digest))
          throw Error("changed fork output");
        const calls = r.output.filter((v: Json) => v.type === "function_call" || v.type === "custom_tool_call");
        if (f.prefix?.toolContinuation && calls.length && calls.length !== r.output.length) delete f.prefix.toolContinuation;
        if (calls.length !== f.calls.size || new Set(calls.map((v: Json) => v.call_id)).size !== calls.length)
          throw Error("unverified fork calls");
      }
      if (f.prefix?.text && !f.calls.size && f.message && r.status === "completed" && Array.isArray(r.output) &&
          r.output.length === 1) {
        const answer = textAnswer(r.output[0]);
        if (answer && (!f.answer || f.answer === answer)) f.prefix.text.answer = answer;
      }
      const counts = f.audio ? completedUsage(r) : undefined;
      const responseId = r.id;
      const inputSeq = this.completed?.id !== responseId ? f.meter?.inputSeq : undefined;
      const publish = () => {
        if (this.flight !== f || this.audioFailed) return;
        if (f.audio) {
          if (!f.audio.complete()) { this.audioFailed = true; return; }
          this.audioIds.add(responseId);
          // Missing usage remains distinct from a reported zero.
          this.ctx.audioUsage?.({inputTokens:counts?.inputTokens??null,cachedTokens:counts?.cachedTokens??null});
        }
        f.delivered?.();
        if (f.baseInstructionDigest && completedResponse(r))
          rememberForkBase(this.ctx.sessionsDir,this.ctx.dir,this.ctx.threadId,fork?.parent ?? "",f.baseInstructionDigest);
        if (f.prefix && !this.completed?.prefix) this.ctx.recovered?.();
        this.completed = { id: responseId, calls: [...f.calls], prefix: f.prefix, lastImage: f.lastImage, audio: f.audio?.next, forkOutput };
        this.flight = undefined;
        if (f.usage) this.ctx.onUsage?.(f.usage);
      };
      if (f.audio && defer) defer(publish);
      else publish();
      if (inputSeq && this.completed?.id === responseId && r.usage) try {
        const usage = frameUsage(data);
        if (usage) this.ctx.onResponseUsage?.(inputSeq, usage);
      } catch { /* A lost diagnostic must not force HTTP fallback. */ }
      return !!f.prefix?.controlEnd || (!f.warmup && !f.prefix?.text?.answer && ((!f.calls.size && f.message) || !!f.visual));
    }
    return false;
  }
}

class WsFailure extends Error {
  readonly wsReason?: string;
  constructor(reason: string, wsReason?: string) {
    super(reason);
    this.wsReason = wsReason;
  }
}

class Refusal extends WsFailure {
  readonly batch?: string;
  constructor(reason: string, batch?: string, wsReason?: string) {
    super(reason, wsReason);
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

type Bridge = Context & WsAttempt & {
  observeInput?: (json: string) => void;
  warmHttp?: () => void;
  key: string;
  offer?: string;
  log: (stats: Json) => void;
};
export function manageSocket(client: Duplex, socket: Duplex, head: Buffer, ctx: Bridge) {
  let inputSeq = 0;
  const turn = new WsTurn(ctx.audioWs ? { ...ctx,
    audioUsage: counts => ctx.log({ frame: "audio-complete", ...counts }),
  } : ctx);
  let header = Buffer.alloc(0) as Buffer;
  let down: WsDecoder | undefined;
  let ended = false, passthrough = false, cannotExtend = false, closePending = false;
  let up: Transform | undefined;
  let partialUpload = head.length > 0;
  // Until the full headers arrive no pipe consumes a client FIN. An
  // abandoned half-open Upgrade must not wait for the rest of the headers.
  const cancelHandshake = () => {
    ended = true;
    socket.destroy();
    client.destroy();
  };
  client.once("end", cancelHandshake);
  const stop = (error: unknown) => {
    if (ended) return;
    ended = true;
    ctx.log({ frame: "fallback", reason: error instanceof Refusal ? error.message : "unsupported websocket",
      ...(error instanceof WsFailure && error.wsReason ? { wsReason: error.wsReason } : {}) });
    ctx.fallback(error instanceof Refusal && error.message === SAME_SIZE ? turn.imageTurn : undefined,
      error instanceof Refusal ? error.batch : undefined);
    socket.destroy();
    client.destroy();
    // The host owns any retry. Overlap worker startup with its reconnect
    // delay, without transferring a body, permission or thread assignment.
    if (error instanceof Refusal && error.message === SAME_SIZE) ctx.warmHttp?.();
  };
  const start = (negotiated: ReturnType<typeof negotiation>) => {
    const decoder = new WsDecoder({ ...negotiated.client,
      maxBytes: ctx.verifiedFork || ctx.workerFork ? negotiated.client.maxBytes : historyCeiling(negotiated.client.maxBytes,ctx.transportTrial) });
    down = new WsDecoder(negotiated.server);
    const forward = async (stream: Transform, chunk: Buffer):Promise<void> => {
      const worker=ctx.workerFork;
      // The socket normally yields smaller chunks. Bound individual
      // transfers even for a coalesced upgrade head or a custom stream.
      const window=256*1024;
      if (worker && chunk.length>window) {
        for (let at=0;at<chunk.length && !ended;at+=window)
          await forward(stream,chunk.subarray(at,at+window));
        return;
      }
      const frames=worker ? await worker.decode(chunk,negotiated.client,
        ctx.transportTrial ? negotiated.client.maxBytes : forkOpeningLimit()) : undefined;
      const messages = frames ? frames.messages : await decoder.pushAsync(chunk);
      partialUpload = !(frames ? frames.boundary : decoder.atBoundary);
      for (const m of messages) {
        if (ended || client.destroyed || socket.destroyed) return;
        if (m.opcode >= 8) {
          if (!m.data) throw Error("missing control data");
          const frame = wsFrame(m.opcode, m.data, { masked: true });
          ctx.log({ frame: "control", upBytes: frame.length });
          stream.push(frame);
          continue;
        }
        if (cannotExtend || closePending || ctx.recovering?.()) throw new Refusal("full restart required");
        if (m.opcode !== 1) throw Error("not text");
        const { data, stats } = await turn.prepare(m.data);
        if (ended || client.destroyed || socket.destroyed) return;
        if (data.length > negotiated.client.maxBytes) throw Error("oversize");
        const out = await wsFrameAsync(1, data, { masked: true, deflate: m.compressed, windowBits: negotiated.client.windowBits });
        if (stats.rewrite?.audio || m.data===null) {
          // The decoder limits the payload independently of its inflated
          // length. RFC 6455 extended length and the mask are not payload.
          const size = out[1] & 127;
          const header = 6 + (size === 127 ? 8 : size === 126 ? 2 : 0);
          if (out.length - header > negotiated.client.maxBytes)
            throw new Refusal(m.data===null ? "full replay exceeds limit" : "audio frame exceeds limit");
        }
        if (ended || client.destroyed || socket.destroyed) return;
        if (cannotExtend || closePending || ctx.recovering?.()) throw new Refusal("full restart required");
        // Selection can change while a large image waits in the zlib queue.
        const checked=turn.checkSelection();
        if (checked) {
          await checked;
          if (ended || client.destroyed || socket.destroyed) return;
          if (cannotExtend || closePending || ctx.recovering?.()) throw new Refusal("full restart required");
        }
        if (stats.frame === "input") {
          ctx.observeInput?.(data.toString("utf8"));
          if (ctx.onResponseUsage) {
            stats.inputSeq = ++inputSeq;
            turn.sent(inputSeq);
          }
        }
        if (ctx.workerFork) stats.forkWork=ctx.workerFork.takeWork();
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
  // A terminal event may straddle provider chunks. Publish its audio proof
  // only after the exact chunk containing the last byte has drained to the
  // client. Keep the original pipe for sockets outside the experiment.
  const pending = ctx.audioWs ? new WeakMap<Buffer, () => void>() : undefined;
  const response = new Transform({ transform(chunk: Buffer, _, done) {
    if (passthrough) return done(null, chunk);
    if (ended) return done();
    try {
      if (!down) {
        header = Buffer.concat([header, chunk]);
        const at = header.indexOf("\r\n\r\n");
        if (at > 65536 || (at < 0 && header.length > 65536)) throw Error("bad headers");
        if (at < 0) return done();
        client.off("end", cancelHandshake);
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
          if (m.opcode === 1 && turn.observe(m.data, pending && (publish => pending.set(chunk,publish)))) closePending = true;
          if (m.opcode === 2) {
            if (ctx.verifiedFork || ctx.workerFork) throw Error("binary fork response");
            turn.invalidateAudio();
          }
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
  client.once("close", () => { turn.close(); turn.invalidateAudio(); up?.destroy(); response.destroy(); });
  socket.once("close", () => turn.close());
  if (pending) {
    const sink = new Writable({
      write(chunk: Buffer, _, done) {
        const confirm = pending.get(chunk);
        client.write(chunk, error => {
          if (error || client.destroyed) turn.invalidateAudio();
          else confirm?.();
          done(error);
        });
      },
      final(done) { client.end(); done(); },
    });
    sink.on("error",stop);
    client.once("close", () => sink.destroy());
    socket.pipe(response).pipe(sink);
  } else socket.pipe(response).pipe(client);
  // During engine replacement, an idle prewarm may be closed. Protect
  // uploads, active tool chains, time spent waiting for a model and EOF drain.
  return () => !!(partialUpload || up?.writableLength || turn.busy ||
    (down && !down.atBoundary) || client.writableLength || response.readableLength);
}
