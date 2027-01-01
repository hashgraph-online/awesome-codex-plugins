// For long screenshot histories, delay reading history until the first 16 MiB of inline URL text.
// Reuse only byte-identical base64, never a positional match or just a pixel hash.
// An unrecorded image stays in this request. No conversation fragments are spooled to disk.
import { createHash, randomUUID } from "node:crypto";
import { imageDigest, imageSize, rememberImageDigest, type ImageDigest } from "../../core/images.ts";
import { lazyImageUrls, sideChatOrigin, verifiedImages, type ThreadIndex } from "./thread-index.ts";
import type { ImageRef } from "../protocols/openai-responses/images.ts";
import type { Replacement } from "../../core/plan.ts";
import { BodyTooLarge } from "../../core/engine/request-body.ts";

type Deferred = { digest: ImageDigest; read: () => string; stored:boolean; urlBytes: number };
type Json = Record<string, any>;
const deferredBytes = new WeakMap<object,number>();
export const streamedImage = (owner: object) => deferredBytes.has(owner);
const SCAN_BYTES = 64 * 1024;

// Only consume whole interior blocks of a plain URL. A quote, control,
// escape or non-ASCII byte must go through the streaming UTF-8/JSON scanner.
function plainInterior(bytes: Buffer) {
  if (bytes.includes(0x5c)) return false;
  let i = 0;
  for (; (bytes.byteOffset+i) % 4; i++) if (bytes[i] <= 0x22 || bytes[i] >= 0x80) return false;
  const words = new Uint32Array(bytes.buffer, bytes.byteOffset+i, (bytes.length-i) >>> 2);
  for (let n = 0; n < words.length; n++) {
    const word = words[n];
    // Each byte must be ASCII and >= '#'. The first byte below '#' sets
    // its high bit on subtraction, regardless of subsequent borrows.
    if ((word | (word - 0x23232323)) & 0x80808080) return false;
  }
  for (i += words.byteLength; i < bytes.length; i++) if (bytes[i] <= 0x22 || bytes[i] >= 0x80) return false;
  return true;
}

// Node 24 supplies the original numeric token to the JSON reviver.
// An opaque seed or numeric identifier must survive the rewrite exactly.
export function exactInteger(_key: string, value: unknown, context?: { source?: string }) {
  if (typeof value !== "number" || Number.isSafeInteger(value) || (Number.isFinite(value) && !Number.isInteger(value))) return value;
  if (!context?.source) throw Error("missing numeric token");
  return (JSON as JSON & { rawJSON(token: string): unknown }).rawJSON(context.source);
}

// Exact size of a JSON item after re-encoding, without loading deferred URLs
// from a rollout during a tentative capacity check. Include every other field.
export function replayItemBytes(item: Json) {
  let extra = 0;
  const text = JSON.stringify(item, (_key, value) => {
    if (!value || typeof value !== "object") return value;
    const size = deferredBytes.get(value);
    if (size === undefined) return value;
    extra += size;
    return Object.fromEntries(Object.keys(value).map(k => [k,k === "image_url" ? "" : value[k]]));
  });
  return extra + Buffer.byteLength(text);
}

// Only a default-sized, managed primary HTTP request can use this second
// budget. Even an explicit 256 MiB setting remains an absolute limit.
export function codexHistoryLimit(limit:number) {
  return process.env.CAM_MAX_BODY_MIB?.trim() || limit!==256*1024**2 ? 0 : limit;
}

export type CheckOmissions=(index:ThreadIndex, refs:ImageRef[], replaced:Replacement[], resend:ImageRef[], mode?:"trial")=>void;

// A smaller candidate can earn more credit. Invalid evidence is never retryable.
export class InsufficientOmissions extends BodyTooLarge {}

