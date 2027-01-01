# Erase and expand (消除, 扩图)

Remove something from an image (passers-by, a sign, a stray object) and extend an image past its edges (a 9:16 frame made 16:9, or the other way, for a clip in another ratio, or room above a product for a headline). Most often for first frames: a first frame must already have the clip's ratio, and anything in it ends up in the video.

## Erase

Name what to remove by where it is and what it looks like, say what belongs behind it, and say that nothing else changes:

> Remove [the two people walking away in the background on the left] of Image 1. Fill the space where they were with what is behind them: [the same platform floor, wall, lights and pillars], in the same perspective. Change nothing else: [the main subject, her pose, face and clothes], the light and the colours stay exactly as they are.

Use a model whose "best for" covers editing an existing image, in the source's ratio. The model redraws the whole image, so check what should have stayed: compare the result with the source outside the erased area (side by side, or a difference image: `magick compare -fuzz 5% -metric AE source.png result.png diff.png`, after resizing both to one size). Faces, small text and fine patterns drift first. If they did, paste the source back over everything except the erased area, or ask again with that part named.

## Expand

Don't only ask for a wider image: the model then recomposes the whole frame, moving and resizing what was there. Put the source on a canvas of the new ratio first, with flat mid-grey where the new parts go, and ask the model to fill only the grey:

```sh
magick source.png -resize x<H> -background "#808080" -gravity center -extent <W>x<H> padded.png   # W:H is the new ratio
```

(`-gravity north` puts new space below, `south` above, and so on.)

> Image 1 is a frame with grey bands on the [left and right]. Fill only the grey bands, continuing the scene beyond the frame's edges: [what is out there: more of the platform on the left, more of the train on the right], in the same perspective, light and colours, so that no seam shows. Keep everything outside the grey bands exactly as it is. No new people, no grey left.

Ask for the same ratio as the padded canvas. Then paste the source back over the middle so those pixels are the original exactly (the model's copy is close, not identical):

```sh
magick result.png \( source.png -resize x<result height> \) -gravity center -composite final.png
```

Check the seams at the edges of the pasted part, that no grey is left, and that nothing new in the extended parts competes with the subject (people, text, a second light source).

Both on one image: erase first, then expand the erased image, and paste the erased image back, not the source (pasting the source would bring back what was erased).

What our test showed (2026-12-10, Nano Banana 3, 1K, a 9:16 frame of a woman running on a subway platform): asked to make it 16:9 from the frame alone, the model redrew the whole scene (the original area differed from the source more than the source shifted by 3 px does); from the grey canvas, the original area came back almost unchanged and the paste-back left no visible seam. Erasing the two passers-by behind her left the rest of the frame almost unchanged.
