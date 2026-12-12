// For long screenshot histories, keep the JSON and one inline image at a time. The rollout already
// owns most images. Reuse only byte-identical base64, never a positional match or just a pixel hash.
// An unrecorded image stays in this request. No conversation fragments are spooled to disk.
import { randomUUID } from "node:crypto";
import { StringDecoder } from "node:string_decoder";
import { imageDigest, rememberImageDigest, type ImageDigest } from "../../core/images.ts";
import { imageData, loadThreadIndex, sideChatOrigin, type IndexedImage, type ThreadIndex } from "./thread-index.ts";

type Deferred = { digest: ImageDigest; read: () => string };
type Json = Record<string, any>;

export function codexRequestReader(sessionsDir: string, threadId: string, forkedFrom: string | null) {
  const origin = sideChatOrigin(threadId, forkedFrom, sessionsDir);
  // Codex may still be writing a new thread. Deduplication here is optional. The actual selection
  // uses a fresh index after the upload, and fails locally if it still cannot be read.
  let index: ThreadIndex | undefined;
  try { index = loadThreadIndex(sessionsDir, origin ?? threadId); } catch { /* retain unrecorded images */ }
  const stored = new Map(index?.images.map(image => [image.contentId, image]));
  const fromRollout = (image: IndexedImage, prefix: string) => () => {
    const value = index?.items && imageData(index.items, image);
    // The lazy rollout reader checks its hash again on read. Never send an empty image after a rotation.
    if (!value) throw new Error("indexed image unavailable");
    return prefix + value;
  };
  const images = new Map<string, Deferred>();
  const nonce = randomUUID();
  const decoder = new StringDecoder("utf8");
  let text = "";
  let literal = "";
  let escaped = false;
  let afterKey = false;
  let inUrl = false;

  function defer(raw: string): string {
    if (raw.length < 4096) return raw;
    const url: string = JSON.parse(raw);
    const match = /^data:([^;,]+);base64,/.exec(url);
    if (!match) return raw;
    // A short V8 slice can otherwise keep the whole base64 string alive.
    const mime = Buffer.from(match[1]).toString();
    const digest = imageDigest({}, url.slice(match[0].length), mime);
    const found = stored.get(digest.contentId);
    const key = nonce + images.size;
    images.set(key, { digest, read: found ? fromRollout(found, "data:" + mime + ";base64,") : () => url });
    return JSON.stringify(key);
  }

  // Scan only JSON string boundaries. Keep escapes (including a backslash at a chunk boundary)
  // verbatim. JSON.parse below still validates the complete structure and the integer guard
  // still sees the original numeric tokens. A quoted example inside a tool result is just text.
  function scan(chunk: string) {
    const delimiters = /["\\]/g;
    let start = 0;
    if (escaped && chunk.length) { delimiters.lastIndex = 1; escaped = false; }
    for (let m = delimiters.exec(chunk); m; m = delimiters.exec(chunk)) {
      if (m[0] === "\\" && literal) {
        if (delimiters.lastIndex === chunk.length) escaped = true;
        delimiters.lastIndex++;
        continue;
      }
      if (m[0] !== '"') continue;
      if (literal) {
        literal += chunk.slice(start, m.index + 1);
        text += inUrl ? defer(literal) : literal;
        afterKey = literal === '"image_url"';
        literal = "";
      } else {
        const between = chunk.slice(start, m.index);
        text += between;
        inUrl = afterKey && /^[\t\r\n :]*$/.test(between);
        literal = '"';
      }
      start = m.index + 1;
    }
    const rest = chunk.slice(start);
    if (literal) literal += rest;
    else {
      text += rest;
      if (afterKey && !/^[\t\r\n :]*$/.test(rest)) afterKey = false;
    }
  }

  return {
    write(chunk: Buffer) { scan(decoder.write(chunk)); },
    finish() {
      scan(decoder.end());
      if (literal) throw new Error("incomplete JSON string");
      const json: Json = JSON.parse(text, (_key, value) => {
        if (value && typeof value === "object" && Object.hasOwn(value, "image_url")) {
          const image = images.get(value.image_url);
          if (image) {
            if (value.type === "input_image" || value.type === "output_image") rememberImageDigest(value, image.digest);
            Object.defineProperty(value, "image_url", { enumerable: true, get: image.read });
          }
        }
        return value;
      });
      return { text, json };
    },
  };
}
