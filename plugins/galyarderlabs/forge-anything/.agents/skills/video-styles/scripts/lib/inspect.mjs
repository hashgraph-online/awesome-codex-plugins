// Measure a finished video with ffprobe and ffmpeg. Used by scripts/qa-video.mjs (one file) and scripts/check-videos.mjs (the whole showcase).
import { spawn } from 'node:child_process';

const run = (cmd, args) => new Promise((res, rej) => {
  const p = spawn(cmd, args); let out = '', err = ''; p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (err += d));
  p.on('error', () => rej(new Error(`${cmd} is not installed or not on PATH`))); p.on('close', (status) => res({ status, out, err }));
});

/**
 * inspect(file, { size: [w, h], seconds: [min, max] }) -> { rows: [{ name, status: 'pass' | 'warn' | 'fail', detail }], facts }
 * fail = not ready to post, warn = a person must decide.
 */
export async function inspect(file, { size = [1080, 1920], seconds = [8, 90] } = {}) {
  const probe = await run('ffprobe', ['-v', 'error', '-print_format', 'json', '-show_streams', '-show_format', file]); if (probe.status !== 0) throw new Error('ffprobe cannot read ' + file + '\n' + probe.err);
  const info = JSON.parse(probe.out), v = info.streams.find((s) => s.codec_type === 'video'), a = info.streams.find((s) => s.codec_type === 'audio'); if (!v) throw new Error('no picture in ' + file);
  const duration = parseFloat(info.format.duration), [n, d] = (v.avg_frame_rate || '0/1').split('/').map(Number), fps = d ? n / d : 0, rows = [], add = (name, status, detail) => rows.push({ name, status, detail });
  const facts = { width: v.width, height: v.height, fps: +fps.toFixed(2), seconds: +duration.toFixed(2), megabytes: +(info.format.size / 1e6).toFixed(1), lufs: null, peak: null };

  add('resolution', v.width === size[0] && v.height === size[1] ? 'pass' : 'fail', `${v.width}x${v.height} (want ${size.join('x')})`);
  add('frame rate', Math.abs(fps - 30) < 0.01 ? 'pass' : 'warn', `${fps.toFixed(2)} fps (want 30)`);
  add('codec', v.codec_name === 'h264' && v.pix_fmt === 'yuv420p' ? 'pass' : 'warn', `${v.codec_name} ${v.pix_fmt} (h264 yuv420p plays everywhere)`);
  add('duration', duration >= seconds[0] && duration <= seconds[1] ? 'pass' : 'warn', `${duration.toFixed(1)} s (want ${seconds.join(' to ')} s)`);
  if (!a) add('audio', 'warn', 'no audio track');
  else {
    const m = (await run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json', '-vn', '-f', 'null', '-'])).err.match(/\{[\s\S]*?"target_offset"[\s\S]*?\}/);
    if (!m) add('loudness', 'warn', 'could not measure');
    else {
      const j = JSON.parse(m[0]); facts.lufs = +parseFloat(j.input_i).toFixed(1); facts.peak = +parseFloat(j.input_tp).toFixed(1);
      add('loudness', facts.lufs > -17 && facts.lufs < -11 ? 'pass' : 'warn', `${facts.lufs} LUFS integrated (want about -14)`); add('true peak', facts.peak <= -0.5 ? 'pass' : 'fail', `${facts.peak} dBTP (want -0.5 or lower)`);
    }
  }
  const look = (await run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-vf', 'freezedetect=n=-55dB:d=1.5,blackdetect=d=0.4:pix_th=0.05:pic_th=0.995', '-an', '-f', 'null', '-'])).err;
  const still = [...look.matchAll(/freeze_duration: ([\d.]+)/g)].map((x) => +x[1]), black = [...look.matchAll(/black_duration:([\d.]+)/g)].map((x) => +x[1]);
  add('frozen picture', still.length ? 'warn' : 'pass', still.length ? `${still.length} still moment(s) over 1.5 s (longest ${Math.max(...still).toFixed(1)} s). Intentional?` : 'no still moment over 1.5 s');
  add('black frames', black.length ? 'warn' : 'pass', black.length ? `${black.length} black stretch(es) over 0.4 s` : 'none over 0.4 s');
  return { rows, facts };
}
