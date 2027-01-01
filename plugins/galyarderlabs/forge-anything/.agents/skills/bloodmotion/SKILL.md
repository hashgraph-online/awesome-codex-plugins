---
name: bloodmotion
description: "Render HTML, CSS, SVG, canvas, WebGL and GSAP animation to MP4, WebM, MOV or GIF with bloodmotion, a native HTML-to-video engine with no browser, no Puppeteer and no GPU. Use when someone wants a video, motion graphic, animated explainer, title card or social clip from a web page, wants a HyperFrames page rendered without Chrome, or wants an existing film page changed and rendered again fast."
---

## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval. Installing bloodmotion is one of those: ask first.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.
- **Workdir layout.** The film project lives under `projects/` in the Forge workdir (`~/forge-anything/projects/<name>/`), never the workdir root or the user's home, and the rendered output stays inside the project (`out/video.mp4`). Logs go to `logs/`, helper scripts to `scripts/`.

---

# bloodmotion

bloodmotion turns an HTML page into a film. It has its own HTML and CSS engine, so there is no browser to install or start: you write the page, look at still pictures of it, fix what is wrong, and render. In Forge, render through the `video-render` tool with `engine: "bloodmotion"` (or let it auto-detect an HTML composition folder); use the CLI directly for `check` and `snapshot`.

This skill is the light path. `code-video` is video as React code with Remotion when the video must live as an editable component project. `video-styles` picks the look. `motion-video` drives one story file. Use bloodmotion when the film is a page and speed and setup weight matter: one native binary plus FFmpeg, against Node plus headless Chrome.

## Setup

If `bloodmotion --version` fails, ask the operator before installing. Download the installer from https://github.com/bikinmotion/bloodmotion/releases/latest/download/install.sh and save it as `bloodmotion-install.sh`. Read it first, and only then run it; never pipe a remote script straight into a shell:

```sh
sh bloodmotion-install.sh
bloodmotion doctor
```

FFmpeg has to be installed too; `doctor` says what is missing. The installer puts the program in `~/.local/share/bloodmotion` with a link in `~/.local/bin` (Windows: `%LOCALAPPDATA%\bloodmotion`). Forge never downloads it for you.

## The page

A film is a folder with an `index.html`. This one is complete:

```html
<!doctype html>
<html><head><meta charset="utf-8"><style>
html, body { margin: 0; background: #101820; }
#root { position: relative; width: 1920px; height: 1080px; overflow: hidden; }
.clip { position: absolute; inset: 0; }
h1 { position: absolute; left: 160px; top: 420px; margin: 0; font: 700 160px Inter, sans-serif; color: #fff; }
</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-width="1920" data-height="1080" data-duration="4">
  <div class="clip" id="one" data-start="0" data-duration="2" data-track-index="0"><h1>First scene</h1></div>
  <div class="clip" id="two" data-start="2" data-duration="2" data-track-index="0"><h1>Second scene</h1></div>
</div>
<script src="gsap.min.js"></script>
<script>
const tl = gsap.timeline({ paused: true });
tl.from('#one h1', { y: 80, opacity: 0, duration: 0.6, ease: 'power3.out' }, 0);
tl.from('#two h1', { y: 80, opacity: 0, duration: 0.6, ease: 'power3.out' }, 2);
window.__timelines = { main: tl };
</script></body></html>
```

- The root names the size and the length in seconds. Every scene is a `.clip` with `data-start`, `data-duration` and `data-track-index`.
- Movement belongs in one paused GSAP timeline in `window.__timelines`, under the name in `data-composition-id`. No `setTimeout`, no `Math.random()` without a seed, no `Date.now()`: every frame has to come out the same each time.
- Put every file next to the page, GSAP too: download https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js and save it as `gsap.min.js` beside `index.html`. The engine loads nothing from the network.
- Sound and clips are `<audio src="music.mp3" data-start="0" data-duration="4" data-track-index="5" data-volume="0.6">` and `<video ... muted>` with the same attributes.
- Built-in fonts: Archivo Black, EB Garamond, IBM Plex Mono, Inter, JetBrains Mono, Lato, League Gothic, Montserrat, Nunito, Open Sans, Oswald, Outfit, Playfair Display, Poppins, Roboto, Source Code Pro, Space Mono. Bring others with `@font-face`.

## The loop

1. `bloodmotion check film/ --json`. Fix everything in `errors`. `unsupported` lists what the engine cannot draw: entries whose `effect` is not `harmless` will look or sound different, so write those parts another way. `ok` and `supported` have to be true.
2. `bloodmotion snapshot film/ --review --json`. Open the pictures it names under `review.sheets` and look at them: is text cut off, does anything overlap, does each scene say what it should? `--at 1.5,3` takes single moments. Never render a film you have not looked at.
3. Fix the page and go back to 1.
4. Render: Forge `video-render` with `engine: "bloodmotion"`, or `bloodmotion render film/ -o film.mp4 --quality draft` while you work and `--quality high` for the last one. After a change only the frames that look different are drawn again, so small corrections are cheap.
5. Tell the operator where the film is, how long it is, and what `check` still says. Verify the output file exists and is non-empty; a render claim without the file is not done.

## More words

| For | Words |
|---|---|
| Other formats | `--format webm`, `mov`, `gif`, `png-sequence`. All but MP4 keep a transparent background |
| Size and rate | `--resolution 1080p`, `4k`, `portrait`, and `--fps 60` |
| A part of the film | `--start 1 --end 3` |
| One page, many films | `--variables '{"title":"Hello"}'`, or `--batch rows.json -o 'out/{name}.mp4'` |

## Limits, stated plainly

On macOS, pages with WebGL are not drawn yet. Pages with WebGPU render only on Linux x86-64; such a page needs `data-requires-webgpu` on its root to be drawn on a machine without a graphics card, and that takes longer. On Windows the command runs inside WSL2: give it relative paths. When `check` says a page asks for something the engine cannot draw, believe it and rewrite that part; do not render and hope.

## Attribution

Adapted from the official bloodmotion skill (`skills/bloodmotion/SKILL.md`) in https://github.com/bikinmotion/bloodmotion by Ginanjar Noviawan, copyright 2026 Ginanjar Noviawan, licensed under the Apache License, Version 2.0. Changes made for Forge Anything: Forge operating-protocols header and workdir layout rule added, rendering routed through the Forge `video-render` tool, setup and limits sections reworded, and cross-references to the sibling video skills added. No bloodmotion code or binary is included in Forge Anything; the `video-render` tool bridges to a bloodmotion binary the operator installs. See `NOTICE.md` in the Forge Anything repository root.
