// Whole-history hosts do not have Codex's native turn log. A visual
// result is eligible only when the request itself proves the complete
// action, the tool's purpose and the identity of every returned picture.
import { BATCH_IN_TURN, KEEP_IN_TURN, retireScreenshots } from "../../core/session.ts";
import { responseItems, userTurns, type Format } from "./turns.ts";

type Json = Record<string, any>;
type Picture = {
  msg?: number; item?: number; key: string; turn: number; kind: string;
  replaceable: boolean; fetchedOf: string | null; base64Chars: number;
};
type Call = { name: string; id?: string };

const captures = /^(?:mcp__[^\s]+__)?(?:screen|screenshot|capture_screen|browser_screenshot|browser_take_screenshot|take_screenshot)$/i;
const valid = (part: Json) => part && !part.error && !part.isError && !part.is_error && !part.willContinue &&
  !part.will_continue && !part.partial && !part.partialArgs && !part.partial_args &&
  !("timestamp_seconds" in Object(part) || "timestampSeconds" in Object(part)) &&
  !part.thought && !part.thoughtSignature && !part.thought_signature &&
  (part.status == null || part.status === "completed" || part.status === "success");
const hasId = (c: Call) => typeof c?.id === "string" && !!c.id;

// Do not use a single matched screenshot to also authorize adjacent
// unknown images, native audio/video, failed calls or a partial batch.
function picturesOnly(parts: Json[] | undefined, format: Format) {
  if (!Array.isArray(parts)) return -1;
  let images = 0;
  for (const p of parts) {
    if (!valid(p)) return -1;
    if (format === "gemini") {
      const data = p.inlineData ?? p.inline_data;
      if (!data || !/^image\//.test(data.mimeType ?? data.mime_type)) return -1;
    } else {
      if ((p.type === "text" || p.type === "input_text") && typeof p.text === "string") continue;
      if (!["image", "image_url", "input_image"].includes(p.type)) return -1;
    }
    images++;
  }
  return images;
}

function calls(row: Json, format: Format): Call[] | undefined {
  if (!valid(row)) return;
  if (format === "openai-responses" && row.type === "function_call") return [{ id: row.call_id, name: row.name }];
  if (format === "gemini" && row.role === "model" && Array.isArray(row.parts))
    return row.parts.flatMap((p: Json) => p?.functionCall ? [valid(p) && valid(p.functionCall) ? p.functionCall : {name:""}] : []);
  if (row.role !== "assistant") return;
  if (format === "openai-chat" && Array.isArray(row.tool_calls))
    return row.tool_calls.map((c: Json) => ({ id: c?.id, name: valid(c) && c.type === "function" &&
      valid(c.function) ? c.function.name : "" }));
  if (format === "anthropic-messages" && Array.isArray(row.content))
    return row.content.filter((p: Json) => p?.type === "tool_use")
      .map((p: Json) => ({id:p.id, name:valid(p) ? p.name : ""}));
}

function results(row: Json, format: Format): Json[] {
  if (!valid(row)) return [];
  if (format === "openai-responses" && row.type === "function_call_output")
    return [{ id: row.call_id, parts: row.output }];
  if (format === "openai-chat" && row.role === "tool") return [{ id: row.tool_call_id, parts: row.content }];
  if (format === "anthropic-messages" && row.role === "user" && Array.isArray(row.content) &&
      row.content.every((p: Json) => valid(p) && p.type === "tool_result"))
    return row.content.map((p: Json) => ({ id: p.tool_use_id, parts: p.content }));
  if (format === "gemini" && Array.isArray(row.parts) &&
      row.parts.every((p: Json) => valid(p) && valid(p.functionResponse) && valid(p.functionResponse.response)))
    return row.parts.map((p: Json) => p.functionResponse);
  return [];
}

// A generic Messages host has no receipt for the prefix covered by a
// thinking signature. Leave those earlier messages entirely alone.
export function signedThrough(format: Format, body: Json) {
  if (format !== "anthropic-messages" || !Array.isArray(body.messages)) return -1;
  return body.messages.findLastIndex((m: Json) => Array.isArray(m?.content) &&
    m.content.some((p: Json) => p?.type === "thinking" || p?.type === "redacted_thinking"));
}

export function screenshotOmissions<T extends Picture>(format: Format, body: Json, images: T[],
  current: number, canFetch: (image: T) => boolean, retainedOnly?: (image: T) => boolean): string[] {
  if (images.length < BATCH_IN_TURN + KEEP_IN_TURN || body.previous_response_id != null || body.conversation != null) return [];
  const rows = format === "openai-responses" ? body.input :
    format === "gemini" ? body.contents ?? body.request?.contents : body.messages;
  if (!Array.isArray(rows)) return [];
  const normalized = format === "openai-responses" ? responseItems(rows)?.items : rows;
  if (!normalized) return [];
  const { firstPrompt } = userTurns(normalized, format);
  if (firstPrompt < 0) return [];
  const start = Math.max(firstPrompt, signedThrough(format, body)) + 1;
  const byRow = new Map<number, T[]>();
  const keys = new Set<string>();
  for (const im of images) {
    if (keys.has(im.key)) return [];
    keys.add(im.key);
    const i = im.msg ?? im.item;
    if (i === undefined || im.turn !== current) continue;
    if (!byRow.has(i)) byRow.set(i, []);
    byRow.get(i)!.push(im);
  }

  const groups: string[][] = [], seen = new Set<string>(), protectedKeys = new Set<string>();
  const gemini = format === "gemini";
  const outputIds = new Map<string, number>();
  for (let i = start; i < rows.length; i++) {
    for (const out of results(rows[i], format)) if (out.id)
      outputIds.set(out.id, (outputIds.get(out.id) ?? 0) + 1);
  }
  for (let i = start; i < rows.length; i++) {
    const batch = calls(rows[i], format);
    if (!batch?.length) continue;
    if (format === "openai-responses") {
      while (rows[i+1]?.type === "function_call" || rows[i+1]?.type === "reasoning" ||
          rows[i+1]?.type === "custom_tool_call") {
        if (rows[i+1].type === "reasoning") { i++; continue; }
        const next = calls(rows[++i], format);
        if (!next) batch.push({name:""});
        else batch.push(...next);
      }
    }
    if (!batch.length) continue;
    const pending = new Map<string, Call>();
    let eligible = true;
    for (const call of batch) {
      if (!call || typeof call.name !== "string" || !captures.test(call.name)) eligible = false;
      if (hasId(call)) {
        if (seen.has(call.id!) || outputIds.get(call.id!) !== 1) eligible = false;
        seen.add(call.id!);
      } else if (!gemini || batch.length !== 1 || call?.id != null) eligible = false;
      pending.set(call?.id ?? "", call);
    }
    if (!eligible) continue;
    const group: string[] = [];
    let keep = false;
    while (pending.size && eligible && i+1 < rows.length) {
      const outputs = results(rows[i+1], format);
      if (!outputs.length) break;
      const refs = byRow.get(++i) ?? [];
      let count = 0;
      for (const out of outputs) {
        const call = pending.get(out.id ?? "");
        const size = picturesOnly(out.parts, format);
        if (!call || (gemini && call.name !== out.name) || size < 1) { eligible = false; break; }
        pending.delete(out.id ?? "");
        count += size;
      }
      if (!eligible || count !== refs.length) eligible = false;
      for (const im of refs) {
        if (im.kind !== "tool" || !im.replaceable || im.fetchedOf || !im.base64Chars) eligible = false;
        else if (!canFetch(im)) {
          if (retainedOnly?.(im)) keep = true;
          else eligible = false;
        }
      }
      if (eligible) for (const ref of refs) group.push(ref.key);
    }
    if (eligible && !pending.size && group.length) {
      groups.push(group);
      if (keep) for (const key of group) protectedKeys.add(key);
    }
  }
  // An over-budget request can complete the five recent screenshots
  // before its new originals have been indexed. They cannot fund this send.
  return retireScreenshots(groups).filter(key => !protectedKeys.has(key));
}
