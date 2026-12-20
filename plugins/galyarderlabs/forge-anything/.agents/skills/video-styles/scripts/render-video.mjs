#!/usr/bin/env node
// Render any deterministic HTML page to MP4 (and optionally GIF), one frame at a time. For the style packs, point it at the project's template/index.html.
//
//   node scripts/render-video.mjs template/index.html --stills 0,3,6 --stills-dir stills      (look before you render)
//   node scripts/render-video.mjs template/index.html --out out/video.mp4
//
// The page must define    window.renderAt(t)    draws the moment t (seconds); may be async
// and may set             window.__ready = true when its assets are loaded, window.__error = 'message' when it failed
//                         window.SHOWCASE = { duration, fps, cues }    defaults for the flags, and the sound cue list; canvas: '#id' when the page is one canvas
//
// Needs Node 22+, Chrome or Edge, and ffmpeg. No npm packages.
import { mkdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { openPage } from './lib/chrome.mjs';
import { LOUDNESS, cuesToWav, encodeVideo, ffmpeg, makeDir, settlePeak, tempDir } from './lib/encode.mjs';

const argv = process.argv.slice(2), page = argv[0] && !argv[0].startsWith('--') ? argv[0] : null, has = (n) => argv.includes(n);
const opt = (n, d = null) => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : d; };
if (!page || has('--help')) {
  console.log(`usage: node scripts/render-video.mjs page.html [options]
  --out video.mp4            --crf 22   --duration s   --fps 30   --size 720x1280   --png (lossless frames)
  --gif file.gif             --gif-width 270   --gif-fps 12
  --stills 0,2,4             --stills-dir dir
  --audio file.wav | --no-audio          default: the page's own cue list
  --remux in.mp4 --out o.mp4             keep the picture, rebuild only the sound
  --query "pack=a/b"         added to the page address       --gpu   use the graphics card
  --eval "js expression"     print a value from the page`); process.exit(page ? 0 : 2);
}

let tab; const t = tempDir();
try {
  tab = await openPage(page, { size: opt('--size', '720x1280').split('x').map(Number), query: opt('--query', ''), gpu: has('--gpu') });
  const meta = JSON.parse(await tab.evaluate('JSON.stringify(window.SHOWCASE || {})')), duration = parseFloat(opt('--duration', meta.duration || 8)), fps = parseInt(opt('--fps', meta.fps || 30), 10), fmt = has('--png') ? 'png' : 'jpeg';
  // a page that is one canvas hands its pixels over directly, which is many times faster than a screenshot
  const frame = meta.canvas ? async (time) => Buffer.from(await tab.evaluate(`(async () => { await window.renderAt(${time}); return document.querySelector('${meta.canvas}').toDataURL('image/${fmt}', 0.95).split(',')[1]; })()`), 'base64')
    : async (time) => { await tab.evaluate(`(async () => { await window.renderAt(${time}); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); })()`); return tab.screenshot(fmt); };
  const out = opt('--out'), gif = opt('--gif');

  if (opt('--eval')) console.log(JSON.stringify(await tab.evaluate(opt('--eval'))));
  else if (opt('--stills')) {
    const dir = resolve(opt('--stills-dir', 'stills')); mkdirSync(dir, { recursive: true });
    for (const s of opt('--stills').split(',').map(Number)) { const f = join(dir, `t${String(s).replace('.', '_')}.${fmt === 'png' ? 'png' : 'jpg'}`); writeFileSync(f, await frame(s)); console.log('still', f); }
  } else if (opt('--remux')) {
    const wav = cuesToWav(meta.cues || [], duration, join(t.dir, 'a.wav'));
    ffmpeg(['-i', resolve(opt('--remux')), '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', LOUDNESS, '-c:a', 'aac', '-b:a', '160k', '-t', String(duration), '-movflags', '+faststart', makeDir(out)]); settlePeak(out); console.log('remuxed', out);
  } else if (out || gif) {
    const wav = has('--no-audio') ? null : opt('--audio') || (meta.cues?.length ? cuesToWav(meta.cues, duration, join(t.dir, 'a.wav')) : null), master = out || join(t.dir, 'v.mp4'), frames = Math.round(duration * fps), t0 = Date.now();
    await encodeVideo({ frames, fps, duration, out: master, audio: wav, crf: opt('--crf', 22), frame: (i) => frame(i / fps), onFrame: (n) => { if (n % 30 === 0 || n === frames) process.stdout.write(`\r${n}/${frames} frames  ${((Date.now() - t0) / 1000).toFixed(0)}s`); } });
    console.log(out ? '\nwrote ' + out : '');
    if (gif) { ffmpeg(['-i', resolve(master), '-vf', `fps=${opt('--gif-fps', 12)},scale=${opt('--gif-width', 270)}:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff:max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle`, '-loop', '0', makeDir(gif)]); console.log('wrote', gif); }
  } else { console.error('give --out, --gif, --stills, --remux or --eval'); process.exitCode = 2; }
} catch (e) { console.error(e.message); process.exitCode = 1; } finally { await tab?.close(); t.done(); }
