// ffmpeg helpers: stream frames into an encoder, add the cue-sheet sound, build contact sheets.
import { spawn, spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { renderCues, wavBytes } from './sfx.mjs';

// -14 LUFS is what the social platforms play at. Gentle compression, then loudness, then a limiter at four times the sample rate:
// the AAC encoder overshoots a little, and this keeps the true peak under -1 dB after it.
export const LOUDNESS = 'acompressor=threshold=0.12:ratio=3:attack=8:release=160:makeup=2,loudnorm=I=-14:TP=-2:LRA=7,aresample=192000,alimiter=limit=0.7:level=disabled:attack=5:release=60,aresample=48000';
// frames arrive as full-range JPEG or PNG; players expect limited-range BT.709
const COLOUR = ['-vf', 'scale=out_range=tv:out_color_matrix=bt709,format=yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709'];

export function ffmpeg(args) { const r = spawnSync('ffmpeg', ['-y', '-v', 'error', ...args], { encoding: 'utf8' }); if (r.error) throw new Error('ffmpeg is not installed or not on PATH'); if (r.status !== 0) throw new Error('ffmpeg: ' + r.stderr); }
export const makeDir = (file) => { mkdirSync(dirname(resolve(file)), { recursive: true }); return resolve(file); };
/** copy a finished file into place. On Windows a viewer or a virus scanner may hold the old one for a moment, so try again before giving up */
export async function place(from, to) { for (let n = 0; ; n++) try { copyFileSync(from, to); return; } catch (e) { if (n === 20) throw e; await new Promise((r) => setTimeout(r, 250)); } }
export const tempDir = () => { const d = mkdtempSync(join(tmpdir(), 'reel-')); return { dir: d, done: () => rmSync(d, { recursive: true, force: true }) }; };
/** synthesise a page's cue list into a wav file */
export function cuesToWav(cues, duration, file) { writeFileSync(file, wavBytes(renderCues(cues, duration))); return file; }

/**
 * Encode frames as they are made. frame(i) resolves to a JPEG or PNG Buffer.
 * audio: path of a wav or null. maxrate: e.g. '700k' keeps noisy looks from ballooning.
 */
export async function encodeVideo({ frames, fps, frame, out, audio = null, duration, crf = 22, preset = 'slow', maxrate = null, onFrame }) {
  makeDir(out);
  const args = ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-', ...(audio ? ['-i', resolve(audio)] : []), '-c:v', 'libx264', '-preset', preset, '-crf', String(crf), ...(maxrate ? ['-maxrate', maxrate, '-bufsize', String(parseInt(maxrate, 10) * 3) + 'k'] : []),
    ...COLOUR, '-movflags', '+faststart', ...(audio ? ['-af', LOUDNESS, '-c:a', 'aac', '-b:a', '160k', '-t', String(duration)] : []), resolve(out)];
  const proc = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'pipe'] }); let err = ''; proc.stderr.on('data', (d) => (err += d));
  const ended = new Promise((res, rej) => { proc.on('error', () => rej(new Error('ffmpeg is not installed or not on PATH'))); proc.on('close', (c) => (c === 0 ? res() : rej(new Error('ffmpeg: ' + err)))); }); ended.catch(() => {}); proc.stdin.on('error', () => {});
  for (let i = 0; i < frames; i++) { const b = await frame(i); if (!proc.stdin.write(b)) await Promise.race([new Promise((r) => proc.stdin.once('drain', r)), ended]); onFrame?.(i + 1); }
  proc.stdin.end(); await ended; if (audio) settlePeak(out);
}

/** AAC can overshoot the limiter on noisy sound. Measure the finished file and, if the true peak is above -1 dB, turn the sound down by exactly that much. */
export function settlePeak(file) {
  const r = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', resolve(file), '-af', 'ebur128=peak=true', '-vn', '-f', 'null', '-'], { encoding: 'utf8', maxBuffer: 1 << 26 }), m = [...(r.stderr || '').matchAll(/Peak:\s+(-?[\d.]+) dBFS/g)].pop(), peak = m ? +m[1] : -99; if (peak <= -1) return;
  const t = tempDir(), tmp = join(t.dir, 'out.mp4'); ffmpeg(['-i', resolve(file), '-c:v', 'copy', '-af', `volume=${(-1.3 - peak).toFixed(2)}dB`, '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', tmp]); copyFileSync(tmp, resolve(file)); t.done();
}

/** tile pictures into one JPEG. cell = [w, h] of one tile */
export function sheet(files, out, { cols = 6, cell = [240, 427], gap = 8, bg = '0x111318', quality = 4 } = {}) {
  makeDir(out); const t = tempDir(); const list = join(t.dir, 'list.txt'); writeFileSync(list, files.map((f) => `file '${resolve(f).replace(/\\/g, '/').replace(/'/g, "'\\''")}'\nduration 1`).join('\n'));
  ffmpeg(['-f', 'concat', '-safe', '0', '-i', list, '-vf', `scale=${cell[0]}:${cell[1]}:force_original_aspect_ratio=decrease:flags=lanczos,pad=${cell[0]}:${cell[1]}:-1:-1:color=${bg},tile=${cols}x${Math.ceil(files.length / cols)}:padding=${gap}:margin=${gap}:color=${bg}`, '-frames:v', '1', '-q:v', String(quality), '-update', '1', resolve(out)]); t.done();
}
