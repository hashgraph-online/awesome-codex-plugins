# Rendering - the page, the two frames, and the checks

This skill ships no program. The agent writes the page and whatever drives the browser on this machine, in the session's temporary area, and only the page and its assets go into `source/`.

## Picking the tool

Use what is already there, in this order: a browser automation library the machine has, a browser tool the agent itself has, the installed browser's own headless screenshot mode. If a library has to be installed, it goes into an isolated temporary folder and drives the browser that is already installed. Never add a dependency to the user's project for a picture.

The browser renders any layout it can display. A converter that turns markup into an image without a browser supports a subset of CSS and drops the rest without a word, so it is used only where the project already runs on one.

## The page

- One page per picture set, each frame a fixed box of its exact pixel size. The page is rendered at a device scale of 1, so a CSS pixel is a file pixel. A larger master, when the user wants one, is the same page at scale 2.
- Everything is local: fonts as files beside the page with their declared faces, images as files. A network font that arrives late or not at all changes every line break. A system font is fine for a picture rendered once on this machine, and is named in the report because another machine will substitute it.
- The frame clips nothing by accident. During the build leave overflow visible, so a spill is seen; hide it only where the bleed is designed.
- A container that positions children absolutely is itself positioned, or the children fly to the page's corner.
- Columns and rows follow the number of items in the data, never a number typed separately.
- Lay out with flex and grid and let text take its own height. Absolute coordinates are for drawn figures, where they belong in one SVG with its own coordinate system. A line that connects two boxes ends at their measured edges.
- Code keeps its own spacing, its line breaks are placed by hand, and its special characters are escaped. Ligatures are off, because a merged pair of characters is not what the reader has to type.
- A 3D scene exposes when it is drawn, and the capture waits for that as it waits for the fonts. The still may be the film's last frame, when the film ends on the whole scene.
- Anything random is seeded, so a second render gives the same picture.

## Capturing

Wait for the fonts to report ready and for every image to be decoded, then one more frame, then capture the frame element rather than the window. A fixed pause is a guess that fails on a slow machine.

The horizontal and the vertical are two captures of two arrangements. Both come from the same list of facts, so a correction to a fact reaches both.

## The vertical frame

Feeds crop a tall picture to 4:5 or to a square from the middle, and full-screen players cover its top and bottom with their own buttons. So:

- What the claim depends on lives in the middle 900 x 1125, which leaves about 237 pixels above and below.
- Those two outer bands are still designed. They carry the ground, the continuation of the figure, the source line: things whose loss costs nothing.
- No line of text is cut by the 4:5 edge. A line is wholly inside the middle band or wholly outside it; half a line at the edge makes the crop look like an accident.
- Stack what stood side by side. A wide figure is turned, not shrunk: a path that ran left to right runs top to bottom.

## Checks on the page, before looking

Measured in the browser, where the numbers are exact:

- Every text element's box lies inside its frame, and its content is no wider or taller than the box.
- No two text boxes that are not parent and child intersect.
- The smallest computed type size meets the floor in `visual-rules.md` for its role.
- Every text's face is the one asked for, and covers every character used.
- In the vertical, elements the claim depends on lie inside the middle band.

## Checks on the file

- The pixel size is read from the file, not from the request.
- The image is opened and looked at. A blank or half-loaded page passes every size check.
- It is looked at again at 360 pixels wide, and the tall one once more cropped to 4:5.
- It is RGB without transparency, because a feed puts its own color behind transparent pixels.

When a check fails by a little, the fix is small: tighten, nudge, shorten a phrase. Failing by a lot means the arrangement is wrong, and shrinking everything to fit is the one repair that is never right.
