# PixVerse V7 recipes: our runs, word for word

Two runs on varg production, with what they cost, what came back and what to change.

## 1. A clay astronaut and a flower that lights the stars

Text only, `pixverse_v7`, 5 s, 720p, 16:9, `audio: true`. Charged $0.36.
[Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_129b8030c8de.mp4)

```text
A tiny astronaut made of clay waters a glowing flower on a small moon, the flower blooms and lights up the stars, stop-motion style, playful music
```

One cause and one effect, in the order written: watering, bloom, then stars in an arc above. The camera is still and the frame stays simple, which suits V7.
A chain of small causes like this fills 5 s; for 15 s add two more links and give each its start time in brackets.

## 2. The alley fight: what V7 is not for

Prompt by [@alien_insurance](https://x.com/alien_insurance/status/2130029424154116363), text only, `audio: true`.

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

What to change for V7: the action is worth about 4 s, so set `duration: 5`, or write a shot list with start times that fills 8 s. For a fight that has to
feel heavy, use `kling_v4_5` or `happy_wan`.

## 3. Check a clip before you show it

```bash
ffmpeg -hide_banner -i clip.mp4 -vf "select='gt(scene,0.18)',showinfo" -f null - 2>&1 | grep -o "pts_time:[0-9.]*"   # where the cuts are
ffmpeg -v error -y -i clip.mp4 -vf "fps=2,scale=384:-2,tile=6x5" -frames:v 1 sheet.jpg                                  # look for people who freeze or appear from nowhere
```
