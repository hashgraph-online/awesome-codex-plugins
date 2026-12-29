# Preview and apply structural edits

Snapshot first. Compare scratch previews for each option, e.g. `story impact move scene chapter-03-scene-02 --chapter chapter-05 --path .`, `story impact split chapter-07 --at '<marker>' --path .`, `story impact merge chapter-07 chapter-08 --path .` or `story impact remove character <id> --path .`. Present added and cleared findings. Agree repairs before proceeding.

Use CLI to preserve ids and links. Preview each step against the current files after any previous write. Show affected files, get approval and rerun without `--dry-run` before the next preview.

- To insert at 8, move each occupied chapter up one, highest first. Example with 9 last:
  1. `story move chapter chapter-09 --number 10 --path . --dry-run`
  2. `story move chapter chapter-08 --number 9 --path . --dry-run`
  3. `story add chapter 'Title' --number 8 --path . --dry-run`
- `story move scene chapter-03-scene-02 --chapter chapter-05 --path .` appends. Use `--scene <n>` to place or alone to reorder. Trim obsolete old cast and locations.
- `story split chapter-07 --at '<marker>' --path . --dry-run` accepts break number, heading or unique line and optional title. Following text takes hook and cast, original keeps outline and arcs. Supply new beats and original hook. Inspect split-references (deaths, setups, progressions) and split-scenes (move mismatched records). Resolve scheduled id collisions according to intended text before retry.
- `story merge chapter-07 chapter-08 --path . --dry-run` combines adjacent text, outlines, scenes and links. Smooth join and inspect merge-conflicts. First values win except later hook and progressions. Repeat revision passes that `story passes . --chapter <id>` shows as stale or pending.
- In branching books split/merge only choice-free chapters, never merge into a pair whose second has incoming choices. Check rewritten choices and split's Continue wording with user.
- Search for old ids and manually fix chapter numbers in prose, outline beats and notes.

After project edits run `story reindex .`, `story wordcount . --write` and `story check .`.
