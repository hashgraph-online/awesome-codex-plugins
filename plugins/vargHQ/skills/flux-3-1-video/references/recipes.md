# FLUX 3.1 Video recipes: our runs, word for word

Three runs on varg production, with what they cost, what came back and what to change.

## 1. Light through glass (Quality), and a tracking shot (Fast)

`flux_3_1_video`, text only, 5 s, 720p, 16:9. Charged $0.60. [Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_1376d17928f1.mp4)

```text
A glass hummingbird hovers over a blooming orchid in a sunlit greenhouse, light refracts through its wings into rainbow caustics, macro lens, shallow depth of field
```

The caustics move over the petals as the bird drifts, and the glass keeps its shape. One subject, one light effect, one lens: enough for 5 s.

`flux_3_1_video_fast`, text only, 5 s, 720p, 16:9. Charged $0.50. [Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_81d130dcf2be.mp4)

```text
A paper airplane glides through a sunlit library, weaving between tall bookshelves, dust motes in the light beams, smooth tracking shot
```

The camera follows the plane down the aisle and the light beams stay in place. With nothing to match, Fast is good enough to keep.

## 2. The alley fight on Fast

Prompt by [@alien_insurance](https://x.com/alien_insurance/status/2130029424154116363), text only.

```text
Night, a narrow rain-soaked alley lit by pink and teal neon. A woman in a black leather jacket and a man in a grey hoodie fight hand to hand. He throws a spinning kick; she ducks under it, drives an elbow into his ribs and a palm strike to his chest. He flies back into a stack of wooden crates that burst apart, splinters and rain spraying through the light. She resets her stance, breathing hard. Handheld camera circles tight around them, one brief slow-motion beat on the crate impact, then full speed. Cinematic, gritty, wet reflections on the pavement. Sound: heavy rain, sharp hits, grunts, wood cracking, a distant siren.
```

The same prompt on three December models, 8 s, 720p, 16:9, one run each on 2026-12-30:

| Model | Charged | Request to file | What came back |
|---|---|---|---|
| [PixVerse V7](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_ccd5120c1824.mp4) | $0.57 | 116 s | every beat in order by about 3.8 s, then about 4 s of near-still stance; the rain is hard to see |
| [FLUX 3.1 Video Fast](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_2c8afb166991.mp4) | $0.80 | 26 s | the beats in order, plus a kick of hers nobody asked for; the best rain and light; a held stance for the last 3 s |
| [Muse Video 2](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_a724e1b58959.mp4) | $0.64 | 39 s | every beat in order after 1.5 s of stance; the wall breaks open with the crates; ends on her close-up |

Older models on the same prompt: [Best AI video generators](https://varg.ai/how-to/best-ai-video-generators).

What to change for FLUX: the action is worth about 5 s, so set `duration: 5`, or give the last seconds their own beat. When time is left over, the model fills it with moves of its own.

## 3. Check a clip before you show it

```bash
ffmpeg -hide_banner -i clip.mp4 -vf "select='gt(scene,0.18)',showinfo" -f null - 2>&1 | grep -o "pts_time:[0-9.]*"   # where the cuts are
ffmpeg -v error -y -i clip.mp4 -vf "fps=2,scale=384:-2,tile=6x5" -frames:v 1 sheet.jpg                                  # look for doubled props and changed lids
```
