// Internal preparation boundary. No model-facing tool is registered in C2.
// The engine snapshots a verified official request's capability. Its epoch
// must not be reacquired when executing a delayed or retried tool call.
import type { MediaStore } from "../../core/media/store.ts";
import type { AudioCall, AudioChoice, AudioView } from "../../core/media/types.ts";
import { codexMediaScope, type CodexMediaEvidence } from "./media-scope.ts";

export type AudioCapability = Pick<AudioCall,"epoch" | "route" | "engine" | "model" | "thread" | "turn">;

export function prepareCodexAudio(store: MediaStore, home: string, evidence: CodexMediaEvidence,
    current: AudioCapability, choices: AudioChoice[], beforeIssue?: (views: AudioView[]) => void) {
  const scope = codexMediaScope(home, evidence);
  if (scope.thread !== current.thread || scope.turn !== current.turn ||
      !current.epoch || current.epoch !== store.access(scope)) throw Error("Inactive audio capability");
  const {epoch, route, engine, model} = current;
  const call: AudioCall = {...scope, epoch, route, engine, model, item:evidence.itemId,
    call:evidence.callId, nested:evidence.meta.callId};
  // Check the host again inside the write transaction. An aborted turn
  // must not leave a new version published under a later turn's authority.
  const group = store.prepare(call,choices,()=>{
    const after = codexMediaScope(home, evidence);
    if (after.window !== call.window || after.actor !== call.actor || after.project !== call.project ||
        store.access(after) !== epoch) throw Error("Audio scope changed");
  },beforeIssue);
  return {call,group};
}
