// PNG codec adapted from GameSkill’s nb3_atlas.mjs (MIT).
import { deflateSync, inflateSync } from 'node:zlib';

const PNG_SIGNATURE = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);

const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();

function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

function pngChunk(type, data) {
  const typeBuf = Buffer.from(type, 'ascii');
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length, 0);
  const body = Buffer.concat([typeBuf, data]);
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(body), 0);
  return Buffer.concat([len, body, crc]);
}

function paethPredictor(a, b, c) {
  const p = a + b - c;
  const pa = Math.abs(p - a);
  const pb = Math.abs(p - b);
  const pc = Math.abs(p - c);
  if (pa <= pb && pa <= pc) return a;
  if (pb <= pc) return b;
  return c;
}

export function decodePng(buf) {
  if (!buf.subarray(0, 8).equals(PNG_SIGNATURE)) {
    throw new Error('Invalid PNG signature');
  }
  let width = 0;
  let height = 0;
  let bitDepth = 0;
  let colorType = 0;
  const idatParts = [];
  let offset = 8;
  let complete = false;

  while (offset < buf.length) {
    const length = buf.readUInt32BE(offset);
    const type = buf.toString('ascii', offset + 4, offset + 8);
    const data = buf.subarray(offset + 8, offset + 8 + length);
    if (
      offset + 12 + length > buf.length ||
      crc32(buf.subarray(offset + 4, offset + 8 + length)) !==
        buf.readUInt32BE(offset + 8 + length)
    ) {
      throw new Error('Corrupt PNG chunk');
    }
    if (type === 'IHDR') {
      if (length !== 13 || offset !== 8 || data[10] || data[11] || data[12])
        throw new Error('Use a non-interlaced PNG');
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      if (!width || !height || width > 4096 || height > 4096)
        throw new Error('Expected a 1–4096 px image on each side');
      bitDepth = data[8];
      colorType = data[9];
      if (bitDepth !== 8 || (colorType !== 6 && colorType !== 2)) {
        throw new Error(
          `Unsupported PNG format: bitDepth=${bitDepth}, colorType=${colorType} (expected 8-bit RGB/RGBA)`
        );
      }
    } else if (type === 'IDAT') {
      idatParts.push(data);
    } else if (type === 'IEND') {
      complete = true;
      break;
    }
    offset += 12 + length;
  }

  const bpp = colorType === 6 ? 4 : 3;
  const stride = width * bpp;
  if (!complete || !width || !idatParts.length)
    throw new Error('Incomplete PNG');
  const size = (stride + 1) * height;
  const raw = inflateSync(Buffer.concat(idatParts), { maxOutputLength: size });
  if (raw.length !== size) throw new Error('Incomplete pixel data');
  const rgba = new Uint8Array(width * height * 4);
  let prev = null;
  let row = new Uint8Array(stride);

  for (let y = 0; y < height; y++) {
    const rowStart = y * (stride + 1);
    const filter = raw[rowStart];
    const src = raw.subarray(rowStart + 1, rowStart + 1 + stride);
    const next = new Uint8Array(stride);

    for (let i = 0; i < stride; i++) {
      const x = src[i];
      const a = i >= bpp ? next[i - bpp] : 0;
      const b = prev ? prev[i] : 0;
      const c = i >= bpp && prev ? prev[i - bpp] : 0;
      if (filter === 0) next[i] = x;
      else if (filter === 1) next[i] = (x + a) & 0xff;
      else if (filter === 2) next[i] = (x + b) & 0xff;
      else if (filter === 3) next[i] = (x + ((a + b) >> 1)) & 0xff;
      else if (filter === 4) next[i] = (x + paethPredictor(a, b, c)) & 0xff;
      else throw new Error(`Unsupported PNG filter ${filter}`);
    }

    row = next;
    prev = row;

    for (let x = 0; x < width; x++) {
      const dstIdx = (y * width + x) * 4;
      const srcIdx = x * bpp;
      rgba[dstIdx] = row[srcIdx];
      rgba[dstIdx + 1] = row[srcIdx + 1];
      rgba[dstIdx + 2] = row[srcIdx + 2];
      rgba[dstIdx + 3] = bpp === 4 ? row[srcIdx + 3] : 255;
    }
  }

  return { width, height, rgba };
}

export function encodePng({ width, height, rgba }) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 6; // RGBA
  ihdr[10] = 0;
  ihdr[11] = 0;
  ihdr[12] = 0;

  const stride = width * 4;
  const raw = Buffer.alloc((stride + 1) * height);
  for (let y = 0; y < height; y++) {
    const outRow = y * (stride + 1);
    raw[outRow] = 0;
    raw.set(rgba.subarray(y * stride, (y + 1) * stride), outRow + 1);
  }
  const idat = deflateSync(raw, { level: 9 });
  return Buffer.concat([
    PNG_SIGNATURE,
    pngChunk('IHDR', ihdr),
    pngChunk('IDAT', idat),
    pngChunk('IEND', Buffer.alloc(0)),
  ]);
}
