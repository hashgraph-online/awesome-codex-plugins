import { readSync } from "node:fs";
import { inspectBlob, wavInfo } from "./blobs-format.ts";
import { check, maxBytes, MiB, RenderError, type Decoder } from "./render-process.ts";
import type { MediaPart, Rendered, View } from "./types.ts";

type Stream = {
  index: number; codec_type: string; codec_name: string; time_base: string;
  start_pts: number; duration_ts: number; sample_rate: string; channels: number; disposition?: { attached_pic?: number };
};
type Audio = { index: number; origin: number; count: number; rate: number; channels: number; codec: string };
type Interval = { start: number; end: number };
type Frame = { time: number; data: Buffer };

// fd: is seekable, unlike pipe:. Do not enable the file protocol even for
// the primary input. The only enabled descriptor is stdin, not a URL or path.
function input(movie: boolean) {
  return ["-v", "error", "-max_alloc", String(64 * MiB), "-threads", "1", "-max_pixels", String(4096 * 2160),
    "-protocol_whitelist", "fd", "-max_streams", "16", "-probesize", String(8 * MiB), "-analyzeduration", "5000000",
    "-err_detect", "explode", "-codec_whitelist",
    (movie ? "h264,mpeg4,aac,alac,hevc,av1,libdav1d" : "mp3,mp3float") + ",mjpeg,png,webp,gif",
    ...(movie ? ["-enable_drefs", "0", "-use_absolute_path", "0", "-f", "mov"] : ["-f", "mp3"]), "-i", "fd:"];
}

function decode(movie: boolean, index: number, start: number, scale: number, stats: string) {
  // Decode a small preroll before trimming seekable video and ALAC streams.
  const seek = movie && start > 1 ? ["-seek_timestamp", "1", "-ss", String(Math.floor(start - 1))] : [];
  return ["-nostdin", "-xerror", "-copyts", "-filter_threads", "1", ...seek, ...input(movie),
    "-map", "0:" + index, "-map_metadata", "-1", "-threads", "1",
    "-enc_time_base", "1:" + scale, "-stats_enc_pre", "pipe:2", "-stats_enc_pre_fmt", stats];
}

function timeScale(s: Stream) {
  check(/^1\/[1-9]\d*$/.test(s.time_base));
  const scale = Number(s.time_base.slice(2));
  check(Number.isSafeInteger(scale) && scale <= 2_147_483_647 && Number.isSafeInteger(s.start_pts) &&
    s.start_pts >= 0 && Number.isSafeInteger(s.duration_ts) && s.duration_ts > 0 &&
    Number.isSafeInteger(s.start_pts + s.duration_ts));
  return scale;
}

async function probe(run: Decoder, movie: boolean) {
  const { data, stats } = await run("ffprobe", [...input(movie), "-show_entries",
    "stream=index,codec_type,codec_name,time_base,start_pts,duration_ts,sample_rate,channels:stream_disposition=attached_pic",
    "-of", "json"], 64 * 1024);
  check(!stats);
  const { streams }: { streams: Stream[] } = JSON.parse(data.toString("utf8"));
  check(streams.length > 0 && streams.length <= 16 && streams.every((s, i) => s.index === i));
  // Artwork (e.g. ID3 APIC) is never selected as a frame or returned to the caller.
  const pictures = streams.filter(s => s.codec_type === "video" && s.disposition?.attached_pic !== 1);
  const tracks = streams.filter(s => s.codec_type === "audio");
  const audio = tracks.flatMap(s => {
    const rate = Number(s.sample_rate);
    if (!(s.channels === 1 || s.channels === 2) || !Number.isInteger(rate) || rate < 8000 || rate > 96000 ||
      (movie ? !["aac", "alac"].includes(s.codec_name) || s.time_base !== "1/" + rate : s.codec_name !== "mp3") ||
      !Number.isSafeInteger(s.start_pts) || s.start_pts < 0 || !Number.isSafeInteger(s.duration_ts) || s.duration_ts <= 0) return [];
    const scale = timeScale(s);
    const origin = Math.round(s.start_pts / scale * rate), count = Math.round(s.duration_ts / scale * rate);
    check(Number.isSafeInteger(origin + count) && count > 0);
    return { index: s.index, origin, count, rate, channels: s.channels, codec: s.codec_name };
  });
  check(pictures.length === Number(movie));
  if (!movie) {
    check(tracks.length === 1 && audio.length === 1);
    return { audio, totalTracks: 1, duration: audio[0].count / audio[0].rate };
  }
  const video = pictures[0];
  check(["h264", "mpeg4", "hevc", "av1"].includes(video.codec_name));
  return { video, audio, totalTracks: tracks.length, duration: (video.start_pts + video.duration_ts) / timeScale(video) };
}

