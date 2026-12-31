# HaryAI plugin for Claude Code, Codex, Gemini CLI, Antigravity, Grok Build and Devin

The `haryai` plugin lets your coding agent make images, videos and audio, and run chat models, through [HaryAI](https://haryai.com/en?utm_source=github&utm_medium=readme&utm_campaign=plugins), the model store for builders, AI filmmakers and dreamers, with video, image and chat models below their official prices.

It has two skills: `haryai-media` for images, video and audio, and `haryai-models` for text work on cheaper chat models. For every job the agent reads the models on sale and works out what gets you a result you accept for the least money in total: a clear brief is made once, a vague one may start with cheap variants, and a job that a cheaper model would get wrong goes to one that gets it right first time. It shows the price and what it saves against the official price, and spends nothing until you say yes.

## What it does

- **Project assets.** App icons and favicons, social share cards (Open Graph), hero and product images, illustrations and posters. It generates one master image per asset and cuts it locally into every size the project needs. Then it puts the files where the framework expects them (Next.js, Vite, Astro, iOS, Android, Chrome extensions).
- **Image edits.** It changes an existing image from a description, or keeps a person or a product from a reference photo. It shows the same scene from another camera (a reverse shot, a high wide shot), erases what shouldn't be there and extends a frame to another ratio without redrawing what was in it: [haryai.com/en/ai-camera-angle](https://haryai.com/en/ai-camera-angle), [haryai.com/en/ai-erase-expand](https://haryai.com/en/ai-erase-expand).
- **Video.** Clips from a prompt, a first and last frame, or reference images. When the look isn't settled it can make a still first; when it is, it goes straight to the clip.
- **Audio.** Voiceovers and dialogue written line by line, in a voice from a recording or a preset one; sound for a silent clip; a finished video dubbed into another language with subtitles; a recording split into voices, music and effects.
- **Character sheets (人设图).** One photo or description made into the four-panel sheet short-drama makers give Seedance (face front, profile, body, back), checked panel by panel, then cited in each shot's prompt so the cast stays the same. How it works: [haryai.com/en/ai-character-sheet](https://haryai.com/en/ai-character-sheet); the whole short-drama method, chapter by chapter: [ai-short-drama-workflow](https://github.com/haryai-com/ai-short-drama-workflow).
- **Product photos (商品图).** From your photo of what you sell: a white-background main image made pure white and cropped to the shop's rules (Amazon, Google, 淘宝, 京东, 拼多多), and lifestyle scenes, each checked against the photo and marked as AI-made. How it works and a three-model test: [haryai.com/en/ai-product-photo](https://haryai.com/en/ai-product-photo).
- **OpenDesign TV.** It sets HaryAI up in [OpenDesign TV](https://github.com/nexu-io/opendesign-tv)'s model settings (Seedance, image and chat models), and puts clips from models those settings can't run, such as Kling and HappyWan, on its canvas.
- **Ads on Meta and TikTok.** It takes a finished video to your ad account: Meta through Meta's own Ads CLI, TikTok through TikTok's own MCP server, asking before each step and leaving new ads paused. Step by step: [haryai.com/en/claude-meta-ads](https://haryai.com/en/claude-meta-ads).
- **Free tools.** With no key and nothing spent: the first and last frame of a video, a grid image cut into panels, the colour palette of a still, how long a script takes to say, a shot list opened as a storyboard you can edit, a picture or video in another shape, what TikTok, Reels and Shorts cover on a vertical frame, clips joined into one MP4, a video's opening frames in one picture, two videos compared frame by frame, the metadata of a file shown and removed, GIFs, reversed and looped clips, and a video's sound as MP3. In the browser: [haryai.com/free-tools](https://haryai.com/en/free-tools?utm_source=github&utm_medium=readme&utm_campaign=plugins).
- **Cheaper text work.** It quotes and runs large batches (translating, summarising, tagging many files) on a cheaper chat model.
- **Code that calls a model.** It writes code against HaryAI's OpenAI- and Anthropic-compatible API.
- **Your habits.** It notes what you pick and reject, and how much it may spend without asking, in `~/.haryai` on your computer, and follows that next time. `haryai.mjs notes --clear` forgets it.

The plugin names no model. It reads the live list from [haryai.com/models.json](https://haryai.com/models.json), so new models and price changes reach it without an update.

## Install

Claude Code:

```
/plugin marketplace add haryai-com/plugins
/plugin install haryai@haryai
```

Codex:

```sh
codex plugin marketplace add haryai-com/plugins
codex plugin add haryai@haryai
```

Gemini CLI (asks for your key on install):

```sh
gemini extensions install https://github.com/haryai-com/plugins
```

Antigravity:

```sh
agy plugin install https://github.com/haryai-com/plugins
```

Grok Build (Cursor): clone the repo into `~/.cursor/plugins/local/haryai` and reload the window (a team admin can also import `https://github.com/haryai-com/plugins` under Dashboard, Plugins & MCPs).

Devin: Customize, Plugins, Add plugin, From repository, with `https://github.com/haryai-com/plugins`; then save the key as a secret named `HARYAI_KEY`.

Any other agent that loads skills: copy the two folders in `skills/` to where it reads skills from.

Then give it your key. You can get one on your [HaryAI account page](https://haryai.com/en/dashboard?utm_source=github&utm_medium=readme&utm_campaign=plugins), which also has a prompt that installs the plugin and stores the key for your agent; a verified new account comes with a small balance to try it. The skills read the key from the environment variable `HARYAI_KEY`, or else from the file `~/.haryai/key`. Desktop apps don't read your shell profile, so keep it where your agent keeps settings (Codex: `[shell_environment_policy.set]` in `~/.codex/config.toml`; Claude Code: `env` in `~/.claude/settings.json`) or in that file.

It needs Node 18 or later and has no other dependencies. To resize images it uses `sips` (macOS), ImageMagick or ffmpeg, whichever is installed. The free tools for videos and images need ffmpeg.

## Use

Ask in plain words, for example:

- "This project needs an app icon with favicons and a share card for the home page."
- "Make a product photo of this mug on a marble counter" (with the mug's photo attached).
- "For the landing page hero, a 5 second clip of a barista pouring latte art."
- "Translate every file in docs/ into Japanese with a cheaper model. How much would it cost?"

The agent replies with its choice and a quote, for example *"Nano Banana 2.1 for both, 1K icon and 2K card: about $0.042 on HaryAI, $0.084 at the official price"*. It waits for your yes, then makes the files and places them.

## Develop without spending

`dev/mock-gateway.mjs` is a fake HaryAI gateway. Images come back as solid-colour PNGs of the requested size, video tasks run through to a tiny mp4, and audio answers in the request with links to placeholder files. It records every request in `dev/mock.log`.

```sh
node dev/mock-gateway.mjs
export HARYAI_BASE_URL=http://localhost:8787 HARYAI_KEY=mock HARYAI_POLL_SECONDS=1
claude --plugin-dir .     # or install it in another agent as above
```

Add `--dry-run` to any `haryai.mjs image`, `video` or `audio` command to print the quote and the exact request without sending it.

## Layout

```
.claude-plugin/marketplace.json        Claude Code marketplace
.claude-plugin/plugin.json             Claude Code manifest (Devin reads it too)
.agents/plugins/marketplace.json       Codex marketplace
.codex-plugin/plugin.json              Codex manifest
gemini-extension.json                  Gemini CLI extension
.antigravity-plugin/plugin.json        Antigravity manifest
.cursor-plugin/plugin.json             Grok Build (Cursor) manifest
assets/logo.png
skills/haryai-media/SKILL.md                 images, video and audio: choose, quote, ask, make, remember
skills/haryai-media/scripts/haryai.mjs       models, quote, image, video, audio, notes, note
skills/haryai-media/references/assets.md     sizes, kinds of model, where files go
skills/haryai-media/references/video.md      ways to spend less, prompts, chaining clips
skills/haryai-media/references/audio.md      the five audio jobs, prompts, voices, dubbing
skills/haryai-media/references/opendesign-tv.md  HaryAI in OpenDesign TV's settings, clips onto its canvas
skills/haryai-media/references/ads.md        a finished video into Meta or TikTok ads
skills/haryai-models/SKILL.md                text work on cheaper chat models, code that calls them
dev/mock-gateway.mjs                   fake gateway for testing
```

## License

MIT. Run by JustOG, Inc. Questions: support@haryai.com
