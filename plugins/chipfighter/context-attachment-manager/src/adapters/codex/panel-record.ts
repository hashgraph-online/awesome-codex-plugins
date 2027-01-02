// A panel needs the response timeline, but not the request proofs, duplicate
// event bodies, audio samples or text-only tool logs. Called on a fresh parse,
// before media getters are installed. Never project a shared history object.
import { explicitImageKey, findImages } from "../protocols/openai-responses/images.ts";
import type { PanelCache } from "./panel-cache.ts";

type Json = Record<string, any>;

const imagePart = (part: Json) => part?.type === "input_image" || part?.type === "output_image";
const toolOutput = (item: Json) => item?.type === "function_call_output" || item?.type === "custom_tool_call_output";

// A normal scan can supply the same hints without changing its parse.
export function notePanelFields(cache: PanelCache, record: Json, line: Buffer, offset: number, binary: Map<string, Buffer>, panel: boolean) {
  const p = record.payload;
  if (record.type === "event_msg" && !["task_started", "turn_aborted", "user_message"].includes(p?.type))
    cache.finishLine(line, offset, "event");
  if (record.type === "response_item" && p?.type === "reasoning") {
    const bytes = binary.get(p.encrypted_content);
    if (bytes) cache.skip(line, bytes);
  }
  if (!panel && record.type === "compacted" && Array.isArray(p?.replacement_history)) {
    // Do not materialize or hash a second copy of anonymous media on a
    // model request. The panel itself can fill in those rows on a later scan.
    try {
      const keys = panelCompactionKeys(p.replacement_history, binary, true);
      if (keys) cache.finishLine(line, offset, keys);
    }
    catch { /* An optional grid hint cannot fail a normal history read. */ }
  }
}

// Keep just the surviving occurrence keys. There is no original to serve
// from a replacement history. Only unnamed items require content hashes,
// and only those items participate in the fallback occurrence counter.
export function panelCompactionKeys(items: Json[], binary?: Map<string, Buffer>): string[];
export function panelCompactionKeys(items: Json[], binary: Map<string, Buffer>, explicitOnly: true): string[] | undefined;
export function panelCompactionKeys(items: Json[], binary?: Map<string, Buffer>, explicitOnly = false): string[] | undefined {
  const keys: string[] = [];
  const unnamed: Json[] = [];
  for (const item of items) {
    if (!item || typeof item !== "object") continue;
    const explicit = explicitImageKey(item, 0);
    if (item.type === "image_generation_call" && typeof item.result === "string" && item.result) {
      if (explicit) keys.push(explicit);
      else {
        if (explicitOnly) return;
        unnamed.push({ ...item, result: binary?.get(item.result)?.toString("latin1") ?? item.result });
      }
      continue;
    }
    const parts = item.type === "message" ? item.content : toolOutput(item) ? item.output : null;
    if (!Array.isArray(parts) || !parts.some(imagePart)) continue;
    if (!explicit) {
      if (explicitOnly) return;
      const field = item.type === "message" ? "content" : "output";
      unnamed.push({ ...item, [field]: parts.map((part: Json) => imagePart(part) && binary?.has(part.image_url)
        ? { ...part, image_url: binary.get(part.image_url)!.toString("latin1") } : part) });
      continue;
    }
    let n = 0;
    for (const part of parts) {
      if (!imagePart(part)) continue;
      // parseFields puts only inline data URLs into the binary map.
      if (typeof part.file_id === "string" || (typeof part.image_url === "string" &&
          (binary?.has(part.image_url) || /^data:[^;,]+;base64,/.test(part.image_url))))
        keys.push(explicitImageKey(item, n++)!);
    }
  }
  for (const ref of findImages(unnamed)) keys.push(ref.key);
  return keys;
}

export function panelRecord(record: Json): Json {
  const { type } = record;
  const payload = record.payload ?? {};
  if (type === "session_meta") {
    const { id, forked_from_id, history_base } = payload;
    return { type, payload: { id, forked_from_id, history_base } };
  }
  if (type === "event_msg") {
    const event = payload.type;
    if (event === "user_message") return { type, payload: { type: event, message: payload.message } };
    if (event === "task_started" || event === "turn_aborted")
      return { type, payload: { type: event, turn_id: payload.turn_id } };
  }
  if (type !== "response_item") return { type, payload: {} };

  // Preserve every item position and call ID. Even text-only continuations
  // can link a frame to a video group. A result containing pictures needs
  // its captions, generated file hints and explicit retrieval labels.
  if (toolOutput(payload)) {
    if (typeof payload.output === "string") delete payload.output;
    else if (Array.isArray(payload.output) && !payload.output.some(imagePart)) {
      for (const part of payload.output) if (typeof part?.text === "string") delete part.text;
    }
  }
  if (payload.type === "message" && payload.role !== "user" && payload.role !== "assistant" &&
      Array.isArray(payload.content) && !payload.content.some(imagePart)) {
    for (const part of payload.content) if (typeof part?.text === "string") delete part.text;
  }
  if (payload.type === "reasoning") delete payload.encrypted_content;
  return { type, payload };
}
