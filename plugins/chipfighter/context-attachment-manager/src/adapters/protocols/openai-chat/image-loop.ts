// Only plain, serial Chat Completions tool exchanges can prove a repeat.
// Inspect the original request after normal rewriting, including client
// deduplication repair. A restored image is never evidence of delivery.
import { CAM_FETCH_NAME, CORE_FETCH_ID, knownImageDigest } from "../../../core/images.ts";
import type { Lang } from "../../../core/lang.ts";
import type { RewriteReport } from "../../../core/plan.ts";
import { readLoop } from "../../../core/read-loop.ts";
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
  const name = messages.at(-2)?.tool_calls?.[0]?.function?.name;
  if (!Array.isArray(body.tools) || typeof name !== "string" || !CAM_FETCH_NAME.test(name) || body.tool_choice !== undefined && body.tool_choice !== "auto"
    || messages.at(-1)?.role !== "tool" || !messages.some(m => m?.role === "user")) return sent;
  const tools = body.tools.filter((tool: Json) => tool?.function?.name === name);
  if (tools.length !== 1 || tools[0].type !== "function" || typeof tools[0].function.description !== "string"
    || !tools[0].function.description.includes(CORE_FETCH_REF_MARKER)) return sent;

  const tail = [];
  let slot = report.sentContentIds.length;
  for (let at = messages.length - 1; at > 0; at -= 2) {
    if (messages[at] !== sent[at] || messages[at - 1] !== sent[at - 1]) break;
    const pair = readPair(messages[at - 1], messages[at], name, index);
    if (!pair) break;
    slot -= pair.ids.length;
    tail.push({ ...pair, at, slot });
  }
  const history: string[] = [];
  const edits = tail.reverse().filter(({ key }) => {
    const repeat = readLoop(history, key);
    history.push(key);
    return repeat > 0;
  });
  if (!edits.length || !unambiguousJson(text, body)) return sent;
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
  const originals = new Map<string, string>();
  for (const { at, ids } of tail) for (const [i, id] of ids.entries()) {
    const url = messages[at].content[2 * i + 1].image_url.url;
    if (!originals.has(id)) {
      const [, bare, ref] = CORE_FETCH_ID.exec(id)!;
      const stored = referencedImage(index.platform, bare, ref, root, index.key, null);
      if (!stored?.data || url !== `data:${stored.seen.mime};base64,${stored.data}`) return sent;
      originals.set(id, url);
    }
    if (url !== originals.get(id)) return sent;
  }
  const next = sent.slice();
  const note = lang === "zh" ? "本次输入已包含相同图片，本处不再附加。" : "The same images are already included in this request.";
  // The first occurrence of each exact group stays attached. Only this
  // unchanged suffix contributes the final image slots in the report.
  for (const { at, ids } of edits) {
    next[at] = { ...sent[at], content: [{ type: "text", text: note }] };
    report.copies.push(...ids);
  }
  for (const { slot, ids } of edits.reverse()) report.sentContentIds.splice(slot, ids.length);
  return next;
}
