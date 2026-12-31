# Illustrated films

Flat drawn worlds: people and animals that act, lit scenes, weather, cameras
with depth. Start from the template and change it, instead of writing a film
from nothing: `uf new illustrated film.json` (three shots: a cottage in the
snow, a room by the fire, a cut-in). Its nodes come a line each, shot by shot;
its drawings are components at the end of the file (person, stone, log, pine,
tree, lantern, jug, cat and more): use them by name without reading them,
recolor them by their `params`, draw your own beside them. `person` takes
skin, hair, cloth, trim, legs, shoes (and `*_far` for the far side).

The ops are in their own set: `uf ops --pack illustrated` (one line each), then
`uf ops rig snap toon camera2d` for the params of the ones you use.

If a pack of drawings is on the computer (`uf ops --index` names it), start
there: `uf ops --pack NAME`. A room or a place of it with people in its
`people` input is the quickest good shot, and its people take the poses, `do`
lines and `snap` below.

## A shot

```json
"world":  { "op": "scene2d", "items": [
  { "source": "sky",    "parallax": 0.05 },
  { "source": "hills",  "parallax": 0.3 },
  { "source": "street", "parallax": 1 },
  { "source": "fence",  "parallax": 1.4 } ] },
"lit":    { "op": "toon", "inputs": { "source": "world" }, "params": { "mood": "golden", "angle": -140 } },
"cam":    { "op": "camera2d", "inputs": { "scene": "lit" }, "params": {
  "look": { "keys": [[0, [900, 560], "in_out_sine"], [4, [1040, 590]]] },
  "zoom": { "keys": [[0, 1, "in_out_sine"], [4, 1.14]] }, "drift": 4, "haze": "#c9b48e" } },
"shot":   { "op": "over", "inputs": ["cam", "snow_near"] },
"film":   { "op": "sequence", "items": [
  { "id": "street", "source": "shot", "duration": 4 },
  { "id": "face", "source": "cam_close", "duration": 2, "from": 4 } ] }
```

- **Depth**: 1 is where the subject stands; 0.05 sky, 0.3 far, 1.2 to 1.5 in
  front. Everything people touch goes in the subject's layer. On a layer of
  depth p, the point in the middle of the picture is M + p × (look − M), where
  M is the frame's middle: place near and far things around that.
- **A cut-in is one more `camera2d` on the same scene.** `from` is what the
  shot's clock reads when it starts, so the action goes on. Give it the same
  `haze`, or the colors change at the cut.
- **Keep the camera alive**: a slow eased push, or `drift`. A new picture every
  two to three seconds; a hold longer than that reads as a still.
- **Weather at two or three depths**: `snowfall`, `rain` behind, between and in
  front of the layers (small and slow far away, big and soft near).

## Draw flat, light with `toon`

Draw each shape once, in its plain color. `toon` adds the lit and the shaded
edge, and keeps them on the right side as things turn. Never draw shading by
hand.

- `mood` sets how colors split (day, morning, golden, dusk, fire, cave, night).
  `kind: "point"` with `light` at the fire and `flicker` lights a room.
- Pieces of one limb share a `limb` name, so no line shows at the joint.
- `toon: false` on eyes, windows, small dark details. `tones` sets a shape's
  three colors by hand.
- `texture` (mottle, grain, weave, hatch, fur, ...) keeps big shapes from
  looking empty. A wall, a floor and a sky each need something on them.
- `light_pool` under every lamp and fire; `cast_shadow` or a soft ellipse under
  everything that stands.
- Night falls on a whole scene with `relight` (animate `amount`).

## People and animals

A `rig` is drawn once, standing, feet at (0, 0), facing right. Items are its
bones, back to front, then its poses, then what it does.

