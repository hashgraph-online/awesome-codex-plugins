// A local summary is a boundary only when the request index matched the
// exact item. Ordinary messages must never stand in for an opaque marker.
type Item = Record<string, unknown>;

export function isCompactionItem(item: Item) {
  return item?.type === "compaction" || item?.type === "context_compaction";
}

export function lastCompaction(input: readonly Item[], matched?: Item): number {
  return matched ? input.indexOf(matched) : input.findLastIndex(isCompactionItem);
}
