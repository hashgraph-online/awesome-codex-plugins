// Assign user turns once on the unmodified history. Upload-only messages
// can be adjacent to the question, while function results belong to the call.
import type { GeminiImage } from "./gemini/rewrite.ts";

type Json = Record<string, any>;
export type Format = "openai-responses" | "openai-chat" | "anthropic-messages" | "gemini";

export function userTurns(messages: Json[], format: Format, requireText = false) {
  const kinds = messages.map(m => {
    if (m?.role !== "user" || (format === "openai-responses" && m.type !== "message")) return null;
    const parts = format === "gemini" ? m.parts : m.content;
    if (typeof parts === "string") return parts.trim() ? "prompt" : null;
    if (!Array.isArray(parts) || parts.some(p => format === "gemini" ? p?.functionResponse : p?.type === "tool_result")) return null;
    const text = format === "openai-responses" ? "input_text" : "text";
    if (parts.some(p => (format === "gemini" ? !p?.thought : p?.type === text)
      && typeof p?.text === "string" && p.text.trim())) return "prompt";
    const image = format === "openai-responses" ? "input_image" : format === "openai-chat" ? "image_url" : "image";
    return parts.some(p => format === "gemini"
      ? typeof p?.inlineData?.mimeType === "string" && p.inlineData.mimeType.startsWith("image/")
      : p?.type === image) ? "upload" : null;
  });
  // A host can split a question across several image-only messages and a text prompt.
  // Keep those uploads with the following prompt, or the preceding one if text came first.
  const at = new Array<number>(messages.length);
  let count = 0;
  for (let i = 0; i < kinds.length; i++) {
    const start = i;
    if (kinds[i] === "upload") {
      while (kinds[i + 1] === "upload") i++;
      if (kinds[i + 1] === "prompt") i++;
      if (kinds[i] === "prompt" || (!requireText && kinds[start - 1] !== "prompt")) count++;
    } else if (kinds[i] === "prompt") count++;
    at.fill(Math.max(1, count), start, i + 1);
  }
  return { at, turns: Math.max(1, count), firstPrompt: kinds.indexOf("prompt") };
}

// Keep App's textual prompt boundaries for native media and offloaded files.
// A preceding group of user uploads travels with the prompt in either mode.
export function assignGeminiTurns(contents: Json[], images: GeminiImage[], app = false) {
  const { at, turns } = userTurns(contents, "gemini", app);
  for (const image of images) {
    image.turn = at[image.msg];
    if (image.responsePart === null && !image.fetchedOf) image.kind = "upload";
  }
  return turns;
}

export function responseItems(input: Json[]) {
  // EasyInputMessage omits type. Restore that spelling after the writer inserts its developer note.
  if (input.some(item => !item || typeof item !== "object" || Array.isArray(item))) return null;
  const short: number[] = [];
  const items = input.map((item, index) => {
    if (item.type !== undefined || item.role !== "user") return item;
    short.push(index);
    return { ...item, type: "message" };
  });
  function restore(out: { items: Json[]; report: { noteAt?: number } }) {
    if (out.items === items) return input;
    for (const index of short) {
      const pos = index + Number(out.report.noteAt !== undefined && out.report.noteAt <= index);
      const { type, ...message } = out.items[pos];
      out.items[pos] = message;
    }
    return out.items;
  }
  return { items, restore };
}