```json
{ "id": "arm_near", "parent": "torso", "pivot": [0, -252], "source": "arm", "swing": -24 },
{ "id": "fore_near", "parent": "arm_near", "pivot": [0, -198], "tip": [0, -152], "source": "fore" },
{ "id": "hand_near", "parent": "fore_near", "pivot": [0, -152], "tip": [1, -142], "source": "hand", "with": "fist" },
{ "id": "thigh_near", "parent": "hips", "pivot": [0, -162], "leg": "near", "source": "thigh" },
{ "id": "skirt", "parent": "hips", "pivot": [0, -168], "source": "skirt", "drape": 1 },
{ "pose": "stand", "arm_near": 6, "fore_near": -16, "thigh_near": -4, "thigh_far": 5 }
```

- Names `arm_near`, `arm_far` and `leg` on the thighs are how it finds its
  limbs. A hand's `tip` is its palm; `with` is its fist.
- Drawn under the head (a collar or a hood lies on it), an arm that goes up
  would pass behind that: draw it again after the head, on a bone with
  `raised` (`{ "id": "arm_over", "parent": "arm_near", "pivot": [0, -252],
  "source": "arm", "raised": "arm_near" }`); it shows only while the arm is up.
- `drape: 1` on skirts, robes, cloaks; `hang` on swords and braids; `lag` on
  tails and hair. Give what hangs its `tip` (its end): sitting, crouching or
  bowing, long cloth then lies on the ground and a sword (`hang: 1`) turns up.
- A stick or staff in a hand: its own bone, its `tip` its foot, `stands: true`.
  When its owner sits down it slides up through the hand, not into the ground.
- Walk with `gait: "walk"` and `travel` in px, and leave `stride` out: it steps
  as fast as it goes, as people do (about two steps a second at a usual pace,
  slower and shorter steps slowly), its arms swing against its legs, its body
  rises and falls and leans into its pace, and feet stay where they land. A
  usual walk is about 0.75 of the figure's height of `travel` a second (1.3
  m/s); a slow one half that. Much slower looks like creeping, faster like it
  should run (`gait: "run"`). Ease `travel` where it sets off and stops
  (`in_out_sine`); stopped anywhere, it finishes its step and stands. Keys from
  0 at full speed: it is shown already walking. Don't move a walking figure
  with `position` keys. `tall` (metres) makes a child step quicker.
- A walking figure carrying something: stick the thing to its hand with `snap`
  (below), or pose the arm to hold it (`pose_hold`): an arm that holds, reaches
  or is posed to doesn't swing.
- Still: `pose_stand: 1`. Alive: `breathe`, `blink`, `talk` (0..1), `look` at a
  point.
- Loose: `wrist_near: 1` and `wrist_far: 1` have a hand come a little after its
  arm, go past where that stops and settle, its fingers with it, but not while
  it has something. Held up, it isn't quite still as the figure breathes. A
  `hand` on such an arm bends at its wrist, and its forearm goes on into the
  arm. `elbows: "loose"` keeps the elbow behind a hand at the chest or in a lap.
- A hand that reaches too far makes the body lean, and bend its knees for low
  things. `lean: 0` turns that off.

### What it does

One line each. `at` is the moment that counts; the body gets there by then
(`before`) and back (`after`). `to` is a point, [x, y] or a name.

