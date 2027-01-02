# Slot-Swap Contract, Clone Mode Routing & Style Board Graduation

Consult this reference at Step 3 (mode routing, slot confirmation and the new world of the story) and Step 5 (saving a reusable **Board**) of `openclips-viral-clone`.

## 1. Clone Mode Auto-Router (4 Production Lanes)

Choose the approach after reviewing the footage. Offline measurements leave `clone_mode` open. Check any suggested mode against the film.

| `clone_mode` | When it applies | Preserved structure | Brand replacement path |
|---|---|---|---|
| `talking_head_edit_clone` | Person speaking to camera with jump cuts, punch-ins, captions, and graphic/B-roll inserts | Exact cut cadence, punch-in rhythm (`1.0x <-> 1.18x`), caption y-band/timing, behind-head typography (`adapters/matte.py`), insert beats | User's own footage (`edit.trims` + `tight_cut`), or original **Cast** with `openclips-avatar-6` and `openclips-voice` for exact speech, `openclips-muse-video-2` for performance with a checked join, or direct on-camera speech routed by spoken language (`openclips-video` for EN/ES/KO/JA/PT/MS; `openclips-omni-flash` for SR/CG/HR/BS and all other languages) |
| `motion_graphics_clone` | Kinetic typography, UI/SaaS product demos, charts, explainers, 2.5D/3D worlds with no primary talking head | Exact beat durations, camera choreography (`kit/camera_rig.js`), palette polarity, measured font heights, easing curves, transition vectors | Rebuilt interactive HTML/CSS/GSAP/SVG scenes + `kit/video/widgets/` + verified **Account** product details, numbers & hex palette + Kit tactile SFX first |
| `product_ugc_clone` | Handheld creator holding, pouring, unboxing, or demonstrating a physical product | Frame-0 friction/action hook, handheld framing, raw native-app captions (thin sans/serif, zero glossy agency pills), natural room acoustics | Exact raster product photos (`cast keep`) + `branded-prop` **Cast** sheet + single-model person+product generation (`openclips-video` or `openclips-omni-flash` per language — never static avatar + floating prop) |
| `cinematic_broll_clone` | Camera-led visual story, luxury brand, travel, architecture, or faceless narrative montage | 3+ framing scales (`ews`/`ws`/`ms`/`macro`), kinetic life inside every frame, lighting polarity, music/foley cadence, minimal closing frame | Account's own moving footage OR unified-lighting keyframe board (`pick: true`) anchored to **Cast** place/prop sheets -> 2–3 choreographed multi-shot takes (or single-shot takes for hero vehicles/products) + `audio_mode: "native"` |

## 2. Interactive "What to Swap" Slot Matrix

Before calling `plan` (`action: check`), convert `swappable_slots` (or `beat_map` + `steal_for_brand`) into one scannable table and wait for the person's choices:

| Window | Reference Slot | Preserved Mechanic | Proposed Brand Swap (`ACCOUNT.md` / `Cast`) | Mode (`ai_writes` / `mine` / `upload` / `generate`) | Est. Cost |
|---|---|---|---|---|---|
| `0:00–0:02` | Opening hook claim + title | 2-line contrast, hard cut at `1.8s` | Brand-truth hook aligned to `awareness_stage` | `AI writes` / `Type` | `$0.00` |
| `0:02–0:06` | On-camera presenter / hero | `1.15x` punch-in at `3.4s`, eyes `32%` | Account presenter / ordinary Cast + voice | `Upload` / `Generate` | `$X.XX` |
| `0:06–0:14` | Proof screen / product UI | 3–4s interactive state changes, `1.3x` zoom | Rebuilt HTML product UI or real screen capture | `Upload` / `HTML ($0.00)` | `$0.00` |
| `0:14–0:20` | Closing payoff & CTA | Minimal overlay / action pill (`<= 4` items) | Account offer, logo (`cast keep`), URL | `AI writes` / `Type` | `$0.00` |

