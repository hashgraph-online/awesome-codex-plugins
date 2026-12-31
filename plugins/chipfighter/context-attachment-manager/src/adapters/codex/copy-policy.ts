// Rank only whole, already verified, expired image comparisons. The replay
// solver owns eligibility, exact rendering and confirmation. These byte
// estimates omit labels and separators and cannot authorize an omission.
export type CopyCandidate = {
  item: number;
  bytes: number;
  age: number; // subsequent complete non-fetch tool actions
  ids: readonly string[];
};

export function* copyPlans<T extends CopyCandidate>(groups: readonly T[], need: number): Generator<T[]> {
  if (!Number.isSafeInteger(need) || need <= 0) return;
  const valid = groups.filter(g => Number.isSafeInteger(g.item) && g.item >= 0 &&
    Number.isSafeInteger(g.bytes) && g.bytes > 0 && Number.isSafeInteger(g.age) && g.age > 0 &&
    g.ids.length && g.ids.every(id => /^IMG-\d{3,}$/.test(id)));
  const latest = new Map<string, number>();
  for (const g of valid) for (const id of g.ids) latest.set(id, Math.max(g.item, latest.get(id) ?? -1));

  // Retire redundant copies first. For the rest, count only the bytes
  // needed to close the gap and prefer older fetches at equal benefit.
  const ranked = valid.map(g => ({
    g, loss: g.ids.filter(id => latest.get(id) === g.item).length / Math.min(need,g.bytes),
  }));
  ranked.sort((a,b) => a.loss - b.loss || b.g.age - a.g.age || a.g.item - b.g.item);

  // Probe the estimated fit, then bound trial renders on long histories.
  let bytes = 0;
  const drop: T[] = [];
  for (const {g} of ranked) {
    bytes += g.bytes;
    drop.push(g);
    if (bytes >= need || drop.length === ranked.length) {
      yield drop.slice();
      need = bytes * 2;
    }
  }
}