| line | at | to |
|---|---|---|
| `{"do": "sit", "at": 2, "until": 6, "to": "stool.top"}` | touches the seat | the top of the seat, a thigh behind its feet (without `at`: sits from the start; `at: 0` sits down at 0, settling as it lands) |
| `{"do": "pick_up", "at": 1.1, "what": "log.grip"}` | has it | where the thing lies |
| `{"do": "bring", "at": 2, "until": 5, "to": "mouth"}` | it is there | a point, of itself or of another; `by` names the point of what it has that goes there (`"by": "tip"`), `turn` is how far it is turned there from upright (degrees; left out, as such a thing is used), `shift` keeps it px off, by a formula if it stirs or saws there (`{"expr": ["26 * cos(t * 6)", "6 * sin(t * 6)"]}`), `along` 0..1 is where on a line it goes (a table's top) |
| `{"do": "put_down", "at": 4, "to": "table.top"}` | lets go | where the hand leaves it |
| `{"do": "throw", "at": 3, "to": [1100, 560], "lands": 3.6}` | leaves the hand | where it lands; `how: "under"` tosses it |
| `{"do": "startle", "at": 2, "to": [900, 800]}` | off the ground | what startles it; `size` 0.2 only flinches, 1 jumps back and stays there |
| `{"do": "climb", "at": 1, "until": 5, "to": [820, 240], "rungs": 46}` | hops on | the highest hold; stand it right in front (a second climb goes on from there) |
| `{"do": "crouch", "at": 2, "until": 3}` | is down | |

- `what` sticks the thing to the hand until it is put down, thrown, or another
  figure picks it up. `arm`: near (default), far or both (`apart`: px between
  the hands). The hand gets to the thing by `at`, so nothing jumps. What it has
  it can `pick_up` with its other hand, or with both: the thing goes over there.
  `put_down` and `throw` go by the hand that has it.
- The lines go with the figure into every shot. A shot may leave the thing out
  if it doesn't show the figure go to it; `check` says from when to when it does.
- A pack person takes these lines as `items` of its node.
- Seated, its hands rest on its legs unless its arms are posed or told to do
  something (`pose_arms_up`, crossed arms, an arm turned or bent). On a seat
  higher than its legs reach (a tall stool, a chair for a child) its feet hang;
  `dangle: 1` swings its legs there, `turn_shin_near` one of them.
- A pose with `yields: true` (a hand made ready for a broom) gives way to what
  else turns that arm; mark how it stands with `rest: true`, so that nothing
  gives way to that. One with `idle: true` is only of a figure that has nothing
  to do (a baby drawn sitting): with a `do` line it stands up as others do.
- A pose with a hand at the face (a chin on a fist, a finger on the lips) says so,
  `near_on: "head"` (or `far_on`): that hand goes along as the head nods or looks
  up, and whatever else of the figure the bone it names is moved by.
- An arm that lies on a table the figure sits behind: draw the figure with
  `layer: 1` (all but its near arm), the table, then the same figure with
  `layer: 2` (that arm and what it has).

### Things made to be held

Let a component say how it is held, and every figure holds it right with no
numbers: `"held"` is the word (`cup`, `bag`, `staff`, `page`, `tray`, `load`,
`pen`, `tool`, `shield`), its point `grip` is where the hand has it, with the
`angle` the thumb points along it as drawn (-90 is up), `grip_far` is for the
second hand, and `mouth`, `lip`, `tip` and `foot` are what goes somewhere.

```json
"mug": { "held": "cup", "output": "art", "nodes": { "art": { "op": "path", "params": { "d": "..." } } },
         "points": { "grip": { "at": [22, -30], "angle": -90 }, "mouth": [-14, -56], "foot": [0, 0] } }
```

- A cup, a tray, a page or a staff stays upright as the arm moves: the wrist
  turns for it. `tilt_near` and `tilt_far` on the figure lean it. A tool turns
  with the hand; a pen lies in the fingers. A tool that points down (`aim_near`)
  is had the other way round, thumb up: a ladle in a pot, but never one with a
  point `edge` (a knife, a saw).
- Such a thing stays the way round it is as it is passed on, put down and taken
  up again: who faces the other way has it by its other side. It turns round with
  who has it; a page, a shield and what has its handle at its side (a jug) also as
  somebody else takes it.
- Brought somewhere, it knows how: a cup tips at a mouth, a jug by its `lip`
  over what it fills, a pen leans on the page, a spoon goes to its holder's
  mouth from the front.
- A staff stands on the ground beside its holder, walking or sitting down.
- A bag that hangs lower than its hand is high has the elbow bend: its `foot`
  is on the ground, not in it.
- `"to": "man.hand_near"` in `snap` gives it to a hand. A figure that is a
  component takes it better as an input, drawn in its own place under the
  fingers: a bone `{ "id": "in_near", "slot": "hand_near", "source": "$holds" }`
  just before the hand's. What is stuck to that point is drawn there too, not
  in your layers, from when the fingers close on it until they open again; a
  fade or a tint of its own goes along. A shape you cut by, and what you blend
  or blur by itself, stays in your layers.
- The figure's setting called `cup_near` (`pen_near`, `tool_far`) is 1 while it
  has such a thing, and a moment longer once it is put down: a `with` or a pose
  on it closes the fingers the right way.
  A finer word goes after a dot: `"held": "cup.mug"` is held as a cup, and
  `mug_near` is 1 too, for a figure whose fingers go through a mug's ear. With a
  bone or a point of that name, the thing is there and not in the palm. What is
  had so by a handle at its side (`cup.handle`) has that to the hand, whichever
  side it is drawn at. Of who faces us the bone of the hand on the right says
  `"mirrored": true`: its handle is to that hand, too.
  `staff.stick` is a stick to walk with: seen from the side, who walks sets it
  down with the foot of the other side and goes past it, the hand with it. Any
  other `staff` is carried along upright.
  `has_near` and `has_far` are 1 while that hand has anything, whatever its word.
- A thing is told, too, by settings it has: `in_hand` is 1 while a hand has it (a
  bucket's handle goes up), `turned_by` the degrees that turns it (what a jug
  pours still falls straight down), `mirrored` 1 where it is seen so.

## Things that touch

`snap` lines stick a point of one thing to a point of another; `touch` lines
only check. Use them for everything a hand, foot or seat meets. A `transform`
is stuck by its `anchor`: put the anchor where it is held.

```json
"holds": { "op": "snap", "items": [
  { "what": "man#hand_near", "to": "flail.grip" },
  { "what": "man#hand_far",  "to": "flail.butt" },
  { "what": "glow.center",   "to": "lamp.flame" } ] }
```

A thing stuck to a hand from a moment (`"what": "cake_at", "to":
"woman.hand_near", "from": 1`) is reached for by that hand, which gets to it by
then; and the hand brings it to where the next line puts it (a place, or
`table.top`), so it never jumps from one to the other. Don't aim the arm at the
thing with numbers, and leave `before` out (it floats the thing there). A
reach the arm is told while it holds something brings the point the thing
hangs from.

With `turn`, a thing stuck to a flipped figure's point is flipped with it:
draw what a person holds or wears for one facing right, and it faces the way
they do.

A thing in the far hand alone goes under its figure in their `over`: the body
hides that hand, and drawn over the body the thing floats in front of it with
no hand on it (`check` says so).

Two hands on one tool: animate the tool, stick both hands to it. The arms,
the lean and the knees follow. At the top of a swing keep the hands below the
chin and let the tool go over the head: raised arms hide the face.

Draw that tool in front of its figure, or the body hides the handle when the
figure bends. Then draw a small closed fist on the tool at each grip, in the
skin's color (a `path` in the tool's own component), or the handle covers half
of each hand. A `motion_blur` `shutter` of 0.3 to 0.35 keeps a fast handle whole.