**Slot-Swap Rules:**
- Every slot in `stays_behind` is forced to swap—never offer `"Keep original"` for third-party logos, voices, faces, music, or copyrighted footage.
- Quote every `Generate` row with two decimal places (`$X.XX`) and roll the exact total into `plan` (`action: check`) before spending.
- Reuse approved body/presenter/music assets across hook, awareness-stage, or language variants automatically via `plan` (`action: variants`, `run: <source_run>`, `plan: {variants: [...]}`) or explicit `reuse_from: {run, item}` (`$0.00`).

## 3. The Same Story in Another World

A remake that only changes the words and the colours looks like the Reference in another paint. Write one line for each turn of the film before you draw it: what this does for the story, and what does the same work in the day of the new customer.

| In the Reference | Its work in the story | For a bakery | For a dental practice |
|---|---|---|---|
| A parcel that travels through every shot | The one thing that the story follows | One loaf with its own cut on the crust and a name on its tag | One tooth on the X-ray, with its number |
| A courier scans a code | Somebody starts it all with a small act | The baker turns the oven dial | The assistant taps the chair's screen |
| `Delivered` on each parcel | Many small ends show the scale | Each loaf with another name and another time | Each patient card with another date |

- **The thing that the story follows** has a face from the first frame: a picture, a name or a shape that no other thing in the film has. It stays the same through every shot, also small and also in the last frame before the logo.
- **Nothing of the old trade stays**, also not as a small sign: its tools, its commands, its jargon, its units.
- **Things that stand for many differ from one another.** Give each its own picture, name or number. The same number on all of them reads as a copy.
- **Colour:** the large grounds come from the Account's palette, or are lighter and darker steps of it. A grey that only came along from the Reference makes the film nobody's.
- **Numbers:** a number that is an example says so beside it, in words that can be read on a phone.
- **The widest shot shows the most.** Look at its four edges in a still: a wall, a floor or a crowd that ends inside the picture gives the set away. What leaves a place takes its shadow along, and what comes covers the hole that waits for it.

## 4. Save the Board

Use `style learn` with the active Account and Board. This example is a partial patch for a presenter with a demonstration above them. Adapt each choice to the inspected material and the person’s instructions.

```json
{
  "action": "learn",
  "account": "<account>",
  "board": "<board>",
  "style_parts": {
    "drawn": "A steady eye-level portrait fills the lower region. A hand moves through the working interface above.",
    "colours": "Warm whites and deep charcoal, with one clear accent.",
    "finish": "Soft sidelight keeps skin texture and fabric visible.",
    "avoid": "Watermarks and baked-in synthetic print."
  },
  "manner_patch": {
    "pacing": {"cuts_per_minute": 20, "shot_seconds_min": 1, "shot_seconds_max": 4},
    "split_y": 0.48,
    "captions": {"enabled": true, "center_y": 0.52, "words_per_block": 3},
    "transitions": {"default": "hard-cut"},
    "sound": {"music_energy": "low", "master_lufs": -14, "duck_db": -16}
  },
  "look_patch": {
    "feel": "Clear and warm",
    "captions": {"ground": "box", "words": 3, "stress": "accent", "motion": "calm"}
  },
  "approve_style": false
}
```

- Use `approve_style: true` only with approval. For a new Style, provide all three required sections. The word limits are 80 for `drawn`, 30 for `colours`, 80 for `finish` and 25 for optional `avoid`. Colours are described in words here. Put Account hex tokens in `look_patch`.
- `split_y` and `captions.center_y` are shares of frame height. The renderer clamps caption boxes to the Format’s safe area. An explicit `edit.seam` on a vertical Run can place the caption on a moving seam. To return to edge positioning, patch `captions.position` with `upper-safe` or `lower-safe` and omit `center_y`.
- The suggested Manner includes median cut rate when supported. Split and caption placement require observations on all References with a spread of at most four percentage points. The face must stay on the same side of the split. Confirm the visual choices and merge approved changes explicitly. A missing suggestion leaves existing Manner settings unchanged.
- Store median shot length, speech pace, typography, audio cues and the reusable sequence of actions in the Series Playbook. Describe what changes on screen during each beat. Study the opening, middle and close. Only the primary Reference contributes the timeline used for the offline comparison.
