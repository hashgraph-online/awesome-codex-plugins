# The 3D scene - the default look

Shared by `content-image-create` and `content-video-create`. The post's claim is built as a small set of solid objects, lit and photographed like a product shot: thick shapes with rounded edges, soft shadows, clear colors, words printed on the objects themselves.

Use flat drawing for a product workflow explained as a visual article, a chart whose lengths are read exactly, a long piece of code, and a user or brand that asks for flat. A third dimension never carries a quantity.

## From the claim to the objects

Find what the claim does, and let a physical fact show it. The object is the argument, not an ornament beside it.

| The claim | What it can be as objects |
| --- | --- |
| This is open, that is closed | Clear boxes with things inside, next to a solid block |
| Much is removed, little is left | A tall stack and a short one, each slab carrying its line |
| This rests on that | Objects standing on a base that carries its own name |
| It passes through a place, readable or not | A thing that travels, bare or inside a shut case |
| Two sides, different in kind | Two materials under the same light |
| It happens in steps | A staircase, or one thing at successive places |

- Test: cover every word. The scene alone still says that the two sides differ, and how.
- Each named item gets an object that says what it is: a device, a window, a tool, a container. A ball, a ring or a cone chosen because it looks good is decoration, and it is replaced.
- Build objects from a handful of rounded boxes, cylinders and extruded outlines. At feed size a silhouette and one detail are enough. A real product's logo or exact case is not modelled.
- The number of objects means something to the viewer. When the count is only illustrative, as in a stack that stands for "many", the report says so.
- Five to twelve objects hold in one frame. More than that is grouped or cut.

## Light, material, color

- One warm key light from above and to the side, a weak sky fill, and a soft studio environment for reflections. Shadows fall on the ground and on the objects below, and are tinted with the ground's color, never gray.
- The ground is one saturated or pastel color with a gentle vertical gradient, and no horizon line: the floor takes only the shadow. It differs between posts published near each other.
- Edges are rounded everywhere. A sharp edge catches no light and looks unfinished.
- Two or three materials in a picture: satin plastic for most things, clear glass for what may be looked into, a matte dark body for what may not.
- Dark bodies need less reflection than light ones, or the studio light turns them gray. Tone mapping that keeps hue is chosen over a filmic curve, which washes bright colors out.
- Glass is drawn as a thin, faint body with reflections. Physically bent light distorts the thing inside, and a strong tint drains its color.
- Four to six object colors, plus the dark body and white. A color that marks a kind of thing marks it everywhere.

## Words

- The headline is ordinary page text above the scene: sharp, and measured like any other text.
- Labels are printed on flat faces turned to the camera, on a plate of their own when the object is small. They move and tilt with the object, up to about 10 degrees.
- A label is drawn at least at twice the size it will have on screen, after the fonts have loaded. Measure it against its plate and keep padding on both sides; a label wider than its plate is cut off without any error.
- The size floors of `visual-rules.md` are measured on the rendered picture, because distance makes the rear row smaller than the front one.

## The camera

- A long lens, 24 to 30 degrees of view, slightly above the scene. A wide lens bends the labels.
- **The framing is calculated, not guessed.** Take the box that holds everything in the shot, take the free rectangle left by the headline and the margins, and solve for the distance and the shift that put one inside the other. Each shape of frame and each beat gets its own rectangle. A camera placed by eye puts an object under the headline in one of the two shapes nearly every time.
- The tall frame is arranged again: more rows and fewer objects in each, or the two sides brought closer. It is not the wide scene seen from further away.

## Building it

Three.js, or the 3D library the project already has, in the isolated temporary folder. Read the installed version's own examples before using a material or a shadow type. The finished page must open from disk by itself, so the code is bundled into one plain script beside it; module files do not load from a local page. `source/` holds the readable scene file, the bundle and the fonts.

Render with the machine's graphics card where the headless browser allows it, at 1.5 to 2 times the pixel size, and scale down. When no graphics support is available, software rendering works for a still and is slow for a film: measure, then say so.

## How it fails

- A pretty render beside the claim: objects that would suit any other post.
- A gray veil over everything: too much reflection, or the filmic curve.
- A horizon line cutting the frame behind the objects.
- A shadow with a straight cut: the light's shadow area is smaller than the scene. Or a shadow of something that already left the frame: move it further away, or hide it.
- Floating labels that do not belong to a surface.
- Everything chrome, glass and neon. The scene is a set of well-made toys, not a showroom.
