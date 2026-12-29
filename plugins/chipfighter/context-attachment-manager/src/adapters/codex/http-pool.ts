// The network loop retains request ownership and transport policy. Keep worker
// affinity for incremental history and per-turn 413 hints. No socket or headers
// leave the engine. A slow upload does not reserve an entire worker.
import type { Readable } from "node:stream";
import { MessageChannel, Worker, type MessagePort } from "node:worker_threads";
import { BodyTooLarge } from "../../core/engine/request-body.ts";
import type { Prepared, Reply, Start, Work } from "./http-work.ts";

type Slot = {
  worker: Worker; active: number; touched: number; idle?: NodeJS.Timeout;
  ports: Set<MessagePort>;
};
type Owner = { slot: Slot; requests: number; holdUntil: number };
const WINDOW = 1024 ** 2;
const THREADS = 2;
const IDLE_MS = 120_000;
type Completion = { value: Prepared; status: (rejectedBytes?: number) => void };

export class HttpRewriters {
  private slots = new Set<Slot>();
  private owners = new Map<string, Owner>();
  private clock = 0;

  private retire(slot: Slot) {
    if (!this.slots.delete(slot)) return;
    clearTimeout(slot.idle);
    for (const [id, owner] of this.owners) if (owner.slot === slot) this.owners.delete(id);
    for (const port of slot.ports) port.close();
    void slot.worker.terminate();
  }

  close() {
    for (const slot of this.slots) this.retire(slot);
  }

  private pick(thread: string) {
    let owner = this.owners.get(thread);
    // A past assignment must not strand an otherwise idle thread behind
    // another chat. Keep an outstanding exchange and its 413 hints together.
    if (owner && owner.slot.active && !owner.requests && owner.holdUntil < Date.now() &&
        (this.slots.size < THREADS || [...this.slots].some(s => !s.active))) owner = undefined;
    if (!owner) {
      let slot = [...this.slots].sort((a, b) => a.active - b.active || a.touched - b.touched)[0];
      if (this.slots.size < THREADS) {
        // Let Node filter process-only options (the installed engine uses
        // --report-*). Explicitly replaying those flags invalidates Worker().
        const worker = new Worker(new URL("./http-worker.ts", import.meta.url),
          process.execArgv.some(arg => arg.startsWith("--input-type")) ? { execArgv: [] } : {});
        const created: Slot = { worker, active: 0, touched: 0, ports: new Set() };
        worker.once("error", () => this.retire(created));
        worker.once("exit", () => this.retire(created));
        worker.unref();
        this.slots.add(created);
        slot = created;
      }
      owner = { slot, requests: 0, holdUntil: 0 };
    }
    this.owners.delete(thread);
    if (this.owners.size >= 128) this.owners.delete(this.owners.keys().next().value!);
    this.owners.set(thread, owner);
    owner.slot.touched = ++this.clock;
    return owner;
  }

  async prepare(req: Readable, work: Work, signal: AbortSignal, count: (bytes: number) => void,
    acceptPause: (notice: boolean) => boolean): Promise<Completion> {
    signal.throwIfAborted();
    const owner = this.pick(work.thread);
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
        let sent = 0, pending = 0, settled = false;
        const write = (part: Buffer) => {
          count(sent += part.length);
          pending += part.length;
          if (pending >= WINDOW) req.pause();
          // The first TCP buffer can also contain authentication headers.
          // Transfer only this body slice, never its backing allocation.
          const bytes = new Uint8Array(part);
          port.postMessage(bytes, [bytes.buffer]);
        };
        const end = () => port.postMessage(null);
        const clean = () => {
          req.off("data", write);
          req.off("end", end);
          req.off("error", fail);
          signal.removeEventListener("abort", fail);
          port.off("message", receive);
          port.off("close", fail);
          settled = true;
        };
        const fail = (error?: unknown) => {
          if (settled) return;
          clean();
          port.close();
          req.resume();
          reject(error instanceof BodyTooLarge ? error : new Error("Codex request worker unavailable"));
        };
        const receive = (reply: Reply) => {
          if (reply.type === "credit") {
            pending -= reply.bytes;
            if (pending < WINDOW / 2) req.resume();
            return;
          }
          if (reply.type === "error") return fail(reply.large ? new BodyTooLarge(reply.limit) : undefined);
          if (reply.type === "pause" && !acceptPause(reply.notice)) { port.postMessage("continue"); return; }
          clean();
          if (reply.type === "pause" || work.replayLimit === undefined) port.close();
          resolve({ value: reply.value, status: statusHandler(port, owner) });
        };
        signal.addEventListener("abort", fail, { once: true });
        port.once("close", fail);
        port.on("message", receive);
        const start: Start = { work, port: port2 };
        try { slot.worker.postMessage(start, [port2]); }
        catch { port2.close(); fail(); return; }
        req.once("error", fail);
        req.once("end", end);
        req.on("data", write);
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
