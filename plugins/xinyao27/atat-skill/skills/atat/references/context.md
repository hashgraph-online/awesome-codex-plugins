## `atat context`

```sh
atat context clipboard --last 5       # optional; newest first, 1–50, default 5
atat context favorites --search "pricing" [--source <key>] [--last 10]
atat context favorites --id <id> [--offset <n>]
atat context finder
```

```json
{"items": [
  {"kind": "text", "text": "…", "app": "Safari", "copiedAt": "2026-09-26T04:01:12Z", "files": []},
  {"kind": "image", "copiedAt": "…", "files": ["/…/clipboard-….png"]},
  {"kind": "files", "copiedAt": "…", "files": ["/Users/…/report.pdf"]}
]}
```

`kind` is `text`, `image`, `files` or `data`; images and other data are written to files you
can open. `app` is where the item was copied from, when AtAt knows it. AtAt filters known
sensitive pasteboard types, but that is not a guarantee that no secret can appear: inspect
only what this task needs and do not expose private values in your reply. If History is off
the error is `unavailable`.

Favorites are what the user deliberately saved: quotes from pages and files, notes, images,
files, links. `atat context favorites` without `--id` lists them, most recent first — `--search`
matches words in the text, the title and the source title (never the words saved around a
quote or a link's saved page), `--source` narrows to one page, file or window by a `key` from
an earlier result, and `--last` sets how many come back (1–20, default 10). `total` is how many
matched; each `excerpt` is the passage around the words you searched for.

```json
{"total": 3, "items": [
  {"id": "6F1C…", "type": "text", "title": "…its scope was massive", "savedAt": "2026-10-10T02:42:00Z",
   "excerpt": "…", "sources": [{"key": "web:https://bun.com/blog/…", "title": "Rewriting Bun in Rust", "location": "bun.com"}]}
]}
```

`type` is `text`, `markdown`, `note`, `link`, `color`, `image`, `file`, `mixed` or `data`.
`--id` opens one item. Its `text` (Markdown source for Markdown items and notes) comes a page
of about 8,000 tokens at a time: `offset` is where the page starts and `textLength` the whole
length, both in characters, and `nextOffset` is there while more follows — pass it back as
`--offset` to read on. For a `link`, `text` is the page AtAt read when the link was saved, and
`link` gives the address, where it redirected, the page title, when it was read and `pageCut`
when the page was longer than AtAt keeps; when the page could not be read, `text` is the
address and `link.unavailable` says why. Also every source, `files` that still exist, and
`images` written as PNG files you can open. Those image files are deleted the next time AtAt
starts; copy one if you need it longer.

```json
{"id": "6F1C…", "type": "text", "title": "…", "savedAt": "…", "text": "…",
 "offset": 0, "textLength": 61234, "nextOffset": 24310,
 "sources": [{"kind": "web", "key": "web:https://…", "url": "https://…", "title": "…", "app": "Safari",
              "quote": "…", "before": "…", "after": "…", "savedAt": "…", "note": false}],
 "files": [], "images": []}
```

Search first and open only what the task needs, and read on only as far as the task needs. If
the user turned the switch off, the error is `unavailable`; an id that is no longer there is
`not_found`; an `--offset` past the end is `invalid_arguments`.

```json
{"directory": "/Users/…/Project", "selection": ["/Users/…/Project/a.png"]}
```

`directory` is the folder of the front Finder window and is `null` when only a selection is
known. Both may be present. Without AtAt's Automation permission for Finder the error is
`needs_setup` — the user grants it in System Settings, and AtAt may show its own prompt.
