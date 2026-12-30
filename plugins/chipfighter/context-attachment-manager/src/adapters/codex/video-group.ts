// Only the isolated video trial may derive model parts. Keep native video
// inputs untouched. Each tool action owns the ordered frames AND its audio.
import { createHash, randomBytes } from "node:crypto";
import { MediaRequestError } from "../../core/media/feedback.ts";
import type { VideoSpec } from "../../core/media/video-decode.ts";
import type { VideoScope } from "../../core/media/video-store.ts";
import { codexMediaScope, type CodexMediaEvidence } from "./media-scope.ts";
import type { AudioCapability } from "./media.ts";

type Json = Record<string,any>;
type Clip = VideoSpec & {file:string;revision?:number;cursor?:string};
type VideoView = {
  version: string; revision: number; file: string; start: number; end: number;
  count: number; track?: number; next?: number; cursor?:string;
};
export type VideoGroup = {
  kind: "video"; receipt: string; expires: number; views: VideoView[];
  parts: Json[]; bytes: number; decoded: number; frames: number; pixels: number;
};
const text = (text:string) => ({type:"input_text",text});
const seconds = (n:number) => Number(n.toFixed(9));
const interval = (a:number,b:number) => "["+seconds(a)+","+seconds(b)+")s";
export function videoReference(group:VideoGroup) {
  const pages=group.views.map((v,i)=>`#${i+1} revision ${v.revision} ${interval(v.start,v.end)}, ${v.count} frames, `+
    (v.track===undefined?"no audio":"track "+v.track)+(v.next===undefined?"":", next offset "+v.next+", cursor "+v.cursor))
    .join(". ")+". ";
  const more=group.views.some(v=>v.next!==undefined)?
    "To continue a clip, copy its original request and update only revision, offset and cursor. Do not fill in missing fields. ":"";
  return pages+more+group.receipt;
}
export function videoMarker(group:VideoGroup) {
  return "Reference only. No video unless frames or audio are attached. "+videoReference(group);
}
export const videoHint = {type:"message",role:"developer",content:[text(
  "For authorized local MP4 review use cam_view_clip in Code Mode. Review each export before overwriting. "+
  'Use a separate exec starting with // @exec: {"yield_time_ms":65000} on its own line. '+
  "Compare in one ordered clips list. Print only text(result.content[0].text). "+
  "For later pages add only the original file to the provided next clip parameters. Check frame times and sample bounds. "+
  "Do not infer sound from frames, unseen intervals from a page, or content from a receipt.")]};

function check(value:unknown):asserts value {
  if(!value) throw Error("Video group unavailable");
}

// A revision number can recur after reauthorization. Bind pagination to the
// immutable version and the requested time/track, never to a live pathname.
function cursorFor(version:string,spec:VideoSpec,offset:number) {
  return createHash("sha256").update(JSON.stringify([version,spec.start??0,spec.end,
    spec.track,spec.mode??"av",offset])).digest("hex").slice(0,32);
}

