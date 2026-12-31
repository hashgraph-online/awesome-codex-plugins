// A project media receipt is only a promise. Count it once its verified
// host action has actually sent the requested group in a completed request.
import { readLoop } from "../../core/read-loop.ts";
import { duplicateMedia } from "../../core/media/feedback.ts";
import type { AudioView } from "../../core/media/types.ts";
import type { VideoGroup } from "./video-group.ts";
import { onlyText } from "./tool-result.ts";
import { actionDigest, type audioHistory } from "./media-scope.ts";
import { audioMarker, type Binding, type MediaGroup } from "./media-wire.ts";

type Issued = Pick<Binding, "call" | "group"> & { action: string };
type Stop = { call: string; action: string; keys: string[] };
type Recent = { receipt: string; key: string };
type Context = { recent: Recent[]; stopped?: Stop };

// Read the immutable version and the actual page or sampling interval.
// The same pathname can refer to a new export between two calls.
export function mediaKey(group: Pick<VideoGroup, "kind" | "views"> | { kind?: "audio"; views: AudioView[] }) {
  return JSON.stringify(group.kind === "video"
    ? group.views.map(v => [v.version, v.start, v.end, v.count, v.track, v.next, v.cursor])
    : group.views.map(v => [v.version, v.first, v.last]));
}

export function mediaReads(history: ReturnType<typeof audioHistory>, previous?: Context & {
  issued: Map<string, Issued>; rejected: Set<string>;
}): Context {
  const recent: Recent[] = [];
  if (!previous) return { recent };
  for (const id of history.tail) {
    const host = history.calls.get(id), issued = previous.issued.get(id);
    if (!host?.output || previous.rejected.has(host.item.id)) { recent.length = 0; continue; }
    const last = previous.stopped;
    const marker = onlyText(host.output.output);
    if (last && id === last.call && id === history.tail.at(-1) && last.action === actionDigest(host.item) &&
        marker && duplicateMedia.includes(marker))
      return { recent: [], stopped: last };
    if (!issued || host.cutoff !== issued.call.cutoff || issued.action !== actionDigest(host.item) ||
        marker !== audioMarker(issued.group)) { recent.length = 0; continue; }
    recent.push({ receipt: issued.group.receipt, key: mediaKey(issued.group) });
  }
  return { recent };
}

// The worker still validates every source and version. It can compare the
// resolved views against this small set before issuing a receipt or
// rendering video frames. Never reject a live pathname from stale metadata.
export function mediaLimit(context: Context, confirmed: ReadonlySet<string>) {
  if (context.stopped) return { candidates: context.stopped.keys, keys: context.stopped.keys };
  const recent: string[] = [];
  for (const { receipt, key } of context.recent) {
    if (confirmed.has(receipt)) recent.push(key);
    else recent.length = 0;
  }
  const candidates: string[] = [], keys = new Set<string>();
  for (const key of new Set(recent)) {
    const count = readLoop(recent, key);
    if (!count) continue;
    candidates.push(key);
    for (const k of recent.slice(-count)) keys.add(k);
  }
  return { candidates, keys: [...keys] };
}
