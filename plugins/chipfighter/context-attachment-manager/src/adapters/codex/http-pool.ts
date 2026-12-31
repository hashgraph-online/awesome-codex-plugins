// The network loop retains request ownership and transport policy. Keep worker
// affinity for incremental history and per-turn 413 hints. No socket or headers
// leave the engine. A slow upload does not reserve an entire worker.
import type { Readable } from "node:stream";
import { MessageChannel, Worker, type MessagePort } from "node:worker_threads";
import { BodyTooLarge } from "../../core/engine/request-body.ts";
import type { Prepared, Reply, Start, Work } from "./http-work.ts";
import { SelectionUnavailable } from "./selection.ts";

type Slot = {
  worker: Worker; active: number; touched: number; idle?: NodeJS.Timeout;
  ready: boolean;
  ports: Set<MessagePort>;
};
type Owner = { slot: Slot; requests: number; holdUntil: number };
const WINDOW = 1024 ** 2;
const THREADS = 2;
const IDLE_MS = 120_000;
type Completion = { value: Prepared; status: (rejectedBytes?: number) => void; timing: Record<string, number> };

export class WorkerUnavailable extends Error {
  constructor() { super("Codex request worker unavailable"); }
}

export class WorkerStartFailed extends WorkerUnavailable {}

// Retain only the exact wire prefix consumed by the first worker. Fixed
// blocks bound the overhead even if the client sends one byte at a time.
const BLOCK = 64 * 1024;
const REQUEST_CAP = 8 * 1024 ** 2;
const TOTAL_CAP = 16 * 1024 ** 2;
class RetryBuffer {
  private static allocated = 0;
  private blocks: Uint8Array<ArrayBuffer>[] = [];
  private size = 0;
  available = true;

  append(part: Buffer) {
    if (!this.available) return;
    if (this.size + part.length > REQUEST_CAP) return this.release();
    for (let at = 0; at < part.length;) {
      const offset = this.size % BLOCK;
      if (!offset) {
        if (RetryBuffer.allocated + BLOCK > TOTAL_CAP) return this.release();
        this.blocks.push(new Uint8Array(BLOCK));
        RetryBuffer.allocated += BLOCK;
      }
      const n = Math.min(BLOCK - offset, part.length - at);
      this.blocks.at(-1)!.set(part.subarray(at, at + n), offset);
      at += n;
      this.size += n;
    }
  }

  take() {
    const block = this.blocks.shift();
    if (!block) return;
    RetryBuffer.allocated -= BLOCK;
    const n = Math.min(this.size, BLOCK);
    this.size -= n;
    return n === BLOCK ? block : block.slice(0, n);
  }

  release() {
    this.available = false;
    RetryBuffer.allocated -= BLOCK * this.blocks.length;
    this.blocks.length = 0;
  }
}

export class HttpRewriters {
  private slots = new Set<Slot>();
  private owners = new Map<string, Owner>();
  private clock = 0;
  private closed = false;

  get cold() { return !this.closed && ![...this.slots].some(slot=>slot.ready || slot.active); }

  private retire(slot: Slot) {
    if (!this.slots.delete(slot)) return;
    clearTimeout(slot.idle);
    for (const [id, owner] of this.owners) if (owner.slot === slot) this.owners.delete(id);
    for (const port of slot.ports) port.close();
    void slot.worker.terminate();
  }

  close() {
    this.closed = true;
    for (const slot of this.slots) this.retire(slot);
  }

  private createSlot(): Slot | undefined {
    // Let Node filter process-only options (the installed engine uses
    // --report-*). Explicitly replaying those flags invalidates Worker().
    let worker: Worker;
    try {
      worker = new Worker(new URL("./http-worker.ts", import.meta.url),
        process.execArgv.some(arg => arg.startsWith("--input-type")) ? { execArgv: [] } : {});
    } catch { return; }
    const slot: Slot = { worker, active: 0, touched: 0, ports: new Set(), ready:false };
    worker.once("message",()=>{ slot.ready=true; });
    worker.once("error", () => this.retire(slot));
    worker.once("exit", () => this.retire(slot));
    worker.unref();
    this.slots.add(slot);
    return slot;
  }

