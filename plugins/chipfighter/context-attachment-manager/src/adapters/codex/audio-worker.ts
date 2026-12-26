// The synchronous file reader must never stall other chats on the shared proxy.
import { parentPort, workerData } from "node:worker_threads";
import { setTimeout as wait } from "node:timers/promises";
import { MediaStore } from "../../core/media/store.ts";
import { prepareCodexAudio } from "./media.ts";
import { audioEvidence } from "./media-scope.ts";
import { effectiveSelection } from "./selection.ts";
import { join } from "node:path";

if (parentPort && (workerData?.action === "prepare-audio" || workerData?.action === "prepare-video")) {
  const {root,home,cap,account,meta,clips,cutoff} = workerData;
  try {
    let evidence;
    for (let n=0; n<=6; n++) {
      try {
        evidence=audioEvidence(home,cap.thread,cap.turn,account,meta,true);
        break;
      } catch { if (n<6) await wait(50); }
    }
    if (!evidence || evidence.cutoff<=cutoff ||
        !effectiveSelection(cap.thread,join(home,"sessions"),join(root,"selection")).auto) throw Error();
    if(workerData.action==="prepare-video"){
      const {prepareVideo}=await import("./video-group.ts");
      parentPort.postMessage(await prepareVideo(root,home,evidence,cap,clips));
    }else{
      using store=new MediaStore(root);
      parentPort.postMessage({...prepareCodexAudio(store,home,evidence,cap,clips),action:evidence.action});
    }
  } catch { parentPort.postMessage(null); }
}
