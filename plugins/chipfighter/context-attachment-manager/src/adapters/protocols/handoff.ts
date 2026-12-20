// Short-lived additions to one outbound request. The host owns the turn and
// verifies the signed receipt against its native call before reading any PNG.
import { isRefList } from "../../core/handoff/receipt.ts";
import { imageDigest, knownImageDigest } from "../../core/images.ts";

type Json = Record<string, any>;
type Host = "codex" | "claude";
type Prompt = { prompt: string; initial: boolean; uploads: string[] };
type Applied = { list: Json[]; images: number; volatile?: { message: number; block: number } };
export type Offer = {
  brief: string;
  prompt: string;
  valid?: () => boolean;
  delivered?: () => void;
  take: (marker: string, callId: string, ids?: string[]) => { ref: string; data: string }[] | null;
};

const textType = (host: Host) => host === "codex" ? "input_text" : "text";
// Keep the native transcript and the outbound wire on the same text boundaries.
export const hostMarkup = /^\s*(?:<\/?[\w-]+(?:\s|>)|# AGENTS\.md instructions|\[Request interrupted by user|\[Image: (?:original |source: ))/i;
export const imageTag = /^<image(?: name=\[Image #\d+\] path=".*")?>$|^<\/image>$/s;
const imageLabel = /^\[(?:图片 IMG-\d{3,}(?:（\[Image #\d+\]）)? 已提供|Image IMG-\d{3,}(?: \(\[Image #\d+\]\))? included)/;

function upload(host: Host, part: Json): string | null {
  const known = knownImageDigest(part);
  if (known) return known.contentId;
  if (host === "claude") {
    const source = part.source;
    return source?.type === "base64" && typeof source.data === "string" && source.data
      ? imageDigest(part, source.data, source.media_type ?? null).contentId : null;
  }
  const url = part.image_url;
  const prefix = typeof url === "string" && /^data:(image\/[^;,]+);base64,/.exec(url);
  return prefix && url.length > prefix[0].length ? imageDigest(part, url.slice(prefix[0].length), prefix[1]).contentId : null;
}

// A tool result is a user message on Messages. Do not search past a new
// ambiguous prompt (including an upload with no text) for a matching old one.
function current(host: Host, list: Json[], rewritten: boolean) {
  let initial = true;
  for (let message = list.length - 1; message >= 0; message--) {
    const item = list[message];
    if (item?.type === "compaction") return null;
    if (item?.role === "system" || item?.role === "developer" || item?.type === "configuration_update") continue;
    if (item?.role !== "user") { initial = false; continue; }
    const content: Json[] = typeof item.content === "string" ? [{ type: textType(host), text: item.content }] : item.content;
    if (!Array.isArray(content) || !content.length) return null;
    if (host === "codex") {
      if (item.type != null && item.type !== "message") return null;
      const meta = item.internal_chat_message_metadata_passthrough;
      const kinds = meta?.content_item_kinds, sources = meta?.content_item_metadata;
      if (kinds != null && (!Array.isArray(kinds) || !kinds.every(k => k === "user.text" || k === "user.image"))) return null;
      if (sources != null && (!Array.isArray(sources) || !sources.every(s => s?.provenance?.type === "user"))) return null;
      if (!rewritten && ((kinds && kinds.length !== content.length) || (sources && sources.length !== content.length))) return null;
    }
    const texts: string[] = [], uploads: string[] = [];
    let results = false;
    for (const [index, part] of content.entries()) {
      if (host === "claude" && part?.type === "tool_result") { results = true; continue; }
      if (part?.type === (host === "codex" ? "input_image" : "image")) {
        const digest = upload(host, part);
        if (!digest) return null;
        uploads.push(digest);
        continue;
      }
      if (part?.type !== textType(host) || typeof part.text !== "string") return null;
      const text = part.text;
      if (host === "claude" ? hostMarkup.test(text) : imageTag.test(text)) continue;
      if (rewritten && imageLabel.test(text)) {
        const next = content[index + 1];
        if (host === "claude" ? next?.type === "image" : next?.type === "input_image" ||
          (next?.type === "input_text" && imageTag.test(next.text) && content[index + 2]?.type === "input_image")) continue;
      }
      texts.push(text);
    }
    if (results) {
      if (texts.length || uploads.length) return null;
      initial = false;
      continue;
    }
    const prompt = texts.join("\n");
    if ((!prompt.trim() && !uploads.length) || hostMarkup.test(prompt)) return null;
    return { message, content, wire: { prompt, initial, uploads } };
  }
  return null;
}

export function wirePrompt(host: Host, list: Json[]): Prompt | null {
  return current(host, list, false)?.wire ?? null;
}

const mcp = /^mcp__[\w.-]+__cam_view_image$/;
const success = (item: Json) => (item.status == null || item.status === "completed") && !item.isError && !item.is_error;
const timing = /^Script completed(?:\r?\nWall time [\d.]+ seconds?\r?\nOutput:)?\s*$/;

function requested(input: Json): string[] | null {
  return input && Object.keys(input).length === 1 && isRefList(input.ids) ? input.ids : null;
}

// A Code Mode script is arbitrary JS. Only the engine's authenticated receipt
// identifies its arguments. Never evaluate source or rely on ids in the script.
function codexCall(call: Json, result: Json): string[] | undefined | null {
  if (result.type !== call.type + "_output" || !success(call)) return null;
  if (call.type === "custom_tool_call") {
    return call.name === "exec" && (!call.namespace || call.namespace === "functions") &&
      typeof call.input === "string" && call.input.includes("cam_view_image") ? undefined : null;
  }
  if (call.name !== "cam_view_image" && !mcp.test(call.name)) return null;
  try { return requested(JSON.parse(call.arguments)); } catch { return null; }
}

function replace(host: Host, value: unknown, id: string, offer: Offer, ids?: string[]): Json[] | null {
  const parts = typeof value === "string" ? [{ type: textType(host), text: value }] : value;
  if (!Array.isArray(parts)) return null;
  const offset = host === "codex" && parts[0]?.type === "input_text" && typeof parts[0].text === "string" && timing.test(parts[0].text) ? 1 : 0;
  const block = parts[offset], marker = block?.text;
  if (parts.length !== offset + 1 || block?.type !== textType(host) || typeof marker !== "string" ||
      marker.length > 700 || !/^\[CAM_REF_V1 [^\[\]\r\n]+\]$/.test(marker)) return null;
  let images;
  try { images = offer.take(marker, id, ids); } catch { return null; }
  if (!images || !isRefList(images.map(i => i.ref)) || (ids && ids.length !== images.length)) return null;
  const output: Json[] = parts.slice(0, offset);
  for (const [index, { ref, data }] of images.entries()) {
    // The native reader verifies the original bytes, checksum and dimensions.
    // Reject unexpected formats here without decoding the entire image again.
    if ((ids && ids[index] !== ref) || typeof data !== "string" || data.length < 60 || data.length % 4 ||
        !data.startsWith("iVBORw0KGgoAAAANSUhEU") ||
        Buffer.from(data.slice(-20), "base64").subarray(-8).toString("hex") !== "49454e44ae426082") return null;
    output.push({ type: textType(host), text: ref }, host === "codex"
      ? { type: "input_image", image_url: "data:image/png;base64," + data }
      : { type: "image", source: { type: "base64", media_type: "image/png", data } });
  }
  if (block.cache_control) output.at(-1)!.cache_control = block.cache_control;
  return output;
}

// Count calls AND results before consuming anything. A duplicate later in the
// request invalidates the first occurrence too, even across a turn boundary.
function unique<T>() {
  const entries = new Map<string, T | null>();
  return {
    add(id: string, value: T) {
      if (typeof id === "string" && id) entries.set(id, entries.has(id) ? null : value);
    },
    get: (id: string) => entries.get(id),
  };
}

function codex(out: Applied, start: number, offer: Offer, delta?: readonly string[]) {
  const calls = unique<number>(), results = unique<number>();
  delta?.forEach(id => calls.add(id, -1));
  out.list.forEach((item, i) => {
    if (item?.type === "custom_tool_call" || item?.type === "function_call") calls.add(item.call_id, i);
    if (item?.type === "custom_tool_call_output" || item?.type === "function_call_output") results.add(item.call_id, i);
  });
  for (let i = start; i < out.list.length; i++) {
    const item = out.list[i], id = item?.call_id, call = calls.get(id);
    if (results.get(id) !== i || call == null || call >= i || !success(item)) continue;
    if (delta ? call !== -1 : call < start) continue;
    const ids = delta ? undefined : codexCall(out.list[call], item);
    if (ids === null) continue;
    const output = replace("codex", item.output, id, offer, ids);
    if (!output) continue;
    out.list[i] = { ...item, output };
    out.images += output.filter(b => b.type === "input_image").length;
  }
}

function claude(out: Applied, start: number, offer: Offer) {
  const calls = unique<{ message: number; block: Json }>(), results = unique<Json>();
  out.list.forEach((item, message) => {
    if (!Array.isArray(item?.content)) return;
    for (const block of item.content) {
      if (block?.type === "tool_use") calls.add(block.id, { message, block });
      if (block?.type === "tool_result") results.add(block.tool_use_id, block);
    }
  });
  for (let i = start + 1; i < out.list.length; i++) {
    const item = out.list[i];
    if (item?.role !== "user" || out.list[i - 1]?.role !== "assistant" || !Array.isArray(item.content)) continue;
    let content: Json[] | undefined;
    item.content.forEach((block: Json, at: number) => {
      const id = block?.tool_use_id, call = calls.get(id);
      if (!call || call.message !== i - 1 || results.get(id) !== block || !success(block) ||
          !mcp.test(call.block.name) || !success(call.block)) return;
      const ids = requested(call.block.input);
      if (!ids) return;
      const images = replace("claude", block.content, id, offer, ids);
      if (!images) return;
      content ??= [...item.content];
      content[at] = { ...block, content: images };
      out.images += ids.length;
    });
    if (content) out.list[i] = { ...item, content };
  }
}

// On a managed WS continuation, deltaCalls belongs to the verified previous
// response. The prompt and its brief are already part of that cached prefix.
export function applyHandoff(host: Host, list: Json[], offer: Offer, deltaCalls?: readonly string[]): Applied | null {
  const out: Applied = { list: [...list], images: 0 };
  if (deltaCalls) {
    if (host !== "codex" || list.some(item => item?.type !== "custom_tool_call_output" &&
      item?.type !== "function_call_output" && item?.role !== "developer")) return null;
    codex(out, 0, offer, deltaCalls);
    return out.images ? out : null;
  }
  const turn = current(host, list, true);
  if (!turn || turn.wire.prompt !== offer.prompt || !offer.brief) return null;
  const { message, content } = turn;
  out.list[message] = { ...list[message], content: [...content, { type: textType(host), text: offer.brief }] };
  if (host === "claude") out.volatile = { message, block: content.length };
  if (!turn.wire.initial) {
    if (host === "claude") claude(out, message + 1, offer);
    else codex(out, message + 1, offer);
  }
  return out;
}
