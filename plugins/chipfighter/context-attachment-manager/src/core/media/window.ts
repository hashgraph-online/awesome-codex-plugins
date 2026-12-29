// One entry per verified action, oldest first. Prices are incremental over
// leaving the reference at its original position. Exited positions stay out.
export const clipLimits = { frames: 1024, pixels: 128_000_000 } as const;
export type WindowGroup = {
  id: string; cost: number; decoded: number; confirmed: boolean; protected?: boolean;
  frames?: number; pixels?: number;
};

type Options = {
  policy: "keep" | "batch" | "wide" | "latest";
  available: number; decoded: number; since: number;
  target?: number;
  reserve?: Pick<WindowGroup, "cost"|"decoded"|"frames"|"pixels">;
};

const valid = (n: number) => Number.isSafeInteger(n) && n >= 0;

// Commit both exits and since only after complete delivery. since counts
// arrivals including the two carried across a normal boundary. Extra locks
// and emergency exits do not move the next boundary.
export function planWindow(groups: WindowGroup[], options: Options) {
  const { policy, since, reserve } = options;
  let { available, decoded } = options;
  let frames:number=clipLimits.frames, pixels:number=clipLimits.pixels;
  const ids = groups.map(g => g.id);
  const reject = (reason: string) => ({ keep: ids, exit: [] as string[], since, reason, fits: false });
  if (!valid(available) || !valid(decoded) || !valid(since) || new Set(ids).size !== ids.length ||
      groups.some(g => !g.id || !valid(g.cost) || !valid(g.decoded) ||
        !valid(g.frames??0) || !valid(g.pixels??0))) return reject("invalid");

  // First deliveries, pinned or irrecoverable results, and the latest action
  // are indivisible even if their combined lower bound exceeds a limit.
  const required = (g: WindowGroup) => !g.confirmed || g.protected || g === groups.at(-1);
  for (const g of groups) {
    if (!required(g)) continue;
    available -= g.cost;
    decoded -= g.decoded;
    frames -= g.frames??0;
    pixels -= g.pixels??0;
  }
  if (available < 0) return reject(decoded < 0 ? "both" : "cost");
  if (decoded < 0) return reject("decoded");
  if (frames < 0 || pixels < 0) return reject("video");
  // The HTTP replay target only constrains optional repeats. Mandatory
  // results above that target must still fit the real request ceiling.
  if (options.target !== undefined) {
    if (!valid(options.target)) return reject("invalid");
    available = Math.max(0, available - Math.max(0, options.available - options.target));
  }

  const confirmed = groups.filter(g => g.confirmed);
  const fresh = groups.length - confirmed.length;
  const limit = { keep: Infinity, batch: 6, wide: 10, latest: 0 }[policy];
  const rotate = fresh > 0 && confirmed.length > 0 && since >= limit;
  let recent = confirmed;
  if (rotate) recent = policy === "latest" ? [] : confirmed.slice(-2);
  const next = (rotate ? recent.length : since) + fresh;
  if (!valid(next)) return reject("invalid");
  const optional = recent.filter(g => !required(g));

  // Evict the oldest eligible prefix. Subtract newest-first to avoid adding
  // large prices together. Try headroom only when an exit is already needed.
  function cutoff(cost: number, pcm: number, pictures=frames, area=pixels) {
    for (let i = optional.length - 1; i >= 0; i--) {
      cost -= optional[i].cost;
      pcm -= optional[i].decoded;
      pictures -= optional[i].frames??0;
      area -= optional[i].pixels??0;
      if (cost < 0 || pcm < 0 || pictures < 0 || area < 0) return i + 1;
    }
    return 0;
  }
  let start = cutoff(available, decoded);
  if (start && reserve && valid(reserve.cost) && valid(reserve.decoded) &&
      valid(reserve.frames??0) && valid(reserve.pixels??0) && (reserve.frames??0)<=frames &&
      (reserve.pixels??0)<=pixels && reserve.cost <= available && reserve.decoded <= decoded) {
    start = cutoff(available - reserve.cost, decoded - reserve.decoded,
      frames-(reserve.frames??0),pixels-(reserve.pixels??0));
  }
  const retained = new Set(optional.slice(start));
  const keep: string[] = [], exit: string[] = [];
  for (const g of groups) (required(g) || retained.has(g) ? keep : exit).push(g.id);
  return { keep, exit, since: next, reason: start ? "capacity" : rotate ? policy : "keep", fits: true };
}
