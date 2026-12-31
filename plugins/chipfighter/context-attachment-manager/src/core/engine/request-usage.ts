// Retain only counts for a pending HTTP response or managed WS frame. Include
// everything added back to the decoded request in the signed byte difference.
import type { UsageCounts } from "../usage.ts";

export type RequestUsage = Pick<UsageCounts, "requests" | "images" | "omitted" | "bytesReduced" | "handoffImages">;

export function requestUsage(report: Record<string, any> | null, before: number | null, after: number | null): RequestUsage | undefined {
  // Claude's final retry sends the unmodified original but keeps the failed
  // rewrite's proposed omissions and handoff in its diagnostic report.
  if (!report || report.skipped || report.blocked || report.fallback || before == null || after == null) return;
  const images = report.images ?? 0;
  const omitted = (report.replaced?.length ?? 0) + (report.copies?.length ?? 0) + (report.offloadedCopies ?? 0);
  const handoffImages = report.handoff?.images ?? 0;
  // A manifest, handoff brief or other attachment text can recur without
  // pixels. Count its full cost on each request. Re-serializing unrelated
  // text can change its byte length too, so require an actual attachment edit.
  const attachmentEdit = report.handoff || report.compacted || report.featureAt !== undefined ||
    report.restoredFetches || report.cleanedFetches || report.pdfs || report.omittedMedia || report.omittedLogs;
  if (!images && !omitted && !attachmentEdit) return;
  return { requests: 1, images, omitted, bytesReduced: before - after, handoffImages };
}