function interval({ start = 0, end }: View, duration: number, audio: Audio | undefined, pictures: number): Interval {
  // Keep millisecond pagination valid under the same precision as the grant.
  const ms = Math.round(start * 1000);
  const room = maxBytes - 44 - pictures * 128 * 1024;
  const span = audio && end === undefined ? Math.min(15000, Math.floor(room * 1000 / (2 * audio.rate * audio.channels))) : 15000;
  let limit = ms / 1000 === start ? (ms + span) / 1000 : start + span / 1000;
  // Internal page boundaries must be both whole milliseconds and whole
  // samples. Otherwise inward rounding would lose one sample at each join.
  if (audio && end === undefined && limit < duration && ms / 1000 === start) {
    let divisor = 1000, remainder = audio.rate;
    while (remainder) [divisor, remainder] = [remainder, divisor % remainder];
    const step = 1000 / divisor;
    limit = Math.floor((ms + span) / step) * step / 1000;
  }
  const stop = end === undefined ? Math.min(limit, duration) : end;
  check(Number.isFinite(start) && Number.isFinite(stop) && start >= 0 && start < stop && stop <= duration, "range");
  check(stop <= limit, "span");
  return { start, end: stop };
}

// Use actual tick times at both authorization boundaries, avoiding round()
// which can include samples outside a fractional authorized interval.
function firstTick(time: number, rate: number) {
  const tick = Math.floor(time * rate);
  return tick / rate < time ? tick + 1 : tick;
}

function samples(range: Interval, a: Audio, movie: boolean) {
  const origin = movie ? a.origin : 0;
  const first = Math.max(origin, firstTick(range.start, a.rate));
  const upper = Math.ceil(range.end * a.rate);
  const last = Math.min(origin + a.count, upper / a.rate > range.end ? upper - 1 : upper);
  check(last > first, movie ? "silent" : "range");
  const size = (last - first) * a.channels * 2;
  check(size + 44 <= maxBytes, "audioLimit");
  return { first, last, size };
}

function wav(pcm: Buffer, a: Audio) {
  const header = Buffer.alloc(44), stride = 2 * a.channels;
  header.write("RIFF");
  header.writeUInt32LE(36 + pcm.length, 4);
  header.write("WAVEfmt ", 8);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20);
  header.writeUInt16LE(a.channels, 22);
  header.writeUInt32LE(a.rate, 24);
  header.writeUInt32LE(a.rate * stride, 28);
  header.writeUInt16LE(stride, 32);
  header.writeUInt16LE(16, 34);
  header.write("data", 36);
  header.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([header, pcm]);
}

async function sound(run: Decoder, range: Interval, a: Audio, movie: boolean, file?: { fd: number; offset: number }) {
  const { first, last, size } = samples(range, a, movie);
  let pcm: Buffer;
  if (file) {
    pcm = Buffer.alloc(size);
    check(readSync(file.fd, pcm, 0, size, file.offset + first * a.channels * 2) === size);
  } else {
    // MP3 starts at the first post-priming sample. MP4 tracks share the
    // movie timeline, including any track-specific delay from an edit list.
    const shift = movie ? 0 : a.origin;
    const filter = `atrim=start_pts=${first + shift}:end_pts=${last + shift}`;
    // Count VBR MP3 from the beginning. AAC perceptual noise substitution
    // also has decoder state that a random seek cannot reproduce exactly.
    const seek = a.codec === "alac" ? range.start : 0;
    const { data, stats } = await run("ffmpeg", [...decode(movie, a.index, seek, a.rate, "{pts} {samp}"),
      "-af", filter, "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"], size);
    let expected = first + shift;
    for (const row of stats.split(/\r?\n/)) {
      check(/^\d+ [1-9]\d*$/.test(row));
      const [pts, count] = row.split(" ").map(Number);
      check(pts === expected);
      expected += count;
    }
    check(expected === last + shift && data.length === size);
    pcm = data;
  }
  return { data: wav(pcm, a), media: { stream: a.index, start: first / a.rate, end: last / a.rate, rate: a.rate, channels: a.channels },
    summary: `Source audio stream ${a.index} [${first / a.rate}, ${last / a.rate}) s (PCM16 WAV, ${a.rate} Hz, ${a.channels} ch).` };
}

