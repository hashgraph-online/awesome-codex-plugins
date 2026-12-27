// The adapter binds a complete action to its verified source and identifies
// which clips survived a history trim. No platform cache or pricing model.
import { createHash } from "node:crypto";
import type { Lang } from "../lang.ts";
import { nativeSource, type NativeSource } from "./native-source.ts";

type Clip = NativeSource & { id: string };
export function nativeClip(scope: string, owner: string, row: number, part: number, mime: string, data: string): Clip | undefined {
  const source = nativeSource(mime, data);
  if (!source) return;
  const tag = createHash("sha256").update(JSON.stringify([scope, owner, row, part, source.mime, source.digest])).digest("hex");
  return { ...source, id: `AUD-${row + 1}-${part + 1}-${tag.slice(0, 24)}` };
}

export function nativePosition(id: unknown) {
  if (typeof id !== "string") return;
  const match = /^AUD-([1-9]\d{0,8})-([1-9]\d{0,8})-[0-9a-f]{24}$/.exec(id);
  if (match) return { row: Number(match[1]) - 1, part: Number(match[2]) - 1 };
}

function describe(clip: Clip) {
  const duration = clip.durationMs ? clip.durationMs + " ms" : "MP3";
  const span = clip.maxSpanMs ? ", endMs-startMs <= " + clip.maxSpanMs : "";
  return clip.id + " " + duration + span;
}

// The newest result and identical retries keep their actual audio. A later
// model action permits retiring the group. An explicit replay is a new group.
export function planNativeGroup(clips: { clip: Clip; present: boolean }[], progressed: boolean, lang: Lang) {
  const omitted = new Map<string, string>(), absent: string[] = [];
  for (const { clip, present } of clips) {
    if (!present) absent.push(describe(clip));
    else if (progressed) omitted.set(clip.id, lang === "zh"
      ? `[历史音频已省略 ${describe(clip)}｜按需用 cam_read_audio 回听]`
      : `[Earlier audio omitted: ${describe(clip)}. Replay with cam_read_audio if needed.]`);
  }
  return { omitted, absent };
}

export function nativeManifest(entries: string[], lang: Lang) {
  const label = lang === "zh"
    ? "压缩前的音频，按出现顺序列出。需要时用 cam_read_audio 按 ID 回听。"
    : "Earlier audio in original order. Replay by ID with cam_read_audio as needed.";
  return [label, ...entries].join("\n");
}
