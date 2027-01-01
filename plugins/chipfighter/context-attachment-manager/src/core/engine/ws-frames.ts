// RFC 6455 messages, one decoder per direction and connection. RFC 7692
// compression is negotiated by the caller. Never interpret transport chunks
// as JSON or assume a control frame ends the surrounding fragmented message.
import { isUtf8 } from "node:buffer";
import { randomFillSync } from "node:crypto";
import { constants, deflateRaw, deflateRawSync, inflateRaw, inflateRawSync } from "node:zlib";
import { withZlibSlot } from "./transport.ts";

export type WsMessage = { opcode: number; data: Buffer; compressed: boolean; bytes: number };
type Options = { masked: boolean; deflate: boolean; maxBytes: number; windowBits?: number; noContext?: boolean };
type FrameOptions = { masked: boolean; deflate?: boolean; windowBits?: number };
type Pending = Omit<WsMessage, "data"> & { blocks: Buffer[]; used: number; size: number };
type Frame = { message: Pending; fin: boolean; length: number; read: number };
const BLOCK = 64 * 1024;
const ASYNC_AT = 256 * 1024;
// Restore the omitted sync-flush trailer. An extra final empty block lets
// zlib verify the end: Z_SYNC_FLUSH alone would return a truncated prefix.
const TRAILER = Buffer.from([0, 0, 255, 255, 1, 0, 0, 255, 255]);

function windowSize(bits = 15) {
  if (!Number.isInteger(bits) || bits < 8 || bits > 15) throw new Error("invalid WebSocket window bits");
  return bits;
}

function validate(opcode: number, data: Buffer) {
  if (opcode === 1 && !isUtf8(data)) throw new Error("invalid WebSocket text UTF-8");
  if (opcode !== 8 || !data.length) return;
  if (data.length === 1) throw new Error("invalid WebSocket close length");
  const code = data.readUInt16BE();
  if (code < 1000 || [1004, 1005, 1006].includes(code) || (code > 1014 && code < 3000) || code >= 5000) {
    throw new Error("invalid WebSocket close code");
  }
  if (!isUtf8(data.subarray(2))) throw new Error("invalid WebSocket close UTF-8");
}

export class WsDecoder {
  private readonly opts: Options;
  private readonly bits: number;
  private readonly header = Buffer.alloc(14);
  private have = 0;
  private need = 2;
  private frame?: Frame;
  private pending?: Pending;
  private dictionary?: Buffer;
  private closed = false;
  private busy = false;
  private openingLimit?: number;

  constructor(opts: Options) {
    if (!Number.isSafeInteger(opts.maxBytes) || opts.maxBytes < 1) throw new Error("invalid WebSocket message limit");
    this.opts = { ...opts };
    this.bits = windowSize(opts.windowBits);
  }

  private start(): Frame {
    const h = this.header;
    const fin = !!(h[0] & 128), compressed = !!(h[0] & 64), opcode = h[0] & 15;
    const control = opcode >= 8;
    if (h[0] & 48 || (compressed && (!this.opts.deflate || control || !opcode))) throw new Error("invalid WebSocket RSV");
    if (opcode > 10 || (opcode > 2 && !control)) throw new Error("invalid WebSocket opcode");
    if (!control && ((opcode === 0) !== !!this.pending)) throw new Error("invalid WebSocket continuation");
    let length = h[1] & 127;
    if (control && (!fin || length > 125)) throw new Error("invalid WebSocket control frame");
    if (length === 126) {
      length = h.readUInt16BE(2);
      if (length < 126) throw new Error("non-minimal WebSocket length");
    } else if (length === 127) {
      const value = h.readBigUInt64BE(2);
      if (value < 65536n || value > BigInt(Number.MAX_SAFE_INTEGER)) throw new Error("invalid WebSocket length");
      length = Number(value);
    }
    const message = opcode ? { opcode, compressed, bytes: 0, blocks: [], used: 0, size: 0 } : this.pending!;
    const limit = message.opcode === 1 ? this.openingLimit ?? this.opts.maxBytes : this.opts.maxBytes;
    if (length > limit - message.size) throw new Error("WebSocket message too large");
    message.bytes += this.need + length;
    if (!control) this.pending = fin ? undefined : message;
    return { message, fin, length, read: 0 };
  }