async function frames(run: Decoder, video: Stream, range: Interval, count: number, bytes: number): Promise<Frame[]> {
  const scale = timeScale(video), first = firstTick(range.start, scale), last = firstTick(range.end, scale);
  check(first < last, "range");
  // First presentation in each nonempty time bucket. No frame duplication,
  // interpolation or invented timestamps, including on variable-rate inputs.
  const bucket = (pts: string) => `floor((${pts}-${first})*${count}/${last - first})`;
  // Reserve RGB bytes and PNG overhead per requested frame. Keep the time
  // range and audio intact even when the pictures are hard to compress.
  const pixels = Math.floor(bytes / count / 3.2);
  check(pixels >= 4096, "limit");
  const filter = `trim=start_pts=${first}:end_pts=${last},` +
    `select='isnan(prev_selected_pts)+gt(${bucket("pts")},${bucket("prev_selected_pts")})',` +
    `scale='min(min(1024,iw),sqrt(${pixels}*a))':'min(min(1024,ih),sqrt(${pixels}/a))':` +
    "force_original_aspect_ratio=decrease,format=rgb24";
  const { data, stats } = await run("ffmpeg", [...decode(true, video.index, range.start, scale, "{pts}"),
    "-vf", filter, "-fps_mode", "passthrough", "-c:v", "png", "-f", "image2pipe", "pipe:1"], bytes);
  check(stats && data.length, "range");
  const rows = stats.split(/\r?\n/);
  check(rows.length <= count);
  let previous = -1, pos = 0;
  const result = rows.map(row => {
    const time = Number(row) / scale, start = pos;
    check(/^\d+$/.test(row) && time >= range.start && time < range.end && time > previous);
    previous = time;
    check(data.toString("hex", pos, pos + 8) === "89504e470d0a1a0a");
    pos += 8;
    for (;;) {
      check(pos + 12 <= data.length);
      const end = data.toString("latin1", pos + 4, pos + 8) === "IEND";
      pos += data.readUInt32BE(pos) + 12;
      if (end) break;
    }
    return { time, data: data.subarray(start, pos) };
  });
  check(pos === data.length);
  return result;
}

export async function renderMedia(fd: number, size: number, mime: string, view: View, run: Decoder, through = Infinity): Promise<Rendered> {
  const movie = mime === "video/mp4", count = view.frames === undefined ? 8 : view.frames;
  check(Number.isInteger(count) && count > 0 && count <= 8 && (view.sound === undefined || typeof view.sound === "boolean") &&
    (view.track === undefined || (view.sound !== false && Number.isInteger(view.track) && view.track >= 0)), "request");
  if (movie) inspectBlob(fd, size, mime);
  const source = mime === "audio/wav" ? wavInfo(fd, size) : undefined;
  const { audio, duration, video, totalTracks } = source ? {
    audio: [{ ...source, index: 0, origin: 0, count: source.frames, codec: "pcm_s16le" }],
    duration: source.frames / source.rate, totalTracks: 1, video: undefined,
  } : await probe(run, movie);
  const begin = (a: Audio) => movie ? a.origin / a.rate : 0;
  const finish = (a: Audio) => ((movie ? a.origin : 0) + a.count) / a.rate;
  const overlaps = (a: Audio, start: number, end: number) => begin(a) < end && finish(a) > start;
  const required = view.sound === true || view.track !== undefined;
  let track: Audio | undefined;
  if (required || (view.sound !== false && totalTracks)) {
    check(totalTracks, "silent");
    check(audio.length, "channels");
    track = view.track === undefined && totalTracks === 1 ? audio[0] : audio.find(a => a.index === view.track);
    if (!track) {
      const choices = audio.filter(a => overlaps(a, view.start ?? 0, Math.min(view.end ?? Infinity, through)));
      check(choices.length, "silent");
      throw new RenderError("track", choices.map(a => a.index));
    }
  }
  // A selected track can extend beyond the picture. A video-only request
  // stops at the last picture interval and never advertises an audio tail.
  const available = Math.min(through, Math.max(duration, track ? finish(track) : 0));
  const range = interval(view, available, track, video && (view.start ?? 0) < duration ? count : 0);
  const clip = track && overlaps(track, range.start, range.end)
    ? await sound(run, range, track, movie, source && { fd, offset: source.offset }) : undefined;
  check(!required || clip, "silent");
  const parts: MediaPart[] = [], media: NonNullable<Rendered["media"]> = { ...clip?.media };
  let summary = "";
  if (video && range.start < duration && range.end > video.start_pts / timeScale(video)) {
    const visual = { start: Math.max(range.start, video.start_pts / timeScale(video)), end: Math.min(duration, range.end) };
    const pictures = await frames(run, video, visual, count, maxBytes - (clip?.data.length ?? 0) - 2 * (count + 1));
    for (const frame of pictures) parts.push({ type: "image", mimeType: "image/png", data: frame.data.toString("base64") });
    media.times = pictures.map(f => f.time);
    summary = `Video [${visual.start}, ${visual.end}) s, sampled frames in order at ${media.times.join(", ")} s. `;
  } else if (video) {
    check(clip, "range");
    summary = "Audio only. No video frames in this interval. ";
  }
  if (clip) {
    parts.push({ type: "audio", mimeType: "audio/wav", data: clip.data.toString("base64") });
    summary += clip.summary;
  } else summary += !totalTracks ? "No audio track." :
    track ? "No audio samples in this interval." : "No audio supplied (video only).";
  const result: Rendered = { parts, summary, media };
  if (view.end === undefined && range.end < available && (!required || (track && finish(track) > range.end))) {
    result.next = { ...view, start: range.end };
  }
  return result;
}
