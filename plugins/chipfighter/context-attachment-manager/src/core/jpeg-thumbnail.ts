// Reduced inverse DCT for the panel grid only. Accept one 8-bit baseline
// scan in grayscale or YCbCr. Let the browser handle other JPEGs, including
// those with orientation metadata. Carry a single RGB profile into the PNG.
export const JPEG_GRID_SIDE = 320;
export const JPEG_INPUT_BYTES = 8 * 1024 ** 2;

function check(ok: unknown): asserts ok {
  if (!ok) throw new Error("unsupported JPEG thumbnail");
}

const zigzag = [
   0, 1, 8,16, 9, 2, 3,10, 17,24,32,25,18,11, 4, 5,
  12,19,26,33,40,48,41,34, 27,20,13, 6, 7,14,21,28,
  35,42,49,56,57,50,43,36, 29,22,15,23,30,37,44,51,
  58,59,52,45,38,31,39,46, 53,60,61,54,47,55,62,63,
];

type Component = { id: number; h: number; v: number; q: number; predictor: number; dc: number; ac: number };

// APP2 uses a 1-based segment number and count. Check the profile envelope
// and tag ranges, leaving color management to the browser as for the source.
function rgbProfile(segment: Buffer) {
  check(segment.toString("latin1", 0, 14) === "ICC_PROFILE\x00\x01\x01");
  const profile = segment.subarray(14);
  check(profile.length >= 132 && profile.readUInt32BE(0) === profile.length &&
    profile.toString("latin1", 16, 20) === "RGB " && profile.toString("latin1", 36, 40) === "acsp");
  const count = profile.readUInt32BE(128), start = 132 + count * 12;
  check(count && start <= profile.length);
  for (let p = 132; p < start; p += 12) {
    const offset = profile.readUInt32BE(p + 4), size = profile.readUInt32BE(p + 8);
    check(offset >= start && !(offset % 4) && size >= 8 && offset + size <= profile.length);
  }
  return profile;
}