  // Allocate only as bytes arrive. Many small fragments share a block. The
  // mask position starts over on each frame, never on a TCP chunk boundary.
  private payload(frame: Frame, chunk: Buffer, offset: number): number {
    const m = frame.message;
    while (frame.read < frame.length && offset < chunk.length) {
      let block = m.blocks.at(-1);
      if (!block || m.used === block.length) {
        const remaining = frame.length - frame.read;
        const capacity = frame.fin ? (remaining <= chunk.length - offset ? remaining : Math.min(remaining, BLOCK))
          : Math.min(Math.max(remaining, 1024), BLOCK);
        block = Buffer.allocUnsafe(capacity);
        m.blocks.push(block);
        m.used = 0;
      }
      const n = Math.min(frame.length - frame.read, block.length - m.used, chunk.length - offset);
      if (this.opts.masked) {
        const key = this.need - 4;
        for (let i = 0; i < n; i++) block[m.used + i] = chunk[offset + i] ^ this.header[key + ((frame.read + i) & 3)];
      } else chunk.copy(block, m.used, offset, offset + n);
      m.used += n;
      m.size += n;
      frame.read += n;
      offset += n;
    }
    return offset;
  }

  private complete(m: Pending): WsMessage;
  private complete(m: Pending, asyncLarge: true): WsMessage | Promise<WsMessage>;
  private complete(m: Pending, asyncLarge = false): WsMessage | Promise<WsMessage> {
    const { opcode, compressed, bytes, blocks, size } = m;
    const maxOutputLength = opcode === 1 ? this.openingLimit ?? this.opts.maxBytes : this.opts.maxBytes;
    if (opcode < 8) this.openingLimit = undefined;
    if (blocks.length) blocks[blocks.length - 1] = blocks.at(-1)!.subarray(0, m.used);
    const done = (data: Buffer) => {
      validate(opcode, data);
      if (opcode === 8) this.clear();
      return { opcode, compressed, bytes, data };
    };
    if (!compressed) return done(blocks.length === 1 ? blocks[0] : Buffer.concat(blocks, size));
    blocks.push(TRAILER);
    const raw = Buffer.concat(blocks, size + TRAILER.length);
    blocks.length = 0;
    const options = { info: true, dictionary: this.dictionary, windowBits: this.bits, maxOutputLength };
    const inflated = (value: unknown) => {
      const result = value as { buffer: Buffer; engine: { bytesWritten: number } };
      const used = result.engine.bytesWritten;
      // RFC 7692 §7.2.3.4 also allows BFINAL=1 plus one empty-block header.
      if (used !== raw.length && !(used === size - 1 && raw[used] === 0)) throw new Error("invalid WebSocket deflate end");
      const data = result.buffer;
      if (!this.opts.noContext) {
        const window = 1 << this.bits;
        const keep = Math.min(this.dictionary?.length ?? 0, Math.max(0, window - data.length));
        // Copy the tail so that the dictionary never retains the full image.
        this.dictionary = keep ? Buffer.concat([this.dictionary!.subarray(-keep), data]) : Buffer.from(data.subarray(-window));
      }
      return done(data);
    };
    if (!asyncLarge || size < ASYNC_AT) return inflated(inflateRawSync(raw, options));
    return withZlibSlot(() => new Promise((resolve, reject) => {
      inflateRaw(raw, { ...options, chunkSize: BLOCK }, (err, value) => err ? reject(err) : resolve(value));
    })).then(inflated);
  }

  push(chunk: Buffer): WsMessage[] {
    if (this.busy) throw new Error("WebSocket decode in progress");
    try {
      return Array.from(this.messages(chunk), message => this.complete(message));
    } catch (error) {
      this.clear();
      throw error;
    }
  }

  // The next message can depend on the previous one's decompressed bytes,
  // even within a single socket read. The caller awaits each chunk in order.
  // A verified fork worker can admit one larger text replay. Do not let
  // another frame in the same read inherit its limit, even with deflate.
  async pushAsync(chunk: Buffer, openingLimit?: number, singleRequest = false): Promise<WsMessage[]> {
    if (this.busy) throw new Error("WebSocket decode in progress");
    if (openingLimit != null && (!Number.isSafeInteger(openingLimit) || openingLimit < 1)) throw Error("invalid opening limit");
    this.openingLimit = openingLimit;
    this.busy = true;
    try {
      const messages: WsMessage[] = [];
      let hasRequest = false;
      for (const message of this.messages(chunk)) {
        // Fork workers do not pipeline requests. Refuse a second data
        // message before inflating it or copying either across threads.
        if (singleRequest && message.opcode < 8) {
          if (hasRequest) throw Error("concurrent WebSocket requests");
          hasRequest = true;
        }
        const result = this.complete(message, true);
        messages.push(result instanceof Promise ? await result : result);
      }
      return messages;
    } catch (error) {
      this.clear();
      throw error;
    } finally {
      this.busy = false;
    }
  }

