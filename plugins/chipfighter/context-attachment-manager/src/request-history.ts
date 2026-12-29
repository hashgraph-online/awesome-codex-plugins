// Extra space is provisional. Only an automatic edit of the current request,
// backed by an existing reference in this session, can pay for it. The normal
// selection and signature rules still decide which images can be omitted.
import { createHash } from "node:crypto";
import { claudeImageData, loadClaudeIndex, type ClaudeImageBatch } from "./adapters/claude/claude-index.ts";
import { findRequestImages } from "./adapters/claude/claude-rewrite.ts";
import { canReadImages, type ClaudeAttempt } from "./adapters/claude/engine.ts";
import { canFetch, readRequest, sessionOfRequest, type FormatName } from "./adapters/protocols/any.ts";
import type { InlinePayloads } from "./adapters/protocols/gemini/request-reader.ts";
import { unambiguousJson } from "./adapters/protocols/json-fields.ts";
import { BodyTooLarge } from "./core/engine/request-body.ts";
import { claudeSelectionDirOf } from "./core/paths.ts";
import { ensureImageReference, hasStoredImage, openRequestIndex, remember, saveRequestIndex, verifiedRequestImage, type RequestIndex } from "./core/request-index.ts";
import { stableIdTimes } from "./core/selection.ts";

type Json = Record<string, any>;
type Source = { claude: string; home?: string } |
  { platform: string; format: FormatName; named: string | null; payloads?: () => InlinePayloads | undefined };
type Backing = { contentId: string; chars: number; available: (current: RequestIndex | undefined, batch: ClaudeImageBatch) => boolean };
type PlatformImage = NonNullable<ReturnType<typeof readRequest>>["images"][number];
const digest = (bytes: Buffer) => createHash("sha256").update(bytes).digest("hex");
const count = (map: Map<string, number>, key: string) => map.set(key, (map.get(key) ?? 0) + 1);

// Used on the buffered prefix and on the serialized result. Look for
// complete, unescaped base64 fields without allocating a full JS string.
// Candidates still need an actual protocol image and a replacement below.
function scan(prefix: Buffer, format: FormatName, consider: (id: string, chars: number) => void, minimum = 4096) {
  const keys = format === "openai-responses" ? ['"image_url"'] : format === "openai-chat" ? ['"url"', '"image_url"'] : ['"data"'];
  for (const key of keys) for (let at = prefix.indexOf(key); at >= 0; at = prefix.indexOf(key, at + key.length)) {
    const head = prefix.toString("latin1", at + key.length, at + key.length + 128);
    const match = key === '"data"' ? /^\s*:\s*"/.exec(head) : /^\s*:\s*"data:image\/[\w.+-]+;base64,/.exec(head);
    if (!match) continue;
    const start = at + key.length + match[0].length;
    const end = prefix.indexOf(34, start);
    if (end < 0) break;
    if (end - start >= minimum) consider(digest(prefix.subarray(start, end)), end - start);
  }
}

