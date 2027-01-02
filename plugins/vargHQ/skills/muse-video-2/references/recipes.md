# Muse Video 2 recipes

Three runs of ours with the prompt word for word, then public prompts worth opening, each linked to its author.

## 1. Two shots in five seconds

Text only, `muse_video_2`, 5 s, 16:9. Charged $0.40. [Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_923e8caef783.mp4)

```text
Shot 1: close-up of a paper boat sailing down a rain gutter at night, neon reflections. Shot 2: wide shot, a child in a yellow raincoat chases it along the street, laughing. Sound of rain and splashing footsteps.
```

The cut comes about halfway, the light and the wet street match in both shots, and the boat is still in the gutter in shot 2. "Shot 1 … Shot 2 …" with a shot size each is all it needs.

## 2. A person, a dog and a place from three pictures

`files`: the woman, the dog, the market. 4 s, 16:9. Charged $0.32. [Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_a186ce3ffd2b.mp4)

```text
The woman in image 1 walks the dog in image 2 through the night market in image 3, she buys a skewer and shares a bite with the dog, rain and market chatter
```

One take of four seconds: she walks up, buys the skewer, and the camera follows her hand down to the dog. Hair, coat, collar and place match the pictures. The model chose the camera move, because the prompt named none.

## 3. The alley fight

Prompt by [@alien_insurance](https://x.com/alien_insurance/status/2130029424154116363), text only, 8 s, 16:9. Charged $0.64, 39 s from request to file. [Watch it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_a724e1b58959.mp4)

```text
Night, a narrow rain-soaked alley lit by pink and teal neon. A woman in a black leather jacket and a man in a grey hoodie fight hand to hand. He throws a spinning kick; she ducks under it, drives an elbow into his ribs and a palm strike to his chest. He flies back into a stack of wooden crates that burst apart, splinters and rain spraying through the light. She resets her stance, breathing hard. Handheld camera circles tight around them, one brief slow-motion beat on the crate impact, then full speed. Cinematic, gritty, wet reflections on the pavement. Sound: heavy rain, sharp hits, grunts, wood cracking, a distant siren.
```

Every beat comes in order after 1.5 s of stance, the crates burst in slow motion, and it ends on her face. The brick wall breaks open as well, which nobody asked for. For a fight that must be exact, use `seedance_2_6` or `kling_v4_5`. The others: [Best AI video generators](https://varg.ai/how-to/best-ai-video-generators).

## 4. Public prompts to learn from

The full prompts are in the authors' posts. Numbers were read on 2026-12-30.

| What | Take from it |
|---|---|
| [Sideline interview with the wrong twin](https://x.com/gokayfem/status/2133376479631143158), @gokayfem (works at fal), 1,824 bookmarks | news-clip footage, a camera that reacts late, one misunderstanding. Name who speaks: the interviewer's last line landed on the wrong person |
| [Rainy-day selfie, brunch cancelled](https://x.com/otoide_a/status/2133506287694487738), @otoide_a, 1,838 bookmarks | one person, one small disappointment, one place |
| [One line in four emotions](https://x.com/gillesguerraz/status/2133648217438847404), @gillesguerraz, 2,278 bookmarks | the same words with four different physical directions; use it as a casting test |
| [Slow push-in monologue from one still](https://x.com/maxescu/status/2135663948833685577), @maxescu, 1,579 bookmarks | a dark still as the first frame, little movement, long pauses |
| [A veteran remembers his brother](https://x.com/javilopen/status/2133707253085536534), @javilopen, 1,291 bookmarks | the silence before the key sentence. It is fiction: label it |
| [Dad brings home the wrong dog](https://x.com/venturetwins/status/2133637348395266115), @venturetwins, 686 bookmarks | a joke with a setup, a pause and a reaction, filmed like a family video |
| [A camera that never rests](https://x.com/Eris_Create_Lab/status/2133349374252200070), @Eris_Create_Lab, 6,278 bookmarks | a drawn music video; swap the studio name in the prompt for a plain description of the look |

## 5. Check a clip before you show it

```bash
ffmpeg -v error -y -i clip.mp4 -vf "fps=2,scale=384:-2,tile=6x5" -frames:v 1 sheet.jpg   # props, extra people, words on signs
```

Then listen once with your eyes closed: who speaks, is every line there once, is there music.
