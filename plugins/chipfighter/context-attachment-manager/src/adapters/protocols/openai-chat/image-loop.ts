// Only plain, serial Chat Completions tool exchanges can prove a repeat.
// Inspect the original request after normal rewriting, including client
// deduplication repair. A restored image is never evidence of delivery.
import { CAM_FETCH_NAME, CORE_FETCH_ID, knownImageDigest } from "../../../core/images.ts";
import type { Lang } from "../../../core/lang.ts";
import type { RewriteReport } from "../../../core/plan.ts";
import { READ_HISTORY, readLoop } from "../../../core/read-loop.ts";
import { CORE_FETCH_REF_MARKER, referencedImage, type RequestIndex } from "../../../core/request-index.ts";
import { fetchedLabel } from "../../../core/words.ts";
import { onlyFields, unambiguousJson } from "../json-fields.ts";

type Json = Record<string, any>;

function readPair(call: Json, result: Json, name: string, index: RequestIndex) {
  const tool = call?.tool_calls?.[0];
  const fn = tool?.function;
  if (!onlyFields(call, "role", "content", "tool_calls") || call.role !== "assistant" || !(call.content == null || call.content === "")
    || !Array.isArray(call.tool_calls) || call.tool_calls.length !== 1 || !onlyFields(tool, "type", "function", "id")
    || tool.type !== "function" || typeof tool.id !== "string" || !tool.id.trim()
    || !onlyFields(fn, "name", "arguments") || fn.name !== name || typeof fn.arguments !== "string"
    || !onlyFields(result, "role", "content", "tool_call_id") || result.role !== "tool"
    || result.tool_call_id !== tool.id || !Array.isArray(result.content)) return null;
  let args: Json;
  try { args = JSON.parse(fn.arguments); } catch { return null; }
  if (!onlyFields(args, "ids") || !Array.isArray(args.ids) || !args.ids.length
    || args.ids.length * 2 !== result.content.length || !unambiguousJson(fn.arguments, args)) return null;
  const ids: string[] = [];
  const labels: string[] = [];
  for (const [i, requested] of args.ids.entries()) {
    const id = typeof requested === "string" ? requested.trim().toUpperCase() : "";
    const parsed = CORE_FETCH_ID.exec(id);
    const label = result.content[2 * i], part = result.content[2 * i + 1];
    if (!parsed?.[2] || !onlyFields(label, "type", "text") || label.type !== "text"
      || !onlyFields(part, "type", "image_url") || part.type !== "image_url" || !onlyFields(part.image_url, "url")) return null;
    const digest = knownImageDigest(part);
    const seen = digest && index.images.get(digest.contentId);
    if (!seen || seen.id !== parsed[1] || seen.ref !== parsed[2] || typeof seen.mime !== "string" || !seen.mime.startsWith("image/")
      || seen.mime !== digest?.mime || !digest.width || !digest.height) return null;
    const image = { ...seen, id, name: null, label: null };
    if (label.text !== fetchedLabel(image, "en") && label.text !== fetchedLabel(image, "zh")) return null;
    ids.push(id);
    labels.push(label.text);
  }
  return { key: JSON.stringify(labels), ids };
}

export function foldChatImageLoop(body: Json, text: string, sent: Json[], index: RequestIndex, root: string, report: RewriteReport, lang: Lang) {
  const messages: Json[] = body.messages;
  const first = messages.findIndex(m => m?.role === "user");
  if (first < 0 || report.sentContentIds.length < 4 || !Array.isArray(body.tools)
    || body.tool_choice !== undefined && body.tool_choice !== "auto") return sent;
  const allowed = new Map<string, boolean>();
  for (const tool of body.tools) {
    const name = tool?.function?.name;
    if (typeof name !== "string" || !CAM_FETCH_NAME.test(name)) continue;
    allowed.set(name, !allowed.has(name) && tool.type === "function" && typeof tool.function.description === "string"
      && tool.function.description.includes(CORE_FETCH_REF_MARKER));
  }

  // Replay every uninterrupted run. An unrelated observation resets the
  // comparison window but does not undo an earlier, independently proven fold.
  type Read = { at: number; name: string; key: string; ids: string[] };
  const history: Read[] = [];
  const candidates = [];
  for (let at = first + 1; at + 1 < messages.length; at++) {
    const name = messages[at]?.tool_calls?.[0]?.function?.name;
    const pair = allowed.get(name) && messages[at] === sent[at] && messages[at + 1] === sent[at + 1]
      ? readPair(messages[at], messages[at + 1], name, index) : null;
    if (!pair || history.at(-1)?.name !== name) history.length = 0;
    if (!pair) continue;
    at++;
    const current = { ...pair, name, at };
    if (readLoop(history.map(read => read.key), current.key)) candidates.push({ current, previous: history.slice() });
    history.push(current);
    if (history.length > READ_HISTORY) history.shift();
  }
  if (!candidates.length || !unambiguousJson(text, body)) return sent;
  const calls = new Set<string>(), results = new Set<string>();
  for (const message of messages) {
    if (Array.isArray(message?.tool_calls)) for (const tool of message.tool_calls) {
      if (calls.has(tool?.id)) return sent;
      calls.add(tool?.id);
    }
    if (message?.tool_call_id !== undefined) {
      if (results.has(message.tool_call_id)) return sent;
      results.add(message.tool_call_id);
    }
  }
  // Resolve each full ID once, and only after detecting a possible loop.
  const originals = new Map<string, string | null>();
  const checked = new Set<number>();
  function verified({ at, ids }: Read) {
    if (checked.has(at)) return true;
    for (const [i, id] of ids.entries()) {
      const url = messages[at].content[2 * i + 1].image_url.url;
      if (!originals.has(id)) {
        const [, bare, ref] = CORE_FETCH_ID.exec(id)!;
        const stored = referencedImage(index.platform, bare, ref, root, index.key, null);
        originals.set(id, stored?.data && url === `data:${stored.seen.mime};base64,${stored.data}` ? url : null);
      }
      if (url !== originals.get(id)) return false;
    }
    checked.add(at);
    return true;
  }
  let next = sent;
  const note = lang === "zh" ? "本次输入已包含相同图片，本处不再附加。" : "The same images are already included in this request.";
  for (const { current, previous } of candidates) {
    if (!verified(current)) continue;
    // A stale reference breaks the sequence, even if its heading and digest
    // match. Only a complete comparison after that boundary can count.
    const failed = previous.findLastIndex(read => !verified(read));
    if (failed >= 0 && !readLoop(previous.slice(failed + 1).map(read => read.key), current.key)) continue;
    const { at, ids } = current;
    if (next === sent) next = sent.slice();
    next[at] = { ...sent[at], content: [{ type: "text", text: note }] };
    report.copies.push(...ids);
  }
  if (next === sent) return sent;
  // Other tools may have sent images between runs. Preserve wire order and
  // exclude client repairs, which have no original digest and are counted separately.
  report.sentContentIds = [];
  for (const message of next) {
    if ((message?.role !== "user" && message?.role !== "tool") || !Array.isArray(message.content)) continue;
    for (const part of message.content) {
      const digest = knownImageDigest(part);
      if (digest) report.sentContentIds.push(digest.contentId);
    }
  }
  return next;
}
