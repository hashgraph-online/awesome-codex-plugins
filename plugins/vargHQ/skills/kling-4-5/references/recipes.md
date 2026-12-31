# Kling 4.5 recipes

Two runs of ours with the prompt word for word, then five public prompts worth opening, each linked to its author.

## 1. A 15-second script in a 5-second clip

Text only, `kling_v4_5`, 5 s, 1080p, 16:9. Charged $0.99.

```text
Gritty, raw handheld 35mm film aesthetic with natural film grain. Harsh, direct sunlight creating high-contrast shadows. Handheld tracking shot (3rd person POV/Over-the-shoulder). Atmosphere: dusty, coastal wind, realistic physics.

Audio: Heavy rhythmic breathing, gravel crunching under feet, intense wind howl, sudden silence during the jump, followed by a heavy "thud" impact on plastic.

[TIMELINE SECOND BY SECOND]

0-4s: [Tracking Shot] Handheld camera follows closely behind a slightly obese man in a grey wrinkled tracksuit running towards a cliff edge. Detailed fabric physics: the tracksuit ripples with every step. Dust kicks up from the ground.

4-7s: [The Leap] The man reaches the precipice and jumps with full force. The camera dips slightly with him as he leaves the ground. Real-time transition to a fast downward tracking shot.

7-12s: [Freefall] Subject falls at high velocity. Camera stays locked on his back/side. Physics: wind distorts the fabric of the tracksuit and his skin. Ground approaches rapidly with realistic motion blur.

12-15s: [The Landing] Subject slams into a massive colorful inflatable air-bag at the bottom. Physics: the inflatable deforms deeply upon impact and bounces back. Camera shakes from the force of the landing. Sound of air rushing out.

[STYLE & QUALITY BOOSTERS]

Photorealistic 8K, ultra-detailed textures, cinematic lighting, perfect motion blur, high dynamic range, no artifacts, coherent mult-modal physics, movie-level stability.
```

The prompt is by @techhalla on X. All four beats came, in order, and the camera follows him down onto the airbag. But the script
says 15 s and the field said 5, so each beat got a third of its time. To give the fall its weight, set `duration: 15` ($2.96 by the
per-second price) or cut the script to two beats. The last block of quality words is not needed.

## 2. One camera move in one sentence

Text only, `kling_v4_5`, 5 s, 1080p, 16:9. Charged $0.99.
See it cut into [our launch film](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_7357bb0e69cd.mp4) (third shot).

```text
A red vintage motorcycle races along a coastal cliff road at sunset, the camera drone sweeps from behind the rider up and over the cliff edge revealing crashing waves far below, warm golden light, cinematic
```

The camera does exactly this: behind the rider, up, over the edge, the sea. The rider leaves the frame at about 4 s, because the
sentence ends on the waves. If the subject must stay, say so: "keep the rider in the lower third until the end".

## 3. Public prompts to learn from

The full prompts are in the authors' posts. Numbers were read on 2026-12-30.

| What | Take from it |
|---|---|
| [A knight against a living forest](https://x.com/imhealmachine/status/2132610163685347562), 30 s, @imhealmachine, 636 bookmarks | one first frame plus prose, no timecodes; "no repeated shots, no repeated actions, every cut should escalate" |
| [A duel that tears a desert train apart](https://x.com/0kncn/status/2132814859389583715), 45 s, @0kncn, 130 bookmarks | 13 numbered shots that add up to 45 s; damage stays from shot to shot; a sound list that starts "only these sounds" |
| [72 storyboard panels on two sheets](https://x.com/dogukanbuilds/status/2134298961380839746), 45 s, @dogukanbuilds, 643 bookmarks | the sheets are the first and the last frame; each timed beat cites its panel numbers |
| [12 anime effects](https://x.com/dogukanbuilds/status/2134666088008781972), @dogukanbuilds, 1,057 bookmarks | one line per effect that says what moves, in what order, and how it ends; paste it after the character line |
| [A sea duel from 196 characters](https://x.com/nanyuan0412/status/2136693407183487265), 45 s, @nanyuan0412, 2,661 bookmarks | one exact opening hit, then a chain of distance changes; swap the three film titles for plain style words |

## 4. Check a clip before you show it

```bash
ffmpeg -hide_banner -i clip.mp4 -vf "select='gt(scene,0.18)',showinfo" -f null - 2>&1 | grep -o "pts_time:[0-9.]*"   # where the cuts are
ffmpeg -v error -y -i clip.mp4 -vf "fps=2,scale=384:-2,tile=6x5" -frames:v 1 sheet.jpg                                  # count people, props and limbs
```
