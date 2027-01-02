# Video

Read the model list first (`haryai.mjs models --kind video`): it gives each video model's resolutions, lengths and price per second.

## Ways to spend less on a clip

Which of these saves money depends on the job (SKILL.md, step 3); none is a rule.

- **A still first.** A still costs cents and a clip much more. When the look of a person, product or scene isn't settled, make the first frame as an image in the clip's ratio, get a yes on it, then make the video with `--first <that image>` (`--last` works the same way). When the look is already settled, skip it.
- **Draft mode.** On a model that has it, `--draft` makes a 480p draft of the real model at the 480p price, and `--final <task id>` turns the one the user picks into the 1080p final. Unlike a cheaper model, the draft shows the model's own look. It doesn't make the final cheaper; it makes the takes the user rejects cheaper, so it's worth it when a shot may take several tries.
- **A cheaper draft.** The cheaper video model at a low resolution shows motion and timing for a fraction of the price. It's worth it when those are in doubt; it won't show how the full model renders the look, so it doesn't replace a final.
- **Shorter clips.** Price is per second: make the length the use needs, and chain short clips (below) rather than redo a long one.
- **The right resolution.** 720p fits most screens and posts; 1080p only when the use needs it.

Lengths run from the catalog's minimum to its maximum seconds. Phones: `--ratio 9:16`.

## Writing the prompt

- Subject, action, setting, camera, light, style, in plain sentences. One clear action per clip.
- Spoken lines go in quotes and need `--audio`; they're spoken with lip sync.
- Several shots in one clip: number them ("Shot 1: … Shot 2: …").
- With `--first` (and `--last`), describe only what happens next, not the image itself.
- References carry what words can't: `--ref` images (who and what: character sheets, places, products, a colour card), `--ref-video` (a camera move, an action or a performance to follow, or a clip you made that the next one should match) and `--ref-audio` (a voice line to speak with that voice, music to cut to). Each model's limits are in its catalog card (`references`); on the 2.0 models, audio needs an image or a video in the same task. A reference video is billed as input seconds; the quote counts it.
- In the prompt, name each reference by type and order ("image 1", "video 1", "audio 1") and say what it's for: whose look it holds, what to copy from the video (only the camera move, not the people in it), what the audio is.
- Use either frames (`--first`, `--last`) or references in one task, not both.
- Don't ask the model to write on-screen text; add captions afterwards.

## Clips that continue

To make clip 2 start where clip 1 ends, make clip 1 with `--last-frame`: the script saves its last frame next to the mp4 (`<task>-last.png`). Make clip 2 with `--first <that file>`. For a clip made without it:

```sh
node <this skill>/scripts/tools.mjs frames clip1.mp4      # clip1-last-frame.png, the very last frame
```

A first frame fixes the opening picture exactly but can't carry the character sheet, so a face that turns or comes closer drifts (tested: a runner who stops and looks back came out younger by the end). References keep the cast without fixing the composition. Chain with frames when the cut must be seamless and the face isn't the point; use the character sheets when the face turns to camera or the next shot is a new angle, and cut on the action.

## After

A clip made without sound, or one whose sound should be redone, can get it from an audio model: `audio --ref-video` (references/audio.md).

Tell the user the file path and open it (`open` on macOS, `xdg-open` on Linux, `start` on Windows). The download link lasts 24 hours; the script has already saved the file.
