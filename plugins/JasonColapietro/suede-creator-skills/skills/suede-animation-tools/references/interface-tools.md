# Interface animation tools

Checked on December 25, 2026 against each project's own repository, license
file and package registry. Versions, prices and license terms change, so open
the linked source before you rely on one.

Sizes are gzipped JavaScript from esbuild 0.28 with minify on, importing only the
functions named and leaving React out. They compare tools with each other. They
don't predict your bundle, so measure your own build.

## Contents

- [In the browser already](#in-the-browser-already)
- [Interface libraries](#interface-libraries): Motion, Anime.js, GSAP
- [Playing a finished file](#playing-a-finished-file): lottie-web, dotLottie
- [Ready-made components](#ready-made-components): affectUI
- [Skip for new work](#skip-for-new-work): TweenJS, Shifty, Ola, LUME

## In the browser already

No download and no license. Support below is from the web-features data set.
"Newly available" means current Chrome, Edge, Firefox and Safari have it, but
people on older versions may not, so the page must still work without it.

| Feature | Good for | Support |
|---|---|---|
| CSS transitions and keyframes, `linear()` easing | State changes, spring-like curves | Widely available |
| `element.animate()` (Web Animations API) | One element controlled from script | Widely available |
| `@starting-style`, `transition-behavior: allow-discrete` | Menus, dialogs and popovers opening and closing | Newly available since August 2024 |
| View transitions in one page | List to detail, tab to tab | Newly available since October 2025 |
| Scroll-driven animations | Reading progress, reveals | Newly available since October 2026 |
| View transitions between pages | Multi-page sites | Newly available since December 2026 |
| `interpolate-size` | Animating to `height: auto` | Chrome and Edge only |

## Interface libraries

### Motion

- **What it is:** animation for React, Vue and plain JavaScript. Formerly Framer
  Motion. Source: <https://github.com/motiondivision/motion>
- **License:** MIT. Motion+ is a separate paid tier for extra examples and APIs.
- **Release checked:** 15.0.3, December 2026.
- **Size:** `animate` from `motion/mini` 3 KB; `animate` from `motion` 31 KB.
  The React `motion` component came to 54 KB in this test, where the bundler
  kept the on-demand parts in the first file. Motion's docs give about 33 KB
  for the first load, so check how your bundler splits it.
- **Use it for:** exit animations before React unmounts, shared layout, reorder,
  drag, and springs that can be interrupted.
- **Skip it for:** hover, press, fades and menus that CSS already covers.
- **Reduced motion:** off until you set it. `MotionConfig reducedMotion="user"`
  drops transform and layout movement and keeps opacity and color. `animate`
  outside React kept moving in our test with reduced motion on, so check
  `matchMedia` yourself.
- **Agent help:** `npx motion-ai` installs Motion's own free skill and its docs
  server. That changes the user's agent setup, so offer it and wait.

### Anime.js

- **What it is:** a timeline and stagger engine for HTML, SVG, canvas and plain
  objects. Source: <https://github.com/juliangarnier/anime>
- **License:** MIT.
- **Release checked:** 5.1.0, December 2026. Version 5 shipped December 1, 2026
  with breaking changes, and versions 3 and 4 differ too. Match the examples
  you follow to the installed version.
- **Size:** `animate` 15 KB; timeline, stagger and SVG helpers 21 KB; the
  browser-native `waapi` version 5 KB.
- **Use it for:** one choreographed sequence with many parts, line drawing,
  morphing, and sites without React.
- **Skip it for:** React exit and layout animation, which it doesn't manage.
- **Reduced motion:** nothing automatic. `createScope` accepts media queries, so
  a scope can switch to the end state.

### GSAP

- **What it is:** a mature timeline engine. It appears here because many
  projects already use it. Source: <https://gsap.com>
- **License:** free, commercial use and plugins included, under GSAP's own
  license rather than an open-source one. It bars use in visual no-code
  animation builders that compete with Webflow's. Read
  <https://gsap.com/standard-license> first.
- **Release checked:** 3.15.1. **Size:** 28 KB for the core.
- **Use it for:** projects that already have it. Don't swap it out unasked.
- **Reduced motion:** nothing automatic; use `gsap.matchMedia()`.

## Playing a finished file

Both players read Lottie JSON exported from a design tool. The animation file
counts toward the download too. Check who made it and whether the project may
use it.

### lottie-web

- **Source:** <https://github.com/airbnb/lottie-web>. **License:** MIT.
- **Release checked:** 5.13.0, May 2025. Releases are infrequent.
- **Size:** 79 KB in full, 49 KB for the `lottie_light` build, which draws to SVG
  and leaves out expressions.
- **Use it for:** one or two simple `.json` files.
- **Reduced motion:** nothing automatic. Load with `autoplay: false`, then show
  the last meaningful frame with `goToAndStop`.

### dotLottie (`@lottiefiles/dotlottie-web`)

- **Source:** <https://github.com/LottieFiles/dotlottie-web>. **License:** MIT.
- **Release checked:** 0.85.0, December 2026, with frequent releases.
- **Size:** 14 KB of script plus a WebAssembly file of about 1.2 MB before
  compression. It is fetched from a public CDN unless you host it and call
  `setWasmUrl`.
- **Use it for:** `.lottie` files, themes, state machines, or many animations at
  once, where drawing in a worker helps.
- **Skip it for:** one small icon.
- **Reduced motion:** nothing automatic. Load with `autoplay: false`, then
  `setFrame` once it has loaded.

## Ready-made components

### affectUI

- **What it is:** React 19 components for agent screens, such as tool calls,
  approvals and handoffs, plus some number, text and loading animations. Each
  is one copied file. Source: <https://github.com/flohoeller/affectui>
- **License:** MIT for what is in the repository. Some components belong to a paid
  Pro tier.
- **Use it for:** a missing agent component the project has no equivalent for.
- **Before copying:** read the file, then replace its colors, radii and timing
  with the project's own. Its readme says every item respects reduced motion;
  test the one you copy.

## Skip for new work

Each does a job that the browser or a tool above now does better. Leave them
alone in a project that already uses them.

| Project | License | Release checked | Why skip it |
|---|---|---|---|
| [TweenJS](https://github.com/CreateJS/TweenJS) (CreateJS) | MIT | 1.0.2, September 2017 | No release since 2017. It pairs with EaselJS, from the same era. |
| [Shifty](https://github.com/jeremyckahn/shifty) | MIT | 3.0.9, November 2026 | Maintained, 6 KB. A tweening core meant for building other tools. `element.animate()` or `motion/mini` covers interface work. |
| [Ola](https://github.com/franciscop/ola) | MIT | 1.2.2, October 2026 | Under 1 KB, and it only eases numbers over time. You write the drawing, cleanup and reduced motion yourself. |
| [LUME](https://github.com/lume/lume) | MIT | 0.3.0-alpha.46, June 2025 | 2D and 3D scenes as HTML elements. The latest release is still an alpha. |

Ola is reasonable for one thing: smoothing a live number on a canvas, such as a
gauge or a cursor trail.
