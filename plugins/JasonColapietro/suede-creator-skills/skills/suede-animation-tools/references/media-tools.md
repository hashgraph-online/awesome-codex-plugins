# Canvas, video and GIF tools

Checked on December 25, 2026 against each project's own repository, license
file and package registry. Versions, prices and license terms change, so open
the linked source before you rely on one.

Sizes are gzipped JavaScript from esbuild 0.28 with minify on, importing only the
functions named and leaving React out. They compare tools with each other. They
don't predict your bundle, so measure your own build.

## Contents

- [Canvas and drawing](#canvas-and-drawing): Konva, Two.js
- [Video and GIF](#video-and-gif): Remotion, Motion Canvas, Manim, gifenc

## Canvas and drawing

A canvas has no built-in text or focus for screen readers and keyboards. Provide
the same information and actions in HTML. Neither library reads the
reduced-motion setting, so check `matchMedia` and draw the final state.

### Konva

- **What it is:** a 2D canvas where each shape has its own events, dragging and
  resizing. Source: <https://github.com/konvajs/konva>
- **License:** MIT. **Release checked:** 10.14.0, December 2026. **Size:** 60 KB.
- **Use it for:** design editors, whiteboards, diagrams, image annotation.
- **Skip it for:** animating ordinary interface elements.

### Two.js

- **What it is:** one drawing API that renders to SVG, canvas or WebGL. Source:
  <https://github.com/jonobr1/two.js>
- **License:** MIT. **Release checked:** 0.8.26, December 2026. **Size:** 54 KB.
- **Use it for:** generated shapes and patterns, or a drawing that must also
  exist as SVG.
- **Skip it for:** interface transitions, or editors that need drag and resize
  handles.

## Video and GIF

These make files, not live interface motion. Use `suede-video` to plan the
video and choose between them.

### Remotion

- **What it is:** videos written as React components. Source:
  <https://github.com/remotion-dev/remotion>. Its official agent skills are at
  <https://github.com/remotion-dev/skills>.
- **License:** its own. Free for individuals, non-profits and for-profit
  organizations with up to 3 employees. Larger for-profit teams need a paid
  company license. Embedding its player in a product counts as use. The license
  file says the terms change slightly in version 5. Read
  <https://github.com/remotion-dev/remotion/blob/main/LICENSE.md>. The agent
  skills repository had no license file on the day it was checked.
- **Release checked:** 4.0.551, December 2026.
- **Use it for:** product videos, or many videos from data, when the team
  already writes React.

### Motion Canvas

- **What it is:** a TypeScript editor for vector explainers timed to a voice-over.
  It is unrelated to Motion. Source:
  <https://github.com/motion-canvas/motion-canvas>
- **License:** MIT. **Release checked:** 3.17.2, December 2024. The repository has
  commits from July 2026, but no stable release in two years.
- **Use it for:** a narrated diagram video. Tell the user about the release gap
  before a long project depends on it.

### Manim (community edition)

- **What it is:** a Python engine for explanatory math videos. Source:
  <https://github.com/ManimCommunity/manim>
- **License:** MIT. **Release checked:** 0.22.1, October 2026.
- **Use it for:** equations, graphs and proofs as video.
- **Skip it for:** anything on a web page. The output is a video file.

### gifenc

- **What it is:** a small GIF encoder for the browser and Node. Source:
  <https://github.com/mattdesl/gifenc>
- **License:** MIT. **Release checked:** 1.0.3, March 2021. **Size:** 4 KB. The
  readme calls it experimental, and it has no dithering.
- **Use it for:** an "Export GIF" button on flat, simple graphics.
- **Skip it for:** motion on the page itself. A short muted video is usually
  smaller and sharper than a GIF.