export async function prepareVideo(root:string,home:string,e:CodexMediaEvidence,cap:AudioCapability,clips:Clip[],
    beforeIssue?: (views:VideoView[])=>void) {
  check(process.env.CAM_VIDEO_TRIAL==="1" && e.action && e.thread===cap.thread && e.turn===cap.turn &&
    Array.isArray(clips) && clips.length>0 && clips.length<=4);
  const scope:VideoScope={...codexMediaScope(home,e),epoch:cap.epoch};
  const call={...scope,route:cap.route,model:cap.model,engine:cap.engine,item:e.itemId,call:e.callId,nested:e.meta.callId};
  const {VideoStore}=await import("../../core/media/video-store.ts");
  const {prepareVideoPage,videoPageSizes,videoPageLimits}=await import("../../core/media/video-decode.ts");
  using store=new VideoStore(root);
  const recheck=()=>{
    const after=codexMediaScope(home,e);
    check(after.window===scope.window && after.actor===scope.actor && after.project===scope.project);
  };
  check(store.access(scope)===cap.epoch);
  const current:string[]=[];
  let sourceBytes=0;
  const old=store.list(scope);
  for(const c of clips) {
    check(c && typeof c.file==="string" && c.file.length<=2048 && /\.mp4$/i.test(c.file) &&
      Object.keys(c).every(k=>["file","revision","start","end","track","mode","offset","limit","cursor"].includes(k)));
    check(c.offset ? !!c.cursor : c.cursor===undefined);
    if(c.revision===undefined) {
      check(!c.offset);
      current.push(c.file);
    } else {
      const name=c.file.replaceAll("\\","/").replace(/^\.\//,"");
      const saved=old.find(v=>v.file===name&&v.revision===c.revision&&v.cutoff<scope.cutoff);
      check(saved);
      if(c.offset&&cursorFor(saved.version,c,c.offset)!==c.cursor)throw new MediaRequestError("videoCursor");
    }
  }
  const captured=current.length?store.captureGroup(scope,current,recheck):[];
  const group:VideoGroup={kind:"video",receipt:"CAM-VIDEO-"+randomBytes(16).toString("hex"),
    expires:0,views:[],parts:[],bytes:0,decoded:0,frames:0,pixels:0};
  const requests=clips.map(c=>{
    const {file,revision,cursor:priorCursor,...spec}=c;
    const target=revision??captured.shift()!.revision;
    const {version,data}=store.read(scope,file,target);
    sourceBytes+=data.length;
    check(sourceBytes<=128*1024**2);
    return {spec,version,target,page:prepareVideoPage(data,spec)};
  });
  const sizes=videoPageSizes(requests.map(r=>r.page));
  group.views=requests.map(({spec,version,target,page},i)=>{
    const count=sizes[i];
    const {start,end,next,track}=page.bounds(count);
    const cursor=next===undefined?undefined:cursorFor(version.version,spec,next);
    return {version:version.version,file:version.file,revision:target,start,end,count,track,next,cursor};
  });
  beforeIssue?.(group.views);
  let volume=0;
  for(const [i,{spec,target,page}] of requests.entries()) {
    const {audio,frames,info,start,end,next}=page.decode(sizes[i]);
    if(frames.length&&(start<info.videoStart||end>info.videoEnd+1e-9))throw new MediaRequestError("videoRange");
    group.frames+=frames.length;
    group.pixels+=frames.length*info.height*info.width;
    check(group.frames<=videoPageLimits.frames && group.pixels<=videoPageLimits.pixels);
    const {cursor,track}=group.views[i];
    check(track===audio?.track && frames.length===sizes[i]);
    const more=next===undefined?"requested range ends here":"partial, next offset "+next;
    // Keep exact request fields, including omissions. Observed audio track
    // and rounded page bounds are evidence, not cursor inputs.
    const resume=cursor?JSON.stringify({...spec,revision:target,offset:next,cursor}):undefined;
    group.parts.push(text(`Attached video #${i+1} revision ${target}, source ${info.duration}s, requested `+
      interval(spec.start??0,spec.end??info.duration)+", page "+interval(start,end)+", "+more+
      `. ${frames.length} consecutive frames, time base ${info.timeBase}, source rotation ${info.rotation} degrees. `+
      (audio?"Audio follows.":info.tracks.length?"Picture only.":"Silent source.")+
      (resume?" Next cursor "+cursor+". Next clip parameters (add only the original file) "+resume:"")));
    for(const frame of frames) {
      volume+=frame.data.length;
      if(volume>48*1024**2)throw new MediaRequestError("videoPage");
      group.parts.push(text(`PTS ${frame.pts} at ${seconds(frame.time)}s`),
        {type:"input_image",image_url:"data:image/png;base64,"+frame.data.toString("base64")});
    }
    if(audio) {
      const track=info.tracks.find(t=>t.index===audio.track)!;
      const a=track.start+audio.first/audio.rate, b=track.start+audio.last/audio.rate;
      if(Math.abs(a-start)>1/audio.rate||Math.abs(b-end)>1/audio.rate)throw new MediaRequestError("videoRange");
      volume+=audio.data.length;
      group.decoded+=Math.max(audio.data.length,Math.ceil((audio.last-audio.first)*24000/audio.rate)*2);
      if(volume>48*1024**2||group.decoded>64*1024**2)throw new MediaRequestError("videoPage");
      group.parts.push(text(`Audio track ${audio.track}, ${interval(a,b)}, samples [${audio.first},${audio.last}) at ${audio.rate} Hz, `+
        `track start ${seconds(track.start)}s.`),
        {type:"input_audio",audio_url:"data:audio/wav;base64,"+audio.data.toString("base64")});
    }
  }
  group.bytes=Buffer.byteLength(JSON.stringify(group.parts));
  recheck();
  check(store.access(scope)===cap.epoch);
  group.expires=Date.now()+600_000;
  return {call,group,action:e.action};
}
