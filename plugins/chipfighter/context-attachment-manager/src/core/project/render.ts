import { fstatSync, lstatSync } from "node:fs";
import { open, type FileHandle } from "node:fs/promises";
import { isAbsolute } from "node:path";
import { inspectBlob } from "./blobs-format.ts";
import { allowedView, validateSharing } from "./policy.ts";
import { renderMedia } from "./render-media.ts";
import { pdfScript } from "./render-pdf.ts";
import { check, decoder, maxBytes, MiB, readFlags, RenderError, snapshot, type Decoder } from "./render-process.ts";
import type { Rendered, Slice, View } from "./types.ts";

export { RenderError };

function png(data: Buffer) {
  check(data.toString("hex", 0, 8) === "89504e470d0a1a0a" && data.toString("hex", data.length - 12) === "0000000049454e44ae426082");
  return { type: "image", mimeType: "image/png", data: data.toString("base64") } as const;
}

async function image(run: Decoder, file: FileHandle, size: number, mime: string): Promise<Rendered> {
  check(size <= 64 * MiB, "limit");
  inspectBlob(file.fd, size, mime);
  if (size <= maxBytes) {
    const raw = Buffer.alloc(size);
    check((await file.read(raw, 0, size, 0)).bytesRead === size);
    return { summary: `Original ${mime} image.`, parts: [{ type: "image", mimeType: mime, data: raw.toString("base64") }] };
  }
  const [format, codec] = mime === "image/png" ? ["png_pipe", "png"] : mime === "image/jpeg" ? ["jpeg_pipe", "mjpeg"] :
    mime === "image/webp" ? ["webp_pipe", "webp"] : ["gif", "gif"];
  const { data, stats } = await run("ffmpeg", ["-nostdin", "-xerror", "-v", "error", "-filter_threads", "1",
    "-max_alloc", String(128 * MiB), "-threads", "1", "-max_pixels", "40000000", "-max_streams", "1",
    "-err_detect", "explode", "-protocol_whitelist", "fd", "-codec_whitelist", codec, "-f", format, "-i", "fd:",
    "-map", "0:v:0", "-map_metadata", "-1", "-frames:v", "1", "-threads", "1", "-vf",
    "scale='min(1024,iw)':'min(1024,ih)':force_original_aspect_ratio=decrease,format=rgba",
    "-c:v", "png", "-f", "image2pipe", "pipe:1"], maxBytes);
  check(!stats);
  const parts = [png(data)];
  const dimensions = data.readUInt32BE(16) + "×" + data.readUInt32BE(20);
  return { summary: `PNG preview of ${mime}, first frame only (${dimensions}). Original omitted.`, parts };
}

async function pdf(run: Decoder, size: number, { page = 1, format }: View): Promise<Rendered> {
  check(Number.isSafeInteger(page) && page > 0 && page <= 2_147_483_647, "request");
  check(size <= 64 * MiB, "limit");
  const number = String(page);
  if (format === "pdf") {
    const { data } = await run("node", ["--max-old-space-size=160", pdfScript, number], maxBytes);
    check(data.toString("latin1", 0, 5) === "%PDF-");
    return { summary: `PDF page ${page} only (derived PDF).`,
      parts: [{ type: "document", mimeType: "application/pdf", data: data.toString("base64") }] };
  }
  const { data } = await run("pdftoppm", ["-f", number, "-l", number, "-singlefile", "-scale-to", "1536", "-png", "-"], maxBytes);
  return { summary: `PDF page ${page} only (PNG preview).`, parts: [png(data)] };
}

