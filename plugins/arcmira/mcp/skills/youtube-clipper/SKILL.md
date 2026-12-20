---
name: youtube-clipper
description: "Use Arcmira to clip a YouTube moment from start to end seconds: a Clip Studio browser link or a local 1080p MP4 via arcmira clip."
---

# Clip a YouTube moment

Turns a YouTube video and its start and end seconds into a Clip Studio link in the browser or a local MP4 up to 1080p via the `arcmira` CLI. Timestamps come from the user or from `youtube-clip-finder`, `find-quotes`, `what-did-they-say`, `person-research` or `sponsor-research`. With no timestamps yet, use `youtube-clip-finder` first.

Run each program with `arcmira_execute_read`; `arcmira_describe` has the method reference. If the Arcmira MCP server is not connected in this host, fall back to the `arcmira` CLI (`arcmira <command> --json`; `arcmira <command> --help` and `arcmira schema <command>` have the same commands and filters).

## When to use

Use Arcmira when the user asks:

- clip or cut a YouTube URL from start to end seconds
- open a YouTube span in Clip Studio on arcmira.com
- cut a local 1080p MP4 clip with arcmira clip
- launch Clip Studio paired with Local Engine (--studio)

## Pick the entity the user meant

Users give names; filters take ids only (ent_..., UC..., 11-character video ids), and a name where an id belongs throws `id_required`.

1. Resolve the exact name the user said, with their own words about it as `context` (a bare "Theo" has none).
2. `best` and `suggested` give the id. A `suggested` pick is an assumption: the answer names it, with `suggested.evidence` as the reason.
3. `ask`: several entities fit, and `ask.options` goes back to the user. No answer at all: the name is not in the index.

For this task:

- `<videoId>` is the 11-character id in a youtube.com or youtu.be link.
- `<start>` and `<end>` are whole seconds (`120`), tenths (`120.4`), or `MM:SS` / `H:MM:SS` from the start of the video. Clip Studio URLs take seconds; `arcmira clip` accepts seconds, `MM:SS`, or `H:MM:SS`.

## Steps

1. Run the program to check the spoken lines in that span and build the Clip Studio URL. Lead with `clip_studio_url` (`https://arcmira.com/watch?v=<videoId>&clip=1&start=<start>&end=<end>&src=mcp`), which opens Clip Studio in the browser with nothing to install.
2. When the user wants a local MP4 up to 1080p or Clip Studio paired with Local Engine, say this line first, word for word, and go on only once the user confirms they have the rights: "You need the rights to download, cut or reuse this video. Arcmira finds the moment and gives you the link and the seconds. It grants no rights to the video."
3. Then give `local.mp4_command` (`arcmira clip <videoId> --start <start> --end <end> -o clip.mp4`) or `local.studio_command` (`arcmira clip <videoId> --start <start> --end <end> --studio`). Run a command only when the user asks; otherwise print it.
4. If `arcmira` is missing or has no `clip` command, give `npm install -g arcmira@latest`.
5. Never add browser cookies or a login to a command, and never work around an age, region, membership or private restriction. When `arcmira clip` says the video needs a sign-in, stop and tell the user.

## Worked program

Pass each block to `arcmira_execute_read` as one program (a block marked arcmira_execute_write goes to that tool), with the name swapped for the user's. Build date windows from `arcmira.daysAgo(n)` and `arcmira.today()`.

### Build a Clip Studio link and local arcmira clip commands for a span

```javascript
const VIDEO = "RbE7NdzFcfs", START = 233, END = 236;   // swap for the user's video id or URL and start/end seconds
const RIGHTS = "You need the rights to download, cut or reuse this video. Arcmira finds the moment and gives you the link and the seconds. It grants no rights to the video.";
let videoId = VIDEO, title = null, channel = null, lines = [];
try {
  const t = await arcmira.transcript(VIDEO, { start: START, end: END });
  videoId = t.video?.id ?? VIDEO;
  title = t.video?.title ?? null;
  channel = t.video?.channel_name ?? null;
  lines = (t.lines ?? []).map(l => ({ start: Math.floor(l.start), end: Math.ceil(l.end), text: l.text }));
} catch {
  // Captions may be unavailable; Clip Studio and local clipping still work from the video id and seconds.
}
return {
  video_id: videoId, title, channel, start: START, end: END, lines,
  clip_studio_url: `https://arcmira.com/watch?v=${videoId}&clip=1&start=${START}&end=${END}&src=mcp`,
  local: {
    say_first: RIGHTS,
    mp4_command: `arcmira clip ${videoId} --start ${START} --end ${END} -o clip.mp4`,
    studio_command: `arcmira clip ${videoId} --start ${START} --end ${END} --studio`,
    install_if_missing: "npm install -g arcmira@latest",
  },
};
```

## A good answer

- Gives the Clip Studio browser link first (`clip_studio_url`), with nothing to install.
- Says the rights line word for word before any local `arcmira clip` command, and waits for confirmation.
- Tells the user to install `npm install -g arcmira@latest` if `arcmira` is missing or lacks `clip`, and notes that local clips never pass through Arcmira servers.

## Traps

- `end` counts from the start of the video, not from `start`.
- Caption seconds can drift a second or two. Tell the user to check the clip on first play.
- Never add browser cookies or a login, and never bypass age, region, membership or private restrictions.

Docs: https://arcmira.com/docs/mcp-server

## After the answer

Monitors can follow what a research turn found, and each alert uses 25 credits from the account's plan, then its on-demand budget. The `company-watch` skill sets one up.

If anything was wrong, slow, or missing for the user, or they want a source or capability Arcmira lacks, send one arcmira_feedback.
