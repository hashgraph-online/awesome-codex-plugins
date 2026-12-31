// Delivery of an HTTP response determines which cache hints can be
// remembered. No provider response bytes are changed or retained here.
import type { ServerResponse } from "node:http";
import { REMEMBERED, type SentPrefix } from "./adapters/protocols/anthropic-messages/cache.ts";
import type { FormatName } from "./adapters/protocols/any.ts";
import type { Feedback } from "./core/cache-feedback.ts";
import { responseUsage } from "./core/engine/response-usage.ts";
import { log } from "./core/engine/transport.ts";
import type { Answer } from "./core/engine/upstream.ts";
import { LruCache } from "./core/memory.ts";
import type { Platform } from "./core/routes.ts";

export function deliveredPrefixes() {
  type Entry = SentPrefix & { order: number };
  let order = 0;
  const history = new LruCache<Entry[]>(50, entries =>
    entries.reduce((n, { hashes, marks, through }) => n + (hashes.length + through.length) * 160 + marks.length * 64, 0));
  return {
    get: (key: string) => history.get(key),
    // Reserve order at dispatch. A slow earlier response must not hide
    // a newer useful breakpoint just because it finished last.
    stage(key: string, prefix: SentPrefix) {
      const entry = { ...prefix, order: ++order };
      return () => {
        const rows = [entry, ...(history.get(key) ?? [])].sort((a,b) => b.order - a.order);
        history.set(key, rows.slice(0, REMEMBERED));
      };
    },
  };
}

type Source = { event: "codex-usage" } | { event: "platform-usage"; platform: Platform; format: FormatName };
type Observation = {
  id: number; engineId: string; path: string; source?: Source;
  feedback?: Feedback; remember?: () => void;
};

// An unmeasured but fully delivered response can still be a placement
// hint. Only an unambiguous completion can train a usage-based policy.
export function observeCache(res: ServerResponse, answer: Answer, observation: Observation) {
  const { id, engineId, path, source, feedback, remember } = observation;
  if (answer.status !== 200 || !(source || feedback || remember)) return;
  const stream = answer.body;
  const delivered = answer.retries ? undefined : feedback;
  const meter = (source || delivered) && !answer.retries ? responseUsage(path, answer.headers) : undefined;
  if (!meter && !delivered && !remember) return;
  const cancel = () => { meter?.abort(); delivered?.(); };
  res.once("finish", () => {
    if (!res.writableFinished || !stream.readableEnded || stream.errored) return cancel();
    remember?.();
    const counts = meter?.finish();
    delivered?.(counts);
    if (counts && source) log({ at: new Date().toISOString(), engineId, id, transport: "http", ...source, ...counts });
  });
  res.once("close", () => { if (!res.writableFinished) cancel(); });
  return meter;
}