  private expireIdle(slot: Slot) {
    if (!slot.ports.size && this.slots.has(slot))
      slot.idle = setTimeout(() => this.retire(slot), IDLE_MS).unref();
  }

  // A declined upgrade can precede HTTP. Load the worker without reserving
  // a thread or extending its lifetime if the client never follows up.
  warm() {
    if (this.closed || this.slots.size) return;
    const slot = this.createSlot();
    if (slot) this.expireIdle(slot);
  }

  private pick(thread: string, avoid?: Slot) {
    let owner = this.owners.get(thread);
    if (avoid && owner?.slot === avoid) owner = undefined;
    // A past assignment must not strand an otherwise idle thread behind
    // another chat. Keep an outstanding exchange and its 413 hints together.
    if (owner && owner.slot.active && !owner.requests && owner.holdUntil < Date.now() &&
        (this.slots.size < THREADS || [...this.slots].some(s => !s.active))) owner = undefined;
    if (!owner) {
      let slot = [...this.slots].filter(s => s !== avoid).sort((a, b) => a.active - b.active || a.touched - b.touched)[0];
      // Reuse idle workers across chats. Only grow for concurrent work;
      // retries still prefer any surviving peer, even a busy one.
      if (this.slots.size < THREADS && (!slot || (!avoid && slot.active > 0)))
        slot = this.createSlot() ?? slot;
      if (!slot) throw new WorkerUnavailable();
      owner = { slot, requests: 0, holdUntil: 0 };
    }
    this.owners.delete(thread);
    if (this.owners.size >= 128) this.owners.delete(this.owners.keys().next().value!);
    this.owners.set(thread, owner);
    owner.slot.touched = ++this.clock;
    return owner;
  }

  async prepare(req: Readable, work: Work, signal: AbortSignal, count: (bytes: number) => void): Promise<Completion> {
    const prefix = new RetryBuffer();
    let sent = 0;
    let avoid: Slot | undefined;
    const consume = (part: Buffer) => {
      prefix.append(part);
      count(sent += part.length);
    };
    try {
      for (let retry = false; ; retry = true) {
        signal.throwIfAborted();
        if (req.destroyed && !req.readableEnded) throw new Error("Codex upload interrupted");
        if (this.closed) throw new WorkerUnavailable();
        try {
          const owner = this.pick(work.thread, avoid);
          avoid = owner.slot;
          const result = await this.exchange(owner, req, work, signal, consume, retry ? prefix : undefined);
          if (retry) result.value.report.workerRetried = true;
          return result;
        } catch (error) {
          // A constructor failure with no surviving slot is the only way
          // pick can fail before assigning avoid. Even a zero-byte exchange
          // has taken ownership of the stream and cannot hand it back.
          if (error instanceof WorkerUnavailable && retry && !avoid && !sent && !this.closed &&
              !signal.aborted && req.readable && !req.readableDidRead && !req.readableFlowing)
            throw new WorkerStartFailed();
          if (!(error instanceof WorkerUnavailable) || retry || !prefix.available || this.closed) throw error;
          // Only the local processor failed. No upstream request has started.
          prefix.available = false;
        }
      }
    } catch (error) {
      if (!(error instanceof WorkerStartFailed)) req.resume();
      throw error;
    } finally { prefix.release(); }
  }

