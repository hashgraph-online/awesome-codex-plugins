// One worker owns decoding, lazy field access, request indexing and rendering.
// Only a bounded upload window and the finished body cross the thread boundary.
import { PassThrough } from "node:stream";
import { isMarkedAsUntransferable, parentPort, type MessagePort } from "node:worker_threads";
import { describeBody } from "../../core/engine/describe-body.ts";
import { BodyTooLarge, readManagedBody } from "../../core/engine/request-body.ts";
import { dataDir, pixelCacheDirOf } from "../../core/paths.ts";
import { setPanelCacheProducer } from "./panel-cache.ts";
import { setPixelCache } from "../../core/pixels.ts";
import { imageSizesOf, rewriteBody } from "./engine.ts";
import { rewriteCodexStream } from "./http-stream.ts";
import { initialForkUrls, largeForkPost } from "./fork-http.ts";
import type { Input, Prepared, Reply, Start, Work, WorkerTiming } from "./http-work.ts";
import { ReplayPressure, type ReplayBudget, type ReplayReceipt } from "./replay.ts";
import { codexRequestReader } from "./request-reader.ts";
import { SelectionUnavailable } from "./selection.ts";
import { knownForkForStats, knownStandaloneForStats, withHistoryCache } from "./thread-index.ts";
import { ActiveRollout } from "./active-rollout.ts";

const pressure = new ReplayPressure();
const page = new ActiveRollout("worker");
function deliver(port: MessagePort, message: Reply) {
  // A pooled Buffer can share its slab with other requests. Transfer only
  // exact-size allocations.
  const transfer: ArrayBuffer[] = [];
  if (message.type === "prepared") {
    for (const key of ["body", "fallback"] as const) {
      const bytes = message.value[key];
      if (!bytes) continue;
      if (bytes.buffer instanceof ArrayBuffer &&
          bytes.byteLength === bytes.buffer.byteLength && !isMarkedAsUntransferable(bytes.buffer)) {
        transfer.push(bytes.buffer);
      } else {
        const copy = new Uint8Array(bytes);
        message.value[key] = copy;
        transfer.push(copy.buffer);
      }
    }
  }
  port.postMessage(message, transfer);
}

async function read(port: MessagePort, work: Work, timing: WorkerTiming) {
  // Let the reader consume several already queued zstd packets in one
  // decoder call. No timer, no minimum input and no change to sender credit.
  const stream = new PassThrough(work.encoding==="zstd" ? {readableHighWaterMark:256*1024} : undefined);
  let reader: ReturnType<typeof codexRequestReader> | undefined;
  let bytes = 0;
  const receive = (value: Input) => {
    if (value === null) {
      timing.eofAt = performance.now();
      stream.end();
    } else if (value instanceof Uint8Array) {
      const n = value.byteLength;
      stream.write(value, error => { if (!error) deliver(port, { type: "credit", bytes: n }); });
    }
  };
  const cancel = () => stream.destroy(new Error("upload cancelled"));
  stream.on("error", () => {});
  port.on("message", receive);
  port.once("close", cancel);
  try {
    const incoming = await readManagedBody(stream, work.encoding, work.limit, n => { bytes = n; },
      () => (reader = codexRequestReader(work.sessions, work.thread, work.fork, work.historyLimit > 0, false,
        work.largeForkHint ? () => initialForkUrls(work) : undefined)), work.historyLimit, timing);
    timing.readAt = performance.now();
    return { incoming, reader, bytes };
  } finally {
    port.off("message", receive);
    port.off("close", cancel);
    stream.destroy();
  }
}

