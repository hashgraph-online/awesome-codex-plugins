import { knownImageDigest } from "../images.ts";

type Json = Record<string, any>;

// Metadata only: counts and sizes, never text or image content.
export function describeBody(path: string, json: Json): Json {
  if (/\/responses$/.test(path)) {
    const input: Json[] = Array.isArray(json.input) ? json.input : [];
    let images = 0;
    let imageBytes = 0;
    const visit = (value: unknown) => {
      if (Array.isArray(value)) return value.forEach(visit);
      if (!value || typeof value !== "object") return;
      const part = value as Json;
      const digest = knownImageDigest(part);
      if (part.type === "input_image") {
        if (digest?.mime) { images++; imageBytes += digest.base64Chars + `data:${digest.mime};base64,`.length; }
        else if (typeof part.image_url === "string") { images++; imageBytes += part.image_url.length; }
      }
      for (const key of Object.keys(part)) {
        if (digest && key === "image_url") continue; // Do not read a deferred image just to count it.
        if (typeof part[key] === "object") visit(part[key]);
      }
    };
    visit(input);
    return { kind: "responses", model: json.model ?? null, inputItems: input.length, images, imageBytes, stream: json.stream ?? null, promptCacheKey: json.prompt_cache_key ?? null };
  }
  if (/\/images\/(generations|edits)$/.test(path)) {
    const inputs = Array.isArray(json.images) ? json.images : json.image ? [json.image] : [];
    return { kind: path.endsWith("edits") ? "image_edit" : "image_generation", model: json.model ?? null, inputImages: inputs.length, size: json.size ?? null };
  }
  // v0.4: Anthropic Messages, with images in user messages and inside tool results.
  if (path === "/v1/messages") {
    const messages: Json[] = Array.isArray(json.messages) ? json.messages : [];
    let images = 0;
    let imageBytes = 0;
    let thinkingBlocks = 0;
    const visit = (blocks: unknown) => {
      if (!Array.isArray(blocks)) return;
      for (const block of blocks as Json[]) {
        if (block?.type === "image" && typeof block.source?.data === "string") { images++; imageBytes += block.source.data.length; }
        if (block?.type === "thinking" || block?.type === "redacted_thinking") thinkingBlocks++;
        if (block?.type === "tool_result") visit(block.content);
      }
    };
    for (const message of messages) visit(message?.content);
    return { kind: "messages", model: json.model ?? null, messages: messages.length, images, imageBytes, thinkingBlocks, thinking: json.thinking?.type ?? null, stream: json.stream ?? null, tools: Array.isArray(json.tools) ? json.tools.length : 0 };
  }
  return { kind: "other" };
}
