// Antigravity App 2.43 can drop MCP audio while forwarding images and the
// accompanying text. Reattach a verified clip only to that exact native
// result, after ordinary image rewriting. Never rewrite a signed response.
import { randomBytes } from "node:crypto";
import { isDeepStrictEqual } from "node:util";
import { appAllows, plainResult } from "./adapters/protocols/gemini/antigravity-parts.ts";
import { onlyFields } from "./adapters/protocols/json-fields.ts";
import type { Peer } from "./core/handoff/native.ts";
import { LruCache } from "./core/memory.ts";
import { ProjectStore } from "./core/project/store.ts";
import type { ProjectIdentity } from "./core/project/types.ts";

type Json = Record<string, any>;
type Pending = {
  who: ProjectIdentity; args: Json; step: number; epoch: number; expires: number; callId?: string;
};
export type AppAppend = (raw: Buffer, limit: number) => Promise<{raw: Buffer; valid: () => boolean} | null>;
const name = "mcp_context-attachment-manager_cam_project_read";

// Look only at the newest isolated call and its adjacent result. No guessing
// about partial, parallel or earlier tool actions in the transcript.
function candidate(body: Json) {
  const contents = body.request?.contents;
  if (!Array.isArray(contents) || contents.length < 3) return;
  const prior = contents.at(-2), last = contents.at(-1);
  if (prior?.role !== "model" || last?.role !== "model" || prior.parts?.length !== 1 || last.parts?.length !== 1) return;
  const a = prior.parts[0], b = last.parts[0], call = a?.functionCall, result = b?.functionResponse;
  if (result?.name !== name || call?.name !== name ||
      !onlyFields(a,"functionCall","thoughtSignature") || !onlyFields(call,"id","name","args") ||
      !plainResult(b) || result.willContinue !== undefined || typeof call.id !== "string" ||
      !/^[\w-]{1,256}$/.test(call.id) || call.id !== result.id || !appAllows(body.request,new Set([name]))) return;
  const output = result.response.output;
  if (output.length > 4096 || !output.includes('"projectAudio"')) return;
  const receipt = JSON.parse(output);
  if (typeof receipt.projectAudio !== "string" || !/^[a-f0-9]{32}\.[a-f0-9]{64}$/.test(receipt.projectAudio) ||
      receipt.audioDelivery !== "pending" || JSON.stringify(receipt) !== output) return;
  const {toolSummary,...args} = call.args;
  if (args.id !== receipt.id || toolSummary !== undefined && typeof toolSummary !== "string") return;
  if (result.parts !== undefined && (!Array.isArray(result.parts) || result.parts.some((p: Json)=>
    !onlyFields(p,"inlineData") || !onlyFields(p.inlineData,"mimeType","data") || p.inlineData.mimeType !== "image/png"))) return;
  for (const row of contents.slice(0,-2)) {
    for (const part of row.parts) if (part.functionCall?.id === call.id || part.functionResponse?.id === call.id ||
        part.functionResponse?.response?.output === output) return;
  }
  return {call,result,args,receipt,output};
}

export class AppAudio {
  private readonly pending = new LruCache<Pending>(64);
  issue(who: ProjectIdentity, args: Json, step: number, epoch: number) {
    const call = randomBytes(16).toString("hex");
    const scoped = {...who,call};
    this.pending.set(call,{who:scoped,args,step,epoch,expires:Date.now()+120_000});
    return scoped;
  }
  prepare(root: string, sender: Peer, json: Json, epoch: number,
      confirm: (project: string, args: Json, output: string) => boolean): AppAppend | null {
    try {
      const pair = candidate(json);
      if (!pair) return null;
      const {call,output,args,receipt} = pair;
      const key = receipt.projectAudio.slice(0,32), issued = this.pending.get(key);
      if (!issued || issued.epoch !== epoch || issued.step + 2 !== sender.step ||
          issued.who.session !== sender.session || issued.who.turn !== sender.turn ||
          issued.callId && issued.callId !== call.id || !isDeepStrictEqual(args,issued.args)) return null;
      const {who} = issued;
      const {id,...view} = args;
      const current = () => this.pending.get(key) === issued && issued.expires >= Date.now() &&
        confirm(who.project,call.args,output);
      return async (raw,limit) => {
        try {
          if (!current()) return null;
          const body = JSON.parse(raw.toString()), target = candidate(body);
          if (!target || !isDeepStrictEqual(target.call,call) || target.output !== output) return null;
          if (issued.callId && issued.callId !== call.id) return null;
          issued.callId = call.id;
          using store = new ProjectStore(root,who.project);
          if (store.audioProof(who,id,view) !== receipt.projectAudio) return null;
          const {parts,...info} = await store.read(who,id,view);
          const audio = parts.at(-1);
          if (audio?.type !== "audio" || audio.mimeType !== "audio/wav" ||
              !isDeepStrictEqual(receipt,{id,...info,audioDelivery:"pending",projectAudio:receipt.projectAudio})) return null;
          // A mixed result must still carry all the expected pictures, in order.
          const pictures = parts.slice(0,-1);
          const existing = target.result.parts ?? [];
          if (pictures.length !== existing.length || pictures.some((p,i)=>p.type !== "image" ||
              p.data !== existing[i].inlineData.data || p.mimeType !== existing[i].inlineData.mimeType)) return null;
          target.result.parts = [...existing,{inlineData:{mimeType:audio.mimeType,data:audio.data}}];
          target.result.response.output = JSON.stringify({id,...info,audioDelivery:"attached"});
          const next = Buffer.from(JSON.stringify(body));
          if (next.length > limit) return null;
          return {raw:next,valid:()=>{
            try {
              if (!current()) return false;
              using verify = new ProjectStore(root,who.project);
              return verify.audioProof(who,id,view) === receipt.projectAudio;
            } catch { return false; }
          }};
        } catch { return null; }
      };
    } catch { return null; }
  }
}
