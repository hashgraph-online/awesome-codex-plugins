// Synchronous local worker boundary. Only a previously authorized snapshot goes
// to stdin. Neither the tool arguments nor the movie supply paths or commands.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { delimiter, isAbsolute, join } from "node:path";
import { MediaRequestError } from "./feedback.ts";
import { mp4Pipe } from "./video-mp4.ts";

type Track = { index: number; rate: number; channels: number; start: number; samples: number };
export type VideoInfo = {
  duration: number; width: number; height: number; frames: number; timeBase: string;
  rotation: number; videoStart: number; videoEnd: number; tracks: Track[];
};
export type VideoSpec = {
  start?: number; end?: number; track?: number; mode?: "av" | "video" | "audio";
  offset?: number; limit?: number;
};
type Stamp = { pts: number; time: number };
export type VideoPage = {
  info: VideoInfo; start: number; end: number;
  frames: (Stamp & { data: Buffer })[];
  // [first,last) counts sample frames relative to the selected track's start.
  audio?: { track: number; rate: number; first: number; last: number; data: Buffer };
  next?: number;
};

const MiB = 1024 * 1024;
const pixels = 4096 * 2160;
export const videoPageLimits = Object.freeze({ frames: 64, pixels: 64_000_000, defaultFrames: 8 });
const windows = process.platform === "win32";

function check(ok: unknown, reason = "Unsupported MP4 timeline or incomplete decoding"): asserts ok {
  if (!ok) throw Error(reason);
}

function run(name: "ffprobe" | "ffmpeg", input: Buffer, args: string[], maxBuffer: number) {
  // Skip implicit current-directory lookup on Windows. Do not inherit FFREPORT,
  // credentials, or other environment variables from the host.
  const file = windows ? name + ".exe" : name;
  // A Windows worker receives a case-sensitive copy, often spelling it Path.
  const dir = (process.env.PATH ?? process.env.Path ?? "").split(delimiter).find(path =>
    isAbsolute(path) && (!windows || /^[a-z]:[\\/]/i.test(path)) && existsSync(join(path, file)));
  check(dir, "Local FFmpeg and FFprobe required for MP4");
  const { SystemRoot } = process.env;
  const opts = ["-v", "error", "-max_alloc", String(64 * MiB), "-threads", "1", "-max_pixels", String(pixels),
    "-protocol_whitelist", "pipe", "-codec_whitelist", "h264,mpeg4,aac,alac", "-max_streams", "5",
    "-err_detect", "explode", "-enable_drefs", "0", "-use_absolute_path", "0", "-f", "mov", "-i", "pipe:0"];
  const decode = name === "ffmpeg" ? ["-nostdin", "-xerror", "-copyts", "-filter_threads", "1"] : [];
  const result = spawnSync(join(dir, file), [...decode, ...opts, ...args], {
    cwd: dir, input, env: { SystemRoot }, maxBuffer, timeout: 30_000, killSignal: "SIGKILL", windowsHide: true,
  });
  // trim/atrim can finish before Node writes the remaining source to stdin.
  // Require a clean exit and independently check every output frame/sample.
  const code = (result.error as NodeJS.ErrnoException | undefined)?.code;
  if (name === "ffmpeg" && code === "ENOBUFS") throw new MediaRequestError("videoPage");
  const closedInput = name === "ffmpeg" && (code === "EOF" || code === "EPIPE");
  check((!result.error || closedInput) && result.status === 0 && !result.stderr.length,
    "Local MP4 decoding failed or exceeded the time or output limit");
  return result.stdout;
}

type Stream = {
  index: number; codec_type: string; codec_name: string; time_base: string; start_pts: number;
  duration_ts: number; nb_frames?: string; width: number; height: number; sample_rate: string;
  channels: number; bits_per_raw_sample?: string; side_data_list?: { rotation?: number }[];
};
type Frame = { stream_index: number; pts: number; nb_samples: number; width: number; height: number };

function audioTrack(stream: Stream, frames: Frame[]): Track {
  const { index, channels, start_pts, duration_ts: samples } = stream, rate = Number(stream.sample_rate);
  check(stream.codec_type === "audio" && (stream.codec_name === "aac" ||
    (stream.codec_name === "alac" && stream.bits_per_raw_sample === "16")) &&
    (channels === 1 || channels === 2) && Number.isInteger(rate) && rate >= 8000 && rate <= 96000 &&
    stream.time_base === "1/" + rate && frames.length, "Unsupported MP4 audio track");
  // FFprobe and FFmpeg both apply the MP4 edit list, including AAC priming.
  // Do not concatenate disjoint intervals or count padding in the last block.
  let count = 0;
  for (const frame of frames) {
    check(frame.pts === start_pts + count && Number.isInteger(frame.nb_samples) && frame.nb_samples > 0,
      "MP4 audio timeline contains a gap or overlap");
    count += frame.nb_samples;
  }
  check(samples <= count && count - samples < frames.at(-1)!.nb_samples);
  return { index, rate, channels, start: start_pts / rate, samples };
}

