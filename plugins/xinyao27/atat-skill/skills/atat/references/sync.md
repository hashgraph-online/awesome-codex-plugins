## `atat sync` — Clipboard sync with Cloud Sync

```sh
atat sync status
atat sync run
```

(`atat icloud status` / `atat icloud sync` remain supported as compatibility aliases.)

Syncs Clipboard History and Favorites with the user's other devices through AtAt Cloud Sync, in
this process, without the app. It follows AtAt's **Cloud Sync** switch in Settings →
General and never changes it or any other setting. Turning that switch on is the step that
needs a plan; while it is on, this command works. AtAt and this command never sync at the
same moment: the second one reports `busy`.

`status` reads what this Mac recorded, never contacts Cloud Sync and never creates a file:

```json
{"version": 1, "enabled": true, "clipboard": {"hasJoined": true, "syncedItems": 182,
 "pendingDeletions": 0, "isPausedByUserDeletion": false, "localOnlyItems": 0,
 "lastChangedAt": "2026-10-14T08:00:00Z"}}
```

`enabled` is the switch. `issue`, when present, is why sync is stopped (the codes below).
`run` (or `sync`) runs one round and prints `{"version", "seconds", "clipboard"}`, where `clipboard`
counts what moved (`uploadedItems`, `downloadedItems`, `mergedItems`, `deletedInCloud`,
`deletedHere`, `localOnlyItems` too large for Cloud Sync, …). Run it once when the user wants the
other devices to have what they just copied, not in a loop: AtAt already syncs on its own.

A failure prints `{"version", "error": {"code", "message", "detail"?}}` on stderr and exits 1.
`syncOff`: Cloud Sync is off — tell the user; only they turn it on. `noAccount`,
`restricted`, `cannotUseICloud`, `accountChanged` (turn the switch off and on to use the new
AtAt account), `quotaExceeded` and `pausedByUserDeletion` (the user chooses **Resync** in
AtAt Settings → Clipboard) need the user: report the `message`, do not retry. `busy`: AtAt is
syncing right now, which covers this round. `unavailable`: Cloud Sync can't be reached for now;
try once more later. `retrying`: a passing problem stopped the round; try once more later. `paused`: the round stopped on something that waits for the user or the account — report the `message`. `cancelled`: Cloud Sync was turned off while it ran. `failed`:
report the `message`. A successful round whose `clipboard.issue` is `needsUpdate` synced
everything except items another device saved with a newer AtAt: tell the user to update AtAt.
Never use `--resync` unless the user asks to upload this Mac's clipboard again after clearing
synced data in Cloud Sync.