// Count LF/CRLF in bytes. A selected line can cross a chunk boundary anywhere,
// including in the middle of a UTF-8 character. Never retain the skipped prefix.
async function lines(file: FileHandle, size: number, request: View, deadline: number, through = Infinity): Promise<Rendered> {
  const { firstLine = 1, lastLine = Math.min(firstLine + 199, through) } = request;
  check(Number.isSafeInteger(firstLine) && firstLine > 0 && Number.isSafeInteger(lastLine) &&
    lastLine >= firstLine && lastLine <= through && lastLine - firstLine < 200, "request");
  let line = 1, consumed = 0, bytes = 0, last = 0;
  const output: Buffer[] = [];
  const buffer = Buffer.allocUnsafe(64 * 1024);
  while (consumed < size) {
    check(performance.now() < deadline, "limit");
    const { bytesRead } = await file.read(buffer, 0, Math.min(size - consumed, buffer.length), consumed);
    check(bytesRead);
    const chunk = buffer.subarray(0, bytesRead);
    let start = 0;
    while (line < firstLine && start < chunk.length) {
      const newline = chunk.indexOf(10, start);
      if (newline < 0) { start = chunk.length; break; }
      start = newline + 1;
      line++;
    }
    let end = start;
    while (end < chunk.length && line <= lastLine) {
      last = line;
      const newline = chunk.indexOf(10, end);
      if (newline < 0) { end = chunk.length; break; }
      end = newline + 1;
      line++;
    }
    consumed += end;
    if (end > start) {
      bytes += end - start;
      check(bytes <= 128 * 1024, "limit");
      output.push(Buffer.from(chunk.subarray(start, end)));
    }
    if (line > lastLine) break;
  }
  check(last > 0, "range");
  const text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(Buffer.concat(output));
  const result: Rendered = { summary: `Log lines ${firstLine}–${last} (inclusive).`, parts: [{ type: "text", text }] };
  if (request.lastLine === undefined && consumed < size && last < through) result.next = { firstLine: last + 1 };
  return result;
}

/** Internal only. The caller resolves the immutable snapshot, authorizes the
 * exact view before rendering and rechecks access before returning its bytes. */
export async function render(path: string, mime: string, request: View, verified?: FileHandle, limit?: Slice): Promise<Rendered> {
  try {
    check(isAbsolute(path) && !/^[\\/]{2}/.test(path) && (process.platform !== "win32" || /^[a-z]:[\\/]/i.test(path)) &&
      request && typeof request === "object" && !Array.isArray(request), "request");
    if (limit !== undefined) {
      const kind = mime === "application/pdf" ? "pdf" : mime === "text/plain" ? "log" :
        mime === "video/mp4" ? "video" : mime.startsWith("audio/") ? "audio" : "image";
      validateSharing({ hosts: [], limit }, kind);
      limit = { ...limit };
      request = allowedView(kind, request, limit);
    }
    const allowed = (...keys: (keyof View)[]) => {
      check(Object.keys(request).every(key => key === "format" || keys.includes(key as keyof View)), "request");
    };
    check(request.format === undefined || request.format === "preview" ||
      (mime === "application/pdf" && request.format === "pdf"), "request");
    const deadline = performance.now() + 15_000;
    const file = verified ?? await open(path, readFlags);
    try {
      const { fd } = file, info = fstatSync(fd, { bigint: true }), size = Number(info.size);
      const stamp = snapshot(info), run = decoder(path, deadline, stamp);
      check(snapshot(lstatSync(path, { bigint: true })) === stamp);
      check(size > 0 && size <= 2 * 1024 * MiB, "limit");
      let result: Rendered;
      switch (mime) {
        case "image/png": case "image/jpeg": case "image/webp": case "image/gif": {
          allowed();
          result = await image(run, file, size, mime);
          break;
        }
        case "application/pdf":
          allowed("page");
          result = await pdf(run, size, request);
          break;
        case "text/plain":
          allowed("firstLine", "lastLine");
          result = await lines(file, size, request, deadline, limit && "lastLine" in limit ? limit.lastLine : undefined);
          break;
        case "audio/wav": case "audio/mpeg": case "video/mp4":
          if (mime === "video/mp4") allowed("start", "end", "frames", "track", "sound");
          else allowed("start", "end");
          result = await renderMedia(fd, size, mime, request, run, limit && "end" in limit ? limit.end : undefined);
          break;
        default: throw new RenderError("request");
      }
      check(snapshot(fstatSync(fd, { bigint: true })) === stamp && snapshot(lstatSync(path, { bigint: true })) === stamp);
      return result;
    } finally { if (!verified) await file.close(); }
  } catch (error) {
    if (error instanceof RenderError) throw error;
    throw new RenderError("decode");
  }
}
