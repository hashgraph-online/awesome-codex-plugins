// For long screenshot histories, delay reading history until the first 16 MiB of inline URL text.
// Reuse only byte-identical base64, never a positional match or just a pixel hash.
// An unrecorded image stays in this request. No conversation fragments are spooled to disk.
import { randomUUID } from "node:crypto";
import { imageDigest, rememberImageDigest, type ImageDigest } from "../../core/images.ts";
import { lazyImageUrls, sideChatOrigin, verifiedImages, type ThreadIndex } from "./thread-index.ts";
import type { ImageRef } from "../protocols/openai-responses/images.ts";
import type { Replacement } from "../../core/plan.ts";
import { BodyTooLarge } from "../../core/engine/request-body.ts";

type Deferred = { digest: ImageDigest; read: () => string; stored:boolean; urlBytes: number };
type Json = Record<string, any>;
const deferredBytes = new WeakMap<object,number>();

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

export function codexRequestReader(sessionsDir: string, threadId: string, forkedFrom: string | null, trackHistory=false,
  knownLarge=false) {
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

  function defer(raw: string): string {
    if (raw.length < 4096) return raw;
    const url: string = JSON.parse(raw);
    const match = /^data:([^;,]+);base64,/.exec(url);
    if (!match) return raw;
    // A short V8 slice can otherwise keep the whole base64 string alive.
    const mime = Buffer.from(match[1]).toString();
    const digest = imageDigest({}, url.slice(match[0].length), mime);
    urlChars += url.length;
    if (!stored && (knownLarge || urlChars > 16 * 1024 ** 2)) {
      stored = storedUrls(sessionsDir, sideChatOrigin(threadId, forkedFrom, sessionsDir) ?? threadId);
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
    const urlBytes = raw.includes("\\") ? Buffer.byteLength(JSON.stringify(url)) - 2 : Buffer.byteLength(url);
    images.set(key, { digest, read: found ? fromRollout(found, mime) : keepUrl(url), stored:!!found, urlBytes });
    return JSON.stringify(key);
  }

  // Scan only JSON string boundaries. Keep escapes (including a backslash at a chunk boundary)
  // verbatim. JSON.parse below still validates the complete structure and the reviver
  // still sees the original numeric tokens. A quoted example inside a tool result is just text.
  function scan(chunk: string) {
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
        if(index.threadId!==threadId || !index.requestTurn || index.requestAmbiguous)throw new BodyTooLarge();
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
    write(chunk: Buffer) { scan(decoder.decode(chunk,{stream:true})); },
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
    const end = Math.min(offset + 64 * 1024, base + reader.historyBytes, data.length);
    if (end <= offset) throw new BodyTooLarge(base);
    reader.write(data.subarray(offset,end));
    offset = end;
  }
  const { text,json } = reader.finish();
  if (!Array.isArray(json?.input)) throw new BodyTooLarge(base);
  return { text, json, check: reader.check(json.input,data.length-base) };
}
