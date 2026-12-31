// Audio already present in a request. No paths, decoders or external probes.
import { createHash } from "node:crypto";

// Decoded file bytes, before base64 expansion in an MCP result.
export const NATIVE_SOURCE_LIMIT = 64 * 1024 ** 2;
export const NATIVE_PLAYBACK_LIMIT = 4 * 1024 ** 2;

export type NativeSource = {
  mime: "audio/wav" | "audio/mpeg";
  digest: string;
  bytes: number;
  durationMs?: number;
  maxSpanMs?: number;
};

function decode(data: string, limit: number) {
  if (typeof data !== "string" || !data || data.length % 4 || data.length > 4 * Math.ceil(limit / 3)) return;
  const raw = Buffer.from(data, "base64");
  if (raw.length > limit || 4 * Math.ceil(raw.length / 3) !== data.length) return;
  // Buffer.from tolerates whitespace, URL-safe characters and nonzero pad
  // bits. Compare the canonical spelling in complete triplets, using the
  // native encoder without allocating another full-length base64 string.
  const block = 48 * 1024;
  for (let i = 0; i < raw.length; i += block) {
    const at = i / 3 * 4;
    if (raw.toString("base64", i, i + block) !== data.slice(at, at + block / 3 * 4)) return;
  }
  return raw;
}

const mpeg1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320];
const mpeg2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160];

// Check the complete Layer III frame chain, including VBR and optional ID3
// tags. Frame boundaries alone cannot support sample-accurate MP3 seeking.
export function isMp3(length: number, read: (offset: number, count: number) => Buffer) {
  let pos = 0, frames = 0, rate = 0;
  if (length < 10) return false;
  const raw = read(0, 10);
  if (raw.toString("latin1", 0, 3) === "ID3") {
    const version = raw[3], flags = raw[5];
    if (raw.length < 10 || version < 2 || version > 4 || raw[4] === 255 ||
        flags & (255 >> version) || raw.readUInt32BE(6) & 0x80808080) return false;
    pos = 10 + (raw[6] << 21) + (raw[7] << 14) + (raw[8] << 7) + raw[9];
    if (flags & 16) {
      if (pos + 10 > length) return false;
      const footer = read(pos, 10);
      if (footer.toString("latin1", 0, 3) !== "3DI" || !footer.subarray(3).equals(raw.subarray(3, 10))) return false;
      pos += 10;
    }
  }
  while (pos < length) {
    if (pos + 4 > length) return false;
    const frame = read(pos, 4);
    if (length - pos === 128 && frame.toString("latin1", 0, 3) === "TAG") break;
    if (frame[0] !== 255 || (frame[1] & 0xe6) !== 0xe2) return false;
    const version = frame[1] >> 3 & 3, info = frame[2];
    const hz = [44100, 48000, 32000][info >> 2 & 3] / (version === 3 ? 1 : version === 2 ? 2 : 4);
    const kbps = (version === 3 ? mpeg1 : mpeg2)[info >> 4];
    if (version === 1 || !kbps || !hz || (rate && hz !== rate) || (frame[3] & 3) === 2) return false;
    rate = hz;
    pos += Math.floor((version === 3 ? 144000 : 72000) * kbps / hz) + (info >> 1 & 1);
    if (pos > length) return false;
    frames++;
  }
  return frames >= 2;
}

const subtype = Buffer.from("00001000800000aa00389b71", "hex");

function format(fmt: Buffer) {
  if (fmt.length < 16) return;
  const codec = fmt.readUInt16LE(0), channels = fmt.readUInt16LE(2), rate = fmt.readUInt32LE(4);
  const stride = fmt.readUInt16LE(12), bits = fmt.readUInt16LE(14);
  if (channels < 1 || channels > 8 || rate < 1000 || rate > 384000 ||
      stride !== channels * bits / 8 || fmt.readUInt32LE(8) !== rate * stride) return;
  let kind = codec;
  if (codec === 0xfffe) {
    if (fmt.length !== 40 || fmt.readUInt16LE(16) !== 22 || !fmt.subarray(28).equals(subtype)) return;
    kind = fmt.readUInt32LE(24);
    const valid = fmt.readUInt16LE(18), mask = fmt.readUInt32LE(20);
    if (!valid || valid > bits || (kind === 3 && valid !== bits) ||
        (mask && (mask > 0x3ffff || mask.toString(2).replaceAll("0", "").length !== channels))) return;
  } else if (fmt.length !== 16 && (fmt.length !== 18 || fmt.readUInt16LE(16) !== 0)) return;
  if (kind === 1 ? ![8, 16, 24, 32].includes(bits) : kind !== 3 || (bits !== 32 && bits !== 64)) return;
  // Rebuild the sample count in a fresh fact chunk for IEEE float clips.
  return { fmt, rate, stride, header: 28 + fmt.length + (kind === 3 ? 12 : 0) };
}

