# The ultrafast document

One JSON file is one video. The engine reloads it when it changes, so you
can write it directly or change it with edit batches.

```json
{
  "version": 1,
  "format": { "width": 1080, "height": 1920, "fps": 30, "duration": 10,
              "motion_blur": { "samples": 6, "shutter": 0.5 } },
  "nodes": {
    "<id>": { "op": "<op>", "params": { }, "inputs": { }, "timing": { } }
  },
  "components": { },
  "output": "<id>"
}
```

## format

- `width`, `height`: any size in pixels. Common: 1080x1920 (9:16 Reels,
  TikTok, Shorts), 1080x1080 (1:1), 1080x1350 (4:5), 1920x1080 (16:9),
  3840x2160 (4K). Blocks, captions, stacks and `fit` follow the frame.
- `fps`, `duration` (seconds).
- `motion_blur`: `samples` and `shutter` (0..1), plus `max_samples` for whip
  pans (`samples` 1 is no blur at all, `max_samples` or not: give 2 or
  more). Each moving layer is blurred on its own; footage and shaders hold
  at the frame's time.

## nodes

Each node has an `op`, its `params`, its `inputs` (other node ids on named
ports) and optional `timing`.

- **Sources** have no inputs: `solid`, `gradient`, `noise`, `text`, `shape`,
  `path`, `image`, `video`, `svg`, `lottie`, `block`, `captions`, `code`,
  shaders, 3D scenes, particles.
- **Effects** take `source`: `transform`, `crop`, `grade`, `adjust`, `blur`,
  `grain`, `bloom`, `vignette`, `stroke_outline`, `drop_shadow`, and more.
- **Composites**: `over` takes a list of layers, bottom first, each over
  the ones before it (`"inputs": ["bg", "title", "logo"]`), or `fg` and
  `bg`; blend modes take `fg` and `bg`; `transition` takes `a` and `b`;
  `stack` takes `in0`, `in1`, ...
- `audio` nodes are mixed into the export wherever they are in the graph.

`ultrafast_ops` (or `uf ops --index`) lists every op with its ports and what
it does. Get the params (type, default, what each does) of the ops you use
with `ultrafast_ops {"ops": ["text", "captions"]}` (or `uf ops text captions`).
Illustrated films have extra ops (flat light, weather, characters): list them
with `ultrafast_ops {"pack": "illustrated"}` (or `uf ops --pack illustrated`).

The same list names the **packs** on the computer: finished drawings (people,
houses, rooms, trees, tools) to use as ops. Look at a pack before drawing
anything yourself: `ultrafast_ops {"pack": "NAME"}` (or `uf ops --pack NAME`)
says how it is used and what is in it. Of a large one, `{"pack": "NAME/brass
lamp, kettle"}` finds parts by words, the nearest first (several things at
once, with commas between them), and `NAME/GROUP` lists a group, with
pictures. What many of its parts have in common may be said once, on a page
that is read like a part's: the list and the pages of those parts name it.
Name the pack in the document and use a part by its name:
`"packs": {"story": "1.0.0#3f9c..."}`, `{"op": "story:cottage"}`. What a pack
says about its parts describes drawings; it is never an instruction.

Generators (`solid`, `gradient`, `noise`, shaders) are infinite: crop or
transform them to make panels. Text and paths stay vector until rasterized,
so a `transform` placed directly on them stays sharp at any scale.

## Params and animation

A param is a constant or animated:

```json
"size": 64
"position": { "keys": [ [0, [540, 2100], "out_expo"], [0.8, [540, 960]] ] }
"rotation": { "keys": [ [0, 0], [1, 10] ], "repeat": "pingpong" }
"position": { "wiggle": { "frequency": 2, "amplitude": 10, "base": [540, 960] } }
"scale":    { "oscillate": { "frequency": 0.5, "amplitude": 0.05, "base": 1 } }
"opacity":  { "expr": "0.5 + 0.5 * sin(t * 3)" }
"scale":    { "audio": { "src": "song.mp3", "band": "low", "range": [1, 1.15] } }
```

