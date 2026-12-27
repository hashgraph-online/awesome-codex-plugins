// Read a managed request before contacting the provider. Count decoded bytes as they arrive, including
// chunked uploads. A size refusal must never take the corrupt-body pass-through path.
import type { IncomingMessage } from "node:http";
import zlib from "node:zlib";
import { MAX_BODY_DECODE_BYTES, parseBody, withZlibSlot, type ParsedBody } from "./transport.ts";

const MIB = 1024 ** 2;
const STREAM_AFTER = 4 * MIB;
export function requestLimit(streamable: boolean): number {
  const setting = process.env.CAM_MAX_BODY_MIB?.trim() ?? "";
  const mib = Number(setting);
  if (/^\d+$/.test(setting) && mib >= 1 && mib <= 512) return mib * MIB;
  return streamable ? 256 * MIB : MAX_BODY_DECODE_BYTES;
}

export class BodyTooLarge extends Error {
  limit?: number;
  constructor(limit?: number) {
    super("request body too large");
    this.limit = limit;
  }
}
type Reader = { write: (chunk: Buffer) => void; finish: () => Pick<ParsedBody, "text" | "json">;
  readonly historyBytes?: number };
type IncomingBody = { streamed: false; original: Buffer; decoded: Buffer | null; parsed: ParsedBody | null }
  | { streamed: true; decodedBytes: number; parsed: ReturnType<Reader["finish"]>; historyRequired?: number };

const join = (parts: Buffer[]) => parts.length === 1 ? parts[0] : Buffer.concat(parts);

export async function readManagedBody(req: IncomingMessage, encoding: string | undefined, limit: number,
  count: (bytes: number) => void, startReader?: () => Reader, historyLimit=0): Promise<IncomingBody> {
  const identity = !encoding || encoding === "identity";
  const decoder = encoding === "gzip" ? zlib.createGunzip() : encoding === "br" ? zlib.createBrotliDecompress()
    : encoding === "zstd" ? zlib.createZstdDecompress() : null;
  // Incompressible data has a small framing overhead. Bound even invalid or padded wire representations.
  const wireLimit = decoder ? limit + MIB : limit;
  const raw: Buffer[] = [];
  const decoded: Buffer[] = [];
  let reader: Reader | undefined;
  let received = 0;
  let size = 0;
  let invalid = false;

  // Only completed, index-backed fields can provisionally extend the
  // stream. The caller must prove actual omissions before serialization.
  const extra = () => Math.min(historyLimit,reader?.historyBytes ?? 0);
  function accept(chunk: Buffer) {
    if (size + chunk.length > limit + historyLimit) throw new BodyTooLarge();
    while (size + chunk.length > limit + extra()) {
      const remaining = limit + extra() - size;
      if (remaining <= 0) throw new BodyTooLarge();
      consume(chunk.subarray(0,remaining));
      chunk = chunk.subarray(remaining);
    }
    if(chunk.length) consume(chunk);
  }
  function consume(chunk: Buffer) {
    size += chunk.length;
    // Keep small requests byte-for-byte for the usual pass-through and retry paths. Once
    // streaming starts, release both representations and forbid fallback to the raw request.
    if (!reader && startReader && size > STREAM_AFTER) {
      reader = startReader();
      for (const part of decoded) reader.write(part);
      raw.length = decoded.length = 0;
    }
    if (reader) reader.write(chunk);
    else decoded.push(chunk);
  }

  // A zlib error can arrive without a write callback. Limit only active writes so even four
  // clients paused halfway through an upload leave the engine free to process other requests.
  let writing: ((error?: Error | null) => void) | undefined;
  let decodingError: Error | undefined;
  decoder?.on("error", error => { decodingError = error; writing?.(error); });
  decoder?.on("data", (chunk: Buffer) => {
    try { accept(chunk); } catch (error) {
      decoder.destroy();
      writing?.(error as Error);
    }
  });
  async function inflate(chunk?: Buffer) {
    if (!decoder || invalid || decoder.readableEnded) return;
    try {
      await withZlibSlot(() => new Promise<void>((resolve, reject) => {
        writing = error => error ? reject(error) : resolve();
        if (chunk) decoder.write(chunk, writing);
        else {
          // Writable completion may precede a trailer/checksum error. Wait for
          // the last decoded byte and the readable side's successful end.
          decoder.once("end", resolve);
          decoder.end();
        }
      }));
    } catch (error) {
      // Keep the existing corrupt-gzip fallback only when the complete bounded original is
      // available. Size and reader failures are never a reason to forward the raw request.
      if (reader || error !== decodingError) throw error;
      invalid = true;
      decoded.length = 0;
    } finally { writing = undefined; }
  }

  try {
    if (!decoder && !identity) throw new Error("unsupported request encoding");
    // A decoder can finish before the HTTP upload does. Read and count every wire chunk.
    for await (const chunk of req.iterator({ destroyOnReturn: false })) {
      received += chunk.length;
      count(received);
      if (received > wireLimit + historyLimit) throw new BodyTooLarge();
      if (identity) accept(chunk);
      else {
        if (!reader && received <= wireLimit && !(startReader && invalid && received > STREAM_AFTER)) raw.push(chunk);
        await inflate(chunk);
        if (received > wireLimit + extra()) throw new BodyTooLarge();
      }
    }
    await inflate();
    if (invalid && received > limit) throw new BodyTooLarge();
    // A bad header can fail before the reader sees any decoded bytes. Never
    // turn that into a pass-through for a large upload or ignore a trailing body.
    if (startReader && decoder && (reader || received > STREAM_AFTER) && (invalid || decoder.bytesWritten !== received)) {
      throw new Error("incomplete compressed request");
    }
    if (reader) {
      const required = Math.max(size-limit,received-wireLimit);
      return { streamed: true, decodedBytes: size, parsed: reader.finish(),
        ...(required>0 ? {historyRequired:required} : {}) };
    }
    const original = join(identity ? decoded : raw);
    const result = invalid ? { decoded: null, parsed: null } : parseBody(identity ? original : join(decoded), undefined, limit);
    return { streamed: false, original, ...result };
  } catch (error) {
    // Leave the response socket open for the local 413/400 and drain any remaining upload.
    req.resume();
    throw error;
  } finally {
    decoder?.destroy();
  }
}
