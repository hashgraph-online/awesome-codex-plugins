# Storyboards (分镜)

A storyboard fixes what words leave vague in a multi-shot clip: where the camera is, how big each shot is, who stands where and which way they move, and the order of the cuts. It is for composition only. Who the people are comes from their character sheets (`sheets.md`); colour from a colour card.

## 1. Shot list first

Write the scene as a shot list before drawing anything, one row per shot: number, seconds, shot size, camera position and lens, what's in frame (who is where, doing what, moving which way), sound and lines, how it joins the shot before. The storyboard draws this table; the video prompt is written from it too.

Check it:

- The seconds add up to the clip length, within the model's longest clip (its catalog card).
- One side of the action: every camera stays on the same side of the line of action (the 180-degree rule), so nobody seems to swap direction between cuts.
- The first panel picks up from where the last clip ended; the last panel ends on a clean state for the next one.

A chat model writes a good first draft of the list from the script; the user should see it before any image is made: `scripts/tools.mjs board` gives a link where they read it as a storyboard, with the total seconds, and edit it.

## 2. Draw it rough, on purpose

One image, each panel in the clip's own ratio, so a composition drawn in a panel survives into the video. Landscape panels stack in a column; portrait (9:16) panels go side by side in a row, since a column of tall panels is taller than any ratio an image model makes (three 9:16 panels in a row fill a 16:9 image); many shots go in a grid. Pick a model whose "best for" covers readable text, at 1K or 1.5K: the drawing is rough, only the labels must read.

> A [3]-panel film storyboard, the panels [side by side, left to right / stacked top to bottom], each panel [9:16 / 16:9], the same ratio as the final video. Pencil line work with grey marker shading on off-white paper, deliberately rough. Every person is a stick figure with no face, no clothing detail and no accessories, showing only position and pose; objects are simple shapes. Red arrows only, for camera moves and the direction of action. Under each panel a small label: shot number, shot size, lens, seconds. Panel 1: [...] Panel 2: [...] Panel 3: [...] No colour, nothing photoreal, no other text.

Why rough: the video model reads every reference image whole. A storyboard with faces and costumes gives the character a second look that fights the character sheet. With stick figures the only thing it adds is composition, which no other image provides.

Check the image: the right number of panels in the right order, each panel's camera and positions as in the list, the action going the same way across cuts, labels legible. Fix one panel by editing the image (name the panel and the change), not by redrawing the whole board.

## 3. Use it in the clip

Pass the storyboard as a reference image with the character sheets (never as `--first`: the clip would open on a pencil drawing). In the prompt, give it one line and number the shots after its panels:

> Image 2 is the storyboard: follow its [3] panels in order for the camera position, shot size and where each person stands, one panel per shot, and take nothing else from it, not its pencil look, paper, grey, red arrows or labels. The final video is photoreal.
> Shot 1 (panel 1, 0-2 s): ...  Shot 2 (panel 2, 2-4 s): ...  Shot 3 (panel 3, 4-6 s): ...

Add to the constraints: no pencil texture, no paper, no red arrows, no panel borders, no labels.

When the opening picture has to be exact (a one-take shot, a join to the last clip's final frame), a first frame does that job better, but then no references go with it (`video.md`). A storyboard is for clips with several cuts, where the order and the cameras matter more than any single frame.

## 4. Check the clip against the board

Panel by panel: the camera and size of each shot, cuts where the board cuts, nobody crossing the line of action, nothing of the drawing leaking in (lines, paper colour, arrows, borders). If one shot is off, write that shot's camera more precisely in the prompt (lens, height, distance, direction) and run it again; the board gives the direction, the words add the detail.