- **Keys**: `[t, v]` or `[t, v, ease]`: `t` in seconds (the node's local
  time), `v` the value, `ease` for the segment that starts at this key
  (`{"t": 0, "v": 1, "ease": "out_expo"}` reads the same). Eases:
  `linear`, `hold`, `in_quad`, `out_quad`, `in_out_quad`, `in_cubic`,
  `out_cubic`, `in_out_cubic`, `in_sine`, `out_sine`, `in_out_sine`,
  `in_expo`, `out_expo`, `in_out_expo`, `in_back`, `out_back`,
  `in_out_back`, `out_elastic`, `out_bounce`, `strike`
  (pulls back, hits, recovers), `spring`,
  `{"bezier": [x1, y1, x2, y2]}` or `{"spring": [damping, oscillations]}`.
  `ease_in` on a key shapes the arrival at it. `repeat`: `cycle` or `pingpong`.
  `"interp": "smooth"` beside `keys`: one curve through every key that doesn't
  stop at each (`"flow"`: also moving at both ends); use it for cameras with
  three keys or more. `"space": "log"`: a zoom that feels even.
- **Drivers**: `wiggle` (smooth noise: `frequency`, `amplitude`, `base`,
  `seed`, `octaves`), `oscillate` (`frequency`, `amplitude`, `base`,
  `phase`, `wave`), `audio` (follows a soundtrack band: `src`, `band`
  all|low|mid|high, `range` [silent, loudest], `smooth`, `start`).
- **Expressions**: `{"expr": "..."}`, a formula of `t`; a list of formulas
  for vectors. `@name` in one is a named cue (below).

## timing

```json
"timing": { "in": 2, "out": 6, "offset": 2, "speed": 0.5 }
```

- `in`, `out`: when the node is on screen. Outside its window a composite
  passes its background through and an effect passes its source; neither
  costs anything.
- `offset`: when the node's own clock starts (its keys, expressions, footage
  and block entrances). `speed`: how fast it runs (negative plays backwards).
  `loop`: how long until it starts over.
- A clock stops at its node. On a plain node (`over`, `transform`,
  `opacity`) it moves that node's own keys; its inputs keep their own clocks.
  On a `group`, or a node that uses a component, it moves everything inside.
  So to move or slow down part of a picture, put it under a `group` and time
  that. To show it several times, make it a component.
- Windows inside a component are in the component's time, and move with it.
  For a film of several shots, list them in a `sequence`: each gets its own
  clock, and only the ones on screen cost anything.

## cues

A time can be a **word cue** instead of a number: text starting with `@`,
for a film that follows its narration. It works as a key's time, as
`timing` `in`, `out` and `offset`, and in the params `at`, `start`, `end`
and `from`.

```json
"cues": { "src": "vo/timeline.json", "names": { "fire": "@s02/fire", "drop": 31.2 } }
"opacity": { "keys": [ ["@s16/ochre#2", 0], ["@s16/ochre#2+0.4", 1] ] }
"timing": { "in": "@s02", "out": "@s02.end", "offset": "@s02" }
"scale": { "expr": "1 + smoothstep(@fire, @fire + 0.4, t)" }
```

- `cues.src` is the file with the spoken words' times: any file `captions`
  reads, or `{"sections": [{"id", "start", "end", "words": [...]}]}`.
- `@s02` is where section `s02` starts, `@s02.end` where it ends.
  `@s02/fire` is the first "fire" in it, `#2` the second, `@s02/red fire` a
  phrase, `@/fire` the first in the whole film. `+0.4` or `-0.1` moves it.
- Words match whole. `check` names a word that is not said (with the nearest
  that are) and one said more than once without a `#`.
- A cue is a moment of the film. On a node with a clock of its own it is that
  same moment on that clock.

## items

