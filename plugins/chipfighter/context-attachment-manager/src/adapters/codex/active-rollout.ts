import { closeSync, fstatSync, openSync, statSync, type Stats } from "node:fs";

// Local to a worker or managed connection. Borrow only for synchronous
// page scans and omission checks, never to grant or serve an original.
// The caller must still resolve the path, stat it and check both boundaries.
const MAX_OPEN = 8;
let count = 0;
type Handle = { file:string; fd:number; timer:NodeJS.Timeout };
const idle = new Map<string, Handle>();
function discard(handle: Handle) {
  count--;
  clearTimeout(handle.timer);
  try { closeSync(handle.fd); } catch { /* Never reuse a failed handle. */ }
}

export class ActiveRollout {
  private open?: Handle;
  private closed = false;
  private session?: string;
  private large = false;
  private worker: boolean;

  // A dedicated worker already retains its index across slow tool calls.
  // Keep only its last read descriptor, never longer than worker lifetime.
  constructor(owner?: "worker") { this.worker=owner==="worker"; }

  // Only a read descriptor survives reconnect. No response, selection,
  // cached request, authorization or ancestor cut can cross this boundary.
  static forSession(dir: string, thread: string) {
    const page = new ActiveRollout();
    const key = page.session = JSON.stringify([dir,thread]);
    const handle = idle.get(key);
    if (handle) {
      idle.delete(key);
      clearTimeout(handle.timer);
      page.attach(handle.file,handle.fd);
      page.large = true;
    }
    return page;
  }

  private attach(file:string, fd:number) {
    this.open = {file,fd,timer:setTimeout(()=>this.release(),this.worker ? 120_000 : 15_000).unref()};
  }

  private release() {
    if (!this.open) return;
    discard(this.open);
    this.open = undefined;
  }

  close() {
    this.closed = true;
    const key = this.session, handle = this.open;
    if (key && handle && this.large && !idle.has(key)) {
      this.open = undefined;
      clearTimeout(handle.timer);
      handle.timer = setTimeout(() => { idle.delete(key); discard(handle); },15_000).unref();
      idle.set(key,handle);
    }
    this.release();
  }

  // A proof may use the handle for the current page only. It must still
  // read and check the original record bytes for this exact occurrence.
  forCheck(file: string) {
    return this.open?.file === file ? this.borrow(file, statSync(file)) : undefined;
  }

  borrow(file: string, observed: Stats): number | undefined {
    if (this.closed || !observed.ino || !observed.isFile() || observed.nlink !== 1) return;
    if (this.open?.file !== file) this.release();
    if (!this.open) {
      if (count >= MAX_OPEN && idle.size) {
        const [key,oldest] = idle.entries().next().value!;
        idle.delete(key);
        discard(oldest);
      }
      if (count >= MAX_OPEN) return;
      const fd = openSync(file,"r");
      this.attach(file,fd);
      count++;
    }
    try {
      const current = this.open!;
      const actual = fstatSync(current.fd);
      if (actual.ino === observed.ino && actual.dev === observed.dev &&
          actual.birthtimeMs === observed.birthtimeMs && actual.nlink === observed.nlink &&
          actual.size === observed.size && actual.ctimeMs === observed.ctimeMs &&
          actual.mtimeMs === observed.mtimeMs) {
        current.timer.refresh();
        this.large = actual.size >= 4*1024**2;
        return current.fd;
      }
    } catch { /* A stale descriptor falls back to a fresh open. */ }
    this.release();
  }
}
