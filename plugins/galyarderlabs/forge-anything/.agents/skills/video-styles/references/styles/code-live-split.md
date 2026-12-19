# Code live split (`code-live-split`)

Family: pixel-dot-ascii · Status: inferred

The result renders on top while the code that makes it types out underneath, a small mascot in the corner.

- **Best for:** Coding explainers and "how I built it".
- **Avoid:** Non-technical viewers.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; typewriter with real syntax highlighting

## Concept

Live coding a launch in 26 lines. Remove a line and that part of the picture disappears.

## Palette

| Colour | Use |
|---|---|
| `#0f1120` | editor |
| `#82aaff` | functions |
| `#c3e88d` | strings |
| `#f78c6c` | numbers |
| `#c792ea` | keywords |
| `#ffd166` | cursor and key words |
| `#ff6b6b` | rocket red |

- **Type:** Cascadia Mono 31 px for code, never smaller; captions Segoe UI 44 px.
- **Light:** Flat illustration above, dark editor below.
- **Material:** Simple vector scene with one-tone shading, editor with line numbers and a highlighted current line.
- **Camera:** Locked split: 55% result, 45% code.
- **Transition:** Cut above, the code scrolls on below so the program stays one file.
- **Sound:** Lo-fi bed at 94 bpm, one key click per two characters.

## The look (every scene, not only the first)

- Top 55% is the result, bottom 45% is the editor.
- Run the code you show. Compile the finished lines and let them draw the picture, or do not show code at all.
- At most five short lines per beat, at 30 px or more.
- Editor uses a dark syntax theme.
- Mascot in a corner, never on the code.

## How it moves

Lines type at 20 to 30 characters per second. When a line is finished the top half updates.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Empty dark result, empty file | sky, ground, stand(rocket), ask("orbit?"): each finished line adds its part | Locked |
| tanks | Rocket on the hill | open(rocket), level = pump(t) * 0.9, two fills: the tanks follow the variable | Locked |
| liftoff | Same hill at dusk | fire(engine1, DOWN), lift(rocket, height), smoke(t): first flame, then height, then smoke | Locked |
| turn | Open sky | turn(rocket, tilt) leans it, trail("gold") adds the path, show prints degrees | Locked |
| staging | High sky | if (empty(tank1)) drop(tank1): the condition becomes true and the stage falls | Locked |
| orbit | Space | planet("earth"), orbit(rocket, speed): the ring appears with that line | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- The code on screen must really produce the result.
- Minimum 25 px font.

## Sources

- Reference reel from the author (inferred method)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
