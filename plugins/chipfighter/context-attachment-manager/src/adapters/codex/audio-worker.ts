// The synchronous file reader must never stall other chats on the shared proxy.
import { parentPort, workerData } from "node:worker_threads";
import { setTimeout as wait } from "node:timers/promises";
import { MediaStore } from "../../core/media/store.ts";
import { MediaRequestError } from "../../core/media/feedback.ts";
import { mediaKey } from "./media-loop.ts";
import { prepareCodexAudio } from "./media.ts";
import { audioEvidence, codexMediaScope } from "./media-scope.ts";
import { effectiveSelection } from "./selection.ts";
import { join } from "node:path";

async function handle(data: any) {
  const { root, home, cap, account, meta, clips, cutoff, blocked } = data;
  const check = (group: Parameters<typeof mediaKey>[0]) => {
    if (blocked?.length && blocked.includes(mediaKey(group))) throw new MediaRequestError("duplicate");
  };
  try {
    let evidence;
    for (let n = 0; n <= 6; n++) {
      try {
        evidence = audioEvidence(home, cap.thread, cap.turn, account, meta, true);
        break;
      } catch { if (n < 6) await wait(50); }
    }
    if (!evidence || evidence.cutoff <= cutoff ||
        !effectiveSelection(cap.thread, join(home, "sessions"), join(root, "selection")).auto) throw Error();
    try {
      if (data.action === "prepare-video") {
        const { prepareVideo } = await import("./video-group.ts");
        parentPort!.postMessage(await prepareVideo(root, home, evidence, cap, clips, views => check({ kind: "video", views })));
      } else {
        using store = new MediaStore(root);
        parentPort!.postMessage({ ...prepareCodexAudio(store, home, evidence, cap, clips, views => check({ views })), action: evidence.action });
      }
    } catch (err) {
      if (!(err instanceof MediaRequestError) || !evidence.action) throw err;
      // A cancellation or changed host action must suppress even a safe hint.
      const call = codexMediaScope(home, evidence);
      parentPort!.postMessage({ call: { ...call, call: evidence.callId }, action: evidence.action, feedback: err.feedback });
    }
  } catch { parentPort!.postMessage(null); }
}

if (parentPort) {
  if (workerData?.action === "prepare-audio" || workerData?.action === "prepare-video") {
    void handle(workerData);
  } else if (workerData?.pooled) {
    parentPort.on("message", (data: any) => {
      if (data?.action === "prepare-audio" || data?.action === "prepare-video") void handle(data);
    });
  }
}
