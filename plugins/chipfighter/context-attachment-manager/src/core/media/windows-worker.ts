// Worker thread owning one persistent PowerShell process that compiles
// windowsReader once in memory and serves synchronous handle-walked reads.
import { spawn, type ChildProcessByStdio } from "node:child_process";
import type { Readable, Writable } from "node:stream";
import { workerData, type MessagePort } from "node:worker_threads";

type Config = { shell: string; cwd: string; env: Record<string, string | undefined>; maxBytes: number; port: MessagePort };
type Request = { line?: string; stop?: boolean; signal: Int32Array };
type Pending = {
  signal: Int32Array;
  resolve: (reply: { ok: boolean; data?: ArrayBuffer }) => void;
};

const { shell, cwd, env, maxBytes, port } = workerData as Config;
const command = "$ErrorActionPreference='Stop'\nAdd-Type -TypeDefinition $env:CAM_READER\n[ProjectWav]::Loop()";
const args = ["-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command];
const IDLE_MS = 60_000;

let child: ChildProcessByStdio<Writable, Readable, null> | null = null;
let idleTimer: ReturnType<typeof setTimeout> | null = null;
let chunks: Buffer[] = [];
let buffered = 0;
let pending: Pending | null = null;

function clearIdle() {
  if (idleTimer) { clearTimeout(idleTimer); idleTimer = null; }
}

function scheduleIdle() {
  clearIdle();
  idleTimer = setTimeout(() => stopChild(), IDLE_MS);
  idleTimer.unref();
}

function failPending() {
  if (!pending) return;
  const cur = pending;
  pending = null;
  cur.resolve({ ok: false });
}

function stopChild() {
  clearIdle();
  chunks = [];
  buffered = 0;
  if (child) {
    const proc = child;
    child = null;
    try { proc.stdin.end(); } catch {}
    try { proc.kill(); } catch {}
  }
  failPending();
}

function take(n: number): Buffer {
  if (chunks.length === 1 && chunks[0].length === n) {
    const out = chunks[0];
    chunks = [];
    buffered = 0;
    return out;
  }
  const combined = Buffer.concat(chunks, buffered);
  const out = combined.subarray(0, n);
  const rest = combined.subarray(n);
  chunks = rest.length ? [rest] : [];
  buffered = rest.length;
  return out;
}

function pump() {
  if (!pending || buffered < 5) return;
  const head = chunks[0].length >= 5 ? chunks[0] : Buffer.concat(chunks, buffered);
  const status = head[0];
  const len = head.readUInt32LE(1);
  if ((status !== 0 && status !== 1) || len > maxBytes) {
    stopChild();
    return;
  }
  if (buffered < 5 + len) return;
  const frame = take(5 + len);
  const cur = pending;
  pending = null;
  if (status === 1) {
    const copy = new Uint8Array(len);
    copy.set(frame.subarray(5));
    cur.resolve({ ok: true, data: copy.buffer });
  } else {
    cur.resolve({ ok: false });
  }
  scheduleIdle();
}

function ensureChild() {
  if (child && child.exitCode === null && !child.killed) return child;
  chunks = [];
  buffered = 0;
  const proc = spawn(shell, args, {
    cwd, env, windowsHide: true, stdio: ["pipe", "pipe", "ignore"],
  });
  proc.stdout.on("data", (chunk: Buffer) => {
    if (proc !== child) return;
    chunks.push(chunk);
    buffered += chunk.length;
    pump();
  });
  const onEnd = () => {
    if (proc !== child) return;
    child = null;
    chunks = [];
    buffered = 0;
    failPending();
  };
  proc.once("error", onEnd);
  proc.once("close", onEnd);
  proc.stdin.on("error", onEnd);
  child = proc;
  return proc;
}

port.on("message", ({ line, stop, signal }: Request) => {
  clearIdle();
  if (stop) {
    const done = () => {
      Atomics.store(signal, 0, 1);
      Atomics.notify(signal, 0);
    };
    const proc = child;
    if (!proc || proc.exitCode !== null) {
      stopChild();
      done();
      return;
    }
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      clearTimeout(guard);
      done();
    };
    const guard = setTimeout(finish, 1500);
    guard.unref();
    proc.once("close", finish);
    stopChild();
    return;
  }
  const reply = (res: { ok: boolean; data?: ArrayBuffer }) => {
    if (res.data) port.postMessage(res, [res.data]);
    else port.postMessage(res);
    Atomics.store(signal, 0, 1);
    Atomics.notify(signal, 0);
  };
  try {
    const proc = ensureChild();
    pending = { signal, resolve: reply };
    proc.stdin.write(line!, "ascii");
  } catch {
    stopChild();
    reply({ ok: false });
  }
});

port.once("close", () => stopChild());
