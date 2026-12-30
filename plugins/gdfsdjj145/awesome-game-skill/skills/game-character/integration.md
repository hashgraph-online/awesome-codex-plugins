# Integrating a portrait

The keyboard in the exported previews uses arrows or A/D to move, J or Space to attack, K for hurt, L for death and R to reset. Move away from the target to miss. The actor signals a contact frame on every uninterrupted strike. Only the sparring demo and the host game decide whether the strike actually hits. The preview includes a sound toggle and four local WAV files. In a real game, use the game’s actual collision results for hit effects and sounds. The source PNG faces right by convention.

## Charged spells

For the Pro mage preset, hold J, Space or the on-screen attack button, then release to cast. Hold for 1.2 seconds to add up to 0.30 character heights to the demo's range. Holding never auto-fires. Hurt, defeat, focus loss and reset cancel a pending cast. Other presets still attack immediately.

Use `actor.startCharge()` in Web or `actor.start_charge()` in Godot on press and `actor.release()` on release. Read `actor.charging` and `actor.charge` (0–1). A host can cancel an active charge with the idle action. Direct attack events still perform a short cast. Host games decide their own damage, range and collision rules.

The optional build flags `--charge-ms 1200` (300–4000) and `--extra-reach 0.30` (0.10–0.40) change the default hold and range. Set `--cast-origin 0.76,0.28` to center the charging orb in the windup and `--cast-contact 0.97,0.35` to set the release point in the attack. Use fractional coordinates on the visible cropped image before mirroring, starting from the top left. With no matching pose the idle image supplies the point. Calibrate against the actual hand or staff. Saved settings travel with character.json and can be reused with --from.

## Web

Open web/index.html locally. To embed, copy the generated web folder under the game's assets. Keep the license files. Load character.js as a classic script. For Pro also load rig.js and pro.js before creating the actor. The standalone page uses manifest.js for local file support. In an existing HTTP app, use the JSON instead.

```js
const baseURL = new URL('./actors/knight/web/', document.baseURI);
const manifest = await fetch(new URL('character.json', baseURL)).then(r => r.json());
const actor = await GameCharacter.create({ manifest, baseURL, onHit: showImpact });
// In the existing update/draw loop, pass elapsed seconds.
actor.step(dtSeconds);
actor.draw(ctx, player.x, player.feetY, manifest.height);
```

Call actor.play('attack'), actor.play('hurt'), actor.play('death') or actor.play('reset') from game events. Use actor.facing for the mirror direction. The optional axis argument to step accepts -1..1 and returns an incremental preview displacement. Ignore it where your existing controller owns position. Keep the host's hit resolution, including misses. Use onHit only as a visual timing cue.

## Godot 4

Open godot/project.godot in the editor once for asset import, then run the main scene. For a fresh command-line launch, import textures **before** starting the game. The bundled verifier also performs this import. Replace godot with the installed Godot 4 binary if needed.

```sh
godot --headless --path character-demo/godot --import
godot --path character-demo/godot
```

To embed, copy Character.tscn, Character.gd, Rig.gd, character.json, assets/, the license files and (Pro) SpringMeshFighter.gd together into a new subdirectory under res://. Keep the preview project.godot outside the host project. Include **/character.json in the export preset's non-resource filters.

Instantiate Character.tscn as a child of the existing character at the feet. Set facing via set_facing(1) or set_facing(-1) and pass set_moving(true) while walking. Forward combat events to play("attack"), play("hurt"), play("death") and reset(). Use contact for impact presentation and finished for returning to normal visuals. Keep existing physics and damage signals intact.

## Acceptance in an existing game

Record a baseline. Compare a normal attack, a second press during windup, hurt before contact, death followed by attack, and reset. An uninterrupted attack emits one visual contact. An interrupted windup emits none. Check the planted foot and facing in the actual camera. Check collisions, jump and damage against the baseline. Review the diff. To roll back remove the new event connections and visual child, restore the original sprite visibility, then remove only the generated files you added.
