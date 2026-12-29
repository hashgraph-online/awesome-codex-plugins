# Media - images, video and the `attachments` key

Phase 10 detail. Read it once the user has named a picture or a video; `No media` needs nothing from here.

**Images.** The supplied file is resolved into `media/` and it is the approved picture. Nothing is drawn or generated: a user who has no picture answers `No media`. Then, without another question, `content-image-adapt` is called with the approved picture and the posts folder. It writes two pictures beside the post files, `horizontal.png` (16:9) and `vertical.png` (9:16), and says which platforms take each; a picture no listed platform takes is not written.

**Video.** One source file becomes stills and a short, both made with video tooling already on the machine (`ffmpeg` is the usual one; confirm it answers first, and where nothing is installed ship the posts text-only and say what was skipped). Stills: at most 4 frames, chosen as the moments the posts talk about, never ticks off a stopwatch. The short: vertical 9:16, cut to the shortest verified video limit among the platforms that take video, keeping the moment the proof lands. Where `x` takes the short, it runs at least 10 seconds: X's ranker counts a quality view only from there (`content-campaign-plan/references/platforms.md`). The still that best carries the post becomes its picture and goes through `content-image-adapt` like a supplied image. Each form file declares the pictures, the other stills or the short its platforms can take.

**Frontmatter.** Media is declared after `hashtags`:

```yaml
attachments: [{ file: horizontal.png, frame: horizontal, alt: "<what it shows and what it means>" }, { file: vertical.png, frame: vertical, alt: "<what it shows and what it means>" }]
```

Each form file lists the pictures its own platforms take: both entries where its group mixes wide and square-or-tall frames, one where it does not. The `frame` marks alternatives rather than a carousel, and the publisher gives each platform the one that matches its shape. Paths are relative to the campaign folder. Alt text is in the output language and carries no date; the publisher types the post's `title` as alt where a platform offers the field. `No media` is an answer about pictures, never about which forms get written.
