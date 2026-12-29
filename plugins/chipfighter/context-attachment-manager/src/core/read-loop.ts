// Callers supply only consecutive, complete reads in one active user
// request. A key identifies an ordered group, including version and range.
// A fresh observation, a failed delivery or an uncertain boundary resets
// the sequence. Identical transport retries are not new reads.
export const READ_HISTORY = 6;

// Return how many preceding groups form the loop, or zero to allow.
// Leave room for three individual checks or two full comparison passes.
export function readLoop(history: readonly string[], candidate: string): number {
  const n = history.length;
  if (n < 3) return 0;
  if (history[n - 1] === candidate && history[n - 2] === candidate && history[n - 3] === candidate) return 1;
  for (const period of [2, 3]) {
    if (n < period * 2 || history[n - period] !== candidate) continue;
    const last = history.slice(-period);
    if (last.every((key, i) => key === history[n - 2 * period + i])) return period;
  }
  // A pair can also recur in a different order. Don't mistake a single
  // new check amid many copies of the other group for a stalled comparison.
  if (n >= READ_HISTORY) {
    const last = history.slice(-READ_HISTORY);
    const same = last.filter(key => key === candidate).length;
    if (new Set(last).size === 2 && same >= 2 && same <= 3) return READ_HISTORY;
  }
  return 0;
}
