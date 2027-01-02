# Character, scene and prop reference images

Images that lock what a person, a creature, a vehicle, a place or a product looks like, so every clip keeps it the same. Short-drama and comic-drama makers call them 人设图 / 定妆图, 三视图 or 四视图, and in the video prompt each one is a 视觉锚定 (visual anchor); a palette image is a 色卡. In English: character sheet, turnaround, model sheet.

They are made once per subject, before any clip, and then given whole to the video model as references in every shot where the subject appears.

## What goes in

- A photo or drawing of the subject, passed with `--ref`. Several photos of the same subject are better than one.
- Or only a description: make one full-body image of it first (9:16, plain grey studio backdrop) and show it. Once accepted, it is the reference for the sheet.
- The look: photoreal, anime, 3D, the style of an existing project. Keep the reference's look unless the user asks for another.

## Make the sheets

2K, one image per subject.

A person (9:16, four panels; the layout of the 100-million-view comic drama 万物生):

> A character design reference sheet of the person in Image 1, keeping their face, hair, body and outfit exactly, [style]. Vertical 9:16. Pure solid neutral light-warm-grey studio backdrop. Single-sided rim backlight from camera-right at 45 degrees behind the subject, no fill light, no front light. Layout: a 2x2 grid with unequal heights, thin light-grey dividing lines, the same backdrop and light in every panel. Top row, two smaller panels about one third of the height: top-left, a tight front face close-up from the collarbones up, facing the camera; top-right, the same close-up in pure side profile. Bottom row, two larger panels about two thirds of the height: bottom-left, full body from the neck down, front view, the face cropped out of frame, showing proportions, outfit, props and shoes; bottom-right, full body back view from the back of the head to the feet. No text.

The face-free body panel lets a later edit change the face without touching the costume, and the costume without touching the face. It also leaves the close-ups as the only face in the sheet, so a wide shot doesn't copy a small, soft one. Keep the backdrop grey: sheets on grey hold up better in Seedance than on white or black.

A creature, vehicle or large prop (16:9, four equal panels): side, front, top and three-quarter views on the same backdrop and light.

A product: front, back, side, top and a close-up of the logo or the most detailed part, on white, keeping the shape, colours, materials, logo and every printed word exactly.

A place: one wide image of it in the story's light, from the angle most shots use.

A 色卡, when the whole piece must hold one palette: 16:9, white background, 10 to 13 swatches in one row, each with its hex code under it.

## Check before showing

Look at the sheet against the reference, panel by panel:

- The same face, hair, outfit and proportions in every panel; the back matches the front (hair length, the back of the clothes).
- The profile a true profile; the right panels in the right places; nothing cut off; no extra limbs or fingers; no text the prompt didn't ask for.
- For a product: the logo and text right and in the same place on every view; no part that isn't on the real product.

If something is wrong, edit the sheet: pass it with `--ref` and name the panel and the one change ("in the top-left and top-right panels, make the jaw narrower; change nothing else"). Generate from scratch only when most panels are wrong.

## Use them in the video prompt

Pass the sheets of everyone and everything in the shot with `--ref`, in order (as many as the model's reference limit in the catalog), and in the prompt name each one's job by its number:

> 图1 作为江流的视觉锚定，酒红皮革背心、米色宽袖衬衫、黑色面板脸严格按此图渲染，本段他平躺在甲板上，仅在镜头1出现。
> 图2 作为飞船甲板的视觉锚定，木质甲板、青铜船舵严格按此图渲染。
> 图3 作为整段画面的色卡，所有颜色严格按色卡执行。
> 人设图只提供长相，不是分屏，画面里每个角色只出现一次。

Without that last line, the model can lay the shot out like the sheet's grid and show the same person twice. List the parts that must not drift (the outfit pieces, a scar, a prosthetic, a logo) right in that line, say what is different in this shot (pose, state, which shot they appear in), and keep the sheet out of the first-frame slot: a sheet is a reference, not the opening image.

## A person talking to the camera (UGC-style ads)

For a phone-filmed look (a person talking to the lens, holding a product), the opening image matters more than the sheet. Make one master photo of the person in their scene first, keep it, and never regenerate the person for a new clip:

> A frame from a real phone video, front camera, vertical 9:16. [the person: age, hair, one distinguishing detail, plain clothes], sitting in an ordinary lived-in room, phone propped at chest height, framed mid-chest up. Window light from one side, sharp background, flat everyday colours, visible skin texture. Relaxed neutral expression, looking into the lens. No beauty filter, no studio light, no text, no logos.

Use the master photo as the video's first frame (or as 图1 with "open on the same framing as 图1"). Add the person's sheet as a second reference only when the face drifts from the photo. A product gets its own sheet from a real photo of it: white background, one row of four views (front, three-quarter, side, top-down), keeping the label exactly.
