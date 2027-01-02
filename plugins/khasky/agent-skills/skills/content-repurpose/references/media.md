# Media - images, video and the `attachments` key

Phase 10 detail. Read it once the user has named a picture or a video; `No media` needs nothing from here.

**Images.** The supplied file is resolved into `media/` and it is the approved picture. Nothing is drawn or generated: a user who has no picture answers `No media`. Then, without another question, `content-image-adapt` is called with the approved picture and the posts folder. It writes two pictures beside the post files, `horizontal.png` (16:9) and `vertical.png` (9:16), and says which platforms take each; a picture no listed platform takes is not written.

**Video.** One source file becomes stills and a short, both made with video tooling already on the machine (`ffmpeg` is the usual one; confirm it answers first, and where nothing is installed ship the posts text-only and say what was skipped). Stills: at most 4 frames, chosen as the moments the posts talk about, never ticks off a stopwatch. Make a vertical 9:16 cut following the duration guidance in `content-video-create`. Aim for 40 to 60 seconds when the footage supports a deeper explanation, or 10 to 30 seconds for a quick demonstration. Keep the moment that proves the point. Check the exported duration against the shortest verified maximum for the formats receiving that cut. Never deliver less than 10 seconds on any platform. If the source is too short or the limit falls below 10 seconds, report the constraint and use an eligible still where possible. The still that best carries the post becomes its picture and goes through `content-image-adapt` like a supplied image. Each form file declares the pictures, the other stills or the short its platforms can take.

**Covers from an approved video.** When the post and video tell the same story, compare settled frames from the opening, evidence and outcome before commissioning separate artwork. Prefer a frame that identifies the subject and makes sense without playback. Skip partial typing, transitions and unexplained numbers. Take each orientation from its own final edit when available. Check the phone view and any required crop, including the central 4:5 area of a tall cover. Preserve prior covers when replacing them. Refresh attachment descriptions and embedded previews together. Keep alternate frames outside the attachment list unless requested. Cite the selected time in the handoff.

**Frontmatter.** Media is declared after `hashtags`:

```yaml
attachments: [{ file: horizontal.png, frame: horizontal, alt: "<what it shows and what it means>" }, { file: vertical.png, frame: vertical, alt: "<what it shows and what it means>" }]
```

Each form file lists the pictures its own platforms take: both entries where its group mixes wide and square-or-tall frames, one where it does not. The `frame` marks alternatives rather than a carousel, and the publisher gives each platform the one that matches its shape. Paths are relative to the campaign folder. Alt text is in the output language and carries no date; the publisher types the post's `title` as alt where a platform offers the field. `No media` is an answer about pictures, never about which forms get written.
