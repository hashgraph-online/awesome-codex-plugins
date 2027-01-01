# Seedance 2.6 recipes: our runs, word for word

Every prompt here ran on varg production between 2026-12-21 and 2026-12-30. Under each: what it cost, what
came back, and what to change. Shot lists and references are the two things 2.6 is good at, so start there.

## 1. Seven shots in 15 seconds from one prompt

Text only, `seedance_2_6`, 15 s, 720p, 16:9. Charged $3.81.
[Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_2517a956441b.mp4)

```text
15 seconds. Premium outdoor-brand ski film, seven shots with clean hard cuts. Photorealistic live action, large-format cinema camera, 24 fps, anamorphic feel, subtle film grain, cold blue-white palette with ONE accent colour: vivid signal orange (#ff5315). No text, no logos, no captions anywhere in frame.

THE SKIER: one adult freeride skier, face always hidden behind large mirrored goggles and a black balaclava. All-black technical shell jacket and pants, black helmet. The only colour on them: signal-orange gloves, a signal-orange goggle strap and signal-orange skis. Same outfit in every shot.

SHOTS
0.0–2.2 — WIDE. Locked-off establishing shot of a jagged granite ridge above a windswept snowfield, spindrift blowing across the foreground, heavy overcast sky, cold blue light. Empty and monumental. The first frame is already a beautiful, fully lit image (no fade in).
2.2–3.6 — GOGGLES. Extreme close-up, the mirrored goggle lens fills the frame and reflects the jagged peaks and racing clouds. The orange strap runs across the top. A breath of frost on the balaclava.
3.6–5.6 — THE DROP. Low angle from below a corniced ridge, bright clouds behind: the skier launches off the lip and flies through the frame as a dark silhouette, orange skis catching the light, lands out of shot.
5.6–8.2 — SPEED. Fast tracking shot beside the skier at full speed down a steep powder face. Hard carving turn, a wall of powder spray erupts and hits the lens, the camera punches through it.
8.2–10.2 — AERIAL. Drone shot rising and pulling back over a knife-edge snow summit above a sea of clouds; the skier is a tiny dark figure with an orange flicker carving a clean line down the face.
10.2–12.6 — HEAD-ON. Low front tracking shot, the skier charges straight at the camera, mirrored goggles reflecting the sky, orange gloves gripping poles, powder exploding behind.
12.6–15.0 — THE STOP. The skier slams a hard hockey stop right in front of the lens, a curtain of snow sweeps across the frame, and as it settles the low sun flares through the drifting ice crystals. Hold on the glowing, settling snow and empty sky for the final second.

SOUND: howling high-altitude wind, the hiss and crunch of ski edges, powder impacts on the lens, a deep cinematic low drum hit on each hard cut, a final rumbling whoosh at the stop, then quiet wind. No dialogue, no vocals.
```

What held: all seven shots, in order, with the same outfit and the one accent colour in each.

What did not, measured with ffmpeg scene detection:

| Cut into | Asked | Came |
|---|---|---|
| Goggles | 2.2 s | 2.3 s |
| The drop | 3.6 s | 4.6 s |
| Speed | 5.6 s | 6.5 s |
| Aerial | 8.2 s | 8.4 s |
| Head-on | 10.2 s | 11.2 s |
| The stop | 12.6 s | 11.9 s |

The 1.4 s goggles shot became 2.3 s, and the shots around it paid for it. The tiny skier in the aerial shot is
missing, and the face mask carries a small logo-like mark although the prompt says "no logos". Next time: six
shots, whole seconds, none under 2 s, "plain, unmarked balaclava", and the skier's size in frame written down.

## 2. A camera move and a performance copied onto a new character

`files`: a 6 s video, then one image of the new character. 720p, 16:9, 6 s, route pinned with
`"model": "byteplus:dreamina-seedance-2-6-261215"` (the plain `seedance_2_6` picks the same one for a video). Charged $1.83; the source clip is billed too.
[Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_18f94f66149f.mp4)

```text
Refer to the camera movement in Video1 and the character's poses and actions in Video1, but replace the main character with Image1.
```

A yellow duck mascot performs a martial-arts routine on a rooftop at sunset: the stances, the kick and the
orbiting camera follow the source clip, and the duck keeps its shape and scarf. One sentence is enough when the
video holds the motion and the image holds the look. Send a source clip without captions or a real person's face.

## 3. Three references, one scene

`files`: a dog, a place, a prop. 720p, 16:9, 4 s. Charged $1.97 on the second provider; the estimate on the first is about $1.03.
[Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_64d5f0b49110.mp4)

```text
The grey terrier from @Image1 runs through the rainy night market from @Image2, grabs the red paper umbrella from @Image3 by its handle and drags it along the cobblestones, stall keepers laugh, low tracking shot, rain and market chatter
```

The dog, the market and the umbrella all match their pictures, and the handle is in its mouth. With two
pictures the same call would have made a morph from the dog to the market: two images are a first and a last frame.

## 4. A blank shot list to fill

```text
{N} seconds. {Format in five words}, {number} shots with clean hard cuts. {Style, camera and palette in one line}. No subtitles.

{THE CHARACTER}: {two or three fixed details}. Plain, unmarked clothes. Same outfit in every shot.

0-3s: {SHOT SIZE}. {Place, light, one thing moving}.
3-6s: {SHOT SIZE}. {One action with a visible result}.
6-9s: {SHOT SIZE}. {One action}. Keep {the thing that matters} fully in frame until {the moment}.
9-12s: {SHOT SIZE}. {The ending, one instruction, held}.

SOUND: {ambience}, {effect tied to an action}, {effect tied to an action}. No BGM.
```

Set `duration` to the last number in the list.

## 5. Check a clip before you show it

```bash
# where the cuts really are
ffmpeg -hide_banner -i clip.mp4 -vf "select='gt(scene,0.18)',showinfo" -f null - 2>&1 | grep -o "pts_time:[0-9.]*"
# two frames a second on one sheet: count the shots, look for marks, missing people and extra limbs
ffmpeg -v error -y -i clip.mp4 -vf "fps=2,scale=384:-2,tile=6x5" -frames:v 1 sheet.jpg
```