The body follows the hands, so a tool that whips from the top to the blow in a
few frames snaps the figure from upright to bent and smears its face. Give the
downswing about half a second: ease it in (`in_sine`) while it bends the body,
and whip only the last quarter. Then look at the frame of each blow: the tool
lands on what it strikes, or move the figure.

## Hands close up

A person's own hands are fine across a room. A hand bigger than about 60 px
(typing, pressing a key, a pinch, a phone) is a `hand` node: a hand in
millimetres posed by its joints, turned and seen as the camera sees it, drawn
as one shape under the shot's `toon` (fingers never come loose from the palm,
lines where fingers touch, nails that face the camera).

```json
"rh": { "op": "hand", "params": { "side": "right", "size": 2.2, "skin": "#d39b78",
        "position": [700, 900], "yaw": 200, "pitch": 30, "pose": "type",
        "sleeve": "#efe8da", "cuff": "#e2d9c6" },
  "items": [
    { "touch": "index", "at": 0.42, "to": [612, 1040] },
    { "touch": "middle", "at": 0.71, "to": [655, 1032] },
    { "pose": "rest", "at": 1.4, "take": 0.3 } ] }
```

- `size` is px a millimetre: a hand is about 180 mm long. `yaw`, `pitch` and
  `roll` all 0: the fingers point right and the back of the hand faces the
  camera; yaw turns it on the screen, pitch tips the fingers into the picture,
  roll 180 shows the palm. Try a few views in one `uf sheet` before you animate.