  private *messages(chunk: Buffer): Generator<Pending> {
    for (let offset = 0; offset < chunk.length;) {
      if (this.closed) throw new Error("WebSocket already closed");
      if (!this.frame) {
        const n = chunk.copy(this.header, this.have, offset, offset + this.need - this.have);
        this.have += n;
        offset += n;
        if (this.have < this.need) break;
        if (this.need === 2) {
          if (!!(this.header[1] & 128) !== this.opts.masked) throw new Error("invalid WebSocket mask");
          const length = this.header[1] & 127;
          this.need += (length === 126 ? 2 : length === 127 ? 8 : 0) + (this.opts.masked ? 4 : 0);
          if (this.need > 2) continue;
        }
        this.frame = this.start();
      }
      const frame = this.frame;
      offset = this.payload(frame, chunk, offset);
      if (frame.read < frame.length) break;
      this.have = 0;
      this.need = 2;
      this.frame = undefined;
      if (frame.fin) yield frame.message;
    }
  }

  private clear() {
    this.closed = true;
    this.dictionary = undefined;
    this.pending = undefined;
    this.frame = undefined;
  }

  // A local close may only follow an entire message, including any trailing
  // frame that shared the TCP read with the completed response.
  get atBoundary(): boolean {
    return !this.busy && !this.have && !this.frame && !this.pending;
  }

  finish(): void {
    if (this.busy) throw new Error("WebSocket decode in progress");
    const incomplete = !this.atBoundary;
    this.clear();
    if (incomplete) throw new Error("incomplete WebSocket message");
  }
}

function checkFrame(opcode: number, data: Buffer, opts: FrameOptions) {
  if (![1, 2, 8, 9, 10].includes(opcode)) throw new Error("invalid WebSocket opcode");
  if (opcode >= 8 && (data.length > 125 || opts.deflate)) throw new Error("invalid WebSocket control frame");
  validate(opcode, data);
}

// A complete standalone message. Fresh deflate state is legal even when the
// peer keeps its window, and never depends on bytes rewritten in an earlier step.
export function wsFrame(opcode: number, data: Buffer, opts: FrameOptions): Buffer {
  checkFrame(opcode, data, opts);
  if (opts.deflate) data = deflateRawSync(data, { windowBits: windowSize(opts.windowBits), finishFlush: constants.Z_SYNC_FLUSH }).subarray(0, -4);
  return frameBytes(opcode, data, opts);
}

export async function wsFrameAsync(opcode: number, data: Buffer, opts: FrameOptions): Promise<Buffer> {
  if (!opts.deflate || data.length < ASYNC_AT) return wsFrame(opcode, data, opts);
  checkFrame(opcode, data, opts);
  const options = { windowBits: windowSize(opts.windowBits), finishFlush: constants.Z_SYNC_FLUSH, chunkSize: BLOCK };
  const compressed = await withZlibSlot(() => new Promise<Buffer>((resolve, reject) => {
    deflateRaw(data, options, (err, value) => err ? reject(err) : resolve(value));
  }));
  return frameBytes(opcode, compressed.subarray(0, -4), opts);
}

function frameBytes(opcode: number, data: Buffer, opts: FrameOptions): Buffer {
  const n = data.length;
  const header = n < 126 ? 2 : n <= 65535 ? 4 : 10;
  const start = header + (opts.masked ? 4 : 0);
  const frame = Buffer.allocUnsafe(start + n);
  frame[0] = 128 | (opts.deflate ? 64 : 0) | opcode;
  frame[1] = (opts.masked ? 128 : 0) | (header === 2 ? n : header === 4 ? 126 : 127);
  if (header === 4) frame.writeUInt16BE(n, 2);
  if (header === 10) frame.writeBigUInt64BE(BigInt(n), 2);
  if (opts.masked) {
    randomFillSync(frame, header, 4);
    for (let i = 0; i < n; i++) frame[start + i] = data[i] ^ frame[header + (i & 3)];
  } else data.copy(frame, start);
  return frame;
}
