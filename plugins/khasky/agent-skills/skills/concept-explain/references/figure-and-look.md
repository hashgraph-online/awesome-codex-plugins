# The figure and its look

One figure carries the explanation. Text around it names things and gives reasons; it does not replace what the figure fails to show.

## Which figure

| Subject | Figure |
| --- | --- |
| Everyday object, vessel, organ | The recognizable object cut open, with what moves inside it visible from the start |
| Machine whose parts move in depth | Solid parts at their true positions; thin stacked layers pulled apart along their axis |
| Machine that works in one plane | A flat section through that plane. Depth would only hide the cause |
| Data structure, algorithm | The structure as textbooks draw it, with one drawn part for each real element |
| Protocol, exchange between parties | The parties at fixed places and messages traveling between them along time |
| System in layers | One plane per responsibility, and the paths that cross them |
| Quantity, probability, trade-off | The quantity itself as area, count or position, with its expected value marked |
| Process in nature | The setting at an honest scale, with a note where scale was bent |

- Roles that differ get different outlines. Identical boxes force the reader to depend on labels.
- Counts are true: a capacity of eight has eight places.
- A limit is a visible thing, such as a rim, a gate or a line that is crossed, not a sentence under the figure.
- Scale bent for clarity is stated on the page together with the true value.
- Decoration that no step mentions is removed.

## Flat or solid

Use a third dimension when position in depth is part of the cause. Otherwise a flat figure is clearer, smaller and faster. A quantity is never encoded in depth.

A flat figure is inline SVG, or a canvas when there are many moving marks. A solid one uses a 3D library, installed in a temporary folder and bundled into the page, after reading the examples of the installed version. When the browser offers no 3D support, the page shows a still of the step with its labels instead of an empty box.

## Color and material

- Structure is neutral. One signal color marks the part the step is about. Further colors are used only for a state with a fixed meaning, such as stored, waiting or failed, and the same color means the same thing on every step.
- Color never carries a meaning alone; a shape, a word or a position repeats it.
- The lit and shaded sides of a solid differ clearly, and its top is not the color of the background. Two near-whites make a solid look flat.
- Parts out of focus move toward the background tone. Making them transparent shows what they should hide. Transparency is kept for glass and for inferred parts.
- Light and dark are each designed and each looked at. Text holds a contrast of at least 4.5 to 1 against what is behind it, in both.

## Labels

- One to three words, in the margin beside the figure, with a short line that ends on the part. The line crosses no other named part.
- A label names the thing at its end. A word placed at an arrow's head reads as "this way".
- Values sit next to what they measure, with units, in figures of equal width so they do not jump.
- The working of a rule, such as an input turned into a position, is shown beside the subject and not hidden in the caption.
- A label that does not fit is dropped or moved. It is never shrunk below the size of body text on a phone.

## Motion

- Everything moves as a function of the model's time, so any moment can be shown directly and looks the same each time.
- Order: what leaves, then what moves, then what arrives. Two things never share one place.
- Something that leaves goes to a place that means something. Fading out does not say "pushed off the end".
- What caused the change is still visible when the motion has stopped, because most readers look at the still.
- Draw a part once and move it. Rebuilding the figure each frame stutters, and on a phone it fails. Aim for 60 frames a second on an ordinary laptop, and report it when the figure falls short.
- With reduced motion, the page goes straight to each result.

## Camera

- The first frame shows the whole subject. A step about a small part moves closer, to about twice the size at most, and keeps the neighbor that the part acts on in view.
- The framing is calculated from the subject's bounds and the space left by the labels and controls, for each screen shape.
- The reader may turn a solid figure, and one action returns it. The direction of view never changes by itself in the middle of a comparison.

## How it fails

- Labeled boxes and arrows standing in for a real object.
- A closed, handsome exterior that hides the mechanism the page is about.
- The same view on every step, with the thing that changed too small to notice.
- A dashboard: readouts, cards and legends crowding out the figure. Two to four readouts are enough.
- Arrows crossing the values they point at.
- A glowing dark scene with gradients in which nothing is the subject.