- `position` puts its `point`: the wrist, or `palm`, `grip`, `pen` or a
  fingertip.
  A `snap` line holds it on a named point and takes it from one to the next:
  `{"what": "rh.position", "to": "machine.key_t", "from": 1.2}` with
  `"point": "index"` puts the index on that key.
- Poses: rest, type, point, press, flat, grip, fist, pinch, write, hold, open.
  To show something: together (flat, the fingers side by side: palms joined, a
  hand held out to stop), thumb_up, two, three, four, ok.
  A `pose` item reaches its pose by `at`. A finger's own param bends it further
  (`"index": 0.5`) or gives its angles.
- A hand the shot is about, seen close: `"folds": true`. It has a line wherever
  one part of it is over another (round each finger, its end, the thumb),
  nothing shows between closed fingers, and a closed hand's thumb lies across
  them with its nail out.
- Typing is a `touch` for each key: the hand moves so the finger, pressed,
  lands on the key at that moment. A careful typist strikes 3 or 4 keys a
  second, a fast one 6 to 8. `tap` presses a finger where the hand is.
- `reach` bends one finger onto a point while the hand stays: fingers resting
  on their keys, a thumb on a phone's screen.
- A thing in the hand: two `hand` nodes alike but for `layer` (`behind`, then
  the thing, then `in_front`: the thumb by default).
- Its points hold things as it moves: the names `point` takes (`wrist`,
  `palm`, `grip`, `pen`, a fingertip). `{"what": "marker", "to": "rh.grip",
  "turn": true}` keeps a marker in the fist and turns it with the hand: drawn
  along +x, its +x end comes out on the thumb's side. With `turn`, the wrist and
  palm face along the hand, a fingertip the way its finger points. A person's
  forearm meets the hand at `rh.wrist`.
- Writing is `"pose": "write"` with the pen stuck to `rh.pen` the same way: it
  lies on the index's knuckle, its tip past the fingers. A right hand at a page
  is `"yaw": 215` with `roll` 25 to 50; `"point": "pen"` moves it by the pen.
- `sleeve` and `cuff` draw a plain sleeve that runs on past the elbow and out
  of the frame; draw your own (lace, buttons) in mm with the wrist at (0, 0)
  and the forearm toward -x, long enough to leave the frame, and give it as the
  `sleeve` input. Never a bare forearm running to the frame's edge.
- Look at every moment a fingertip meets something at full size, and a strip
  of frames around it: fingertips on the key at the hit, no finger floating.

## Again and again

- `"repeat": "cycle"` on keys starts them over: one blow, one step, one turn.
- Two of a kind: make it a component, use it twice, and give the second
  `"timing": {"offset": -0.5}` so they don't move as one.
- Chaff, sparks, spray at every hit: one `particles` with `rate` keyed in the
  same cycle (`[[0, 0, "hold"], [0.44, 900, "hold"], [0.48, 0, "hold"], [1, 0]]`).

## Check before you look

- `uf check film.json --no-gpu` says which hand misses what, when, and by how
  many px, what jumps as it changes hands, and which walk steps too fast or
  too slowly for its speed. Fix those first. (Without `--no-gpu` it also tries
  shaders and files.)
- Then one `uf sheet` of the shot, then single frames where something moves
  fast. Look at faces, hands and feet close up.
- `uf review film.json` before the final render.

## Mistakes to avoid

- A person standing in front of a blank wall. Give every layer something: a
  texture, a prop, a light.
- Everyone upright and still. Give each figure something to do, and a reason to
  look somewhere (`look`).
- Moving an arm by hand to meet a thing. Use `do` or `snap`.
- A `stride` on a walk: it makes the steps too quick or too slow for the
  speed. Leave it out.
- A hand over the face at the peak of a swing. Look at the peak frame.
- Two tools, or a tool and a person, crossing as they pass. Look at the moment
  they are closest.
- `ease` on the last key (it does nothing; `check` says so).
