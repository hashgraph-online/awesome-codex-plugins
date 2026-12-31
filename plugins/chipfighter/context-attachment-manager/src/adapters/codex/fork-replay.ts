import { THREAD_ID } from "../../core/selection.ts";
import type { RequestIdentity } from "./engine.ts";
import { WS_INPUT_LIMIT } from "./replay.ts";

// A recent HTTP observation only selects a transport to try. It never
// authorizes a payload. The socket must re-prove lineage, selection and
// the actual frame under the ordinary limits. No original or digest is kept.
type Sample = { parent: string; until: number };
const MAX_SAMPLES = 128;

export class ForkReplayHints {
  private latest = new Map<string, Sample>();

  begin(identity: RequestIdentity) {
    const {threadId, forkedFrom, parentThreadId, subagentKind} = identity;
    if (!threadId || typeof threadId !== "string") return;
    this.latest.delete(threadId);
    if (typeof forkedFrom !== "string" || forkedFrom === threadId || !THREAD_ID.test(forkedFrom) ||
        !THREAD_ID.test(threadId) || parentThreadId || subagentKind || !identity.turnId) return;
    const sample = {parent:forkedFrom,until:0};
    this.latest.set(threadId,sample);
    if (this.latest.size > MAX_SAMPLES) this.latest.delete(this.latest.keys().next().value!);
    return (decoded: number | null, report: Record<string,any>, now=Date.now()) => {
      // Only an entirely omitted visual history is a useful hint. Reserve
      // room for additions and never invite a known oversize full frame.
      if (!decoded || decoded > WS_INPUT_LIMIT * 0.75 || report.auto !== true || !report.images ||
          !Array.isArray(report.replaced) || report.replaced.length !== report.images ||
          !Array.isArray(report.sentImageHashes) || report.sentImageHashes.length ||
          report.locked?.length || report.unknown || report.skipped || report.historyUnavailable ||
          report.compacted || report.revisionConflict || report.sideChatOf || report.handoff ||
          report.audio || report.nativeAudio || report.archivedImages || report.generatedOmissions) return;
      sample.until = now + 5*60_000;
    };
  }

  eligible(identity: RequestIdentity, now=Date.now()) {
    if (!identity.threadId || !identity.forkedFrom) return false;
    const sample = this.latest.get(identity.threadId);
    return !!sample && sample.parent === identity.forkedFrom && sample.until > now;
  }
}
