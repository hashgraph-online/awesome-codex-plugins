# Drawing the letters and making them vector shapes

## Four ways to get the letters

Use what the host has. A round may mix them.

| Way | Good for | Watch for |
| --- | --- | --- |
| Drawn by an image model | the widest range of kinds, joined and nested letters, scripts | spelling, uneven weights, small debris; the result is a picture and has to be traced |
| Outlines of a licensed font | exact, even, fast | looks typed. The outlines themselves have to change, or it is a font sample |
| Built from shapes as paths | modular, squared, circular and multi-line lettering | stiff curves, optical mistakes: round letters need to be slightly taller than flat ones |
| An exact effect computed on clean lettering | overlap, dots, level fills, weight that grows evenly, equal gaps | seams between letters, letters welded by accident |

An image model draws an idea of the letter well and an exact rule badly. When the idea is a rule (one level line, an even gap, every crossing inverted), first get a clean lettering with free-standing letters and no effect, then compute the rule on it.

## The brief for one drawing

Each variant gets its own brief, written from zero. A brief that says "the same, but" returns the same. It contains, in this order:

1. **The text.** The name, then its letters spelled out one by one with their number, and that nothing else is written.
2. **The use and the mood,** in one line.
3. **The letters,** in drawing terms: weight, width, contrast, how strokes end, how round shapes are built, capitals or lowercase. A font's name says less than these words and invites a copy.
4. **The one idea:** which letters it touches, what happens to them, and that everything else stays normal and complete.
5. **The layout:** the rows and what stands in each, equal row widths when it is a block, a level baseline, letters free-standing or touching.
6. **The finish:** repeated letters drawn the same, even spacing, straight edges, crisp borders.
7. **What must not appear:** figures, things, symbols, frames, extra words, texture, and the looks the tone rules out, each by name.
8. **The medium:** the two pure colors, flat, and an empty margin on all sides so that nothing is cut off.

Run the drawings side by side in the background within the host's limits. A finished one is not drawn again, a failed one is tried once more, and a limit or a lost login stops the whole queue.

Check early: open the first few before the rest finish. When they share a fault (all too similar, all too decorated), stop the queue and correct the brief.

## Exact effects

Work on a large bitmap of the clean lettering, at least 4000 pixels wide, or on the outlines directly. The distance from each point to the nearest edge of the letter gives most of what is needed: heavier, lighter, outline, inner line, even gap, soft corner.

- **Weight.** Move the edge by a distance that changes along the word. Widen the gaps by the same amount, or the heavy letters close up.
- **Width.** Changing the width of a whole letter changes its stems. Correct the weight afterwards, or draw the wide and narrow letters as separate drawings.
- **Overlap.** Move the letters together by one constant amount, then turn the ground color on wherever an odd or even number of them lies. Look at every pair of straight stems.
- **Dots.** Set the smallest dot by what survives at 180 pixels wide. When the word disappears in the middle, enlarge the smallest dot.
- **Soft joins** between neighbors grow out of control on heavy letters. Keep the join small and look above the cap line and below the baseline for bumps.
- **Pieces per letter.** Work on each letter alone where the effect belongs to the letter, so that a neighbor does not leave a seam.

A mix of two very different typefaces, halfway between their shapes, looks melted. Blend only weights or widths of one design.

## From picture to SVG

- Enlarge the picture smoothly before tracing: three to four times its size, to at least 6000 pixels of word width.
- Place the border between the two colors in the middle. A border moved toward the light color thins every stroke and deletes hairlines. When a drawing has hairlines, trace it at two positions and compare both with the drawing.
- Straight runs become exact straight lines, level edges share one height, corners stay sharp. Curves are fitted only between them, with as few points as hold the shape.
- Remove specks smaller than the smallest wanted detail. In a dotted design, that detail is a dot.
- One filled shape or a few, in one color. Counters are real holes, never patches of the ground color laid on top: those show as soon as the ground changes.
- The view box fits the lettering with an even margin. No fixed ground, picture, live text, filter, style sheet, script or outside link inside.

## Proof that nothing was lost

Render the SVG at the drawing's size and compare the two.

| Check | Passes when |
| --- | --- |
| Difference | Pixels that differ, counted against the lettering's area, stay under 2%, or under 4% for thin lettering, where the edge is a large part of the area. Everything above 2% is also compared side by side |
| Parts and holes | The number of separate shapes and of holes is the same as in the drawing. Where it is not, the place is found and looked at: a removed speck, or two tips that touch or part by a hair, is harmless; a lost joint or a filled hole is not |
| Hairlines | Seen side by side at large size, no thin stroke is broken, missing or doubled |
| Edges | Enlarged four times, straight edges are straight and curves have no bumps |
| Color | One fill color in the whole file |
| Weight | Usually 3 to 30 KB, and up to 200 KB for a design made of dots. A plain lettering above that range holds too many points |

A drawing that keeps failing here is drawn again. Repairing points by hand costs more than a new drawing.

## Looking at the result

Make contact sheets of the final SVG files, three to four in a row, large enough to read every letter. Go through them in this order: spelling, then letters that turn into others, then broken or extra pieces, then tone, then repeats across the whole set. Then one sheet of all of them small.

Look at the sheet, not at the numbers. A lettering can pass every measurement and still read as a different word.
