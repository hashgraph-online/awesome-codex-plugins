---
name: sfxmint
description: "Client-side audio integration, UX, and Remotion timing guide for SFXMint (CC0 1.0 sound effects, seamless BGM, and AI-generated SFX/voice/ambience/music/video foley). Prefer SFXMint's Remote MCP for live tools and catalog discovery; use this skill for workflow rules, code snippets, and non-MCP REST/CLI usage whenever adding UI, game, or video audio."
---

# SFXMint — audio integration & workflow skill

SFXMint (https://sfxmint.com) provides CC0 1.0 sound effects and seamless looping BGM (WAV, MP3, OGG, and silence-trimmed `?trim=1` cuts with measured acoustics/LUFS/SHA-256 metadata) plus optional AI generation for custom SFX, packs, voice/dialogue, looping ambience, instrumental BGM, and frame-synced video foley.

## Live capabilities come from MCP, thin CLI, or the API

Do not rely on memorized tool names, set IDs, or pricing rules:

- **With SFXMint Remote MCP connected** (`https://sfxmint.com/mcp`): follow the live MCP `tools/list` and server instructions directly; all new tools, sound sets, and limits update server-side automatically.
- **Without MCP or to save context tokens (Thin Dynamic CLI)**: run `npx sfxmint tools` to list live remote + local tools on demand, `npx sfxmint help <tool>` for one tool's exact parameters, `npx sfxmint guide` for live server rules, and `npx sfxmint call <tool> '<json>'` (compact output by default; `--raw` for full JSON). Because the CLI forwards directly to `/mcp`, future tools and rules stay in sync automatically.
- **Plain HTTP**: discover current options live via `GET https://sfxmint.com/api/v1/roles?via=skill`, `GET https://sfxmint.com/api/v1/sets?via=skill`, `GET https://sfxmint.com/api/v1/search?q={words}&response=structured&via=skill`, or read `https://sfxmint.com/llms.txt` for the latest endpoints.
- Never invent a slug, set ID, or download URL. Use only URLs returned by MCP, the CLI, or the API, unchanged.

## Use this skill when

- Adding sound effects, ambience, voice, or background music to a web app, game, prototype, or code-driven video (Remotion, Motion Canvas).
- Wiring audio cleanly in client code (autoplay unlock, mute persistence, volume balance, frame-accurate video alignment).

## Do not use it for

- Searching the **free CC0 library** for vocal songs or speech/TTS (the free library holds SFX, ambience, and instrumental BGM; for custom voice/narration, bespoke SFX packs, or video foley, ask the user before using SFXMint's keyed AI generation tools).
- Real recordings of a specific product, brand, or person — SFXMint audio is AI-generated or synthesized.
- Visual game assets (transparent 512px icons, 9-slice UI kits, VFX particle masks) — use SFXMint's sister site GFXMint via Remote MCP (`https://gfxmint.com/api/mcp?ref=sfxmint`, docs at `https://gfxmint.com/mcp`).

## Core workflow rules

1. **Pick the right lookup**: use a **role** for one named interaction (`button-click`, `purchase-success`, `error`, `jump`, `coin`), a **set** for a whole product or game, and **search** (or MCP batch search) for descriptions. Search by what the sound *is* (`card pop`), not the scene around it.
2. **Retrieval is not listening acceptance**: text matches, scores, and file-QC metadata narrow candidates; they do not prove listening suitability. Do not promote `near_matches` into compliant candidates.
3. **Scale auditioning to project size**: for **1–3 events**, download your single best pick per event directly (never download multiple candidates for the same event) so the user hears them in context fast. For **4 or more events** (a whole app, game, or video), create one listening page (`create_listen_page` or `POST https://sfxmint.com/api/v1/listen?via=skill`, ~3 candidates per event, your pick first; zero credits spent while previewing) and tell the user they can pick on the page and press Done, or reply `"go ahead"` / `"use your picks"` in chat to download one recommended cue per event. Confirm the exact count first before spending 10+ paid download credits at once.
4. **Ask before paid AI generation, lock character voices, and never pay on the user's behalf**: when the library lacks a sound, or when custom voice, BGM, or video foley is needed, tell the user what is missing and ask before calling keyed generation tools. When generating multiple dialogue lines for the same custom character, design the voice once (first line or voice pack) and reuse its `reference_order_id` on subsequent lines so the voice stays consistent and does not spend extra voice-design credits. If an API/MCP/CLI response returns a `pay_url`, `buy_url`, `connect_url`, or `429`/`402` message, relay that message and link to the user as-is and do not retry from another address. If the user declines, list gaps under a `Missing` heading in `SOUNDS.md` or use another permitted source.
5. **Keep provenance clean**: when bundling files locally, keep downloaded originals, source `page_url`, license, and SHA-256 hashes in `SOUNDS.md` (record `page_url`, never temporary signed URLs containing `g=`). If you trim, filter, or level a file, keep the original, processing recipe, and output SHA-256 separately. For Steam or itch.io releases, note AI-generated audio disclosure in `SOUNDS.md` (see https://sfxmint.com/guides/steam-ai-disclosure-sound-effects).

## Audio UX rules (interactive apps & games)

Flag or fix these if the project breaks them (rendered videos are exempt from first-gesture and mute rules):

- **Unlock on first user gesture**: browsers block autoplay before a click/key/tap — call `audio.play().catch(() => {})` and never play on mount or page load.
- **Ship a persisted mute toggle**: store state in `localStorage`. Keep default volume ≤ 0.6 and UI cues around 0.3–0.5.
- **Keep UI cues crisp and sparse**: prefer `acoustics.onset_ms` < 50, `peak_ms` < 120, and duration ≤ 300 ms; one sound per event; no hover sounds on touch devices; never on every keystroke.
- **Mix across four volume tiers**: keep BGM (`0.25–0.35`) and ambience (`0.20–0.30`) underneath UI/footsteps (`0.35–0.50`) and impacts/pickups/voice (`0.70–0.90`) so foreground feedback stays clear instead of clipping or getting buried.
- **Prevent rapid-fire audio fatigue**: for footsteps, coin streams, rapid hits, or gunfire, enforce a `50 ms` minimum cooldown per cue and vary pitch slightly (`playbackRate` `0.94–1.06`) or rotate 2–3 variants so repeated triggers do not sound robotic.
- **Pick engine-ready formats**: preload the top 3–5 cues (`preload="auto"`). Prefer `?trim=1` WAV for tight hits and UI clicks (no MP3 encoder padding delay), and verified seamless loop WAV or OGG for BGM and ambience. For Roblox Studio projects, upload local audio with `npx sfxmint roblox-upload` (or MCP `upload_to_roblox`) to generate `SoundConfig.luau` with `rbxassetid://` IDs.
- **Preview cues together in context**: sharing a set or style organizes files, not sonic coherence.

## Code-driven video rules (Remotion, Motion Canvas)

- **Drive timing from animation constants**: read each event's frame directly from code so timing edits move animation and audio together. Never estimate timestamps from a rendered video.
- **Sound only key moments**: accent cuts, card landings, and reveals — not every motion. For fast staggers, compare one grouped cue against per-item cues.
- **Align the peak, not the file start**: start each cue early so its loudest moment lands on the visual hit:
  `from = at - round(acoustics.peak_ms / 1000 * fps)`
  Use `peak_ms`, not `attack_ms` (`attack_ms` excludes leading silence). Prefer WAV when exact frame alignment matters, since MP3 adds encoder framing delay. If `acoustics` is `null`, measure peak ms locally with `ffmpeg -loglevel error -i sound.mp3 -ac 2 -ar 48000 -f f32le - | python3 -c "import sys,array;a=array.array('f',sys.stdin.buffer.read());print(max(range(len(a)),key=lambda i:abs(a[i]))//96)"`.
- **Balance levels and prevent clipping**: use `acoustics.peak_dbfs` / `rms_dbfs` to set per-cue `volume`. After rendering, run `ffmpeg -i out.mp4 -af volumedetect -f null -` and lower volumes if `max_volume` exceeds `-1 dB`.
- **Deliver for human listening**: return the rendered video plus a table of event, frame, and sound, and list any unfilled cues.

## Integration snippets

Replace example URLs with URLs from the current MCP/API response (or local bundled paths for offline/app-store builds).

### React / Web — zero dependencies

```ts
// src/sfx.ts
const URLS = {
  click: "https://sfxmint.com/dl/ui-click-30.mp3",
  save: "https://sfxmint.com/dl/feedback-success-56.mp3",
  error: "https://sfxmint.com/dl/feedback-error-34.mp3",
} as const;

export type Sfx = keyof typeof URLS;
const cache = new Map<Sfx, HTMLAudioElement>();
let muted = false;

export function setMuted(m: boolean) {
  muted = m;
}

export function play(name: Sfx, volume = 0.5) {
  if (muted || typeof window === "undefined") return;
  let a = cache.get(name);
  if (!a) {
    a = new Audio(URLS[name]);
    a.preload = "auto";
    cache.set(name, a);
  }
  a.currentTime = 0;
  a.volume = volume;
  a.play().catch(() => {}); // blocked until first user gesture
}
```

Guide: https://sfxmint.com/guides/react-app-sounds

### Phaser 3

```js
const SFX = {
  jump: "https://sfxmint.com/dl/retro-game-jump-01.mp3",
  coin: "https://sfxmint.com/dl/retro-game-coin-52.mp3",
};

preload() {
  for (const [key, url] of Object.entries(SFX)) this.load.audio(key, url);
}
create() {
  this.sound.play("coin", { volume: 0.6 });
}
```

For loops, verify `loop_status` and use WAV with `loop: true`, starting after `Phaser.Sound.Events.UNLOCKED` if `this.sound.locked`. Guide: https://sfxmint.com/guides/phaser-web-game-sounds

### Remotion

```tsx
import { staticFile } from "remotion";
import { Audio } from "@remotion/media";

const FPS = 30;
const cardAt = (i: number) => 15 + i * 12;
const HIT = cardAt(8) + 15;
const WHOOSH_PEAK_MS = 159; // acoustics.peak_ms of the chosen file
const WHOOSH_AT = HIT - Math.round((WHOOSH_PEAK_MS / 1000) * FPS);

export const CardSounds = () => (
  <>
    {Array.from({ length: 8 }, (_, i) => (
      <Audio key={i} from={cardAt(i)} src={staticFile("sounds/pop.mp3")} volume={0.5} />
    ))}
    <Audio from={WHOOSH_AT} src={staticFile("sounds/whoosh.mp3")} volume={0.6} />
    <Audio from={HIT} src={staticFile("sounds/impact.mp3")} volume={0.8} />
  </>
);
```

## Downloading, hotlinking & CLI

- **Hotlinking**: `/dl/{slug}.mp3`, `.wav`, and `.ogg` are permanent (`Cache-Control: immutable`, CORS `*`). Browser playback is never counted. Never append query parameters to `/dl/` URLs (`via=skill` belongs on `/api/v1/` requests only and is optional, carrying no user data). Do not bulk-mirror the catalog.
- **API downloads & CLI**: non-browser downloads require an API key in `SFXMINT_API_KEY` (free keys at https://sfxmint.com/dashboard/keys; plans and credit packs at https://sfxmint.com/pricing).
- **Quick local install**: `npx sfxmint add coin jump hit` (or `--set <id>`) downloads files into `public/sounds` and writes `sounds.json` + `SOUNDS.md`. The `sfxmint` package also exports `createSoundboard(manifest)` for Web Audio unlock, overlap playback, and persisted mute. Dependency-free script alternative: https://sfxmint.com/examples/download-sounds.mjs.

## License

- **Public library**: CC0-1.0 — commercial use, no attribution, no signup.
- **AI-generated audio**: commercial use allowed in your own projects; not CC0 and may not be redistributed as standalone audio files.
