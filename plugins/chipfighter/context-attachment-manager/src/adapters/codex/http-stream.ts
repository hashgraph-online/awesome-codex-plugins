import { BodyTooLarge } from "../../core/engine/request-body.ts";
import type { ParsedBody } from "../../core/engine/transport.ts";
import type { Offer } from "../protocols/handoff.ts";
import { rewriteCodexInput } from "./engine.ts";
import type { Work } from "./http-work.ts";
import type { ReplayBudget } from "./replay.ts";
import type { CheckOmissions } from "./request-reader.ts";

type StreamOptions = Pick<Work, "thread" | "turn" | "fork" | "sessions" | "dir" | "native" | "resumeGroups" | "limit"> & {
  parsed: Pick<ParsedBody, "text" | "json">;
  check: { verify: CheckOmissions; assertApproved(): void } | null;
  budget?: ReplayBudget;
  handoff?: Offer | null;
};

// The stream reader has released the original bytes. Both execution paths
// must finish the same selection and omission proof before serializing.
export function rewriteCodexStream({ parsed, thread, sessions, dir, turn, fork, resumeGroups, native,
  limit, check, budget, handoff }: StreamOptions) {
  const { report } = rewriteCodexInput(parsed, thread, sessions, dir, turn, fork, undefined, resumeGroups,
    handoff, check?.verify, budget, native);
  check?.assertApproved();
  if (report.skipped) throw new Error("unsafe rewrite");
  const raw = Buffer.from(JSON.stringify(parsed.json));
  // Only an input borrowing history space needs this final ingress check.
  if (check && raw.length > limit) throw new BodyTooLarge(limit);
  return { raw, report };
}
