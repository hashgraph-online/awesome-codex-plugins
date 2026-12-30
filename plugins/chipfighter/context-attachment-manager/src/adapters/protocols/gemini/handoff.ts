// Antigravity App wraps the user's words and sends tool *results* as model
// messages. Keep the original envelope intact for matching and for the wire.
import { isRefList } from "../../../core/handoff/receipt.ts";
import { imageDigest, knownImageDigest } from "../../../core/images.ts";
import { featureNote } from "../../../core/words.ts";
import type { Offer } from "../handoff.ts";

type Json = Record<string, any>;
type Prompt = { prompt: string; raw: string; initial: boolean; uploads: string[]; message: number };
const envelope = /^<USER_REQUEST>\r?\n(.*?)\r?\n<\/USER_REQUEST>\r?\n<ADDITIONAL_METADATA>\r?\n([^<>]+?)\r?\n<\/ADDITIONAL_METADATA>(?:\r?\n<USER_SETTINGS_CHANGE>\r?\n([^<>]+?)\r?\n<\/USER_SETTINGS_CHANGE>)?(?:\r?\n)?$/s;
const control = /<\s*(?:\/\s*)?(?:[a-z]+_|(?:user|assistant|model|system|developer)\b)/i;

// Use exactly the same boundaries when reading the native transcript. Do
// not let text inside a copied envelope or a host note supply the prompt.
export function agText(raw: string): string | null {
  const match = typeof raw === "string" && envelope.exec(raw);
  if (!match || !match[1].trim() || control.test(match[1]) || !match[2].trim() ||
      (match[3] !== undefined && !match[3].trim())) return null;
  return match[1];
}

function only(value: Json, ...keys: string[]) {
  return value && typeof value === "object" && !Array.isArray(value) && Object.keys(value).every(k => keys.includes(k));
}

const label = /^\[(?:图片 IMG-\d{3,}(?:-[A-F0-9]{24})? 已提供｜|Image IMG-\d{3,}(?:-[A-F0-9]{24})? included \| )[^\r\n\]]+\]$/;

// The native reader verifies the full PNG. Check the framing here without
// decoding another full-size copy.
function png(data: unknown): data is string {
  return typeof data === "string" && data.length >= 60 && data.length % 4 === 0 &&
    data.startsWith("iVBORw0KGgoAAAANSUhEU") &&
    Buffer.from(data.slice(-20), "base64").subarray(-8).toString("hex") === "49454e44ae426082";
}

function current(contents: Json[], rewritten: boolean): Prompt | null {
  let message = contents.length - 1;
  while (message >= 0 && contents[message]?.role === "model") {
    const parts = contents[message].parts;
    if (!Array.isArray(parts) || !parts.length) return null;
    message--;
  }
  const item = contents[message];
  if (item?.role !== "user" || !Array.isArray(item.parts)) return null;
  let raw: string | undefined;
  const uploads: string[] = [];
  for (const [i, part] of item.parts.entries()) {
    if (only(part, "inlineData") && part.inlineData?.mimeType === "image/png") {
      const known = knownImageDigest(part);
      if (known) {
        if (known.mime !== "image/png" || !known.width || !known.height) return null;
        uploads.push(known.contentId);
      } else {
        const { data, mimeType } = part.inlineData;
        if (!png(data)) return null;
        uploads.push(imageDigest(part, data, mimeType).contentId);
      }
      continue;
    }
    if (!only(part, "text") || typeof part.text !== "string") return null;
    // rewriteGemini can prepend the feature instructions and label an upload.
    // Neither is allowed when first establishing the user's actual request.
    if (rewritten && i === 0 && (part.text === featureNote("zh") || part.text === featureNote("en"))) continue;
    if (rewritten && item.parts[i + 1]?.inlineData && label.test(part.text)) continue;
    if (raw !== undefined) return null;
    raw = part.text;
  }
  if (!raw) return null;
  const prompt = agText(raw);
  return prompt === null ? null : { prompt, raw, message, uploads, initial: message === contents.length - 1 };
}