  private async exchange(owner: Owner, req: Readable, work: Work, signal: AbortSignal,
    consume: (part: Buffer) => void, replay?: RetryBuffer): Promise<Completion> {
    const { slot } = owner;
    owner.requests++;
    clearTimeout(slot.idle);
    slot.active++;
    const { port1: port, port2 } = new MessageChannel();
    slot.ports.add(port);
    port.once("close", () => {
      owner.requests--;
      slot.ports.delete(port);
      if (!slot.ports.size && this.slots.has(slot))
        slot.idle = setTimeout(() => this.retire(slot), IDLE_MS).unref();
    });
    try {
      return await new Promise<Completion>((resolve, reject) => {
        let pending = 0, settled = false, reading = false;
        let pausedAt: number | undefined, pausedMs = 0, pauses = 0, eofAt = 0;
        const endPause = () => {
          if (pausedAt === undefined) return;
          pausedMs += performance.now() - pausedAt;
          pausedAt = undefined;
        };
        const post = (bytes: Uint8Array<ArrayBuffer>) => {
          pending += bytes.length;
          if (pending >= WINDOW) {
            if (pausedAt === undefined) { pausedAt = performance.now(); pauses++; }
            req.pause();
          }
          try { port.postMessage(bytes, [bytes.buffer]); }
          catch { unavailable(); }
        };
        const write = (part: Buffer) => {
          consume(part);
          // The first TCP buffer can also contain authentication headers.
          // Transfer only this body slice, never its backing allocation.
          post(new Uint8Array(part));
        };
        const end = () => {
          endPause();
          eofAt = performance.now();
          try { port.postMessage(null); }
          catch { unavailable(); }
        };
        const pump = () => {
          // Respect the same credit window on replay. Do not consume the
          // next client byte or send EOF until the prefix has been posted.
          while (!settled && pending < WINDOW && !reading) {
            const bytes = replay?.take();
            if (bytes) { post(bytes); continue; }
            reading = true;
            if (req.readableEnded) return end();
            req.once("end", end);
            req.on("data", write);
          }
          if (!settled && pending < WINDOW) req.resume();
        };
        const clean = () => {
          req.off("data", write);
          req.off("end", end);
          req.off("error", interrupted);
          req.off("close", closed);
          signal.removeEventListener("abort", interrupted);
          port.off("message", receive);
          port.off("close", unavailable);
          port.off("messageerror", unavailable);
          settled = true;
        };
        const fail = (error: Error) => {
          if (settled) return;
          req.pause();
          clean();
          port.close();
          reject(error);
        };
        const interrupted = () => fail(new Error("Codex upload interrupted"));
        const closed = () => { if (!req.readableEnded) interrupted(); };
        const unavailable = () => fail(new WorkerUnavailable());
        const receive = (reply: Reply) => {
          if (reply.type === "credit") {
            pending -= reply.bytes;
            if (pending < WINDOW / 2) { endPause(); pump(); }
            return;
          }
          if (reply.type === "selection") return fail(new SelectionUnavailable());
          if (reply.type === "error") return fail(reply.large ? new BodyTooLarge(reply.limit) : new Error("Codex body processing failed"));
          clean();
          if (work.replayLimit === undefined) port.close();
          // All intervals describe the successful exchange. Worker startup,
          // window pauses and reading can overlap, including on a retry.
          const timing: Record<string, number> = { pauses, pausedMs };
          if (reply.timing) {
            const { startedAt, eofAt: receivedAt, readAt, inflateMs, parseMs } = reply.timing;
            Object.assign(timing, {
              dispatchMs: startedAt - postedAt, eofDeliveryMs: receivedAt - eofAt,
              readMs: readAt - startedAt, readTailMs: readAt - receivedAt, inflateMs, parseMs,
            });
          }
          resolve({ value: reply.value, status: statusHandler(port, owner), timing });
        };
        signal.addEventListener("abort", interrupted, { once: true });
        req.once("error", interrupted);
        req.once("close", closed);
        port.once("close", unavailable);
        port.once("messageerror", unavailable);
        port.on("message", receive);
        const start: Start = { work, port: port2 };
        const postedAt = performance.now();
        try { slot.worker.postMessage(start, [port2]); }
        catch { port2.close(); unavailable(); return; }
        pump();
      });
    } finally { slot.active--; }
  }
}

// Separate scope so waiting for a late HTTP response keeps no upload buffers.
function statusHandler(port: MessagePort, owner: Owner) {
  let sent = false;
  return (rejectedBytes?: number) => {
    if (sent) return;
    sent = true;
    if (rejectedBytes !== undefined) {
      owner.holdUntil = Date.now() + 60_000;
      port.postMessage(rejectedBytes);
    }
    port.close();
  };
}