// For ordinary uploads yield the input bytes back on demand. They are already
// on hand, and the selection pass will read a fresh, verified history. Keep
// base64 off the JS heap without decoding or changing its spelling.
function keepUrl(url: string, plainAscii: boolean) {
  const encoding = (plainAscii || Buffer.byteLength(url, "utf8") === url.length) ? "latin1" : "utf16le";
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

export function codexRequestReader(sessionsDir: string, threadId: string, forkedFrom: string | null, trackHistory=false,
  knownLarge=false, initialUrls?: () => Map<string, () => string> | undefined) {
  let stored: ReturnType<typeof storedUrls> | undefined;
  let urlChars = 0;
  const images = new Map<string, Deferred>();
  const backed = new WeakSet<object>();
  let historyBytes=0, members=0, parsedMembers=0;
  const nonce = randomUUID();
  const decoder = new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});
  let text = "";
  let literal = "";
  let escaped = false;
  let afterKey = false;
  let inUrl = false;
  let asciiBoundary = true;
  // The first piece is always the opening literal. Interior buffers have
  // already passed plainInterior and need no decoding to hash their bytes.
  let pieces: (string | Buffer)[] | undefined;

  function plainUrl(parts: (string | Buffer)[]) {
    const match = /^"data:(image\/[\w.+-]{1,80});base64,/.exec(literal);
    if (!match || parts.some(p => typeof p === "string" && /[^\x20-\x7e]|\\/.test(p))) return;
    const mime = match[1], hash = createHash("sha256");
    let base64Chars = 0, header = "";
    for (let i=0; i<parts.length; i++) {
      const body = i ? parts[i] : literal.slice(match[0].length);
      base64Chars += body.length;
      if (typeof body === "string") hash.update(body,"latin1");
      else hash.update(body);
      if (header.length < 96*1024) header += body.slice(0,96*1024-header.length).toString();
    }
    const size = imageSize(Buffer.from(header,"base64"));
    const digest = { contentId:hash.digest("hex"), base64Chars, mime, width:size?.width ?? null, height:size?.height ?? null };
    const length = match[0].length - 1 + base64Chars;
    return register(digest,mime,length,length,()=>{
      const bytes = Buffer.allocUnsafe(length);
      let at=0;
      for (let i=0; i<parts.length; i++) {
        const part = i ? parts[i] : literal.slice(1);
        at += typeof part === "string" ? bytes.write(part,at,"latin1") : part.copy(bytes,at);
      }
      if (at !== length) throw Error("incomplete image URL");
      return () => bytes.toString("latin1");
    });
  }

  function defer(raw: string): string {
    if (raw.length < 4096) return raw;
    // scan has isolated a quoted literal. Only printable ASCII without escapes
    // needs no further JSON decoding. Leave control characters to JSON.parse.
    const escapedUrl = raw.includes("\\");
    const plainAscii = !escapedUrl && !/[^\x20-\x7e]/.test(raw);
    const url: string = plainAscii ? raw.slice(1, -1) : JSON.parse(raw);
    const match = /^data:([^;,]+);base64,/.exec(url);
    if (!match) return raw;
    // A short V8 slice can otherwise keep the whole base64 string alive.
    const mime = Buffer.from(match[1]).toString();
    const digest = imageDigest({}, url.slice(match[0].length), mime);
    const urlBytes = plainAscii ? url.length : escapedUrl ? Buffer.byteLength(JSON.stringify(url)) - 2 : Buffer.byteLength(url);
    return register(digest,mime,url.length,urlBytes,()=>keepUrl(url, plainAscii));
  }

  function register(digest: ImageDigest, mime: string, chars: number, urlBytes: number, keep: () => () => string) {
    urlChars += chars;
    if (!stored && (knownLarge || urlChars > 16 * 1024 ** 2)) {
      stored = initialUrls?.() ?? storedUrls(sessionsDir, sideChatOrigin(threadId, forkedFrom, sessionsDir) ?? threadId);
      // Check the buffered prefix once, without replacing its in-memory
      // readers. Final credit still requires a verified, omitted occurrence.
      if (trackHistory) for (const early of images.values()) {
        if (!stored.has(early.digest.contentId)) continue;
        early.stored = true;
        historyBytes += early.digest.base64Chars;
      }
    }
    const found = stored?.get(digest.contentId);
    const key = nonce + images.size;
    if (trackHistory && found) historyBytes+=digest.base64Chars;
    images.set(key, { digest, read: found ? fromRollout(found, mime) : keep(), stored:!!found, urlBytes });
    return JSON.stringify(key);
  }

  // Scan only JSON string boundaries. Keep escapes (including a backslash at a chunk boundary)
  // verbatim. JSON.parse below still validates the complete structure and the reviver
  // still sees the original numeric tokens. A quoted example inside a tool result is just text.
  function scan(chunk: string, bytes = 0) {
    // Interior chunks of large strings have no boundaries to scan. Colons
    // inside strings never count as members, even when tracking history.
    if (literal && !escaped && !chunk.includes('"') && !chunk.includes("\\")) {
      if (inUrl && chunk.length >= 4096 && (pieces || literal.startsWith('"data:image/'))) {
        (pieces ??= [literal]).push(chunk);
      } else if (pieces) {
        literal = pieces.join("") + chunk;
        pieces = undefined;
      } else literal += chunk;
      return;
    }
    if (pieces) {
      const parts = pieces;
      pieces = undefined;
      const quote = chunk.indexOf('"');
      if (quote >= 0 && !chunk.slice(0,quote).includes("\\")) {
        parts.push(chunk.slice(0,quote));
        const key = plainUrl(parts);
        if (key) {
          text += key;
          literal = "";
          afterKey = inUrl = false;
          chunk = chunk.slice(quote+1);
        } else { parts.pop(); literal = parts.join(""); }
      } else literal = parts.join("");
    }
    // A URL's first/last fragment may share a two-byte V8 string with
    // surrounding Unicode text. Detach just that ASCII fragment so joining
    // the URL need not widen megabytes of base64. Byte count is only a hint.
    function piece(part: string) {
      if (inUrl && bytes !== chunk.length && part.length && !/[^\x00-\x7f]/.test(part))
        return Buffer.from(part, "latin1").toString("latin1");
      return part;
    }
    const delimiters = trackHistory ? /["\\:]/g : /["\\]/g;
    let start = 0;
    if (escaped && chunk.length) { delimiters.lastIndex = 1; escaped = false; }
    for (let m = delimiters.exec(chunk); m; m = delimiters.exec(chunk)) {
      if (m[0] === "\\" && literal) {
        if (delimiters.lastIndex === chunk.length) escaped = true;
        delimiters.lastIndex++;
        continue;
      }
      if (m[0] !== '"') {
        if (m[0] === ":" && !literal) members++;
        continue;
      }
      if (literal) {
        literal += piece(chunk.slice(start, m.index + 1));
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
    if (literal) literal += piece(rest);
    else {
      text += rest;
      if (afterKey && !/^[\t\r\n :]*$/.test(rest)) afterKey = false;
    }
  }

  function writeBlock(chunk: Buffer) {
    // Never skip bytes with a possibly partial code point in the decoder.
    if (chunk.length >= 4096 && asciiBoundary && inUrl && !escaped &&
        (pieces || literal.startsWith('"data:image/')) && plainInterior(chunk)) {
      // The producer may reuse its buffer as soon as write returns.
      (pieces ??= [literal]).push(Buffer.from(chunk));
      return;
    }
    if (chunk.length) asciiBoundary = chunk[chunk.length-1] < 0x80;
    scan(decoder.decode(chunk, { stream: true }), chunk.length);
  }

  return {
    get historyBytes(){return historyBytes;},
    // The initial digest lookup is only a memory optimization. Final credit
    // requires the exact occurrence in the verified request prefix and a
    // replacement from the normal automatic selection pass.
    check(input:Json[],required:number) {
      if(!trackHistory || members!==parsedMembers || required>historyBytes)throw new BodyTooLarge();
      let approved=false;
      const verify:CheckOmissions=(index,refs,replaced,resend,mode)=>{
        const trial = mode === "trial";
        if (!trial) approved = false;
        if(index.threadId!==threadId || !index.requestTurn || index.requestAmbiguous ||
           index.conflictingImageTurn || (!!index.inheritedHistory !== !!forkedFrom))throw new BodyTooLarge();
        const unique=new Map<string,ImageRef>();
        let matched=0;
        for(const ref of refs){
          if(unique.has(ref.key))throw new BodyTooLarge();
          unique.set(ref.key,ref);
          if(ref.part!==null){
            const item=input[ref.item];
            const part=(item.type==="message"?item.content:item.output)?.[ref.part];
            if(backed.has(part))matched+=ref.base64Chars;
          }
        }
        // Metadata can also contain an image_url. It is never a slot.
        if(matched!==historyBytes)throw new BodyTooLarge();
        // Trials without a resend only price credit. Avoid rereading the
        // entire archive for each candidate. Never approve a trial.
        const originals=trial && !resend.length ? undefined : verifiedImages(index);
        // A compacted image restored in this turn is still sent. Any
        // additional pinned originals must also fit before loading them.
        const restored=new Set(resend.map(r=>r.key));
        let credit=-resend.reduce((n,r)=>n+(unique.has(r.key)?0:r.base64Chars),0);
        for(const row of replaced){
          const ref=unique.get(row.key), im=index.byKey.get(row.key);
          unique.delete(row.key);
          if(!ref || ref.part===null || index.nativeVideoKeys?.has(row.key) || !im || im.id!==row.id || !im.replaceable ||
            im.mime!==ref.mime || im.contentId!==ref.contentId || im.base64Chars!==ref.base64Chars ||
            im.part!==ref.part || !ref.base64Chars)throw new BodyTooLarge();
          const item=input[ref.item];
          const recorded=index.items?.[im.item];
          // Matching content or an item id alone cannot move omission
          // credit to a different output (including after compaction).
          if(!recorded || recorded.type!==item.type || recorded.role!==item.role || recorded.call_id!==item.call_id ||
            (recorded.id!=null && item.id!=null && recorded.id!==item.id) ||
            (ref.turnId && im.turnId && ref.turnId!==im.turnId) || (originals && !originals.available(im)))throw new BodyTooLarge();
          const part=(item.type==="message"?item.content:item.output)?.[ref.part];
          if(!restored.has(row.key) && backed.has(part))credit+=ref.base64Chars;
        }
        if(credit<required)throw new InsufficientOmissions();
        if(!trial)approved=true;
      };
      return {verify,assertApproved(){if(!approved)throw new BodyTooLarge();}};
    },
    write(chunk: Buffer) {
      // Limit how much base64 a single Unicode character can widen during decoding.
      while (chunk.length > SCAN_BYTES) {
        writeBlock(chunk.subarray(0, SCAN_BYTES));
        chunk = chunk.subarray(SCAN_BYTES);
      }
      writeBlock(chunk);
    },
    finish() {
      scan(decoder.decode());
      if (literal) throw new Error("incomplete JSON string");
      const json: Json = JSON.parse(text, (key, value, context?: { source?: string }) => {
        if (typeof value==="number" && !Number.isFinite(value)) throw new Error("invalid numeric value");
        if (typeof value === "number") return exactInteger(key, value, context);
        if (trackHistory && value && typeof value === "object" && !Array.isArray(value))
          parsedMembers+=Object.keys(value).length;
        if (value && typeof value === "object" && Object.hasOwn(value, "image_url")) {
          const image = images.get(value.image_url);
          if (image) {
            deferredBytes.set(value, image.urlBytes);
            if (trackHistory && image.stored) backed.add(value);
            if (value.type === "input_image" || value.type === "output_image") rememberImageDigest(value, image.digest);
            Object.defineProperty(value, "image_url", { enumerable: true, get: image.read });
          }
        }
        return value;
      });
      return { text, json, exactIntegers: true as const };
    },
  };
}

// Called only for an already bounded, oversized WS message. Reuse HTTP's
// verified lazy fields instead of turning a whole Base64 history into a JS
// string. Only complete, locally backed fields can extend the rolling budget.
export function readLargeReplay(data: Buffer, sessionsDir: string, threadId: string, base: number) {
  if (data.length <= base || data.length > 2 * base) throw new BodyTooLarge(base);
  const reader = codexRequestReader(sessionsDir, threadId, null, true, true);
  for (let offset = 0; offset < data.length;) {
    const end = Math.min(offset + SCAN_BYTES, base + reader.historyBytes, data.length);
    if (end <= offset) throw new BodyTooLarge(base);
    reader.write(data.subarray(offset,end));
    offset = end;
  }
  const { text,json } = reader.finish();
  if (!Array.isArray(json?.input)) throw new BodyTooLarge(base);
  return { text, json, check: reader.check(json.input,data.length-base) };
}
