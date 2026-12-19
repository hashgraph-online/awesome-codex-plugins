#!/usr/bin/env node
// The automatic half of the QA gate, for one finished video. Prints a pass / warn / fail table and exits 1 on any fail. Needs ffmpeg and ffprobe.
//
//   node scripts/qa-video.mjs out/video.mp4 --sheet out/sheet.jpg            wants 1080x1920
//   node scripts/qa-video.mjs showcase/rocket/cut-paper.mp4 --size 720x1280  the size of the examples in this repo
import { inspect } from './lib/inspect.mjs';
import { ffmpeg, makeDir } from './lib/encode.mjs';

const argv = process.argv.slice(2), opt = (n, d = null) => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : d; }, file = argv.find((a, i) => !a.startsWith('--') && !['--sheet', '--size'].includes(argv[i - 1]));
if (!file) { console.error('usage: node scripts/qa-video.mjs video.mp4 [--size 1080x1920] [--sheet contact.jpg]'); process.exit(2); }
try {
  const { rows, facts } = await inspect(file, { size: opt('--size', '1080x1920').split('x').map(Number) }), out = opt('--sheet');
  if (out) { const every = facts.seconds / 12; ffmpeg(['-i', file, '-vf', `fps=${1 / every},scale=216:384:force_original_aspect_ratio=decrease,tile=6x2`, '-frames:v', '1', '-update', '1', makeDir(out)]); rows.push({ name: 'contact sheet', status: 'pass', detail: `wrote ${out} (one frame every ${every.toFixed(1)} s). Look at it.` }); }
  for (const r of rows) console.log(`${r.status.toUpperCase()}  ${r.name.padEnd(16)} ${r.detail}`);
  console.log('\nThe other half of the gate (safe area, clipped text, facts, first and last frame) needs eyes: core/qa-gate/SKILL.md.'); process.exitCode = rows.some((r) => r.status === 'fail') ? 1 : 0;
} catch (e) { console.error(e.message); process.exitCode = 2; }