export function requestHistory(limit: number, root: string, source: Source) {
  if (process.env.CAM_MAX_BODY_MIB?.trim()) return;
  const candidates = new Map<string, number>();
  const format = "claude" in source ? "anthropic-messages" : source.format;
  const transcript = (id: string) => loadClaudeIndex(id, "claude" in source ? source.home : undefined,
    stableIdTimes(claudeSelectionDirOf(root)));
  return {
    limit: Math.min(Math.floor(limit / 8), 16 * 1024 ** 2),
    available(prefix: Buffer) {
      candidates.clear();
      try {
        const recorded = "claude" in source ? new Set(transcript(source.claude).images.map(image => image.contentId)) : null;
        const consider = (id: string, chars: number) => {
          if ("claude" in source ? recorded!.has(id) : hasStoredImage(root, source.platform, id))
            candidates.set(id, (candidates.get(id) ?? 0) + chars);
        };
        const payloads = "platform" in source && source.payloads?.();
        if (payloads) {
          // The Gemini reader keys completed payloads by nonce + SHA-256.
          for (const [marker, payload] of payloads) consider(marker.slice(-64), payload.length);
        } else scan(prefix, format, consider);
        return [...candidates.values()].reduce((sum, chars) => sum + chars, 0);
      } catch { return 0; }
    },
    check({ text, json }: { text: string; json: Json }, required: number) {
      const known = new Map<string, string>();
      const originals = new Map<string, Backing>();
      const received = new Map<string, number>();
      const occurrences = new Map<string, number>();
      const pending = new Map<string, PlatformImage>();
      let reopen: (() => RequestIndex) | undefined;
      try {
        if (!unambiguousJson(text, json)) throw new BodyTooLarge();
        if ("claude" in source) {
          if (!canReadImages(json) || !Array.isArray(json.messages)) throw new BodyTooLarge();
          const index = transcript(source.claude);
          const keys = new Set<string>();
          for (const ref of findRequestImages(json.messages, index)) {
            count(received, ref.contentId);
            if (!ref.key) continue;
            if (keys.has(ref.key)) throw new BodyTooLarge();
            keys.add(ref.key);
            const image = index.byKey.get(ref.key);
            if (!image || image.compacted || !ref.mime?.startsWith("image/") || ref.block.source.type !== "base64" || image.mime !== ref.mime ||
                image.contentId !== ref.contentId || image.base64Chars !== ref.base64Chars) continue;
            const chars = ref.base64Chars;
            count(occurrences, image.id);
            originals.set(image.id, { contentId: image.contentId, chars,
              available: (_, batch) => claudeImageData(index, image, batch)?.length === chars });
          }
        } else {
          const { platform, named } = source;
          const app = platform === "antigravity" && format === "gemini";
          if (!canFetch(format, json, app)) throw new BodyTooLarge();
          const read = readRequest(format, json, app);
          const session = read && sessionOfRequest(platform, named, read.first);
          if (!read || !session) throw new BodyTooLarge();
          reopen = () => openRequestIndex(platform, session, root);
          const index = reopen();
          if (index.firstPrompt !== !named) throw new BodyTooLarge();
          const keys = new Set<string>();
          for (const image of read.images) {
            if (keys.has(image.key)) throw new BodyTooLarge();
            keys.add(image.key);
            const { contentId, base64Chars: chars, mime } = image;
            count(received, contentId);
            if (!image.data || image.fetchedOf || !image.replaceable || !mime?.startsWith("image/")) continue;
            const entry = index.images.get(contentId);
            if (!entry) {
              if (!pending.has(contentId)) pending.set(contentId, image);
              continue;
            }
            if (entry.mime !== mime) continue;
            const id = known.get(contentId) ?? verifiedRequestImage(index, contentId, chars, root);
            if (!id) continue;
            count(occurrences, id);
            known.set(contentId, id);
            originals.set(id, { contentId, chars, available: current => !!current && current.firstPrompt === !named &&
              current.images.get(contentId)?.mime === mime && verifiedRequestImage(current, contentId, chars, root) === id });
          }
        }
      } catch { throw new BodyTooLarge(); }
      if (![...originals.values()].some(image => candidates.has(image.contentId))) throw new BodyTooLarge();
      function verify(raw: Buffer | undefined, report: Json, canPublish?: () => boolean) {
        if (!raw || raw.length > limit || report.auto !== true || report.skipped || report.handoff || report.fallback ||
            report.restoredFetches || report.compacted?.resent?.length || !Array.isArray(report.replaced)) throw new BodyTooLarge();
        // A later fetch can have identical bytes. Count only the decrease
        // in occurrences, bounded by both completed fields and actual edits.
        const sent = new Map<string, number>();
        scan(raw, format, id => { if (received.has(id)) count(sent, id); }, pending.size ? 1 : 4096);
        const counted = new Map<string, number>();
        const edits = new Map<string, number>();
        const batch: ClaudeImageBatch = {};
        let current: RequestIndex | undefined;
        try { current = reopen?.(); } catch { throw new BodyTooLarge(); }
        let credit = 0;
        for (const row of report.replaced) {
          const backing = originals.get(row.id);
          const n = (edits.get(row.id) ?? 0) + 1;
          if (!backing || n > (occurrences.get(row.id) ?? 0) || row.base64Chars !== backing.chars ||
              (n === 1 && !backing.available(current, batch))) throw new BodyTooLarge();
          edits.set(row.id, n);
          const { contentId, chars } = backing;
          const paid = (counted.get(contentId) ?? 0) + 1;
          if (paid > (received.get(contentId) ?? 0) - (sent.get(contentId) ?? 0) ||
              paid * chars > (candidates.get(contentId) ?? 0)) continue;
          counted.set(contentId, paid);
          credit += chars;
        }
        if (credit < required) throw new BodyTooLarge();
        // Only after validation may a new upload become history for a future
        // request. Use the fresh index, never the snapshot used for planning.
        // No original or reader is retained by a response callback.
        if (pending.size && current && "platform" in source) {
          try {
            if (!canPublish?.()) return;
            const payloads = source.payloads?.();
            let added = false;
            for (const [id, image] of pending) {
              if (!sent.has(id) || current.images.has(id) || !image.data) continue;
              const stored = payloads?.get(image.data);
              if (payloads && !stored && image.data.startsWith("@cam-")) continue;
              const seen = remember(current, image, stored ? stored.base64() : image.data, image.turn, root);
              if (hasStoredImage(root, source.platform, id) && ensureImageReference(current, id, seen, root) &&
                  verifiedRequestImage(current, id, image.base64Chars, root)) added = true;
              else current.images.delete(id); // Leave failed publications retryable.
            }
            if (added) saveRequestIndex(current, root);
          } catch { /* Best effort. These images are already present in the outgoing body. */ }
          finally { pending.clear(); }
        }
      }
      return { known, verify };
    },
  };
}

export type HistoryProof = ReturnType<NonNullable<ReturnType<typeof requestHistory>>["check"]>;

// Preserve lazy signature retries, including retries with less thinking.
// The original oversized body must never be an attempt or an error fallback.
export function checkedAttempts(attempts: ClaudeAttempt[], proof: HistoryProof) {
  const safe = attempts.filter(attempt => attempt.edited);
  if (!safe.length) throw new BodyTooLarge();
  for (const attempt of safe) {
    const build = attempt.materialize;
    attempt.materialize = defer => {
      const result = build(defer);
      proof.verify(result.raw, result.report);
      return result;
    };
  }
  return safe;
}
