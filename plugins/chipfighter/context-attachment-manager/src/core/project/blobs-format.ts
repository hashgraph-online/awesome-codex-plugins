// Inspect container structure without decoding media or following references.
// All offsets are positions in a private, already opened file. Even a large
// mdat, RIFF chunk or ID3 tag never becomes an allocation size.
import { readSync } from "node:fs";
import { crc32 } from "node:zlib";
import { isMp3 } from "../media/native-source.ts";
import { MAX_BLOB_BYTES } from "../media/source.ts";
import { pcm16Format } from "../media/wav.ts";

function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Invalid or unsupported project file");
}

type Read = (pos: number, n: number) => Buffer;
const block = 64 * 1024;
function windowAt(fd: number, size: number): Read {
  check(Number.isSafeInteger(size) && size > 0 && size <= MAX_BLOB_BYTES);
  let start = -1, data = Buffer.alloc(0);
  return (pos, n) => {
    check(pos >= 0 && n > 0 && n <= block && pos + n <= size);
    if (pos < start || pos + n > start + data.length) {
      start = pos;
      data = Buffer.allocUnsafe(Math.min(block, size - pos));
      for (let i = 0; i < data.length;) {
        const count = readSync(fd, data, i, data.length - i, start + i);
        check(count > 0);
        i += count;
      }
    }
    return data.subarray(pos - start, pos - start + n);
  };
}

export function wavInfo(fd: number, bytes: number) {
  const read = windowAt(fd, bytes), header = read(0, 12);
  check(header.toString("latin1", 0, 4) === "RIFF" && header.readUInt32LE(4) === bytes - 8 &&
    header.toString("latin1", 8) === "WAVE");
  let fmt: ReturnType<typeof pcm16Format> | undefined, offset = 0, frames = 0, chunks = 0;
  for (let pos = 12; pos < bytes;) {
    const chunk = read(pos, 8), type = chunk.toString("latin1", 0, 4), size = chunk.readUInt32LE(4);
    const begin = pos + 8;
    pos = begin + size + (size & 1);
    check(++chunks <= 4096 && pos <= bytes);
    if (type === "fmt ") {
      check(!fmt && size <= 40);
      fmt = pcm16Format(read(begin, size));
    } else if (type === "data") {
      check(fmt && !offset && size > 0);
      offset = begin;
      frames = size / (2 * fmt.channels);
      check(Number.isInteger(frames));
    } else {
      check(type !== "slnt" && type !== "plst" &&
        (type !== "LIST" || (size >= 4 && read(begin, 4).toString("latin1") !== "wavl")));
    }
  }
  check(fmt && frames);
  return { ...fmt, offset, frames };
}

type Box = { type: string; body: number; end: number };
function mp4(read: Read, bytes: number) {
  let count = 0;
  function boxes({ body, end }: Pick<Box, "body" | "end">) {
    const list: Box[] = [];
    for (let pos = body; pos < end;) {
      check(++count <= 65536 && pos + 8 <= end);
      const head = read(pos, 8), type = head.toString("latin1", 4), size = head.readUInt32BE();
      const start = pos + (size === 1 ? 16 : 8);
      const next = size === 1 ? pos + Number(read(pos + 8, 8).readBigUInt64BE()) : size ? pos + size : end;
      check(start <= next && next <= end);
      list.push({ type, body: start, end: next });
      pos = next;
    }
    return list;
  }
  function child(parent: Box, type: string) {
    const found = boxes(parent).filter(b => b.type === type);
    check(found.length === 1);
    return found[0];
  }
  const root = { type: "", body: 0, end: bytes }, top = boxes(root);
  const brand = child(root, "ftyp"), movie = child(root, "moov");
  check(top[0].type === "ftyp" && brand.body + 8 <= brand.end &&
    /^(isom|iso[2-9]|mp4[12]|avc1|dash|M4V |MSNV|av01|hvc1)$/.test(read(brand.body, 4).toString("latin1")) &&
    top.some(b => b.type === "mdat" && b.end > b.body));
  const tracks = boxes(movie).filter(box => box.type === "trak");
  check(tracks.length > 0 && tracks.length <= 16);
  let video = false;
  for (const track of tracks) {
    const media = child(track, "mdia"), info = child(media, "minf");
    const ref = child(child(info, "dinf"), "dref");
    // One url entry, self-contained flag set, no URI, alias or path payload.
    check(ref.end - ref.body === 20 &&
      read(ref.body, 20).equals(Buffer.from("00000000000000010000000c75726c2000000001", "hex")));
    const sample = child(child(info, "stbl"), "stsd");
    check(sample.body + 24 <= sample.end && read(sample.body, 8).readBigUInt64BE() === 1n);
    const entry = read(sample.body + 8, 16), codec = entry.toString("latin1", 4, 8);
    check(entry.readUInt32BE() === sample.end - sample.body - 8 && entry.readUInt16BE(14) === 1);
    const handler = child(media, "hdlr");
    check(handler.body + 12 <= handler.end);
    const type = read(handler.body + 8, 4).toString("latin1");
    if (type === "vide") {
      check(["avc1", "avc3", "mp4v", "hvc1", "hev1", "av01"].includes(codec));
      video = true;
    } else check(type === "soun" && ["mp4a", "alac"].includes(codec));
  }
  check(video);
}

