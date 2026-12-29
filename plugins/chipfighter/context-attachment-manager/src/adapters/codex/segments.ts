// The suffix is a page ID, not a separate conversation. history_base points
// to a page, which is the original thread ID only on the first page.
export const SEGMENT_NAME = /^rollout-[0-9T:-]+-([0-9a-f-]{36})(?:_([0-9a-f-]{36}))?\.jsonl(?:\.zst)?$/;

export function segmentHeads(ids: string[], parent: (id: string) => string | undefined) {
  const bases = new Set(ids.length > 1 ? ids.map(parent) : []);
  return ids.filter(id => !bases.has(id));
}

export function validCut(cut: Record<string, any> | null): cut is Record<string, any> {
  return !!cut && typeof cut.thread_id === "string" && !!cut.thread_id &&
    Number.isSafeInteger(cut.end_byte_offset) && cut.end_byte_offset > 0 &&
    Number.isSafeInteger(cut.end_ordinal_exclusive) && cut.end_ordinal_exclusive > 0;
}