export function reducedJpeg(bytes: Buffer, side: number) {
  check(Number.isInteger(side) && side > 0 && side <= JPEG_GRID_SIDE && bytes.length <= JPEG_INPUT_BYTES && bytes.readUInt16BE(0) === 0xffd8);
  const tables: Uint16Array[] = [], quant: Buffer[] = [], components: Component[] = [];
  let pos = 2, width = 0, height = 0, restart = 0;
  let profile: Buffer | undefined;
  for (let segments = 0; ; segments++) {
    check(segments < 64 && bytes[pos++] === 255);
    const marker = bytes[pos++], end = pos + bytes.readUInt16BE(pos);
    pos += 2;
    check(end >= pos && end <= bytes.length);
    if (marker === 0xdb) {
      while (pos < end) {
        const id = bytes[pos++];
        check(id < 4 && !quant[id] && pos + 64 <= end);
        quant[id] = bytes.subarray(pos, pos + 64);
        pos += 64;
        check(!quant[id].includes(0));
      }
    } else if (marker === 0xc4) {
      while (pos < end) {
        const id = bytes[pos++];
        check([0, 1, 16, 17].includes(id) && !tables[id] && pos + 16 <= end);
        // A 16-bit lookahead gives the Huffman code length and its symbol
        // in one lookup. At most four tables (512 KiB) per image.
        const table = tables[id] = new Uint16Array(65536);
        const counts = pos;
        pos += 16;
        let code = 0;
        for (let length = 1; length <= 16; length++) {
          const size = 1 << (16 - length);
          for (let i = 0; i < bytes[counts + length - 1]; i++) {
            check(pos < end && code + size < 65536);
            table.fill((length << 8) | bytes[pos++], code, code + size);
            code += size;
          }
        }
        check(code && pos - counts - 16 <= 256);
      }
    } else if (marker === 0xe2) {
      check(!profile);
      profile = rgbProfile(bytes.subarray(pos, end));
    } else if (marker === 0xc0) {
      check(!components.length && bytes[pos++] === 8);
      height = bytes.readUInt16BE(pos);
      width = bytes.readUInt16BE(pos + 2);
      pos += 4;
      const n = bytes[pos++];
      check(width && height && width * height <= 16_000_000 && (n === 1 || n === 3) && pos + n * 3 === end);
      for (let i = 0; i < n; i++) {
        const id = bytes[pos++], sampling = bytes[pos++], q = bytes[pos++];
        const h = sampling >> 4, v = sampling & 15;
        check((n === 1 ? sampling === 17 : id === i + 1) && h && v && h <= 2 && v <= 2);
        check(components.every(c => c.h % h === 0 && c.v % v === 0));
        components.push({ id, h, v, q, predictor: 0, dc: 0, ac: 0 });
      }
    } else if (marker === 0xdd) {
      check(pos + 2 === end);
      restart = bytes.readUInt16BE(pos);
    } else if (marker === 0xda) {
      check(components.length && bytes[pos++] === components.length);
      for (const c of components) {
        check(bytes[pos++] === c.id);
        const choice = bytes[pos++];
        c.dc = choice >> 4;
        c.ac = 16 + (choice & 15);
        check(tables[c.dc] && tables[c.ac] && quant[c.q]);
      }
      check(pos + 3 === end && bytes.readUIntBE(pos, 3) === 0x003f00);
      pos = end;
      break;
    } else check(marker === 0xe0 || marker === 0xfe);
    pos = end;
  }

  check(!profile || components.length === 3);
  let bits = 0, left = 0;
  function fill(n: number) {
    while (left < n) {
      const byte = bytes[pos];
      if (byte === undefined || (byte === 255 && bytes[pos + 1] !== 0)) break;
      pos += byte === 255 ? 2 : 1;
      bits = (bits << 8) | byte;
      left += 8;
    }
  }
  function symbol(table: Uint16Array) {
    fill(16);
    const entry = table[(left >= 16 ? bits >>> (left - 16) : bits << (16 - left)) & 65535];
    left -= entry >> 8;
    check(entry && left >= 0);
    return entry & 255;
  }
  function signed(n: number) {
    if (!n) return 0;
    if (left < n) fill(n);
    left -= n;
    check(left >= 0);
    const v = (bits >>> left) & ((1 << n) - 1);
    return v < (1 << n) / 2 ? v + 1 - (1 << n) : v;
  }

  // Keep only the low frequencies needed for N samples per block axis.
  const n = Math.min(8, Math.ceil(side * 8 / Math.max(width, height)));
  const basis = Array.from({ length: n }, (_, x) => Array.from({ length: n }, (_, u) =>
    u ? Math.SQRT2 * Math.cos(Math.PI * (x + 0.5) * u / n) : 1));
  const coeff = new Int32Array(64), tmp = new Float64Array(64);
  function block(c: Component, target: Uint8ClampedArray, start: number, stride: number) {
    const q = quant[c.q], dc = symbol(tables[c.dc]);
    check(dc <= 11);
    c.predictor += signed(dc);
    check(Math.abs(c.predictor) <= 1024);
    coeff.fill(0);
    coeff[0] = c.predictor * q[0];
    for (let k = 1; k < 64; k++) {
      const ac = symbol(tables[c.ac]);
      if (!ac) break;
      k += ac >> 4;
      const size = ac & 15;
      check(k < 64 && size <= 10 && (size || ac === 240));
      coeff[zigzag[k]] = signed(size) * q[k];
    }
    for (let v = 0; v < n; v++) for (let x = 0; x < n; x++) {
      let sum = 0;
      for (let u = 0; u < n; u++) sum += basis[x][u] * coeff[v * 8 + u];
      tmp[v * n + x] = sum;
    }
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      let sum = 0;
      for (let v = 0; v < n; v++) sum += basis[y][v] * tmp[v * n + x];
      target[start + y * stride + x] = 128 + sum / 8;
    }
  }

  const { h, v } = components[0];
  const columns = Math.ceil(width / (8 * h)), rows = Math.ceil(height / (8 * v));
  const planes = components.map(c => new Uint8ClampedArray(columns * rows * c.h * c.v * n * n));
  const deadline = performance.now() + 250;
  for (let i = 0; i < columns * rows; i++) {
    if (i % 256 === 0) check(performance.now() < deadline);
    if (i && restart && i % restart === 0) {
      check(left < 8 && bytes[pos++] === 255 && bytes[pos++] === 208 + ((i / restart - 1) % 8));
      left = 0;
      for (const c of components) c.predictor = 0;
    }
    for (let j = 0; j < components.length; j++) {
      const c = components[j], stride = columns * c.h * n;
      const start = (Math.floor(i / columns) * stride * c.v + (i % columns) * c.h) * n;
      for (let y = 0; y < c.v; y++) for (let x = 0; x < c.h; x++) block(c, planes[j], start + (y * stride + x) * n, stride);
    }
  }
  check(left < 8 && bytes.readUInt16BE(pos) === 0xffd9);
  const outWidth = Math.ceil(width * n / 8), outHeight = Math.ceil(height * n / 8);
  const rgba = new Uint8ClampedArray(outWidth * outHeight * 4);
  function chroma(j: number, x: number, y: number) {
    const c = components[j];
    return c ? planes[j][Math.floor(y * c.v / v) * columns * c.h * n + Math.floor(x * c.h / h)] - 128 : 0;
  }
  for (let y = 0; y < outHeight; y++) for (let x = 0; x < outWidth; x++) {
    const dst = 4 * (y * outWidth + x);
    const luma = planes[0][y * columns * h * n + x], cb = chroma(1, x, y), cr = chroma(2, x, y);
    rgba[dst] = luma + 1.402 * cr;
    rgba[dst + 1] = luma - 0.344136 * cb - 0.714136 * cr;
    rgba[dst + 2] = luma + 1.772 * cb;
    rgba[dst + 3] = 255;
  }
  return { width: outWidth, height: outHeight, pixels: Buffer.from(rgba.buffer), profile };
}
