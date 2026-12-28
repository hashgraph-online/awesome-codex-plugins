// The adapter binds a complete action to its verified source and identifies
// which clips survived a history trim. No platform cache or pricing model.
import { createHash } from "node:crypto";
import type { Lang } from "../lang.ts";
import { NATIVE_PLAYBACK_LIMIT, nativeSource, type NativeSource } from "./native-source.ts";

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

export type NativeGroup = {
  clips: { clip: Clip; part?: number }[];
  progressed: boolean;
  recent: boolean;
};
const content = (clip: Clip) => clip.mime + ":" + clip.digest;

// Only a consecutive run of verified repeats can extend the usual one-step
// lifetime. A digest matches content, never an owner or a read permission.
export function nativeComparison(groups: NativeGroup[]) {
  const seen = new Set<string>(), repeats: NativeGroup[] = [];
  const copies = new Set<Clip>();
  for (const group of groups) {
    for (const { clip } of group.clips) if (seen.has(content(clip))) copies.add(clip);
    if (group.recent && group.clips.every(({ clip }) => copies.has(clip))) repeats.push(group);
    else repeats.length = 0;
    for (const { clip } of group.clips) seen.add(content(clip));
  }
  const extra: NativeGroup[] = [];
  const active = new Set<string>();
  let remaining = 2 * NATIVE_PLAYBACK_LIMIT;
  for (let i = repeats.length - 1; i >= 0; i--) {
    const group = repeats[i];
    if (group.progressed) {
      if (!active.size) break;
      if (group.clips.some(({ clip }) => active.has(content(clip)))) continue;
      remaining -= group.clips.reduce((size, { clip }) => size + clip.bytes, 0);
      if (remaining < 0 || extra.length === 2) break;
      extra.push(group);
    }
    for (const { clip } of group.clips) active.add(content(clip));
  }
  const repeated = new Set(repeats.flatMap(group => group.clips.map(({ clip }) => content(clip))));
  return { extra, repeated, copies };
}

// A matching clip may come from any tool. Describe only the bytes retained
// in this rendering. Manifest ordinals never replace occurrence IDs.
export function planNativeReplay(groups: NativeGroup[], keepExtra: NativeGroup[],
    { repeated, copies }: ReturnType<typeof nativeComparison>, lang: Lang) {
  const attached = new Set<string>(), omitted = new Map<string, string>(), absent: string[] = [];
  const listed = new Map<string, number>();
  const keep = (group: NativeGroup) => !group.progressed || keepExtra.includes(group);
  for (const group of groups) {
    if (!keep(group)) continue;
    for (const { clip, part } of group.clips) if (part !== undefined) attached.add(content(clip));
  }
  for (const group of groups) {
    for (const { clip, part } of group.clips) {
      if (part !== undefined && keep(group)) continue;
      const key = content(clip), label = describe(clip);
      const present = attached.has(key), prior = listed.get(key);
      let hint = present
        ? (lang === "zh" ? "本次已附相同原声" : "same audio attached now")
        : (lang === "zh" ? "此前已附，本次未附" : "previously attached, not attached now");
      if (prior) hint += lang === "zh" ? `，与清单第 ${prior} 项相同` : `, same as entry #${prior}`;
      if (part === undefined) {
        const number = absent.length + 1;
        if (!prior) listed.set(key, number);
        absent.push(`#${number} ${label} (${hint})`);
      } else {
        if (!present && !repeated.has(key) && !copies.has(clip)) {
          hint += lang === "zh" ? "，可用 cam_read_audio 回听" : ", replay with cam_read_audio";
        }
        omitted.set(clip.id, lang === "zh" ? `[历史音频 ${label}｜${hint}]` : `[Earlier audio ${label} — ${hint}]`);
      }
    }
  }
  return { omitted, absent };
}

export function nativeManifest(entries: string[], lang: Lang) {
  const label = lang === "zh"
    ? "压缩前的音频，按出现顺序列出。需要时用 cam_read_audio 按 ID 回听。"
    : "Earlier audio in original order. Replay by ID with cam_read_audio as needed.";
  return [label, ...entries].join("\n");
}
