// Render verified native audio positions. The minimum request is used to
// select images and logs. Optional comparisons can only use the space left.
import type { Lang } from "../../core/lang.ts";
import { nativeComparison, nativeManifest, planNativeReplay, type NativeGroup } from "../../core/media/native-replay.ts";

type Json = Record<string, any>;
type Group = NativeGroup & { at?: number };

export function nativeWire(wire: Json[], groups: Group[], lang: Lang, deferComparison: boolean) {
  const comparison = nativeComparison(groups), { extra } = comparison;
  const sizes = new Map<string, number>();
  function render(keep: NativeGroup[]) {
    const { omitted, absent } = planNativeReplay(groups, keep, comparison, lang);
    if (!omitted.size && !absent.length) return;
    let savedBytes = 0;
    const input = wire.slice();
    for (const { at, clips } of groups) {
      if (at === undefined) continue;
      const item = wire[at], field = item.type === "message" ? "content" : "output";
      let replacement: Json[] | undefined;
      for (const { clip, part } of clips) {
        const text = omitted.get(clip.id);
        if (part === undefined || !text) continue;
        const bytes = sizes.get(clip.id) ?? Buffer.byteLength(JSON.stringify(item[field][part]));
        sizes.set(clip.id, bytes);
        replacement ??= [...item[field]];
        replacement[part] = { type: "input_text", text };
        savedBytes += bytes - Buffer.byteLength(JSON.stringify(replacement[part]));
      }
      if (replacement) input[at] = { ...item, [field]: replacement };
    }
    const manifest = absent.length ? nativeManifest(absent, lang) : undefined;
    return { input, report: { omitted: omitted.size, listed: absent.length, savedBytes }, manifest };
  }

  const base = render(deferComparison ? [] : extra);
  if (!base) return;
  // Image and log edits can insert items or shift positions. Upgrade only
  // the exact audio rows that survived those edits. Dropping an optional
  // group also changes which earlier references may promise attached audio.
  function* comparisons(rendered: Json[]) {
    const positions = new Map(rendered.map((item, i) => [item, i]));
    for (let n = extra.length; n > 0; n--) {
      const trial = render(extra.slice(0, n));
      if (!trial) return;
      const input = rendered.slice();
      for (const { at } of groups) {
        if (at === undefined) continue;
        const pos = positions.get(base!.input[at]);
        if (pos === undefined) return;
        input[pos] = trial.input[at];
      }
      yield { ...trial, input };
    }
  }
  return { ...base, comparisons: deferComparison && extra.length ? comparisons : undefined };
}
