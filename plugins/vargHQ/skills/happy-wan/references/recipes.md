# HappyWan recipes from launch week

The most-saved HappyWan posts on X between 2026-12-04 and 12-08, each with the prompt word for word
and credited to its author, and what happened when we ran it on varg's production API. Metrics are
a snapshot from 2026-12-08. Our runs: varg team library, 2026-12-07/08; prices are what varg charged.

The same prompts as a list with JSON and a website: [vargHQ/awesome-happywan-prompts](https://github.com/vargHQ/awesome-happywan-prompts). Six video models on one prompt: [Best AI video generators in 2026](https://varg.ai/how-to/best-ai-video-generators).

## 1. A 45-second action set piece from one sentence

[@adilinthewild](https://x.com/adilinthewild/status/2129363479937405438): 387,576 views, 1,280
bookmarks, the most-saved creator post of launch week. Made before launch, when the model was
"Black Falcon" on Higgsfield's arena; nine shots in one generation.

```text
Real-time, nine-shot 2.39:1 sequence in overcast downtown San Francisco: a battered red mech with a round shield and a gray horn-plated quadruped kaiju, both 180 metres tall and level with fifty-story rooftops, smash through the towers and square off at an intersection. Shoot it as witnessed footage, alternating shaky handheld telephoto from afar with street-level and helicopter views, where every camera jolt has a physical cause and falling slabs, hanging dust and pressure waves sell the scale across cuts
```

Our run: `happy_wan_prime`, 45 s, 720p, `aspect_ratio: "21:9"` → 1470×630, about nine cuts (helicopter
window, street level, rooftop telephoto, the duel at the intersection). $6.30, 12 min. 0 duplicate
frames. [file](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_712b6f143818.mp4)

Why it works: a camera persona ("witnessed footage") and a rule for it ("every jolt has a physical
cause") instead of a shot list. The replies named what still breaks: the shield vanishes mid-clip,
too much shake, the music.

## 2. One continuous take with eight references

[@axultan](https://x.com/axultan/status/2129703982604185998): 90,962 views, 436 bookmarks.
Reference-to-video with eight images (three of the water wall, the cow, the grandfather, the rod,
the trout, the grandson); the prompt and the images are in the replies.

```text
45-second photorealistic live-action adventure comedy, one continuous take with no cuts and no dialogue, on a high mountain pasture at dawn where a whole lake stands upright on the meadow as a sixty-metre wall of clear water full of trout (@Image 1, @Image 2, @Image 3).

A cow (@Image 4) drinks straight from the wall's face while the heavy cinema camera rises up the water, flies over its top and dives back down to a grandfather (@Image 5) casting his old cane rod (@Image 6) sideways into it. He hooks the giant trout (@Image 7) he has been losing for years and cannot land it, so his bored, skinny grandson (@Image 8) kicks off his boots, dives into the wall, swims to the fish and bear-hugs it.

Grandpa hauls with his whole body and yanks boy and fish out onto the grass in one wet thud, laughs until he cries, drops the trout in his basket and walks off toward the hut, leaving the soaked, barefoot kid laughing at the sky. Only cowbells, wind, effort and laughter; no music.
```

Our run: eight references made on FLUX 3.1 Image (3 credits each), then `happy_wan_prime`, 45 s,
720p, $6.30, 11 min. Every beat landed in order: the cow drinks, the camera flies over the top, the
boy dives in and hugs the trout, grandpa laughs and walks to the hut. The wall took the shape of our
references (a glass block), so make the references look the way you want the scene.
[file](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_5a00e99c5db4.mp4)

Check it before you use it: 266 of 1,081 frames (24.6%) repeat the frame before, about six every
second all the way through, which plays at roughly 18 distinct frames a second. The wedding scene
(section 4) did the same; our text-to-video clips and the short reference scene (section 5) had none.

## 3. A dialogue scene where the model writes the lines

[@madmadhere](https://x.com/madmadhere/status/2129357492165693793): 64,994 views, 230 bookmarks.

```text
45-second fast-cut, luxury-ad-style comedy where a smug gentleman in a suit lectures his friend over dinner on the art, until the friend asks about the bill and he refuses to pay.
```

Our run: `happy_wan_prime`, 45 s, 720p, $6.30, 10 min. The model wrote and spoke the script
(transcribed): "Dinner is not a meal. It's a performance. The art is restraint… You don't simply
enjoy luxury. You curate it." / "Excellent. So you're paying the bill?" / "Absolutely not. I provide
the conversation." Faces and the restaurant held across every cut.
[file](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_3b62d34339a7.mp4)

When the words matter, write them yourself: replies to the post found model-written dialogue "so AI"
in its rhythm.

## 4. Directing actors with references: PJ Ace's method

[@PJaccetturo](https://x.com/PJaccetturo/status/2129977577762894143): 41,806 views, 583
bookmarks, a five-step thread on his short "Death - Show Me":

1. Build the references first: character sheets per age, props, a 21:9 location plate.
2. Bind every image and say what to take and what to ignore: `@Image1 - Death. Character appearance
   only. Ignore the grey background, split panels and the wooden staff.`
3. Give each character a GOAL, an OBSTACLE and a TACTIC instead of an emotion.
4. Lock the geography (who is frame left, the 180-degree line) and one lens per shot.
5. Run 2-4 takes of each shot.

His full prompts (a 15 s garden scene and a 10 s wedding scene, about 5,700 characters each) are in
the thread's replies. They run on varg since `happy_wan` takes prompts up to 25,000 characters.

Our run of the wedding scene, word for word, with four references made on FLUX 3.1 (a character
sheet of Death, a sheet of the bride, the night garden venue, a lighting reference):
`happy_wan_prime`, 10 s, 720p, 21:9, $1.40, 264 s. All four shots came back as written: Death at the
dark edge of the floor, her hands pulling his, his boot landing on her satin shoe, her laugh with a
hand on his shoulder; she stayed frame left and he frame right in every shot. 60 of 241 frames
repeated the one before (24.9%).
[file](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_cd13dbada4cb.mp4)

The shape, cut down:

```text
[TITLE - SCENE - 10s - 4 SHOTS, HANDHELD, ANAMORPHIC, 180 RULE, NEW ANGLE EVERY SHOT]
@Image1 - <character>. Character appearance only. Ignore <what is in the picture but not in the scene>.
@Image2 - <character>. Character appearance only: <exact face, hair, costume>.
@Image3 - <place>. Environment and layout only, never copy framing.
LOOK: … LIGHTING: … REALISM: …
GEOGRAPHY AND 180 LOCK: <who is frame left and right, where the camera stays>.
CONTINUITY LOCK: exactly ONE of each character, never doubled.
ACTING TASK: <name> - GOAL: … OBSTACLE: … TACTIC: …
SHOT 1 (0-3s) - WIDE, 35mm … SHOT 2 (3-5.5s) - MEDIUM, 50mm … SHOT 3 … SHOT 4 …
SOUND: <ambience and Foley, one by one>. No music, no subtitles, no on-screen text.
STRICTLY EXCLUDE: <what must not appear>.
```

## 5. Three references, one line of dialogue (ours)

Not from X: our own test of the reference route, with three FLUX 3.1 stills (a woman in a yellow
raincoat, a black thermos printed "EMBER", a ramen stall at night).

```text
The woman in Image 1 stands under the red paper lantern of the ramen stall in Image 3 on a rainy night. She unscrews the orange cap of the thermos in Image 2, pours steaming tea into the cap and says with a grin: "Warm enough?" Rain patters on the awning, distant traffic. Slow push-in, 35mm, cinematic.
```

`happy_wan_prime`, 8 s, 720p, $1.12, 143 s. Face, label and stall kept for all 8 seconds; she says
the line. [file](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_b596899cd738.mp4)

## 6. Edit a video

Our image-to-video clip of the same woman (`happy_wan`, 5 s, $0.50), then:

```text
Turn Video 1 into stop-motion claymation: plasticine skin and hair with visible fingerprints, a felt yellow raincoat, a painted cardboard backdrop, slightly choppy 12 fps motion. Keep her pose, her words and the timing.
```

`happy_wan`, $1.02 (5.1 s of output plus 5 s of source), 363 s. Pose, timing and speech kept.
[file](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_cf7135556a42.mp4)

## Comparisons

**Our run, same prompt, four models.** [@alien_insurance](https://x.com/alien_insurance/status/2130029424154116363)'s
alley fight, 10 s, 720p, 16:9, on varg prod:

```text
Night, a narrow rain-soaked alley lit by pink and teal neon. A woman in a black leather jacket and a man in a grey hoodie fight hand to hand. He throws a spinning kick; she ducks under it, drives an elbow into his ribs and a palm strike to his chest. He flies back into a stack of wooden crates that burst apart, splinters and rain spraying through the light. She resets her stance, breathing hard. Handheld camera circles tight around them, one brief slow-motion beat on the crate impact, then full speed. Cinematic, gritty, wet reflections on the pavement. Sound: heavy rain, sharp hits, grunts, wood cracking, a distant siren.
```

| Model | Charged | Request to file | Result |
|---|---|---|---|
| `happy_wan` | $1.00 | 390 s | one handheld take circling them, the crates burst |
| `happy_wan_prime` | $1.40 | 119 s | one take, the crates burst on the hit, she resets her stance |
| `seedance_2_5` | $2.33 | 408 s | pallets instead of crates, ends on her close-up |
| `kling_v4` | $1.57 | 990 s | three shots, the crates smashed, ends on her stance |

Side by side: [grid video](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_645e4acc00e1.mp4).

**What testers on X found:**

- [@omidaziz](https://x.com/omidaziz/status/2130013025180733886) (can pour): HappyWan smoother and
  cheaper than Seedance 2.5, twice as slow; replies say use Prime for speed.
- [@MasonMosen](https://x.com/MasonMosen/status/2129526158815645709): HappyWan won on 3D physics and
  grade, Seedance 2.5 on character consistency and crisp textures.
- [@ToshiArte](https://x.com/ToshiArte/status/2130044688975691874): "Better than Seedance 2.5? No…
  On par with Kling 4 and Magi 2", competitive on price and speed.
- [@mann_hodge](https://x.com/mann_hodge/status/2130087817317343261): Prime followed a violent prompt
  better than standard (it still softened it); standard "didn't follow along at all".
- [@adilinthewild](https://x.com/adilinthewild/status/2129704339107447293): 27 images and 3 videos took
  four generations, three failed. Keep reference sets small.
