# Motion

Scrolling moves the story, never the page against the visitor's will: no locked wheel, snapping or waiting. `scene()` keeps their place when a phone turns or a window changes.

## A scene

```html
<link rel="stylesheet" href="kit/stage.css">  <!-- before your own styles -->
<section class="night" id="night"><div class="stage">
  <div class="scenery"><div class="still"><img src="img/impact.webp" alt="…" width="1536" height="1024"></div>
    <svg aria-hidden="true"><path id="wire" d="…"/></svg></div>
  <ol class="beats"><li><h2>Today, this is how you find out.</h2><p>…</p></li> …</ol>
</div></section>
```

`stage.css` pins the stage. Everything drawn, its ground too, goes into the `scenery`: a phone shows it to the screen's edge. Words and buttons go
beside it, clear of the toolbar; labels on a picture go into it, with a `z-index`. The section stays a plain block, and its `::before` is taken.

```css
.night { height: 900vh }                              /* a screen for each beat */
.js .beats li { position: absolute; opacity: 0 }      /* hidden only when the script runs */
```

```html
<script>document.documentElement.classList.add('js')</script>
<script type="module" src="main.js" onerror="document.documentElement.classList.remove('js')"></script>  <!-- lost on the way: the words come back -->
```

Safari never fetches a `preload` again: a returning visitor gets the old file. Put a hash of the contents into the address, `kit/scene.js?2a7fb251`,
for imported scripts through an import map above every module and `modulepreload`.

```js
import { scene, near, steps, span, ease, along, trace } from './kit/scene.js';
import { still } from './kit/still.js';
const night = document.querySelector('#night'), beats = [...night.querySelectorAll('.beats li')], STARTS = [0, .12, .25, .4, .55, .7, .85, 1]; let sea, read = 0;
const state = () => { if (sea) sea.at = 3 * span(read, .12, .22); };   // four states of one frame
near(night, async () => { sea = await still(night.querySelector('.still'), { pictures: ['impact', 'near', 'far', 'calm'].map(n => `img/${n}.webp`), dust: .4 }); state(); });
scene(night, p => {
  read = p; state();                                  // the pictures may come late
  trace(wire, ease(span(p, .25, .35)));
  clock.textContent = time(along(p, [[0, 1930], [.12, 1930], [.22, 840], [1, 1930]]));
  steps(beats, STARTS, p);
});
```

Keep the timeline in one table; tune it on the film sheets.

- **One thing changes at a time:** the picture, then the words, always in one place, then the next picture. Each beat rests for half its length.
- **The hinge** is worth the most work: compute both shapes in screen pixels and mix them, so the cable lifts off the sand and lies down as the axis.
- **Leave the scene** by turning the light on, or let the next section, in another colour with rounded top corners, slide over its last screen:
  `scene(section, draw, { after: 1 })`.
- **On a phone** the words go above, the recomposed picture below. Drop what does not fit, keep every beat.

## One take

When the story travels, let the camera fly there without a cut: [one take](take.md).

## A heap that finds its order

Thirty-four letters lift out of a drawer, stand as the number 34, and land on the lines of one page:

```js
import { gather } from './kit/gather.js';
const figure = { word: '34', in: '.figure' }, letters = await gather(scenery, { things: ['img/letters-1.webp', …], count: 34,
  path: [[0, { heap: '.drawer' }], [.3, figure], [.5, figure], [.8, { onto: '.rows i' }]] });
scene(section, p => { if (letters) letters.at = p; });
```

Places are elements in that box, measured from its top in `svh`: a phone makes it higher. Cut-outs come from [one sheet](pictures.md#the-shoot).

## A photograph that lives

`still.js` draws over the `<img>` and falls back to it. Move only what really would:

| Option | For |
|---|---|
| `water: {horizon, line}` | Sea, lakes, a wet street; `line` when the lens is half under water |
| `haze`, `mist` | Fog, breath, dust in light |
| `stir`, `zone` | Smoke, steam, silt, leaves, in one part of the frame |
| `dust` | Snow, sparks, plankton, motes |
| `lamps` | City lights, screens, fire |
| `depth` | A camera that drifts: set `eye` from the pointer or the scroll, up to .03 |

```js
const hero = await still(box, { depth: 'img/hero-depth.webp', water: { horizon: .53, line: .6 }, haze: .2 });
addEventListener('pointermove', e => { aim = [(.5 - e.clientX / innerWidth) * .03, (.5 - e.clientY / innerHeight) * .012]; });
```

Cut-outs from the shoot are layers of one size, stacked over the frame without them. Transforms make them fall (distance grows with `t * t`, a small bounce
sells the weight), slide past each other or come apart.

Follow the pointer slowly, a sixteenth of the way each frame. The user's real footage beats all this: `muted loop playsinline`, a poster,
under 4 MB.

A component may leave the page while pictures load: keep the promise, `ready.then(one => one?.stop())`, and call the function `scene()` returned.

## Arrivals

- **The first screen** comes up from black in a second and a half: picture first, headline lines rising out of a mask, then the sentence and the
  button. Everything is readable after one second; scrolling ends it sooner.
- **Below it**, `arrive()` lifts a block 24 px as it fades in, once. Neighbours follow 80 ms apart.
- **`light()`** turns a statement's words from grey to full as they are read. Once on a page, from a grey that already reads at 3 to 1.
- **Product pictures act by themselves:** a row arrives, a cursor chooses, a number changes, then a rest of two seconds. Pause them out of view.

## In the interface

150 to 250 ms for what a press causes, less for leaving than for arriving, never more than 600. `cubic-bezier(.22, 1, .36, 1)` to arrive. Move
`transform` and `opacity`. View transitions carry one element from screen to screen. A press answers with `scale(.97)`.

## Under reduced motion

Scenes answer the scroll without smoothing, camera or loops; `take.js` cuts from stop to stop. Everything else is simply there. `design check` looks at the page this way, and
without scripts: the words must be readable.