function png(read: Read, size: number) {
  const header = read(0, 33);
  check(header.subarray(0, 16).equals(Buffer.from("89504e470d0a1a0a0000000d49484452", "hex")) &&
    header.readUInt32BE(16) && header.readUInt32BE(20) && header.readUInt32BE(29) === crc32(header.subarray(12, 29)));
  let image = false, chunks = 0;
  for (let pos = 33; pos < size;) {
    const head = read(pos, 8), length = head.readUInt32BE(), type = head.toString("latin1", 4);
    pos += length + 12;
    check(++chunks <= 1_000_000 && pos <= size && type !== "IHDR");
    if (type === "IDAT" && length) image = true;
    if (type === "IEND") return check(image && !length && pos === size && read(pos - 4, 4).readUInt32BE() === 0xae426082);
  }
  throw Error("Missing PNG end marker");
}

function jpeg(read: Read, size: number) {
  check(read(0, 2).readUInt16BE() === 0xffd8 && read(size - 2, 2).readUInt16BE() === 0xffd9);
  let frame = false, segments = 0;
  for (let pos = 2; pos < size;) {
    const header = read(pos, 4), type = header[1], length = header.readUInt16BE(2);
    check(++segments <= 65536 && header[0] === 255);
    if (type === 255) { pos++; continue; }
    check(length >= 2 && pos + 2 + length <= size - 2);
    if ([0xc0, 0xc1, 0xc2].includes(type)) {
      const dimensions = read(pos + 5, 4);
      check(length >= 11 && dimensions.readUInt16BE() && dimensions.readUInt16BE(2));
      frame = true;
    }
    if (type === 0xda) return check(frame && length >= 8 && pos + length + 4 < size);
    pos += 2 + length;
  }
  throw Error("Missing JPEG scan");
}

function gif(read: Read, size: number) {
  const header = read(0, 13);
  check(/^GIF8[79]a$/.test(header.toString("latin1", 0, 6)) && header.readUInt16LE(6) && header.readUInt16LE(8));
  const table = (flags: number) => flags & 128 ? 3 << (1 + (flags & 7)) : 0;
  let pos = 13 + table(header[10]), image = false, blocks = 0;
  while (pos < size) {
    const tag = read(pos++, 1)[0];
    if (tag === 0x3b) return check(image && pos === size);
    if (tag === 0x2c) {
      const frame = read(pos, 9);
      check(frame.readUInt16LE(4) && frame.readUInt16LE(6));
      pos += 9 + table(frame[8]);
      const code = read(pos++, 1)[0];
      check(code >= 2 && code <= 8 && read(pos, 1)[0] > 0);
      image = true;
    } else { check(tag === 0x21); pos++; }
    for (;;) {
      check(++blocks <= 10_000_000);
      const length = read(pos++, 1)[0];
      if (!length) break;
      pos += length;
    }
  }
  throw Error("Missing GIF trailer");
}

function webp(read: Read, size: number) {
  const header = read(0, 12);
  check(header.toString("latin1", 0, 4) === "RIFF" && header.toString("latin1", 8) === "WEBP" &&
    header.readUInt32LE(4) === size - 8);
  let image = false, extended = false, chunks = 0;
  for (let pos = 12; pos < size;) {
    const head = read(pos, 8), length = head.readUInt32LE(4), type = head.toString("latin1", 0, 4);
    const start = pos + 8;
    pos = start + length + (length & 1);
    check(++chunks <= 1_000_000 && pos <= size);
    if (type === "VP8X") { check(length === 10 && chunks === 1); extended = true; }
    if (type === "VP8 ") {
      const data = read(start, 10);
      check(length > 10 && data.readUIntBE(3, 3) === 0x9d012a &&
        (data.readUInt16LE(6) & 0x3fff) && (data.readUInt16LE(8) & 0x3fff));
      image = true;
    }
    if (type === "VP8L") { check(length > 5 && read(start, 1)[0] === 0x2f); image = true; }
    if (type === "ANMF") { check(extended && length > 24); image = true; }
  }
  check(image);
}

export function logValidator() {
  const decoder = new TextDecoder("utf-8", { fatal: true });
  return (chunk?: Uint8Array) => {
    const text = decoder.decode(chunk, { stream: chunk !== undefined });
    // Allow ANSI escapes and ordinary log whitespace, reject binary controls.
    check(!/[\x00-\x08\x0b\x0e-\x1a\x1c-\x1f]/.test(text));
  };
}

export function inspectBlob(fd: number, bytes: number, mime: string): void {
  const read = windowAt(fd, bytes);
  switch (mime) {
    case "audio/wav": wavInfo(fd, bytes); return;
    case "audio/mpeg": return check(isMp3(bytes, read));
    case "video/mp4": return mp4(read, bytes);
    case "image/png": return png(read, bytes);
    case "image/jpeg": return jpeg(read, bytes);
    case "image/gif": return gif(read, bytes);
    case "image/webp": return webp(read, bytes);
    case "application/pdf": {
      const n = Math.min(bytes, 4096), tail = read(bytes - n, n).toString("latin1");
      const xref = /startxref\s+(\d+)\s+%%EOF\s*$/.exec(tail);
      return check(/^%PDF-(?:1\.[0-7]|2\.0)[\r\n]/.test(read(0, 9).toString("latin1")) &&
        xref && Number(xref[1]) > 0 && Number(xref[1]) < bytes);
    }
    case "text/plain": {
      const validate = logValidator();
      for (let pos = 0; pos < bytes; pos += block) validate(read(pos, Math.min(block, bytes - pos)));
      validate();
      return;
    }
    default: throw Error("Unsupported project format");
  }
}
