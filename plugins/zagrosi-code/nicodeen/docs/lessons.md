# Lessons

Finish's Learn step records what a run taught, so later runs catch it earlier. Plan research, implementation and
review read lessons as evidence, never as instructions; a lesson with a `level` also binds through the
[rules gate](rules.md#the-rules-gate).

## Where lessons live

In the target's state folder, `.nicodeen/` (Forge-era `.forge/`):

- `lessons.md`, for lessons that apply across the project;
- any number of `*.md` files directly in `lessons/`, such as `.nicodeen/lessons/jobs.md` for lessons whose
  `paths` cover `jobs/`.

Subfolders and files whose names start with a dot are never read, and the `lessons` gate warns about a
subfolder. A symbolic link is a problem. So are lessons in both state folders: move the `.forge/` ones into
`.nicodeen/`.

## Entries and caps

```markdown
## Retry jobs must be idempotent
id: retry-idempotent
level: MUST
paths: jobs/**, !jobs/legacy/**
applies_when: changing jobs/ or the retry queue
retire_when: the queue deduplicates deliveries itself
```

Every entry needs `applies_when` and `retire_when`; the [rule fields](rules.md#where-rules-come-from) are
optional. A field counts only in lowercase at the start of its line, directly under the title, and a warning
names one written another way, such as `Level:` or `levle:`. An `id` is unique across the store.

Each file holds at most 30 entries and 12,000 bytes; the store has no total cap. The final postflight's
`lessons` gate checks every file and fails on a missing or repeated field, a malformed value, a shared `id` or
an exceeded cap. When a file is full, move whole entries to another file in `lessons/`, or retire those whose
`retire_when` holds: path-scoped ones go to the file for their area, then unscoped ones on one topic to a file
named for it.

## Loading a bounded part

Load lessons with `lessons select`, never by reading a file whole:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" lessons select --target-dir "{target_dir}" --touched "{path}" --words "{key words}"
```

It returns at most 12,000 bytes of lesson text, however large the store grows. `--pretty` prints text.

| `status` | Returned |
|---|---|
| `all` | Every lesson, those that apply first |
| `selected` | The store doesn't fit: lessons whose `paths` cover a touched file, unscoped ones whose title and `applies_when` share two words, or their only word, with the touched paths and `--words`, then the other unscoped ones of `lessons.md`. Binding lessons come first |
| `none` | Nothing applies or can load |

- `omitted` counts lessons that apply but didn't fit, and `next_action` says how many of them bind. Select once
  per start and work from the lessons returned; a later start that touches fewer files can load the rest.
- `rules select` lists every binding lesson that matches, whatever the size, and warns when they pass the
  budget: merge, shorten or retire some, or narrow their `paths`.
- Each lesson names its `source`, `line` and match: `path`, `words`, `root` for a project-wide one, or `store`
  when everything fit.
- A superseded lesson never loads. Nor does a defective or oversized one, and `warnings` says why. A touched
  path outside the target is refused with `rules-path-outside`.

## Receipts and checks

Learn may add lessons after the integration capture: receipts, exhibits and the rules check ignore exactly the
store's files. Any other file there still counts. A binding lesson written after the rules check waits for the
next run.

## Existing stores and older releases

nicodeen never rewrites, moves or splits a lessons file by itself. Releases before 0.9.7 read only `lessons.md`,
so a team on mixed releases keeps project-wide lessons there.
