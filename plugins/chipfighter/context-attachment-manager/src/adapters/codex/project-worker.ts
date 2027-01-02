// Keep synchronous native scans off the shared proxy loop. Serialize calls
// from the same session so a burst cannot occupy both workers.
import { parentPort, Worker, workerData } from "node:worker_threads";
import { codexProjectCall } from "./media-scope.ts";

type Input = Parameters<typeof codexProjectCall>;
type Result = ReturnType<typeof codexProjectCall> | null;
type Job = { input: Input; until: number; finish: (result: Result) => void };
type Slot = { worker: Worker; session?: string; job?: Job; idle?: NodeJS.Timeout };
const timeout = 5000, idle = 120_000;

export class CodexProjectCalls {
  private readonly slots = new Set<Slot>();
  private readonly waiting = new Set<Job>();

  verify(...input: Input): Promise<Result> {
    if (this.waiting.size >= 16) return Promise.resolve(null);
    return new Promise(resolve => {
      const job: Job = {
        input, until: performance.now() + timeout,
        finish: result => {
          clearTimeout(timer);
          resolve(performance.now() <= job.until ? result : null);
        },
      };
      const timer = setTimeout(() => {
        if (this.waiting.delete(job)) return job.finish(null);
        for (const slot of this.slots) if (slot.job === job) return this.retire(slot);
      }, timeout);
      this.waiting.add(job);
      this.dispatch();
    });
  }

  private dispatch() {
    for (const job of this.waiting) {
      const session = job.input[3].threadId;
      const slots = [...this.slots];
      let slot = slots.find(s => s.session === session) ?? slots.find(s => !s.job);
      if (slot?.job) continue;
      if (!slot && slots.length >= 2) return;
      this.waiting.delete(job);
      if (performance.now() >= job.until) { job.finish(null); continue; }
      try {
        slot ??= this.create();
        clearTimeout(slot.idle);
        slot.session = session;
        slot.job = job;
        slot.worker.postMessage(job.input);
      } catch {
        if (slot) this.retire(slot);
        else job.finish(null);
      }
    }
  }

  private create() {
    const worker = new Worker(new URL(import.meta.url), {
      workerData: "codex-project",
      ...(process.execArgv.some(arg => arg.startsWith("--input-type")) && { execArgv: [] }),
    });
    const slot: Slot = { worker };
    this.slots.add(slot);
    worker.on("message", (result: Result) => {
      if (!slot.job) return;
      slot.job.finish(result);
      slot.job = undefined;
      slot.idle = setTimeout(() => this.retire(slot), idle).unref();
      this.dispatch();
    });
    worker.once("error", () => this.retire(slot));
    worker.once("exit", () => this.retire(slot));
    worker.unref();
    return slot;
  }

  private retire(slot: Slot) {
    if (!this.slots.delete(slot)) return;
    clearTimeout(slot.idle);
    slot.job?.finish(null);
    slot.job = undefined;
    void slot.worker.terminate();
    this.dispatch();
  }
}

if (parentPort && workerData === "codex-project") {
  const port = parentPort;
  port.on("message", (input: Input) => {
    try { port.postMessage(codexProjectCall(...input)); }
    catch { port.postMessage(null); }
  });
}