function scan(source: Buffer) {
  const input = mp4Pipe(source);
  const raw = run("ffprobe", input, ["-show_entries",
    "stream=index,codec_type,codec_name,time_base,start_pts,duration_ts,nb_frames,width,height,sample_rate,channels,bits_per_raw_sample" +
    ":stream_side_data=rotation:frame=stream_index,pts,width,height,nb_samples", "-of", "json=compact=1"], 24 * MiB);
  const { streams, frames }: { streams: Stream[]; frames: Frame[] } = JSON.parse(raw.toString("utf8"));
  check(streams?.length && streams.length <= 5 && frames?.length && streams.every((s, i) =>
    s.index === i && Number.isSafeInteger(s.start_pts) && s.start_pts >= 0 &&
    Number.isSafeInteger(s.duration_ts) && s.duration_ts > 0));
  const video = streams.find(s => s.codec_type === "video");
  check(video && ["h264", "mpeg4"].includes(video.codec_name) && /^1\/[1-9]\d*$/.test(video.time_base));
  const { index, width, height, time_base: timeBase } = video;
  const scale = Number(timeBase.slice(2)), rotation = video.side_data_list?.find(d => d.rotation !== undefined)?.rotation ?? 0;
  check(width > 0 && height > 0 && width * height <= pixels && rotation % 90 === 0 && Number.isSafeInteger(scale));
  const stamps: Stamp[] = [];
  for (const f of frames) {
    if (f.stream_index !== index) continue;
    check(f.width === width && f.height === height && Number.isSafeInteger(f.pts) &&
      (stamps.length ? f.pts > stamps.at(-1)!.pts : f.pts === video.start_pts));
    stamps.push({ pts: f.pts, time: f.pts / scale });
  }
  const videoEnd = (video.start_pts + video.duration_ts) / scale;
  check(stamps.length && stamps.length <= 72_000 && stamps.at(-1)!.time < videoEnd &&
    (video.nb_frames === undefined || Number(video.nb_frames) === stamps.length));
  const tracks = streams.filter(s => s !== video).map(s => audioTrack(s, frames.filter(f => f.stream_index === s.index)));
  const duration = Math.max(videoEnd, ...tracks.map(t => (Math.round(t.start * t.rate) + t.samples) / t.rate));
  check(duration <= 600, "MP4 exceeds 10 minutes");
  const info: VideoInfo = { duration, width, height, frames: stamps.length, timeBase, rotation,
    videoStart: stamps[0].time, videoEnd, tracks };
  return { info, input, stamps, index };
}

export function probeVideo(source: Buffer): VideoInfo {
  return scan(source).info;
}

// Boundaries come from PNG chunks, never a byte search through compressed data.
function pictures(movie: ReturnType<typeof scan>, first: number, last: number) {
  const { input, index, stamps, info } = movie;
  const raw = run("ffmpeg", input, ["-map", "0:" + index, "-vf", "trim=start_frame=" + first + ":end_frame=" + last,
    "-fps_mode", "passthrough", "-threads", "1", "-c:v", "png", "-f", "image2pipe", "pipe:1"], 64 * MiB);
  let pos = 0;
  const frames = stamps.slice(first, last).map(stamp => {
    const start = pos, rotated = info.rotation % 180 !== 0;
    check(pos + 33 <= raw.length && raw.toString("hex", pos, pos + 8) === "89504e470d0a1a0a" &&
      raw.readUInt32BE(pos + 16) === (rotated ? info.height : info.width) &&
      raw.readUInt32BE(pos + 20) === (rotated ? info.width : info.height));
    pos += 8;
    for (;;) {
      check(pos + 12 <= raw.length);
      const end = raw.toString("latin1", pos + 4, pos + 8) === "IEND";
      pos += raw.readUInt32BE(pos) + 12;
      if (end) break;
    }
    return { ...stamp, data: raw.subarray(start, pos) };
  });
  check(pos === raw.length);
  return frames;
}

export function previewVideo(source: Buffer, time: number) {
  const movie = scan(source);
  check(Number.isFinite(time) && time >= movie.info.videoStart && time < movie.info.videoEnd,
    "Preview time outside video track");
  const first = movie.stamps.findLastIndex(s => s.time <= time);
  return pictures(movie, first, first + 1)[0];
}

