# Scene Template

Use this template when creating a machine-readable scene file at `scenes/chapter-{NN}-scene-{NN}.md`.

```yaml
---
title: "{Scene Title}"
chapter: chapter-{NN}
scene: {N}
pov: {character-kebab}
location: {location-kebab}
characters:
  - {character-kebab}
mentions:
  - {referenced-character-kebab}
arcs-advanced:
  - {arc-kebab}
status: {outline|draft|revised|final|complete}
date: {YYYY-MM-DD}
time: "{HH:MM}"
travel-hours: {N}
travel-mode: {one of the story.md travel-modes}
outcome: {yes|no|yes-but|no-and}
sequel: {true|false}
dilemma: "{The choice the POV character must make in the sequel}"
state-changes:
  - character: {character-kebab}
    knowledge: "{What they learned in this scene}"
  - character: {character-kebab}
    physical: "{An injury or other bodily change that carries forward}"
  - target: {artifact-kebab}
    owner: {character-kebab}
    change: "{What happened to the object}"
---
```

Include only applicable fields.

- Set dates promptly. Time can also be dawn/morning/midday/afternoon/evening/night. Undated scenes skip clock and route checks. Positive travel without dates warns. For journeys use numeric minimum hours since previous scene. Insufficient time errors. With configured modes and geography, insufficient distance coverage warns (fastest mode if unspecified).
- References and memories go in `mentions`. For enduring changes use `character` with `knowledge`, `physical` or `emotional`. Match `knowledge-state` in `continuity/state.md` including any `fact` id so later context reflects learning. Only artifacts use `target` with `change` and optional new `owner` or `location`. Check against `object-state`.
- `outcome` records goal success. Prefer complications. Three consecutive clean wins warn. For pure reactions omit outcome and set `sequel: true` with optional `dilemma`. Ordinary action can omit both sequel fields.

## Purpose

What this scene changes for plot, character, theme, or reader knowledge.

## Sequel

For `sequel: true` scenes — the reaction → dilemma → decision half that follows a scene ending in a setback:

- **Reaction:** How the POV character processes the setback emotionally
- **Dilemma:** The impossible choice they face between the options available
- **Decision:** What they decide to do next — the goal that launches the following scene

## Continuity Notes

Track character state, object state, knowledge, timing, and location facts that later chapters must preserve.