async function prepare(port: MessagePort, work: Work, timing: WorkerTiming, budget?: ReplayBudget): Promise<Prepared> {
  const { thread, turn, fork, sessions, dir, encoding, native, resumeGroups, path } = work;
  const { incoming, reader, bytes } = await read(port, work, timing);
  const started = performance.now();
  const parsed = incoming.parsed;
  const decodedBytes = incoming.streamed ? incoming.decodedBytes : incoming.decoded?.length ?? null;
  if (!incoming.streamed && !incoming.parsed) return {
    decodedBytes, details: decodedBytes === null ? {} : { kind: "unparsed" }, body: incoming.original,
    report: { skipped: decodedBytes === null ? "undecodable body" : "unparsable body" }, edited: false, rewriteMs: 0,
  };
  if (!parsed || decodedBytes === null) throw new Error("missing request");
  const input = parsed.json?.input;
  const check = incoming.streamed && incoming.historyRequired ? reader!.check(input, incoming.historyRequired) : null;
  let details: Prepared["details"] = {};
  let imageSizes: Prepared["imageSizes"];
  const measure = () => {
    try {
      details = describeBody(path, { ...parsed.json, input });
      if (path.endsWith("/responses") && Array.isArray(input)) imageSizes = imageSizesOf(input);
    } catch { details = { kind: "unparsed" }; }
  };
  if (!check) measure();
  let body: Buffer, edited: boolean, fallback: Buffer | undefined, report: Prepared["report"];
  let forkProof:Prepared["forkProof"];
  if (incoming.streamed) {
    if (check && fork) {
      try { ({raw:body,report,forkProof}=largeForkPost(work,parsed.json,check,page)); }
      catch { throw new BodyTooLarge(work.limit); }
    } else ({ raw: body, report } = rewriteCodexStream({ ...work, parsed, check, budget }));
    if (check) measure();
    report = { ...report, decodedBefore: decodedBytes, decodedAfter: body.length, encodedBefore: bytes };
    edited = true;
  } else {
    let result;
    try {
      result = rewriteBody(incoming.original, encoding, thread, sessions, dir, turn, fork, incoming.parsed!,
        { deferEncode: true, resumeGroups, replayBudget: budget, native });
    } catch (error) {
      if (error instanceof SelectionUnavailable) throw error;
      // Only the buffered path still owns the full unmodified request.
      return { body: incoming.original, edited: false, report: { skipped: "rewrite failed" },
        decodedBytes, details, imageSizes, rewriteMs: Math.round(performance.now()-started) };
    }
    body = result.body;
    edited = !!result.raw;
    if (edited) fallback = incoming.original;
    report = result.report;
  }
  return { body, edited, fallback, report, decodedBytes, details, imageSizes, rewriteMs: Math.round(performance.now()-started),
    forkProof, directForkForStats: !!fork && knownForkForStats(thread,fork),
    standaloneForStats: !fork && knownStandaloneForStats(thread) };
}

async function run({ port, work }: Start) {
  const timing = { startedAt: performance.now(), eofAt: 0, readAt: 0, inflateMs: 0, parseMs: 0 };
  let receipt: ReplayReceipt | undefined;
  const hint = pressure.open();
  const budget: ReplayBudget | undefined = work.replayLimit === undefined ? undefined : {
    dir: work.dir, limit: work.replayLimit, ingressLimit: work.limit, pressure: hint, stage: (_, value) => { receipt = value; },
  };
  try {
    const value = await withHistoryCache(() => prepare(port, work, timing, budget),page);
    if (value.edited) value.receipt = receipt;
    deliver(port, { type: "prepared", value, timing });
    // Do not retain the request or the index while waiting for headers.
    if (budget) waitForStatus(port, hint);
    else port.close();
  } catch (error) {
    if (error instanceof SelectionUnavailable) deliver(port, { type: "selection" });
    else deliver(port, { type: "error", large: error instanceof BodyTooLarge, limit: error instanceof BodyTooLarge ? error.limit : undefined });
    port.close();
  }
}

function waitForStatus(port: MessagePort, hint: ReturnType<ReplayPressure["open"]>) {
  port.once("message", (size: Input) => {
    if (typeof size === "number") hint.reject(size);
    port.close();
  });
}

if (parentPort) {
  setPixelCache(pixelCacheDirOf());
  setPanelCacheProducer(dataDir());
  parentPort.on("message", (start: Start) => { void run(start); });
  parentPort.postMessage("ready");
}
