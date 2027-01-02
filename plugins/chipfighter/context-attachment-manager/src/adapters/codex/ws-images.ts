// Codex WS can compress successive same-size tool images against each
// other. Keep originals intact, separate complete result groups, and never
// try to split one output (or parallel results) into extra messages.
import { autoFeatureNote, featureNote } from "../../core/words.ts";
import { knownImageDigest } from "../../core/images.ts";
import { containsNativeVideo } from "./video-native.ts";
import { toolOutputEnd, type ImageRef } from "../protocols/openai-responses/images.ts";

type Json = Record<string, any>;
const features = new Set([featureNote("en"), featureNote("zh"), autoFeatureNote("en"), autoFeatureNote("zh")]);
const hasNote = (item?: Json) => item?.type === "message" && item.role === "developer" &&
  item.content?.length === 1 && features.has(item.content[0]?.text);

// No quality evidence for native files, audio/video or remote data on this
// route. Let Codex replay the regular HTTP request before sending this frame.
export function needsFullMedia(input: Json[], historicalAudio?: Set<Json>) {
  if(containsNativeVideo(input))return true;
  for (const item of input) {
    if (item.type === "image_generation_call" || /(?:^|_)(?:audio|video|file|document)$/.test(item.type)) return true;
    for (const parts of [item.content, item.output]) {
      if (!Array.isArray(parts)) continue;
      for (const p of parts) {
        if (p?.type === "input_image" || p?.type === "output_image") {
          if (p.file_id != null) return true;
          if (knownImageDigest(p)?.mime?.startsWith("image/")) continue;
          if (typeof p.image_url !== "string" || !p.image_url.startsWith("data:image/")) return true;
        } else if (historicalAudio && p?.type === "input_audio" &&
            (item.type === "function_call_output" || item.type === "custom_tool_call_output") &&
            parts === item.output && typeof p.audio_url === "string" && p.audio_url.startsWith("data:audio/")) {
          historicalAudio.add(p);
        } else if (/(?:^|_)(?:image|audio|video|file|document)(?:_|$)/.test(p?.type)) return true;
      }
    }
  }
  return false;
}

// Run after normal selection, including restored pinned originals. Distinct
// A/B/A' at the same geometry still collide even if B has a different size.
// A full reconnect and the concatenated deltas produce the same boundaries.
export const SAME_SIZE = "same-size images require HTTP";
const separator = () => ({type:"message",role:"developer",content:[{type:"input_text",text:""}]});
const separatorBytes = Buffer.byteLength(JSON.stringify(separator())) + 1; // comma in a nonempty input
export function groupOriginals(input: Json[], refs: ImageRef[], transport: "ws" | "replay" = "ws",
  remainingBytes?: () => number): { input: Json[] } | { reason: string } {
  if (!refs.length) return { input };
  const after = new Set<number>();
  const seen = new Map<string,string>();
  let end = -1;
  let checkedThrough = -1;
  for (const ref of refs) {
    const { width, height, contentId, item } = ref;
    if (!width || !height || ref.part === null || !ref.base64Chars) {
      if (transport === "ws") return { reason: "unknown image dimensions" };
      // An unverified result can share the current parallel group. Stop
      // before that group without undoing earlier independent boundaries.
      if (item <= end) after.delete(end);
      break;
    }
    if (item > end) {
      seen.clear();
      const last = toolOutputEnd(input, item);
      end = last ?? item;
      if (transport === "replay" && last !== null) {
        // This group and the rest had to travel over full HTTP. Inspect
        // each item at most once and keep all earlier verified boundaries.
        if (needsFullMedia(input.slice(checkedThrough + 1, end + 1))) break;
        checkedThrough = end;
      }
      if (last !== null && !hasNote(input[end+1])) after.add(end);
    }
    const geometry = width + "x" + height;
    const previous = seen.get(geometry);
    if (previous && previous !== contentId) {
      if (transport === "ws") return { reason: SAME_SIZE };
      // HTTP replays only the boundaries already sent over WS. Leave
      // the conflicting group and all later HTTP results intact.
      after.delete(end);
      break;
    }
    seen.set(geometry, contentId);
  }
  if (!after.size) return { input };
  // HTTP can omit optional boundaries when the hard ceiling leaves no
  // room for them. Preserve the earliest ones for the longest prefix.
  let left = transport === "replay" && remainingBytes ? Math.floor(remainingBytes() / separatorBytes) : after.size;
  if (left < 1) return { input };
  const next: Json[] = [];
  for (const [i,item] of input.entries()) {
    next.push(item);
    if (left && after.has(i)) {
      next.push(separator());
      left--;
    }
  }
  return { input: next };
}
