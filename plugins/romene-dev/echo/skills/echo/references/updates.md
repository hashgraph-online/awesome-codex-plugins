# Update and lifecycle

An explicit update enters [multi-turn drafting](drafting.md). Collect edits without changing the base or active pin until clear completion, reviewed validation and successful publication. Cancel preserves the original. Inspection shows manifest, sources, claim-specific confidence, gaps, contradictions, and history. An explicit update preserves source policy unless separately changed by the user. Review both confirming and conflicting evidence for authenticity, full context, date, satire/impersonation/editing, source dependence, and alternate interpretations. Determine whether differences reflect error, context, or historical change. Keep credible unresolved tension. Record additions, corrections/retractions, reasoning, and old/new versions.

Before mutation copy the complete current echo to sibling `.versions/<id>/<version>/` (outside the live person folder), validate it, and then increment the version. Active chats remain pinned: use that snapshot if the live version differs. Never overwrite a snapshot. Save updates atomically where possible and validate all evidence links. Rollback restores a snapshot as a new version, preserving history.

Delete only an unambiguous exact item; name the item and affected scope. Move the person folder into sibling `.trash/<id>-<timestamp>/` for recoverability. Do not delete sessions, snapshots, or similarly named people as collateral. Off is not delete. If a pinned active item is deleted, stop activation and disclose deletion; do not silently substitute another person.

Export only explicitly selected echo data; exclude chat-state, credentials, private materials without redistribution permission, and unrelated echoes. Installation or export does not authorize publication.

Use `scripts/drafts.py` to review/finalize ordinary create/update candidates; it delegates validated publication to `scripts/library.py`. The low-level library helper also supports controlled migration and recoverable deletion of an exact item. Update requires the same identity/type, the next version, retained/extended change history and unchanged source scope unless the user explicitly authorized a scope change. The helper's `--allow-scope-change` flag records that caller decision; it is not authorization by itself. Draft publication never changes an active session; explicit version adoption uses the state helper or current-chat context.

Library mutations are serialized with a lock. Updates stage and validate a candidate, preserve and verify an immutable snapshot, replace the live folder with rollback on ordinary operation failure, and retain recovery copies if rollback itself fails. Do not claim a concurrent-reader/crash-safe database: directory replacement has a short transition window. Keep manual workflows sequential and report a failed action rather than silently advancing its version. Active state JSON replacement is separately atomic.

Restore brings back the most recent deleted copy with `library.py restore --id <slug>`; it refuses if an echo with that ID already exists.

What to tell the user: one or two plain lines. Delete: "Deleted your [name] echo. Say \"restore [name]\" if you want it back." Restore: "[Name] is back. Say \"talk to [name]\" to continue." Leave out folder paths, trash locations and version numbers. Before deleting, pass `--state-dir chat-state --session <this chat>`; if the helper reports the echo is active in another chat, ask once: "[Name] is active in another chat. Delete it anyway?" and rerun with `--confirm-active` only after yes. If another chat later finds its active echo was deleted, say so in one line and offer restore or another echo.

Recoverable delete preserves snapshots and private session files. If the deleted profile was active in the current chat, end its activation immediately and say so. Do not imply permanent erasure or delete other profiles. Permanent deletion and broad archival cleanup are outside this helper.

## Schema migration

New profiles use schema_version 2. Missing schema_version means legacy schema 1, still readable by current validation/state helpers. Unsupported future versions require a compatible skill update after End echo; they are not silently treated as corrupted legacy data.

Use the migration helper to prepare a separate schema-2 draft from a legacy profile, review and curate its human-facing philosophy/psychology/emotions/experiences summaries and supporting evidences records, then publish as an explicit versioned update. Preserve source/claim IDs, author/target/account attribution and old audit content. Old prose can remain in .internal/legacy as a preservation copy; immutable old versions also remain under library .versions. New audit content belongs in .internal/changes.md, not a human-facing history tree. The active conversation stays pinned to its old snapshot until explicit adoption. Migration of profile data is a lifecycle operation; installing/updating the skill itself still requires End echo.

Modernization is a session knowledge-mode operation, not a source-evidence update or installed-skill update. A later chat “modernize” never rewrites manifest/default/as_of, claims or sources. If a user explicitly requests a durable library-default or cutoff change, review its evidence/setting basis and publish a new version; active pins and overrides follow world-knowledge.md.
