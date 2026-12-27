# Repair and restructure branches

Reconnect unreachable chapters with an approved incoming choice or follow this approved removal process:

1. Get approval and take a snapshot (see `../../revision-continuity/references/draft-versions.md`).
2. `remove chapter` refuses while scene files point at the chapter, so
   dry-run each of its scenes: `story remove scene <scene-id> --path .
   --dry-run`.
3. Dry-run the chapter: `story remove chapter <id> --path . --dry-run`.
   While the chapter still has scenes, this prints only that refusal.
   It also refuses while a `died-in`, `revived-in`, `since`, or `learned-in` field,
   or a progression's `from`, names the chapter, so search the project
   for the chapter id and list those references too: each needs another
   chapter before the removal can run.
4. Show the scene previews and all blocking references. Get explicit approval before you repoint references or remove scenes.
5. After those changes rerun `story remove chapter <id> --path . --dry-run`. If refused, stop and ask whether to repair or restore the snapshot (preview `story snapshot --restore <name> --path . --dry-run` first).
6. Show every file update, deletion and lost choice, including choices in the removed chapter. Preview the entire resulting graph even without a `choices-dropped` warning. If any choices remain, chapters without choices are endings. If none remain, the book becomes linear and each chapter leads to the next. Explain all changed paths. Get separate explicit approval for the removal and resulting paths before deleting the chapter.
7. Recheck the whole graph, reachability and endings against the approved paths.

Move, split and merge rewrite choice targets. Split/merge require choice-free chapters and no incoming choice to a merge's second chapter. Otherwise restructure by hand. Check split's Continue wording and prose chapter numbers manually.

After project edits run `story reindex .`, `story wordcount . --write` and `story check .`.