export function agPrompt(contents: Json[]): Prompt | null {
  return current(contents, false);
}

export const agFetchName = "mcp_context-attachment-manager_cam_view_image";
const wrapper = /^<untrusted_context>\r?\n([^\r\n]+)\r?\n<\/untrusted_context>$/;

function markerOf(output: unknown): string | null {
  if (typeof output !== "string" || output.length > 750) return null;
  const marker = wrapper.exec(output)?.[1] ?? output;
  return marker.length <= 700 && /^\[CAM_REF_V1 [^\[\]\r\n]+\]$/.test(marker) ? marker : null;
}

// Check uniqueness across the entire conversation *before* verifying any
// receipt. The App's MCP receipt does not itself include the wire call ID:
// reusing a receipt under a new ID must also invalidate the original pair.
function candidates(contents: Json[], start: number) {
  const calls = new Set<string>(), results = new Set<string>(), markers = new Set<string>(), duplicates = new Set<string>();
  function record(seen: Set<string>, value: string) {
    if (seen.has(value)) duplicates.add(value);
    seen.add(value);
  }
  const pairs: { i: number; id: string; marker: string }[] = [];
  let pending = false;
  for (const [i, item] of contents.entries()) {
    if (!Array.isArray(item?.parts)) continue;
    for (const part of item.parts) {
      const call = part?.functionCall, result = part?.functionResponse;
      if (call) {
        record(calls, call.id);
        if (i >= start) {
          if (pending) return [];
          pending = true;
        }
      }
      if (result) {
        record(results, result.id);
        const marker = markerOf(result.response?.output);
        if (marker) record(markers, marker);
        if (i >= start) {
          pending = false;
          if (marker && i > start && item.parts.length === 1 && result.name === agFetchName) pairs.push({ i, id: result.id, marker });
        }
      }
    }
  }
  return pairs.filter(({ id, marker }) => !duplicates.has(id) && !duplicates.has(marker));
}

function replace(previous: Json, item: Json, marker: string, offer: Offer): Json | null {
  if (previous.parts?.length !== 1) return null;
  const before = previous.parts[0], part = item.parts[0];
  if (!only(before, "functionCall", "thoughtSignature") || !only(part, "functionResponse", "thoughtSignature")) return null;
  const call = before.functionCall, result = part.functionResponse;
  const { id, response } = result;
  if (typeof id !== "string" || !/^[A-Za-z0-9_-]{1,256}$/.test(id) || call?.id !== id || call.name !== agFetchName ||
      !only(call, "id", "name", "args") || !only(result, "id", "name", "response") || !only(response, "output")) return null;
  const args = call.args;
  if (!only(args, "ids", "toolSummary") || !isRefList(args.ids) ||
      ("toolSummary" in args && typeof args.toolSummary !== "string")) return null;
  let images;
  try { images = offer.take(marker, id, args.ids); } catch { return null; }
  if (!Array.isArray(images) || images.length !== args.ids.length) return null;
  const parts = [];
  for (const [i, image] of images.entries()) {
    if (image?.ref !== args.ids[i] || !png(image.data)) return null;
    parts.push({ inlineData: { mimeType: "image/png", data: image.data } });
  }
  const text = response.output.replace(marker, args.ids.join("\n"));
  return { ...part, functionResponse: { ...result, response: { ...response, output: text }, parts } };
}

export function applyAgHandoff(contents: Json[], offer: Offer): { list: Json[]; images: number } | null {
  const turn = current(contents, true);
  if (!turn || offer.prompt !== turn.prompt || !offer.brief) return null;
  const list = [...contents], user = list[turn.message];
  list[turn.message] = { ...user, parts: [...user.parts, { text: offer.brief }] };
  let images = 0;
  if (!turn.initial) {
    for (const { i, marker } of candidates(contents, turn.message + 1)) {
      const part = replace(contents[i - 1], contents[i], marker, offer);
      if (!part) continue;
      list[i] = { ...contents[i], parts: [part] };
      images += part.functionResponse.parts.length;
    }
  }
  return { list, images };
}