function sound(input: Buffer, t: Track, start: number, end: number) {
  const { index: track, channels, samples, rate } = t, stride = channels * 2;
  const origin = Math.round(t.start * rate);
  const first = Math.max(0, Math.round(start * rate) - origin), last = Math.min(samples, Math.round(end * rate) - origin);
  if (first >= last) throw new MediaRequestError("videoRange", "No audio samples in this interval");
  const size = (last - first) * stride;
  if (size + 44 > 64 * MiB) throw new MediaRequestError("videoPage", "Video audio exceeds 64 MiB");
  const pcm = run("ffmpeg", input, ["-map", "0:" + track, "-af", "atrim=start_sample=" + first + ":end_sample=" + last,
    "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"], size);
  check(pcm.length === size);
  const data = Buffer.alloc(44 + size);
  data.write("RIFF");
  data.writeUInt32LE(36 + size, 4);
  data.write("WAVEfmt ", 8);
  data.writeUInt32LE(16, 16);
  data.writeUInt16LE(1, 20);
  data.writeUInt16LE(channels, 22);
  data.writeUInt32LE(rate, 24);
  data.writeUInt32LE(rate * stride, 28);
  data.writeUInt16LE(stride, 32);
  data.writeUInt16LE(16, 34);
  data.write("data", 36);
  data.writeUInt32LE(size, 40);
  pcm.copy(data, 44);
  return { track, rate, first, last, data };
}

// Reserve explicit pages (up to the actual end of each interval) and one
// frame per remaining picture clip. Spend spare capacity one round at a time.
type PageDemand = { available: number; pixels: number; limit?: number };
export function videoPageSizes(pages: PageDemand[]) {
  let frames: number = videoPageLimits.frames, area: number = videoPageLimits.pixels;
  const counts = pages.map(({ available, pixels, limit }) => {
    const count = Math.min(available, limit ?? 1);
    frames -= count;
    area -= count * pixels;
    return count;
  });
  if (frames < 0 || area < 0) throw new MediaRequestError("videoPage");
  for (let round = 2; round <= videoPageLimits.defaultFrames; round++) {
    for (const [i, { available, pixels, limit }] of pages.entries()) {
      if (limit !== undefined || available < round || !frames || area < pixels) continue;
      counts[i]++;
      frames--;
      area -= pixels;
    }
  }
  return counts;
}

// Scan once for exact VFR bounds. Do not render a partial comparison before
// the caller has checked the combined page demands.
export function prepareVideoPage(source: Buffer, spec: VideoSpec = {}) {
  check(spec && typeof spec === "object" && !Array.isArray(spec) &&
    Object.keys(spec).every(k => ["mode", "start", "end", "offset", "limit", "track"].includes(k)), "Invalid video request");
  const { mode = "av", offset = 0, limit = videoPageLimits.defaultFrames, track } = spec;
  check(["av", "audio", "video"].includes(mode) && Number.isSafeInteger(offset) && offset >= 0 &&
    Number.isInteger(limit) && limit > 0 && limit <= videoPageLimits.frames && (mode !== "video" || track === undefined) &&
    (mode !== "audio" || (spec.offset === undefined && spec.limit === undefined)), "Invalid video mode, track or pagination");
  const movie = scan(source), { info, stamps } = movie;
  const { start = 0, end = info.duration } = spec;
  if (!(Number.isFinite(start) && Number.isFinite(end) && start >= 0 && end <= info.duration && start < end))
    throw new MediaRequestError("videoRange", "Invalid video interval");
  const selected = track === undefined && info.tracks.length === 1 ? info.tracks[0] : info.tracks.find(t => t.index === track);
  if (mode !== "video") {
    if (!info.tracks.length) throw new MediaRequestError("noAudio", "No audio track. Request video only.");
    if (!selected) throw new MediaRequestError("selectTrack", "Select one available audio track by stream index");
  }
  let first = 0, available = 0;
  if (mode !== "audio") {
    const base = stamps.findIndex(s => s.time >= start);
    first = base + offset;
    available = stamps.findLastIndex(s => s.time < end) + 1 - first;
    if (base < 0 || available <= 0)
      throw new MediaRequestError("videoRange", "No video frames at this interval or offset");
  }
  // Compute the exact page before allocating pixels or rendering samples.
  // Both the loop guard and the decoder use these same VFR boundaries.
  function bounds(count: number) {
    check(Number.isInteger(count) && (available ? count > 0 && count <= Math.min(available, limit) : count === 0));
    return {
      start: offset ? stamps[first].time : start,
      end: count < available ? stamps[first + count].time : end,
      next: count < available ? offset + count : undefined,
      track: mode === "video" ? undefined : selected!.index,
    };
  }
  function decode(count: number): VideoPage {
    const { start, end, next } = bounds(count);
    const page: VideoPage = { info, start, end, frames: [] };
    if (next !== undefined) page.next = next;
    if (count) page.frames = pictures(movie, first, first + count);
    if (mode !== "video") page.audio = sound(movie.input, selected!, page.start, page.end);
    return page;
  }
  return { available, pixels: info.width * info.height, limit: spec.limit, bounds, decode };
}

export function decodeVideo(source: Buffer, spec: VideoSpec = {}): VideoPage {
  const page = prepareVideoPage(source, spec);
  return page.decode(videoPageSizes([page])[0]);
}
