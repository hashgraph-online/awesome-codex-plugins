# Audio visualiser (`audio-viz`)

Family: ui-type-abstract · Status: showcase

Radial spectrum bars around a centre disc, a mirrored waveform and a beat counter.

- **Best for:** Music, podcasts, voice-led clips.
- **Avoid:** Silent content.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; FFT from the real audio file

## Concept

The soundtrack flies the rocket. What you hear is the same data as what you see.

## Palette

| Colour | Use |
|---|---|
| `#07071a` | background |
| `#ff5fa2` | low tones |
| `#ffd23f` | middle |
| `#5cd6ff` | high tones |
| `#f4f2ff` | rocket |

- **Type:** Consolas for the beat counter and labels, Segoe UI Black captions.
- **Light:** Bars glow by 14 px. The inner disc is lit by the level of the sound.
- **Material:** Round-capped bars of 8 px, hue by angle; one oscilloscope line under the ring.
- **Camera:** Locked; the ring scales by 3% with the bass.
- **Transition:** Cut on the beat.
- **Sound:** Pulse bed at 120 bpm. Analysed with an FFT at 30 frames per second, smoothed over three frames and stored in spectrum.js.

## The look (every scene, not only the first)

- Drive the bars with the FFT of the final soundtrack, smoothed over 3 frames. Never with random numbers.
- Give the ring a job: here it is gauge, engine, compass, joint and orbit.
- Hue shifts around the circle, round caps, glow.
- Beat counter in a monospace face.
- Rebuild the spectrum file after every change to the sound (npm run spectrum).

## How it moves

Bars are driven by the FFT of the actual audio, smoothed over 3 frames.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Ring with the rocket in its centre, beat counter at the top | Bars wake up with the first bass note, a yellow ? lands | Locked |
| tanks | Same ring as a gauge | Only bars up to 90% are lit: cyan for oxygen, orange for fuel | Locked |
| liftoff | Ring above, flat row of bars below | The low tones shoot down as exhaust, the ring lifts | Ring rises with the level |
| turn | Ring as a compass | The loudest bars wander from top to the right with the rocket | Locked |
| staging | Two half rings | The lower half falls and goes grey, the upper one keeps the colours | Locked |
| orbit | Earth in the centre, ring as orbit | The capsule runs round, bars rise where it passes | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Never fake the audio data. Read it from the file.

## Sources

- its-applied-ai: audio viz

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
