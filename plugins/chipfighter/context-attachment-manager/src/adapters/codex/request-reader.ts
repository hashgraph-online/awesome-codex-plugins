// For long screenshot histories, delay reading history until the first 16 MiB of inline URL text.
// Reuse only byte-identical base64, never a positional match or just a pixel hash.
// An unrecorded image stays in this request. No conversation fragments are spooled to disk.
import { randomUUID } from "node:crypto";
import { StringDecoder } from "node:string_decoder";
import { imageDigest, rememberImageDigest, type ImageDigest } from "../../core/images.ts";
import { lazyImageUrls, sideChatOrigin } from "./thread-index.ts";

type Deferred = { digest: ImageDigest; read: () => string };
type Json = Record<string, any>;

// For ordinary uploads yield the input bytes back on demand. They are already
// on hand, and the selection pass will read a fresh, verified history. Keep
// base64 off the JS heap without decoding or changing its spelling.
function keepUrl(url: string) {
  const encoding = Buffer.byteLength(url, "utf8") === url.length ? "latin1" : "utf16le";
  const bytes = Buffer.from(url, encoding);
  return () => bytes.toString(encoding);
}

// For longer streams use only verified-on-read field accessors. A reader
// waiting for the rest of its upload must not hold every message in the index.
function storedUrls(sessionsDir: string, thread: string) {
  try {
    return lazyImageUrls(sessionsDir, thread);
  } catch { /* Unavailable rollout: keep the input URL. */ }
  return new Map<string, () => string>();
}

function fromRollout(get: () => string, mime: string) {
  return () => {
    const url = get();
    const comma = url.indexOf(",");
    if (comma < 0 || comma + 1 === url.length) throw new Error("indexed image unavailable");
    return "data:" + mime + ";base64," + url.slice(comma + 1);
  };
}

export function codexRequestReader(sessionsDir: string, threadId: string, forkedFrom: string | null) {
  let stored: ReturnType<typeof storedUrls> | undefined;
  let urlChars = 0;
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
    urlChars += url.length;
    if (!stored && urlChars > 16 * 1024 ** 2) {
      stored = storedUrls(sessionsDir, sideChatOrigin(threadId, forkedFrom, sessionsDir) ?? threadId);
    }
    const found = stored?.get(digest.contentId);
    const key = nonce + images.size;
    images.set(key, { digest, read: found ? fromRollout(found, mime) : keepUrl(url) });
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
