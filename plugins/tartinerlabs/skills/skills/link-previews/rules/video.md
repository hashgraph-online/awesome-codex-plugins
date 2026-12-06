---
title: Video
impact: MEDIUM
tags: og-video, mp4, animated, gif, loop, telegram, discord, imessage, poster
---

**Rule**: For a moving preview, keep the static image and add a short, silent, looping MP4 through `og:video`. Do not use an animated GIF as the preview image.

**Evidence**: Apple (TN3156) downloads and auto-plays an `og:video` that points to a playable file such as an MPEG-4, and limits a page's preview assets to 10 MB in total. Discord's documentation plays MP4, WebM, and MOV inline, but only when `og:type` is a video type or `twitter:card` is `player`; it requires `og:image` as the poster and hides the description in that layout. Meta's documentation requires `og:video:width` and `og:video:height` and says inline playback is not guaranteed. Signal's client reads no video tag. X's last published documentation used only the first frame of an animated GIF. Telegram has been observed playing an `og:video` MP4 inline with a "GIF" label, but publishes no requirements.

```html
<meta property="og:video" content="https://example.com/og.mp4">
<meta property="og:video:secure_url" content="https://example.com/og.mp4">
<meta property="og:video:type" content="video/mp4">
<meta property="og:video:width" content="1200">
<meta property="og:video:height" content="630">
```

## Where It Plays

| App | `og:video` MP4 | Basis |
|---|---|---|
| Apple Messages | Plays automatically | Documented |
| Discord | Plays, with a video `og:type` or a `player` card | Documented |
| Telegram | Plays, labelled "GIF" | Observed, undocumented |
| Facebook | Not guaranteed | Documented |
| X | No; needs a `player` card | Last documented |
| Signal | No | Client source |
| Slack, WhatsApp, LinkedIn, Teams | Unknown | Undocumented |

An animated GIF as `og:image` is documented to animate nowhere. Treat every "unknown" as a static image, and test in the apps the audience uses before promising a moving preview.

### When Building

- **Get the static preview right first.** Most apps show only the image, and apps that play video still use it as the poster.
- **Make the first frame match the static image,** so the card does not jump when playback starts.
- **Use the same 1200×630 size** as the image, and declare the width, height, and type.
- **Keep it short and light:** a few seconds, around 1 MB. Apps download the file before showing anything.
- **Make it loop cleanly,** with the last frame leading back into the first.
- **Remove the audio track.** Apps that auto-play do so muted, and a silent file is what messaging apps treat as an animation.
- **Encode as H.264 in an MP4 container,** with the index at the start of the file so playback can begin before the download ends.
- **Serve the file itself** over `https`, from a URL that returns `video/mp4`. A page that embeds a player does not play inline.
- **Decide the Discord trade-off deliberately.** Keeping `og:type` as `website` shows Discord the static image with its description. Changing it to a video type plays the clip there but drops the description, and changes how other apps classify the page.
- **Keep the motion calm.** A preview that flashes or moves fast in someone else's conversation reads as an advert. Avoid flashing altogether.

With `ffmpeg`, a clip can be prepared like this:

```bash
ffmpeg -i input.mov -an -c:v libx264 -pix_fmt yuv420p -vf "scale=1200:630" -movflags +faststart og.mp4
```

`-an` drops the audio, `yuv420p` is the pixel format every player accepts, and `+faststart` moves the index to the start.

### When Auditing

- An animated GIF used as `og:image`: heavy, and shown as a still almost everywhere
- `og:video` with no `og:image`, leaving most apps with no picture at all
- A video whose first frame is blank or differs from the static image
- A video file of several megabytes, or one with an audio track
- `og:video` pointing at a page, a streaming playlist, or an `http` URL
- Missing `og:video:type`, width, or height
- A relative `og:video` URL

### Why This Matters

Movement makes a link stand out in the few apps that play it, and costs nothing in the rest as long as the static image is still there. The risk is in doing it the wrong way round: a GIF image or a video-only setup makes the preview worse for most people.

### Alternatives

A page that is itself a video (a film, a recording, a demo) should use a video `og:type` and, for X, a `player` card; that is a larger setup with its own requirements. A site whose audience is on apps that show only the image gains nothing from a video and can skip it.