function wave(raw: Buffer) {
  const tag = (at: number) => raw.toString("latin1", at, at + 4);
  if (raw.length < 44 || tag(0) !== "RIFF" || tag(8) !== "WAVE") return;
  const riffSize = raw.readUInt32LE(4), streamed = riffSize === 0xffffffff;
  if (!streamed && riffSize !== raw.length - 8) return;
  let chunks = 0, info: ReturnType<typeof format>, samples: Buffer | undefined, fact: number | undefined;
  for (let pos = 12; pos < raw.length;) {
    if (++chunks > 4096 || pos + 8 > raw.length) return;
    const id = tag(pos), declared = raw.readUInt32LE(pos + 4), begin = pos + 8;
    // FFmpeg cannot seek back on a pipe. Only paired RIFF/data sentinels
    // mean that every remaining byte belongs to the final sample block.
    const tail = streamed && id === "data";
    if (tail !== (declared === 0xffffffff)) return;
    const size = tail ? raw.length - begin : declared, end = begin + size;
    pos = tail ? end : end + (size & 1);
    if (pos > raw.length) return;
    if (id === "fmt ") {
      if (info) return;
      info = format(raw.subarray(begin, end));
      if (!info) return;
    } else if (id === "data") {
      if (!info || samples || !size || size % info.stride) return;
      samples = raw.subarray(begin, end);
    } else if (id === "fact") {
      if (fact !== undefined || size < 4) return;
      fact = raw.readUInt32LE(begin);
    } else if (id === "slnt" || id === "plst" || (id === "LIST" && (size < 4 || tag(begin) === "wavl"))) return;
  }
  if (!info || !samples) return;
  const frames = samples.length / info.stride;
  if ((fact !== undefined && fact !== frames) || frames > info.rate * 70 * 60) return;
  const durationMs = Math.ceil(frames * 1000 / info.rate);
  if (raw.length > NATIVE_PLAYBACK_LIMIT && durationMs === 1) return;
  return { ...info, samples, frames, durationMs };
}

function parse(mime: string, base64: string) {
  if (typeof mime !== "string") return;
  switch (mime.toLowerCase()) {
    case "audio/mp3":
    case "audio/mpeg": {
      const raw = decode(base64, NATIVE_PLAYBACK_LIMIT);
      if (raw && isMp3(raw.length, (pos, n) => raw.subarray(pos, pos + n))) return { mime: "audio/mpeg", raw } as const;
      return;
    }
    case "audio/wav":
    case "audio/x-wav": {
      const raw = decode(base64, NATIVE_SOURCE_LIMIT);
      const wav = raw && wave(raw);
      if (raw && wav) return { mime: "audio/wav", raw, wav } as const;
    }
  }
}

/** SHA-256 hex of the original bytes. Only WAV has a duration, rounded up
 * to whole milliseconds. maxSpanMs suggests a safe window when a full
 * result would exceed the byte limit, including any source metadata. */
export function nativeSource(mime: string, base64: string): NativeSource | undefined {
  const src = parse(mime, base64);
  if (!src) return;
  const info: NativeSource = {
    mime: src.mime, digest: createHash("sha256").update(src.raw).digest("hex"), bytes: src.raw.length,
  };
  if (src.wav) {
    const { durationMs, header, stride, rate } = src.wav;
    info.durationMs = durationMs;
    if (info.bytes > NATIVE_PLAYBACK_LIMIT) {
      const frames = Math.floor((NATIVE_PLAYBACK_LIMIT - header) / stride);
      info.maxSpanMs = Math.min(durationMs - 1, Math.floor(frames * 1000 / rate));
    }
  }
  return info;
}

/** Omit both bounds for the exact original or pass a WAV interval [startMs,
 * endMs) in integer milliseconds. Invalid or oversized requests return undefined. */
export function nativePlayback(mime: string, base64: string, startMs?: number, endMs?: number) {
  const src = parse(mime, base64);
  if (!src) return;
  const { wav, raw } = src;
  if (startMs === undefined && endMs === undefined || (wav && startMs === 0 && endMs === wav.durationMs)) {
    if (raw.length <= NATIVE_PLAYBACK_LIMIT) return { mime: src.mime, data: base64 };
    return;
  }
  if (!wav || startMs === undefined || endMs === undefined || !Number.isSafeInteger(startMs) ||
      !Number.isSafeInteger(endMs) || startMs < 0 || endMs <= startMs || endMs > wav.durationMs) return;
  const { rate, stride, samples, frames, fmt, header } = wav;
  // Select timestamps at or after each boundary, so adjacent clips share
  // neither a gap nor a duplicated frame, even at 44.1 kHz.
  const first = Math.ceil(startMs * rate / 1000), last = Math.min(frames, Math.ceil(endMs * rate / 1000));
  const size = (last - first) * stride, length = header + size + (size & 1);
  if (size <= 0 || length > NATIVE_PLAYBACK_LIMIT) return;
  const clip = Buffer.alloc(length);
  clip.write("RIFF");
  clip.writeUInt32LE(length - 8, 4);
  clip.write("WAVEfmt ", 8);
  clip.writeUInt32LE(fmt.length, 16);
  fmt.copy(clip, 20);
  if (header > 28 + fmt.length) {
    clip.write("fact", header - 20);
    clip.writeUInt32LE(4, header - 16);
    clip.writeUInt32LE(last - first, header - 12);
  }
  clip.write("data", header - 8);
  clip.writeUInt32LE(size, header - 4);
  samples.copy(clip, header, first * stride, last * stride);
  return { mime: src.mime, data: clip.toString("base64") };
}
