// Inspect an already authorized RIFF/WAVE buffer and select whole PCM frames.
// No decoder, file access, or resampling. The caller owns the source buffer.
import { MediaRequestError } from "./feedback.ts";

export type AudioRange = { start?: number; end?: number };

const MAX_BYTES = 64 * 1024 * 1024;
const MAX_CHUNKS = 4096;
// Bound duration even for a forged low sample rate. 64 MiB of mono PCM16 at
// 8 kHz already fits within 70 minutes.
const MAX_SECONDS = 70 * 60;
const PCM_GUID = Buffer.from("0100000000001000800000aa00389b71", "hex");

function check(ok: unknown): asserts ok {
  if (!ok) throw new Error("Invalid or unsupported mono/stereo 16-bit PCM WAV");
}

export function pcm16Format(fmt: Buffer) {
  check(fmt.length >= 16);
  const codec = fmt.readUInt16LE(0), channels = fmt.readUInt16LE(2), rate = fmt.readUInt32LE(4);
  const stride = channels * 2;
  check((channels === 1 || channels === 2) && rate > 0 && rate <= 384000 &&
    fmt.readUInt32LE(8) === rate * stride && fmt.readUInt16LE(12) === stride && fmt.readUInt16LE(14) === 16);
  if (codec === 1) {
    check(fmt.length === 16 || (fmt.length === 18 && fmt.readUInt16LE(16) === 0));
  } else {
    // WAVE_FORMAT_EXTENSIBLE: PCM subtype, all 16 bits valid, standard or
    // unspecified mono/stereo speaker layout. Never forward opaque extensions.
    check(codec === 0xfffe && fmt.length === 40 && fmt.readUInt16LE(16) === 22 &&
      fmt.readUInt16LE(18) === 16 && fmt.subarray(24).equals(PCM_GUID));
    const mask = fmt.readUInt32LE(20);
    check(mask === 0 || mask === (channels === 1 ? 4 : 3));
  }
  return { rate, channels };
}

function parse(raw: Buffer) {
  if (raw.length > MAX_BYTES) throw new Error("WAV exceeds 64 MiB");
  const tag = (offset: number) => raw.toString("latin1", offset, offset + 4);
  check(raw.length >= 44 && tag(0) === "RIFF" && raw.readUInt32LE(4) === raw.length - 8 && tag(8) === "WAVE");
  let fmt: Buffer | undefined, pcm: Buffer | undefined;
  let chunks = 0;
  for (let pos = 12; pos < raw.length;) {
    check(++chunks <= MAX_CHUNKS && pos + 8 <= raw.length);
    const id = tag(pos), size = raw.readUInt32LE(pos + 4), begin = pos + 8, end = begin + size;
    pos = end + (size & 1);
    check(pos <= raw.length);
    if (id === "fmt ") {
      check(!fmt);
      fmt = raw.subarray(begin, end);
    } else if (id === "data") {
      check(fmt && !pcm && size > 0);
      pcm = raw.subarray(begin, end);
    } else {
      // A segmented waveform or playlist cannot be reduced to one data chunk.
      check(id !== "slnt" && id !== "plst" && (id !== "LIST" || (size >= 4 && tag(begin) !== "wavl")));
    }
  }
  check(fmt && pcm);
  const { rate, channels } = pcm16Format(fmt);
  const frames = pcm.length / (channels * 2);
  check(Number.isInteger(frames));
  if (frames > rate * MAX_SECONDS) throw new Error("WAV exceeds 70 minutes");
  return { rate, channels, frames, fmt, pcm, chunks };
}

export function inspectWav(raw: Buffer) {
  const { rate, channels, frames } = parse(raw);
  return { rate, channels, frames };
}

function pack(fmt: Buffer, samples: Buffer): Buffer {
  // Both validated chunks are even-sized. Discard all other bytes, including
  // FFmpeg LIST/INFO, stale cue points, unknown chunks and padding.
  const header = 28 + fmt.length;
  const data = Buffer.alloc(header + samples.length);
  data.write("RIFF");
  data.writeUInt32LE(data.length - 8, 4);
  data.write("WAVEfmt ", 8);
  data.writeUInt32LE(fmt.length, 16);
  fmt.copy(data, 20);
  data.write("data", header - 8);
  data.writeUInt32LE(samples.length, header - 4);
  samples.copy(data, header);
  return data;
}

// first and last are source frame indices [first, last). frames always counts
// the entire source. An exact result reuses raw and must be treated as read-only.
export function renderWav(raw: Buffer, range: AudioRange = {}) {
  const { rate, channels, frames, fmt, pcm, chunks } = parse(raw);
  if (!range || typeof range !== "object" || Array.isArray(range) ||
      Object.keys(range).some(key => key !== "start" && key !== "end")) {
    throw new Error("Invalid WAV interval");
  }
  const { start = 0, end = frames / rate } = range;
  if (!Number.isFinite(start) || !Number.isFinite(end) || start < 0 || end > frames / rate || start >= end) {
    throw new MediaRequestError("audioRange", "WAV interval must be within the recording");
  }
  const first = Math.round(start * rate), last = Math.round(end * rate);
  if (first >= last) throw new MediaRequestError("audioRange", "WAV interval contains no frames");
  const exact = chunks === 2 && first === 0 && last === frames;
  const stride = channels * 2;
  const data = exact ? raw : pack(fmt, pcm.subarray(first * stride, last * stride));
  return { data, first, last, exact, rate, channels, frames };
}
