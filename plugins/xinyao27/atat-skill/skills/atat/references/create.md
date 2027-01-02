## `atat create image` (alias `atat image`)

```sh
atat create image "a paper boat on a calm lake at sunrise"
atat create image "flat app icon, a blue @@ on white" --size square --out assets/icon.png
atat create image "restyle this sketch in warm studio lighting" --image draft.png --size landscape
```

It draws with whoever draws in AtAt, so you never pick a service: the agent or image service the
user picked on the Draw chip in AtAt Settings → Agent → Providers (Codex, Grok, Antigravity,
Google, OpenAI, OpenRouter, Grok API, fal, Recraft, BytePlus), else their OpenAI, Google or
OpenRouter key. Pass up to 6 local reference images with repeatable `--image <path>`. `--size`
takes `auto` (default), `square`, `landscape` or `portrait`. A picture takes up to a few minutes;
run it once per picture you need.

```json
{"drawer": "Codex", "path": "/var/folders/…/T/GeneratedImages/3f2a….png"}
```

Without `--out` the file stays in a temporary folder for a day; `--out` copies it to that file,
or into that folder when it is one, and never replaces an existing file. `needs_setup` means
nothing is set up to draw: tell the user its `message`, which names where to turn it on.
`needs_plan` means the user's plan doesn't cover it. Write the prompt in full: subject, style,
composition, colours, and any text the picture must show.

## `atat create video` (alias `atat video`)

```sh
atat create video "raindrops rippling across neon Tokyo asphalt at dusk, slow dolly in"
atat create video "camera orbits this ceramic mug on a wooden desk" --image mug.png --aspect 16:9 --duration 8 --out hero.mp4
```

Generates an MP4 video clip with the provider picked on the Video chip in AtAt Settings → Agent →
Providers (Google, Grok API, BytePlus, fal, Runway), else any configured Video provider key on
this Mac. Pass up to 6 reference images with `--image <path>` (start frame or multi-image input).
`--aspect` takes `16:9` (default), `9:16` or `1:1`; `--duration` takes `1`–`30` seconds (default
`8`, mapped to the closest duration the provider supports); `--no-audio` mutes generated sound
where supported. Video generation commonly takes 30–180 seconds; run it once per clip.

```json
{"path": "/var/folders/…/T/GeneratedMedia/8c1e….mp4", "provider": "Google Omni Video"}
```

## `atat create music` (alias `atat music`)

```sh
atat create music "warm lo-fi jazz piano with upright bass and vinyl crackle, 88 bpm" --instrumental
atat create music "upbeat synth-pop chorus" --lyrics "City lights wake up tonight…" --clip --out chorus.mp3
```

Composes a song or instrumental track with the provider picked on the Music chip in AtAt Settings →
Agent → Providers (Google, ElevenLabs, fal), else any configured Music provider key on this Mac.
Optional flags: `--lyrics <text>` or `--lyrics-file <path>`, `--instrumental`, `--clip` (short ~30 s
preview on Google Lyria), repeatable `--image <path>` (visual inspiration on Google Lyria), and
`--out <path>`.

```json
{"lyrics": "…", "path": "/var/folders/…/T/GeneratedMedia/4a9b….mp3", "provider": "Google Lyria"}
```

## `atat create speak` (alias `atat speak`)

```sh
atat create speak "Welcome back to AtAt." --instructions "warm, unhurried documentary narrator" --out intro.wav
atat create speak "Host: Ready to ship?\nGuest: Let's roll." --speakers "Host=Kore,Guest=Puck"
```

Synthesizes spoken narration or two-speaker dialogue with the provider picked on the Speak chip in
AtAt Settings → Agent → Providers (Google, ElevenLabs, Fish Audio), else any configured Speak
provider key on this Mac. Optional flags: `--voice <name|id>`, `--instructions <style>`,
`--speakers "<Speaker=Voice,...>"` (multi-speaker dialogue on Google Gemini TTS), and `--out <path>`.

```json
{"path": "/var/folders/…/T/GeneratedMedia/9d2c….wav", "provider": "Google Gemini TTS"}
```
