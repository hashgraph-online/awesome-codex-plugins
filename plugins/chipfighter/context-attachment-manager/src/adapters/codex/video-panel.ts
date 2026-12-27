// Local-only MCP App data. No media, file names, or project identifiers are
// returned in model content. A panel binding never substitutes for the owner.
import { parentPort, workerData, Worker } from "node:worker_threads";
import { THREAD_ID } from "../../core/selection.ts";
import { videoAvailable } from "../../core/media/enabled.ts";
import { videoPanelScope } from "./media-scope.ts";
import { PLUGIN_ID } from "./install.ts";

type Json = Record<string,any>;
const mb = 1024 ** 2;
export const videoPanelDeclaration = (zh: boolean) => ({
  name: "cam_video_panel", title: zh ? "项目视频版本" : "Project video versions",
  description: zh ? "仅在当前任务的本地面板内管理已授权的 MP4。" : "Manage authorized MP4s in this task's local panel.",
  inputSchema: { type: "object", required: ["action"], additionalProperties: false, properties: {
    action: { type: "string", enum: ["list","capture","preview","play"] }, lang: { type: "string" },
    file: { type: "string", maxLength: 2048 }, id: { type: "string" }, time: { type: "number", minimum: 0 },
  }},
  _meta: { ui: { visibility: ["app"] } },
});
const result = (video: Json) => ({ content: [], _meta: { video } });
const failure = (reason: string) => ({ ...result({reason}), isError: true });

function owner(args: Json, meta?: Json) {
  const thread = meta?.threadId ?? meta?.thread_id;
  if (typeof thread !== "string" || !THREAD_ID.test(thread) || !meta ||
      ["threadId","thread_id","sessionId","session_id"].some(k => k in meta && meta[k] !== thread) ||
      ["x-codex-turn-metadata","itemId","callId","turnId","turn_id","subagent_kind","parent_thread_id",
        "forked_from_thread_id","x-openai-subagent","x-codex-parent-thread-id"].some(k => k in meta) ||
      (meta.plugin_id != null && meta.plugin_id !== PLUGIN_ID) || !args || typeof args !== "object") return;
  const fields = args.action === "list" ? [] : args.action === "capture" ? ["file"] :
    args.action === "preview" ? ["id","time"] : args.action === "play" ? ["id"] : null;
  if (!fields || Object.keys(args).some(k=>!["action","lang",...fields].includes(k)) ||
      fields.some(k=>!(k in args)) || ("id" in args && (typeof args.id !== "string" || args.id.length>128)) ||
      ("time" in args && (!Number.isFinite(args.time) || args.time<0)) ||
      ("file" in args && (typeof args.file !== "string" || args.file.length>2048))) return;
  return thread;
}

export async function panelVideo(root: string, home: string, args: Json, meta?: Json) {
  const thread = owner(args,meta);
  if (!thread) return failure("denied");
  try {
    const base = videoPanelScope(home,thread);
    if (!videoAvailable(root)) return failure("denied");
    const { VideoStore }=await import("../../core/media/video-store.ts");
    using store = new VideoStore(root,{readOnly: args.action !== "capture"});
    const epoch = store.access(base);
    if (!epoch) return args.action==="list" ? result({active:false,versions:[],bytes:0,reason:"denied"}) : failure("denied");
    const scope = {...base,epoch};
    const recheck = () => {
      const latest = videoPanelScope(home,thread);
      if (latest.window !== scope.window || latest.actor !== scope.actor || latest.project !== scope.project ||
          latest.cutoff < scope.cutoff) throw Error("changed");
    };
    if (args.action==="capture") store.capture(scope,args.file,recheck);
    const rows = store.list(scope);
    let response: Json;
    if (args.action==="list" || args.action==="capture") {
      const versions = rows.map(({version: id,file,revision,at,bytes,info})=>({id,file,revision,at,bytes,...info}));
      response = { active:true, versions, bytes:store.status(scope).bytes };
    } else {
      const v = rows.find(x=>x.version===args.id);
      if (!v) return failure("changed");
      if (args.action==="play" && v.bytes>8*mb) return failure("limit");
      const {version,data} = store.read(scope,v.file,v.revision);
      if (version.version !== v.version) return failure("changed");
      if (args.action==="play") response = { id:v.version, url:"data:video/mp4;base64," + data.toString("base64") };
      else {
        const {previewVideo}=await import("../../core/media/video-decode.ts");
        const frame=previewVideo(data,args.time);
        if (frame.data.length>8*mb) return failure("limit");
        response = { id:v.version,time:frame.time,url:"data:image/png;base64,"+frame.data.toString("base64") };
      }
    }
    recheck();
    return store.access(scope)===epoch ? result(response) : failure("denied");
  } catch (error) {
    const message = error instanceof Error ? error.message : "";
    return failure(/quota|size|limit|large/i.test(message) ? "limit" : /changed/i.test(message) ? "changed" :
      /format|unsupported|codec|ffmpeg|timeline/i.test(message) ? "unsupported" : "unavailable");
  }
}

let running=0;
export async function panelVideoAsync(root: string,home: string,args: Json,meta?: Json) {
  const threadId=owner(args,meta);
  if (!threadId) return failure("denied");
  if (running>=4) return failure("limit");
  running++;
  try {
    return await new Promise<Json>((resolve,reject)=>{
      const worker=new Worker(new URL(import.meta.url),{workerData:{action:"video-panel",root,home,args,threadId}});
      const timer=setTimeout(()=>{void worker.terminate();reject(Error());},45000);
      worker.once("message",resolve);
      worker.once("error",reject);
      worker.once("exit",()=>{clearTimeout(timer);reject(Error());});
    });
  } catch { return failure("unavailable"); }
  finally { running--; }
}

if (parentPort && workerData?.action==="video-panel") {
  const {root,home,args,threadId}=workerData;
  parentPort.postMessage(await panelVideo(root,home,args,{threadId}));
}
