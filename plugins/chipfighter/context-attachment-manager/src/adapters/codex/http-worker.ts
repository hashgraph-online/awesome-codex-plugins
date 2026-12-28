// One worker owns decoding, lazy field access, request indexing and rendering.
// Only a bounded upload window and the finished body cross the thread boundary.
import { PassThrough } from "node:stream";
import { isMarkedAsUntransferable, parentPort, type MessagePort } from "node:worker_threads";
import { describeBody } from "../../core/engine/describe-body.ts";
import { BodyTooLarge, readManagedBody } from "../../core/engine/request-body.ts";
import { encodeBodyAsync, hasUnsafeInteger } from "../../core/engine/transport.ts";
import { pixelCacheDirOf } from "../../core/paths.ts";
import { setPixelCache } from "../../core/pixels.ts";
import { imageSizesOf, rewriteBody, rewriteCodexInput } from "./engine.ts";
import type { Input, Prepared, Reply, Start, Work } from "./http-work.ts";
import { currentLang } from "./language.ts";
import { canPause, recoveryNotice } from "./recovery.ts";
import { ReplayPressure, type ReplayBudget, type ReplayReceipt } from "./replay.ts";
import { codexRequestReader } from "./request-reader.ts";
import { withHistoryCache } from "./thread-index.ts";

const pressure = new ReplayPressure();
function deliver(port: MessagePort, message: Reply) {
  // A pooled Buffer can share its slab with other requests. Transfer only
  // exact-size allocations. A declined pause still needs the original.
  const transfer: ArrayBuffer[] = [];
  if (message.type === "prepared" || message.type === "pause") {
    for (const key of ["body", "note", "fallback"] as const) {
      const bytes = message.value[key];
      if (!bytes) continue;
      if (message.type === "prepared" && bytes.buffer instanceof ArrayBuffer &&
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

async function read(port: MessagePort, work: Work) {
  const stream = new PassThrough();
  let reader: ReturnType<typeof codexRequestReader> | undefined;
  let bytes = 0;
  const receive = (value: Input) => {
    if (value === null) stream.end();
    else if (value instanceof Uint8Array) {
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
      () => (reader = codexRequestReader(work.sessions, work.thread, work.fork, work.historyLimit > 0)), work.historyLimit);
    return { incoming, reader, bytes };
  } finally {
    port.off("message", receive);
    port.off("close", cancel);
    stream.destroy();
  }
}

// The engine rechecks the live incident after encoding. If it has expired
// or a manual exclusion appeared, render the ordinary request from scratch.
function declined(port: MessagePort) {
  return new Promise<boolean>(resolve => {
    const proceed = () => { port.off("close", stop); resolve(true); };
    const stop = () => { port.off("message", proceed); resolve(false); };
    port.once("message", proceed);
    port.once("close", stop);
  });
}

async function prepare(port: MessagePort, work: Work, budget?: ReplayBudget): Promise<Prepared | undefined> {
  const { thread, turn, fork, sessions, dir, limit, encoding, native, resumeGroups, path } = work;
  const { incoming, reader, bytes } = await read(port, work);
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
  if (!check && work.pause && turn && budget && decodedBytes <= budget.limit &&
      Array.isArray(input) && !parsed.json.previous_response_id && !hasUnsafeInteger(parsed.text) &&
      canPause(thread, sessions, dir)) {
    const note = work.notice ? recoveryNotice(parsed, thread, turn, sessions, currentLang(), budget.limit) : undefined;
    const raw = note ?? (incoming.streamed ? Buffer.from(JSON.stringify(parsed.json)) : undefined);
    if (!raw || raw.length <= budget.limit) {
      const body = raw ? await encodeBodyAsync(raw, encoding).catch(() => undefined) :
        !incoming.streamed ? incoming.original : undefined;
      if (body && body.length <= limit) {
        deliver(port, { type: "pause", notice: !!note, value: { body, edited: false, decodedBytes, details, imageSizes,
          report: { recovery: true, decodedAfter: note?.length ?? decodedBytes }, rewriteMs: Math.round(performance.now()-started) } });
        if (!await declined(port)) return;
      }
    }
  }
  let body: Buffer, edited: boolean, fallback: Buffer | undefined, report: Prepared["report"];
  if (incoming.streamed) {
    ({ report } = rewriteCodexInput(parsed, thread, sessions, dir, turn, fork, undefined, resumeGroups,
      null, check?.verify, budget, native));
    check?.assertApproved();
    if (report.skipped) throw new Error("unsafe rewrite");
    body = Buffer.from(JSON.stringify(parsed.json));
    if (check) {
      if (body.length > limit) throw new BodyTooLarge(limit);
      measure();
    }
    report = { ...report, decodedBefore: decodedBytes, decodedAfter: body.length, encodedBefore: bytes };
    edited = true;
  } else {
    let result;
    try {
      result = rewriteBody(incoming.original, encoding, thread, sessions, dir, turn, fork, incoming.parsed!,
        { deferEncode: true, resumeGroups, replayBudget: budget, native });
    } catch {
      // Only the buffered path still owns the full unmodified request.
      return { body: incoming.original, edited: false, report: { skipped: "rewrite failed" },
        decodedBytes, details, imageSizes, rewriteMs: Math.round(performance.now()-started) };
    }
    body = result.body;
    edited = !!result.raw;
    if (edited) fallback = incoming.original;
    report = result.report;
  }
  const note = work.notice && budget && turn && !report.skipped && (edited ? body.length : decodedBytes) <= budget.limit
    ? recoveryNotice(parsed, thread, turn, sessions, currentLang(), budget.limit) : undefined;
  return { body, edited, fallback, report, decodedBytes, details, imageSizes, note, rewriteMs: Math.round(performance.now()-started) };
}

async function run({ port, work }: Start) {
  let receipt: ReplayReceipt | undefined;
  const hint = pressure.open();
  const budget: ReplayBudget | undefined = work.replayLimit === undefined ? undefined : {
    dir: work.dir, limit: work.replayLimit, pressure: hint, stage: (_, value) => { receipt = value; },
  };
  try {
    const value = await withHistoryCache(() => prepare(port, work, budget));
    if (!value) return;
    if (value.edited) value.receipt = receipt;
    deliver(port, { type: "prepared", value });
    // Do not retain the request or the index while waiting for headers.
    if (budget) waitForStatus(port, hint);
    else port.close();
  } catch (error) {
    deliver(port, { type: "error", large: error instanceof BodyTooLarge, limit: error instanceof BodyTooLarge ? error.limit : undefined });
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
  parentPort.on("message", (start: Start) => { void run(start); });
}
