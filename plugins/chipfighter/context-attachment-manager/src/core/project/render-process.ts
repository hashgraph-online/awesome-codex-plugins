// Local decoders get a read-only descriptor for one immutable snapshot. Never
// include child diagnostics, paths, host credentials or inherited debug flags.
import { spawn } from "node:child_process";
import { closeSync, constants, existsSync, fstatSync, openSync, type BigIntStats } from "node:fs";
import { delimiter, dirname, isAbsolute, join } from "node:path";

export const MiB = 1024 * 1024;
export const maxBytes = 6 * MiB * 3 / 4; // 6 MiB after Base64, including padding
const errors = {
  request: "Invalid preview parameters for this media type.",
  range: "Requested page, line or time range is unavailable.",
  limit: "Preview exceeds the output or processing limit. Request less content.",
  decode: "Cannot safely decode this media or the requested range.",
  ffmpeg: "Local FFmpeg and FFprobe with fd input and encoder statistics are required.",
  poppler: "Local pdftoppm is required for PDF previews.",
  track: "Select one available audio stream by index or request video without sound.",
  silent: "No audio samples in this interval. Request video without sound.",
  channels: "No supported mono or stereo track. Request video without sound.",
  audioLimit: "Audio exceeds the 6 MiB encoded preview limit. Request a shorter interval or omit the end for automatic pagination.",
  span: "Request at most 15 seconds or omit the end for automatic pagination.",
};
type Reason = keyof typeof errors;

export class RenderError extends Error {
  constructor(reason: Reason, tracks: number[] = []) {
    super(errors[reason] + (reason === "track" && tracks.length ? " Available indices: " + tracks.join(", ") + "." : ""));
  }
}

export function check(ok: unknown, reason: Reason = "decode"): asserts ok {
  if (!ok) throw new RenderError(reason);
}

type Tool = "ffmpeg" | "ffprobe" | "pdftoppm" | "node";

function executable(tool: Tool) {
  if (tool === "node") return process.execPath;
  const windows = process.platform === "win32";
  const file = windows ? tool + ".exe" : tool;
  const directory = (process.env.PATH ?? process.env.Path ?? "").split(delimiter).find(dir =>
    isAbsolute(dir) && (!windows || /^[a-z]:[\\/]/i.test(dir)) && existsSync(join(dir, file)));
  check(directory, tool === "pdftoppm" ? "poppler" : "ffmpeg");
  return join(directory, file);
}

export const readFlags = constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK;

export function snapshot(info: BigIntStats) {
  check(info.isFile());
  return [info.dev, info.ino, info.birthtimeNs, info.size, info.ctimeNs, info.mtimeNs].join(":");
}

export function decoder(path: string, deadline: number, stamp: string) {
  return async (tool: Tool, args: string[], bytes: number) => {
    const command = executable(tool);
    check(bytes > 0 && performance.now() < deadline, "limit");
    // Reopen for every pass. Duplicating one descriptor would share its
    // current offset between probing, video and audio on some platforms.
    const fd = openSync(path, readFlags);
    const child = (() => {
      try {
        check(snapshot(fstatSync(fd, { bigint: true })) === stamp);
        return spawn(command, args, { cwd: dirname(command), windowsHide: true,
          stdio: [fd, "pipe", "pipe"], env: { SystemRoot: process.env.SystemRoot } });
      } finally { closeSync(fd); }
    })();
    return new Promise<{ data: Buffer; stats: string }>((resolve, reject) => {
      let limited = false;
      const stop = () => { limited = true; child.kill("SIGKILL"); };
      const timer = setTimeout(stop, Math.max(1, deadline - performance.now()));
      const capture = (stream: NodeJS.ReadableStream, limit: number) => {
        const chunks: Buffer[] = [];
        stream.on("data", (chunk: Buffer) => {
          if (limited) return;
          limit -= chunk.length;
          if (limit < 0) stop();
          else chunks.push(chunk);
        });
        stream.on("error", stop);
        return chunks;
      };
      const output = capture(child.stdout!, bytes), stderr = capture(child.stderr!, 256 * 1024);
      child.on("error", () => { clearTimeout(timer); reject(new RenderError("decode")); });
      child.on("close", code => {
        clearTimeout(timer);
        if (limited || code !== 0) reject(new RenderError(limited ? "limit" : "decode"));
        else resolve({ data: Buffer.concat(output), stats: Buffer.concat(stderr).toString("utf8").trim() });
      });
    });
  };
}

export type Decoder = ReturnType<typeof decoder>;
