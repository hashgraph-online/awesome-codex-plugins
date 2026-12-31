// A panel can drive just its own project. The engine drives every opt-in.
// Both are safe to run together. File checks and copying stay off the proxy
// event loop, and no worker is started until a catalog requests collection.
import { parentPort, Worker, workerData } from "node:worker_threads";
import { ProjectScanner, watchedProjects } from "./core/project/watch-scan.ts";

export function watchProjects(dataRoot: string, active: () => boolean, projectDir?: string): () => void {
  const stopped = new Int32Array(new SharedArrayBuffer(4));
  let worker: Worker | undefined, busy = false;
  const running = () => !Atomics.load(stopped,0) && active();
  async function poll() {
    if (busy || !running()) return;
    busy = true;
    try {
      if (!worker) {
        let found = false;
        for await (const _ of watchedProjects(dataRoot,projectDir)) { found = true; break; }
        if (!found || !running()) return;
        worker = new Worker(new URL(import.meta.url),{
          workerData:{action:"project-watch",dataRoot,projectDir,stopped},
        });
        worker.on("message",()=>{ busy = false; });
        worker.on("error",()=>{ /* A later poll can retry. */ });
        worker.once("exit",()=>{ worker = undefined; busy = false; });
        worker.unref();
      }
      worker.postMessage("scan");
    } catch { /* Local collection must not interrupt the host. */ }
    finally { if (!worker) busy = false; }
  }
  const timer = setInterval(poll,2000).unref();
  void poll();
  return () => {
    clearInterval(timer);
    Atomics.store(stopped,0,1);
    worker?.postMessage("stop");
  };
}

if (parentPort && workerData?.action === "project-watch") {
  const port = parentPort, scanner = new ProjectScanner();
  const {dataRoot,projectDir,stopped} = workerData;
  const active = () => !Atomics.load(stopped,0);
  port.on("message",async task=>{
    if (task !== "scan" || !active()) return port.close();
    const count = await scanner.scan(dataRoot,active,projectDir).catch(()=>0);
    if (!count || !active()) port.close();
    else port.postMessage("ready");
  });
}
