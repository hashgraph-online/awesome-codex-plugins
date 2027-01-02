// Purpose: scaled-down PNGs for the panel, made from inline PNGs and baseline JPEGs.
// Input: base64 image data and a maximum side length. Output: a PNG data URL, cached per content and size.

import { createHash } from "node:crypto";
import zlib from "node:zlib";
import { JPEG_GRID_SIDE, JPEG_INPUT_BYTES, reducedJpeg } from "./jpeg-thumbnail.ts";
import { LruCache } from "./memory.ts";
import { decodePng } from "./png.ts";

const cache = new LruCache<string | null>(4096, (url) => (url?.length ?? 0) * 2);

// Box filter: every target pixel is the average of the source block it covers.
export function shrink(width: number, height: number, rgba: Buffer, maxSide: number): { width: number; height: number; pixels: Buffer } {
  const scale = Math.min(1, maxSide / Math.max(width, height));
  const tw = Math.max(1, Math.round(width * scale));
  const th = Math.max(1, Math.round(height * scale));
  const out = Buffer.alloc(tw * th * 4);
  for (let ty = 0; ty < th; ty++) {
    const y0 = Math.floor((ty * height) / th);
    const y1 = Math.max(y0 + 1, Math.floor(((ty + 1) * height) / th));
    for (let tx = 0; tx < tw; tx++) {
      const x0 = Math.floor((tx * width) / tw);
      const x1 = Math.max(x0 + 1, Math.floor(((tx + 1) * width) / tw));
      const sum = [0, 0, 0, 0];
      for (let y = y0; y < y1; y++) {
        for (let x = x0; x < x1; x++) {
          const source = (y * width + x) * 4;
          for (let c = 0; c < 4; c++) sum[c] += rgba[source + c];
        }
      }
      const count = (y1 - y0) * (x1 - x0);
      for (let c = 0; c < 4; c++) out[(ty * tw + tx) * 4 + c] = Math.round(sum[c] / count);
    }
  }
  return { width: tw, height: th, pixels: out };
}

export function encodePngRgba(width: number, height: number, rgba: Buffer, profile?: Buffer): Buffer {
  const stride = width * 4;
  const raw = Buffer.alloc((stride + 1) * height);
  for (let y = 0; y < height; y++) rgba.copy(raw, y * (stride + 1) + 1, y * stride, (y + 1) * stride);
  const chunk = (type: string, data: Buffer) => {
    const length = Buffer.alloc(4);
    length.writeUInt32BE(data.length);
    const crc = Buffer.alloc(4);
    crc.writeUInt32BE(zlib.crc32(Buffer.concat([Buffer.from(type, "ascii"), data])));
    return Buffer.concat([length, Buffer.from(type, "ascii"), data, crc]);
  };
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  header[8] = 8;
  header[9] = 6;
  const color = profile ? chunk("iCCP", Buffer.concat([Buffer.from("ICC\x00\x00"), zlib.deflateSync(profile)])) : Buffer.alloc(0);
  return Buffer.concat([Buffer.from("89504e470d0a1a0a", "hex"), chunk("IHDR", header), color, chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}

function thumbnail(base64: string, maxSide: number, format: "png" | "jpeg"): string | null {
  const key = `${format}:${createHash("sha256").update(base64).digest("hex")}:${maxSide}`;
  const hit = cache.get(key);
  if (hit !== undefined) return hit;
  let result: string | null = null;
  try {
    const bytes = Buffer.from(base64, "base64");
    const decoded = format === "png" ? decodePng(bytes) : reducedJpeg(bytes, maxSide);
    const small = shrink(decoded.width, decoded.height, decoded.pixels, maxSide);
    const encoded = encodePngRgba(small.width, small.height, small.pixels, "profile" in decoded ? decoded.profile : undefined);
    if (format === "png" || encoded.length < bytes.length) result = `data:image/png;base64,${encoded.toString("base64")}`;
  } catch {
    result = null;
  }
  cache.set(key, result);
  return result;
}

export function pngThumbnail(base64: string, maxSide = 96): string | null {
  return thumbnail(base64, maxSide, "png");
}

export function jpegThumbnail(base64: string, maxSide = 96): string | null {
  if (!Number.isInteger(maxSide) || maxSide < 1 || maxSide > JPEG_GRID_SIDE || base64.length > 4 * Math.ceil(JPEG_INPUT_BYTES / 3)) return null;
  return thumbnail(base64, maxSide, "jpeg");
}
