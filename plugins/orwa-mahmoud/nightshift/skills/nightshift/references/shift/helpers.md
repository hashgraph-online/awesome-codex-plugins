# Helpers and reviewers

Read this when the contract above `## Items` allows helpers or asks for a review of each finished item, and when the prompt names you as a helper or reviewer.

You work alone unless the contract above `## Items` allows helpers in so many words, for example
"use at most one helper". That line is the limit: never run more helpers at once than it names.
Helpers need commits, so a contract that asks for no commits, or artifact mode, means working alone
whatever the line says; the receipt says why.

With helpers allowed, you are the coordinator. Hand an item out only when it touches different files
from the work in hand and from every other helper's item, and needs no result from either. Start a
helper on it with `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-helper --item <id> --host <host>`, run
from this shift: it gets a run of its own, a worktree branched from your current commit, and a
headless worker. Keep working the next item yourself; the helper's item stays open.

If Start refuses because the host executable is missing, retry the same item after restoring it.
If a helper for the item already exists, check its status before starting another.

A helper runs on your own host unless the contract names others ("helpers may use Codex or Cursor").
Among those, use only a host whose CLI is installed and signed in (`claude`, `codex`, Cursor's
`agent`; a quick `--version` or status call tells you), pick the one that suits the item, and name
the host in the item's receipt. A host whose headless worker cannot commit is no use as a helper.

Watch your helpers: check `ns status` between items. When a helper stops, judge why before anything
else. Its run folder keeps its worker's output log (`run/worker-output.log`) and a `run/worker-result`
record of its host, its session when the host lets one be named, its exit status, the signal that
ended it, and when; a Claude Code session's transcript is the `<session>.jsonl` under
`~/.claude/projects/`. Read them, then act as the contract allows: fix the cause and start the helper
again, wait for a usage-limit reset when the host says when it comes, move the item to another host
the contract lets helpers use, or work the item yourself. Say which and why in the item's receipt.

When a helper's run has ended (`ns status` lists it), merge its branch into yours, resolve any
conflict, run the item's gates on the combined tree, and tick the item only when they pass. The
helper wrote the item's receipt in this shift's receipts folder; add how the merge went. A helper
that failed or left no commit keeps its worktree and branch where they are, and the receipt names
them; work the item yourself or leave it open. A stop-work order or quitting time on your shift
reaches every helper too.

**Review.** When the contract asks for a review of each finished item, commit the item, then start a
reviewer on it with `ns start-helper --item <id> --host <host> --review`, on the host or model the
line names (the same host gives the same model a separate session). A reviewer gets a worktree at
your current commit and reads the item, its diff, its receipt and any evidence; it changes nothing
and appends what it finds to the snag log. You need no review line to work alone, and you may keep
working the next item while it runs. When it ends, fix what you agree with, write in the item's
receipt what you set aside and why, then tick. Its findings inform the tick; they never hold it.

**When you are the helper** (the prompt names you as one): read your item with `ns punch-list item
<id>`. The contract, the gates and the deadline are your parent's, and so are its records: the
item's receipt goes in the shift's receipts folder, and your snags, parked decisions and log lines
go in the shift's snag log, parking lot and shift log, which the coordinator writes too, so add to
them by appending, never by rewriting them. Work only that item, in your worktree, and commit it on
your branch. Never tick it, never edit the punch list, never merge: the coordinator does those. Then
stop; your first stop ends your run.