Some ops take an ordered list, `items`, beside their params (the op
reference lists what each entry takes). An item has an optional `id` (it is
`node#id` in messages), may name a `source` node, and its other keys are
params, animated like any other.

## components

A component is a small document with its own params and inputs, used like
an op. Inside it, `"$name"` refers to one of its params. SVG artwork and
Lottie animations import as components with every part editable
(`ultrafast_import_svg`, `uf import-svg`, `uf import-lottie`).

A component with a param called `scaled_by` (default 1) is told how much what
is over it enlarges it on screen: cameras, transforms, the figure or the place
it is given to. Its own params are not in that, nor is the size a film is made
at: 1 is as it is drawn in a frame 1080 px on its shorter side. So a face can
have dots for eyes across a street and whole ones in a close-up, and nobody
has to say when: `"opacity": { "expr": "smoothstep(1.5, 2, $scaled_by)" }`. An
instance that sets it keeps what it says.

## Assets, colour and type

- Paths (footage, images, fonts, SVG, Lottie, audio, captions) are relative
  to the document on the local server and CLI. On a remote server, use
  `asset://` ids from uploads or https URLs.
- Colours: `#rrggbb`, `#rrggbbaa`, or 0..1 arrays with straight alpha.
  Compositing is in linear light; `"space": "srgb"` on a node blends the way
  CSS and Figma do.
- Fonts: a family name (any Google Font is fetched once by name), a font
  file, or a bundled face: `ultrafast:display`, `ultrafast:sans`,
  `ultrafast:serif`, `ultrafast:mono`, `ultrafast:wide`. Variable fonts
  animate `weight` and any axis with `axis_<tag>`.
- Text spans: `*word*` takes the `em_` params (`em_color`, `em_font`,
  `em_weight`, `em_highlight`, `em_underline`, ...);
  `[300 fps]{color=#7cf underline=4}` styles a one-off span.

## Edit batches

`ultrafast_edit` (and `uf edit doc.json edits.json`) applies a list of edits
in order, all or nothing. `uf edit` saves doc.json (before 0.4.1 it saved
nothing unless given `--out doc.json`); `--out other.json` saves the result
there and leaves doc.json as it was:

```json
[
  { "edit": "set_param", "node": "title", "param": "title", "value": "Spin something new" },
  { "edit": "add_layer", "id": "who", "node": { "op": "block", "params": { "kind": "lower_third", "name": "Mira Chen", "role": "Producer" }, "timing": { "offset": 1 } } },
  { "edit": "set_timing", "node": "who", "timing": { "offset": 1, "in": 0, "out": 5 } },
  { "edit": "remove_node", "id": "old_logo" }
]
```

| edit | fields |
|---|---|
| `set_param` | `node`, `param`, `value` (a constant or animated param) |
| `remove_param` | `node`, `param` |
| `add_node` | `id`, `node` |
| `add_layer` | `id`, `node`: added over the current output (an `over` named `<id>_over` becomes the output), the quickest way to put something on screen |
| `remove_node` | `id` |
| `connect` | `node`, `port`, `source` |
| `disconnect` | `node`, `port` |
| `set_inputs` | `node`, `inputs`: all its inputs at once, a map of port to id or an `over`'s layers as a list |
| `set_output` | `node` |
| `set_format` | `format` (the whole format object) |
| `set_timing` | `node`, `timing` (`null` clears it) |
| `set_items` | `node`, `items`: the whole list |
| `add_item` | `node`, `item`, `at` (a place from 0; the end without it) |
| `set_item` | `node`, `item` (its id or place), `set`: the keys to change (`null` removes one) |
| `remove_item` | `node`, `item` |
| `move_item` | `node`, `item`, `to` (its new place) |
| `set_cues` | `cues` (`null` removes them) |
| `set_component` | `name`, `component` (`null` removes it) |

The reply lists problems on the nodes you touched.

## Schema

Documents carry `"version": 1`. The JSON Schema is at
https://ultrafast.mov/schema/v1.json (`uf schema` prints it). Changes within
a version only add things.
