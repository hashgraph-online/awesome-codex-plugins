// Inspect only complete native calls and the attachments still present after
// normal image selection and PDF expansion. Never infer delivery from MCP state.
import { fetchedIdIn, knownImageDigest } from "../../core/images.ts";
import type { Lang } from "../../core/lang.ts";
import { READ_HISTORY, readLoop } from "../../core/read-loop.ts";
import { pdfMarker } from "../../core/words.ts";
import { isPdfBlock, pdfBlocks, type PdfReport } from "../protocols/anthropic-messages/documents.ts";
import type { ClaudeIndex } from "./claude-index.ts";

type Json = Record<string, any>;
const fetchName = /^(?:mcp__[\w.-]+__)?cam_view_image$/;
const only = (value: Json, ...keys: string[]) => value && typeof value === "object" && !Array.isArray(value)
  && Object.keys(value).every(key => keys.includes(key));

export function foldClaudeReads(original: Json[], messages: Json[], index: ClaudeIndex, current: number,
  pdfs: PdfReport, lang: Lang) {
  const removed = new Map<Json, string>();
  if (index.copies.size + pdfs.fetched.length < 4) return { messages, removed };
  // Ambiguous call IDs invalidate both occurrences, including earlier ones.
  const calls = new Set<string>(), results = new Map<string, Json>(), ambiguous = new Set<string>();
  for (const message of original) {
    if (!Array.isArray(message?.content)) continue;
    for (const block of message.content) {
      if (block?.type === "tool_use") {
        if (calls.has(block.id)) ambiguous.add(block.id);
        calls.add(block.id);
      } else if (block?.type === "tool_result") {
        if (results.has(block.tool_use_id)) ambiguous.add(block.tool_use_id);
        results.set(block.tool_use_id, block);
      }
    }
  }
  const images = new Map(index.images.map(image => [image.id, image]));
  const documents = new Map(index.pdfs.map(pdf => [pdf.id, pdf]));
  function group(call: Json, result: Json) {
    if (call?.type !== "tool_use" || typeof call.name !== "string" || !fetchName.test(call.name) || typeof call.id !== "string" ||
      !call.id || ambiguous.has(call.id) || !only(call, "type", "id", "name", "input", "cache_control") ||
      !only(call.input, "ids", "pages") || result?.type !== "tool_result" || result.tool_use_id !== call.id ||
      !only(result, "type", "tool_use_id", "content", "is_error", "cache_control") ||
      (result.is_error !== undefined && result.is_error !== false)) return;
    const { ids, pages } = call.input;
    const parts = result.content;
    if (!Array.isArray(ids) || !ids.length || !Array.isArray(parts) || parts.length !== ids.length * 2 ||
      (pages !== undefined && typeof pages !== "string")) return;
    const pdf = parts[1]?.type === "document";
    let markers: string[] = [];
    if (pdf) {
      const raw = results.get(call.id)?.content;
      if (typeof raw === "string") markers = raw.split("\n");
      else if (Array.isArray(raw) && raw.every(p => p?.type === "text" && typeof p.text === "string"))
        markers = raw.flatMap(part => part.text.split("\n"));
      if (markers.length !== ids.length) return;
    }
    const media: Json[] = [];
    for (const [i, id] of ids.entries()) {
      const label = parts[2 * i], block = parts[2 * i + 1];
      if (typeof id !== "string" || label?.type !== "text" || typeof label.text !== "string" ||
        !only(label, "type", "text") || !only(block, "type", "source", "cache_control") ||
        !only(block.source, "type", "media_type", "data") || block.source.type !== "base64" || !block.source.data) return;
      if (pdf) {
        const file = documents.get(id);
        if (!file || !isPdfBlock(block)) return;
        const info = { ...file, pages: null, textPages: null };
        if (!(["zh", "en"] as const).some(language => markers[i] === pdfMarker(info, pages?.trim() || null, language))) return;
      } else {
        const copy = index.copies.get(`tool:${call.id}#${i}`), image = images.get(id);
        if (pages !== undefined || block.type !== "image" || fetchedIdIn(label.text) !== id ||
          !label.text.endsWith("]") || /[\r\n]/.test(label.text) ||
          !copy || copy.turn !== current || copy.of !== id || !image || image.mime !== block.source.media_type ||
          knownImageDigest(block)?.contentId !== image.contentId) return;
      }
      media.push(block);
    }
    return { key: JSON.stringify([call.name, ids, pages]), media, ids, pdf };
  }
  const history: string[] = [], retained = new Map<string, Json[]>(), dropped = new Set<Json>();
  let next = messages;
  for (let at = 0; at < messages.length; at++) {
    const action = messages[at], answer = messages[at + 1];
    const batch = action?.role === "assistant" && Array.isArray(action.content) && action.content.length === 1 &&
      answer?.role === "user" && Array.isArray(answer.content) && answer.content.length === 1
      ? group(action.content[0], answer.content[0]) : undefined;
    if (!batch) { history.length = 0; retained.clear(); continue; }
    at++;
    const { key, media, ids, pdf } = batch;
    const earlier = retained.get(key);
    if (earlier && readLoop(history, key) && (!pdf || earlier.every((block, i) => block.source.data === media[i].source.data))) {
      const content = media.map((block, i) => {
        if (pdf) dropped.add(block);
        else removed.set(block, ids[i]);
        const text = lang === "zh" ? `[${ids[i]} 与本轮前面取回的内容相同，原内容仍在本次请求中。]`
          : `[${ids[i]} matches an earlier result this turn. That result is still included in this request.]`;
        return { type: "text", text, ...(block.cache_control ? { cache_control: block.cache_control } : {}) };
      });
      if (next === messages) next = [...messages];
      next[at] = { ...answer, content: [{ ...answer.content[0], content }] };
    } else retained.set(key, media);
    history.push(key);
    if (history.length > READ_HISTORY) {
      const oldest = history.shift()!;
      if (!history.includes(oldest)) retained.delete(oldest);
    }
  }
  if (dropped.size) {
    // Only generated documents appear in the PDF fetch report, in wire order.
    const originals = new Set(pdfBlocks(original).map(ref => ref.block));
    const generated = pdfBlocks(messages).filter(ref => !originals.has(ref.block));
    pdfs.fetched = pdfs.fetched.filter((_, i) => !dropped.has(generated[i]?.block));
  }
  return { messages: next, removed };
}
