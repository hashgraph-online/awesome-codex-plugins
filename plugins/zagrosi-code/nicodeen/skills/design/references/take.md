# One take

The camera never cuts: from a cup of coffee up to the planet, or into a model house and down to one dripping joint, while day turns to night. The scroll is the
flight. Use it when the story is about distance, scale, origin, or what lies inside, and make it the spine of the page. The pictures come first: [a world of pictures](world.md).

## The flight

```js
import nest from './nest.js';
import { take } from './kit/take.js';
import { scene, span, ease } from './kit/scene.js';
const pictures = Object.fromEntries(Object.entries(nest).map(([name, one]) => [name, { ...one, src: `img/${name}.webp` }]));
pictures.house.metres = 9; pictures.night.grows = [.1, .2];    // how wide it is; a state that spreads from a point instead of fading in
pictures.house.large = 'img/house-2x.webp';                    // from `--sharpen`: only for sharp laptops, once the camera is close
const wide = [[0, { in: 'bench', width: .98 }], [.02, { in: 'bench', width: .98 }], [.1, { in: 'house', at: [.4, .5], width: 1.1 }], [.15, { in: 'house', at: [.4, .5], width: 1.05 }], [.24, { in: 'bath' }], …];
let p = 0;
const live = await take(box, { pictures, at: p, path: shape => shape > 1 ? wide : tall, each(now) {
  now.pin(label, 'bath', [.36, .77], [.46, .77], ease(span(p, .24, .26)));   // HTML in `box`, with a `z-index`: its upper edge between two points
  now.show.night = now.show['house-night'] = ease(span(p, .5, .53));          // one hour comes up over the other,
  now.show.house = now.show.bath = +(p < .53);                                // and then the pictures of the earlier one go
  ruler.style.width = `${10 / now.metres() * box.clientWidth}px`;            // ten metres, at any height
} });
scene(section, value => { p = value; if (live) live.at = p; }, { smooth: .12 });
```

`box`, the [`scenery`](motion.md#a-scene) of the stage, holds an `<img>` of the first picture, exactly where the flight begins: it shows until the camera is ready, and stays when it never is. Without WebGL the same stops
are plain pictures. The camera never looks past the widest picture, unless you give the colour `beyond` it. `cut: [left, top, right, bottom]`
uses only a part of a picture whose rim differs from the wider one. `beside: 'corner'` stands a stretch of street at the right edge of another.

## What lives

A world where nothing moves is a photograph. Give each resting place one or two things that do, and `take()` moves them in every picture that shows them:

```js
life: { stove: { kind: 'fire', in: 'cellar', at: [.51, .8], size: [.17, .22] },        // the middle and the size, in shares of that picture
  canal: { kind: 'water', in: 'city', at: [.8, .5], size: [.3, 1.6], only: [.17, .32, .37] } }   // only what has this colour, and not the quays
```

Also `lamp`, `steam`, `leaves` (and cloth), `stream` (with `way: [x, y]`) and `breath`, for whoever sleeps. `live.life.stove = 0` puts it out at night. Just enough that people look twice.

## What to mind

- **Travel, rest, travel.** Two nearly equal stops make a rest, and the words belong there. One screen of scroll for each picture passed, two for a rest; about 14 in all.
- **Upright screens need their own path.** Put the words above and the camera's box in the lower 60 percent, `top: 40%`, with every subject in its middle. `shape` is that box, width by
  height.
- **Words stand still** on one small sheet, in one place, while the world moves behind them. The sheet grows before longer words come and
  shrinks once they are gone. White on a flight over changing ground is never readable.
- **Something small runs along** and carries the argument: a receipt prints a line at each stop, a ruler grows.
- **Nothing just vanishes.** What a visitor has seen leaves with the world: the shadow on the wall shrinks with the wall and goes out of the picture with it.
- **Blank screens, tags, displays and signs** in the pictures get their words from HTML with `pin`: sharp, translatable, readable aloud. Make the element exactly as large as
  the glass or the tag, set the words well inside it, and let it cut off what does not fit.
- **What you add obeys the picture.** A line of flags is tied to a hook in sight, each end keeps its own distance from the camera, no line crosses another or a word, and every
  shadow falls away from the light. Numbers agree with what is there: a small basket does not weigh 62 kilos.
- **`clouds`**, made with `clear`, hang between two levels, and so may leaves, flags or a lamp: the camera passes through them. **`shade`** lets their shadows drift over the land.
- **Come home.** At the end fly back in a tenth of the scroll to the first picture, with one thing changed by what happened. It scrolls away whole: a next section that slides
  over it in the same colour slices it.
- **Then let them walk.** On a click `live.go({ in: 'bath' })` flies to any view, and reading on flies back: further down, the same world can be explored.

Tune the stops with `design look`, then watch a `design film`: a flight shows its faults between the stops.
