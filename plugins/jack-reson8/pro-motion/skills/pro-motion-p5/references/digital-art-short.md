# Digital-art shorts (p5.js / generative / 小红书 艺术短片)

Read this when the brief is an art piece, not an ad: a 7–15 s generative or p5.js short for Xiaohongshu / Douyin / IG, "数字艺术", "p5js", "情绪短片", "aha这也是艺术". This file **replaces SKILL.md steps 1b–5** (audio-first, refs gate, three style frames) with the §0 order; SKILL.md steps 6–8 (deterministic render, verify, iterate by timestamp) still apply. Distilled from the p5-mood-art project (2026-10-25/27): about 12 rejected directions, two accepted films (作文本, 日历), then three 「土」 ones made out of this order.

## 0 · The order for every p5.js / art short (how 作文本 and 日历 were made; skipping a step is how 秋千 / 萤火虫 / 键盘 failed)
Jack 2026-10-27:「画面好看第一位 后面再根据音乐调整」「以后p5js就按日历和飞鸟的工作流程」. Picture beauty comes first; music is fitted to it afterwards. Where any other file in this skill says audio first, it means ads, not art shorts.
1. `docs/scene.md` once per account (§A).
2. Association-chain table, ≥6 rows on different life axes (`creative-process.md`). Keep only rows where: the bridge is **natural matter** a shader renders well (birds, leaves, rain, sky, water) · it reads **without a person on screen** · it happens in **one set** (one page and its sky, one wall and its floor). Strap → swing, keyboard → piano and office → field each failed one of these.
3. **2–3 direction frames in parallel**: 10 s, silent, one Opus agent each, prompt = `assets/template/art-brief.md`. Show them side by side. 「不需要出图」 removes the contact sheet, never this step; "it's slow" is answered by running directions in parallel, not by merging frame and film.
4. The user picks. Fix only what was named weak (by the user or by the agent's own "weakest point"); keep what was praised (「前面的镜头非常好」 → only the second half was replaced).
5. Music, after the look is approved: candidates can be searched while the frames render, but the picture is not timed to them. Find the explosion point / run `music_fit.py` on the approved picture's key moments (§D). Per-note choreography, if any, is a second pass that only moves timing constants.
6. Real SFX per event, `mix.py`, `ship_check.py --hits`, post kit (§D–E).

## A · Before any idea: read the scene, write `docs/scene.md`
Scrape 20–40 posts of the creators the user names, plus the top posts for the genre tags. Use `node tools/xhs.js` if the project has it; otherwise the browser. For each post, log the title, the body, the first 2 s, when the music enters, the cover frame and likes. Then write two lists. **共性** is what all the winners share; you must keep these. **个性** is the angle nobody is doing; your film lives there.
Patterns already found (✓ measured on 4 creators and 164 posts, 2026-10):
- Title: a short emotional or poetic line, or an idiom twisted (放羊 / 走马不观花 / 老师说，梦想要写在纸上). It is never a description of the technique.
- Body: only hashtags. No explanation of how the piece was made.
- Picture: quiet for the first 2–3 s. The music enters at the moment of transformation.
- Topic: a memory everyone shares (school notebook, office badge, phone in bed). That is what makes people save and share. Pure abstraction gets likes but no shares.

## B · The idea: one everyday symbol transforms itself (fill the association-chain table in `creative-process.md` first)
Gate: write the idea as **"<a symbol everyone has touched> → by its own material, becomes → <what it secretly means>"**. Examples:
- composition-book lines → torn page cells become a flock of birds (梦想 flies away);
- a fingerprint clock-in → contour mountains;
- a falling stock chart → a ski slope.

The change must have a cause the viewer can read in one view. The symbol's own parts (its lines, cells, characters) become the new thing. Do not cut to something new. Propose ≥6 symbols on different axes, pick 2–3, make them as direction frames (§0 step 3).
Rejected, with the user's words, so don't repeat them:
- **Abstract squares / grids / "modern art" looks.** Squares and grids that only read as "modern art" were rejected four times as "看不出含义".
- **Meaning hidden in voice or text.** A meaning carried only by a voice clip or by text was rejected: "看不出含义", "还是普". The meaning must be readable from the picture alone.
- **Flat Canvas-2D primitives** for clouds, willow, silk or flowers: "20 年前动画的感觉".
- **Clip-art endings.** An ending that "grows" something (line-drawn clouds, sprouts) was called ugly. Motion beats a static image: "动态永远比静态好看". End on many things scattering or flying apart, not on a picture that sits still.

Music timing (2026-10-26, Jack:「你忘记找配乐了」, corrected 2026-10-27): that complaint came when the film was **shipped** without music, not at the direction frame; the calendar frame was silent and was called 「特别好」. So: search and identify candidate tracks (AudD on a 12 s cut) while the direction frames render, write them into `docs/idea-trail.md`, and cut the music to the approved picture (§0 step 5). Never ship a film without music; never put note timing into a direction-frame brief.

## C · Look: material first, motion always
- **Shaders draw everything that is a surface; never assemble the scene from crude shapes** (Jack 2026-10-27:「千万不要用低劣的图形拼」). How the two accepted films are actually built:
  - 日历: WebGL2 for the whole set. The wall, floor, every page and leaf are a mesh in a vertex shader (curl, fold, tear) with a fragment shader for paper fibre → leaf vein, backlit translucency and window light. Canvas 2D only prints the dates into textures and does the finish (bloom, vignette, grain).
  - 作文本: paper (baked once) and sky (every frame) are shaders. Birds and pulled lines are Canvas 2D, but each has depth z, haze by distance, ink colour, motion blur and ghost copies for the near ones, and the whole frame gets bloom and grain.
  - So: surfaces and natural matter → shader; small agents may be 2D only with depth, haze and blur; text → printed into a texture. A flat ellipse cloud, a straight swinging willow, rectangle buildings, a polygon piano or emoji-like fireworks are never acceptable.
- **Natural material is a full-screen fragment shader, never 2D shapes.** Use paper fibre, domain-warped fbm sky, and backlit rims; pass the camera into the shader as a uniform so the parallax is real. Acceptance test: crop to half the screen and there is still texture. See also `lessons.md` 2026-10-26.
- **Dissolve the symbol into particles.** Each cell, glyph or stroke of the symbol becomes one agent. Draw the symbol into an offscreen canvas and punch `destination-out` holes where agents leave, so the source visibly empties.
- **Agents have readable physics.** Each agent gets a burst, then a rise, a sideways drift, a shared low-frequency noise (the flock feels one) and a depth z that sets size and haze. Launch them in a wave from the cause, for example the tear edge, not all at once.
- **Something must drag the old form along.** For example, a bird pulls its line out of the page. This keeps the transformation causal. Fade the traces out within about 2 s, or they look like grass.
- **Make it big and close.** Add 3–4 hero agents that pass close to the camera, in screen space, with blur and ghost copies. Move the camera too, for example pitching up into the sky. These give the depth and the "wow" frame, which is also the cover.
- **Never hard-cut a leftover.** Fade remnants with alpha over ≥0.5 s. A piece that disappears in one frame reads as a bug ("是不是 bug 了").
- **Engineering rules.** `render(t)` is pure; `window.renderAt(t)` is the recording hook; one HTML file; no `Math.random` (hash per agent id).

## D · Sound: real recordings, the creator's music, measured balance
- **Music.** The user's reference creators' BGM can be used directly; don't refuse and don't synthesise. Numpy music-box plinks were "太难听".
  - Identify the track first: cut a 12 s mp3 and `curl -F file=@clip.mp3 https://api.audd.io/`. ShazamKit CLI fails with error 201.
  - Credit the track in the post, and attach the same track from the platform's music library when publishing.
  - Get the best source. xhs default downloads are HE-AAC 56k. Take the highest-`avgBitrate` stream from `__INITIAL_STATE__…video.media.stream` (h265, 128k audio) and download it with a Referer header.
- **Once identified, use the whole original, not the creator's clip** (2026-10-26, Jack:「下次音乐也未必要一定用一样的片段」). Use the creator's video as the identification route only. Get the full track, e.g. the official upload with the skill's pinned yt-dlp, audio only. Then pick the section that fits both the emotion and the rhythm.
  - Picture-first: list the picture's key moments (first tear, the transformation, the gust, the last page), then run `python3 scripts/music_fit.py full.wav --dur <film> --hits t1,t2:2,… --quiet 0-1 --swell <t>`. Cut the track at the best offset. The key moments must land on onsets within about ±40 ms; that matters more than which bar the clip starts on.
  - **Pick a track with one explosion point** (2026-10-26, Jack:「要选那种有一个突变点或者有个情绪点的音乐，这样你画面的变化才能和它音乐变化结合上」「不要选流行歌…选一些有大众认知度的」). An even groove (Summer's opening) gives the transformation nothing to land on. Prefer well-known instrumental soundtracks in China (久石让 / 宫崎骏 suites, famous film scores), not pop songs. Find the point by script: the largest jump of 3 s mean level after vs before (a near-silent fermata then a tutti is best: 《人生的旋转木马》 361 s version, 331.70 s, −56 → −24 dB). Put it exactly on the transformation frame: offset = point − t_transform. Resample every source to the mix rate first; a 44.1k file cut with 48k indices drifts by 9 %.
  - Even when the track is known first, the picture is still made and approved first (§0). Only then run `music_events.py` and move the picture's timing constants (T_MORPH, gust, last page) onto its events. Never design the picture as note-by-note choreography: keys v1/v2 did that and came out 「土」.
- **Mastered commercial track = 1:1.** Peaks are already at 0 dBFS, so add no gain and no extra limiting. Fit the SFX around the music. Pushing it was heard as "smaller and worse than the original".
- **SFX are real recordings, synced per event.** Sources:
  - Final Cut Pro library `/Library/Audio/Apple Loops/Apple/Final Cut Pro Sound Effects/`: pencil, room tone, tear, wings, low hit, whoosh, airy. Best first stop.
  - Logic Alchemy `/Library/Application Support/Logic/Alchemy Samples/`.

  Slice the pencil sound per written character. Put a low hit on the transformation frame. Wings follow the bird waves.
- **Hook the silence.** The first second must already make sound: pencil scratch plus room tone plus air. "刚进来没有配乐也没有声音" was a complaint.
- **Mix in code** (`mix.py`: numpy `put(file, t, gain, pan, fade)`, env vars `MUSIC_DB` / `SFX_DB`, `STEMS=1` writes `stem_music.wav` / `stem_sfx.wav`).
  - Balance **per section**, not by integrated LUFS. A sparse intro got buried under the pencil although the total looked fine.
  - The limiter ceiling is 0 dB, `alimiter=limit=1`. Set loudness with the gain before it, aiming for about −10 LUFS integrated. Never crush to get there: limiter gain reduction ≤3–4 dB, crest ≥10 dB per section.

## E · Iterate and ship
- **Audio-only change = remux, never re-render.** Use `-map 0:v -map 1:a -c:v copy`, to a **new filename**. If you kill a recorder, kill its ffmpeg child too: a stray child overwrote a delivered file and froze both picture and sound.
- **Gate before every delivery:**
  `python3 <skill>/scripts/ship_check.py out/film.mp4 --cuts <section seconds> --music stem_music.wav --sfx stem_sfx.wav --hits <every picture key moment>`
  It must print ✓. It checks frozen frames, audio length, LUFS, true peak, crest per section, music over SFX per section, and that **every** picture key moment sits on a music onset (±60 ms). Aligning one swell and laying the rest of the track over the picture fails: Jack 2026-10-26「视频没和频谱对应起来 属于是乱搞」. Don't let the user be the tester.
- **Kill rule.** A topic rejected twice on taste is dropped, not patched a third time. Never put people or hands on screen unless they already look good in a still; otherwise imply them with objects.
- **Post kit.** Write it with the `renhua` skill and show 2–3 alternatives with one-line reasons.
  - Title per §A: a short line, no technique words.
  - Body: hashtags only (topic tags + #数字艺术 #vibecoding #aha这也是艺术 …) plus the BGM credit.
  - Cover: the widest, most dynamic frame (hero agents near the camera), **no text on the cover**.

## F · Process that produced the good ones (作文本、日历) vs the 「土」 ones (秋千、萤火虫、键盘), 2026-10-27
Jack:「你去看一下你做它的流程和做日历还有做那个作文的时候有什么区别」. The tooling was the same; the order was not.
1. **Direction frame first.** Calendar shipped a 10 s direction frame, two directions in parallel, Jack picked, then the film. The rejected ones went straight to a finished film, so the look was never judged before audio, SFX and timing were stacked on it.
2. **The brief names one real place and its materials, never "big / lively / beautiful".** Calendar's brief: wall calendar, thin paper, torn fibres, backlit translucency, fibre → vein. Keys' brief asked for 「要大、要热闹、要美（城市灯海/星河/音乐厅）」 and got fireworks, lanterns, a skyline: screensaver kitsch. Write materials and one motivated light, not adjectives.
3. **Transform into natural matter rendered by shaders.** Paper → birds/sky, page → leaf. Man-made → fantasy set pieces built from primitives reads cheap.
4. **Picture first, then fit the music.** Calendar's picture was approved, then music_fit found the offset. Per-note choreography written into the first brief makes the agent spend its effort on timing instead of the look; lock the look, then cut to the track.
5. **Why the order was skipped although it was written.** Three things, all in the transcript: 「说实话都有十秒动态其实是不需要出图的」 (about the contact sheet) was generalised into "no separate frame stage"; 「咋这次又慢了」 was answered by merging frame and film; and the skill itself said "music before the direction frame" and SKILL.md said "audio first", so each later brief grew music constraints. Speed is solved by parallel directions; a user remark narrows one step, it never deletes one.

## Worked examples
- `~/Desktop/vibecoding/p5-mood-art/samples/calendar/index.html` (direction frame Jack called 「特别好」): real cm-scale set, window light, page mesh morphing into leaves, true lunar dates ending on 霜降. Read it before any new art short; it is the current quality bar.
`~/Desktop/vibecoding/p5-mood-art/samples/zuowen/` (published 2026-10-26 as 「老师说，梦想要写在纸上」):
- `index.html`: paper and sky shaders, tear, cells → birds, pulled lines, near birds, camera;
- `mix.py`: creator BGM 1:1, Final Cut SFX per character, stems;
- `shotmap.md`;
- `docs/coordination/current-work.md` in that project has every rejected round.
