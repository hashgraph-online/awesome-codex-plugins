# Setup on a site that already exists

What the defaults screen also offers when the rules file or the punch list is already there.

**Local rule profiles.** The defaults screen may list the shipped examples in
`$NIGHTSHIFT_PLUGIN_ROOT/config/profiles/` (every version-1 or version-2 JSON
file there). Apply the one the owner names as Customize's "A profile" says: show the exact
changes first; applying requires an explicit yes, and is refused while armed. Profiles are a one-time local copy — no network, no
subscription. After applying a profile,
write a preset receipt from
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/receipts/cycle-specialist-evidence.md` so branch mode,
allowed sources, verification profile, receipt retention, resource limits, and direct-mode
boundaries trace to `rules.json`. Owner rules remain authoritative;
presets never capture hidden policy.

**Template evolution — offer, never impose.** On a re-run with the file already present, compare
the shipped template's top-level keys and its nested `toolDeny` keys to the owner's file (read the
JSON in the skill; do not ask the owner to install `jq` or Python). List each missing key with its default on the defaults screen —
"this version added `request_user_input`; add it?" — and never
touch a value the owner already has. A missing native question key is a configuration error, not
permission to invent a fallback.

Same posture for the contract: if the shipped punch-list template's contract (the text above
`## Items`) has changed since the owner's copy was scaffolded, or the owner's contract is
leftover campaign text (a finished branch, release, or issue-close list), put one line on the defaults
screen that shows the diff and offers to restore the template contract. The owner's
wording wins every conflict, and a punch list with open boxes is never touched at all.
Never rewrite without an explicit yes.

**A receipts repo on a site at version `1`.** A site still at version `1` keeps the runtime's files at the top of `$NS/`, so there it
names the transient markers instead: `STOP`, `.stall`, `.notified`, `deadline`, `.session-end`,
`.shift-pulse`, `.mint-failed`, `.shift-session`, `.shift-session.tmp.*`, `.shift-worker`,
`.shift-lease`, `.shift-lease.tmp.*`, `.mutex-scope`, `.mutex-scope.tmp.*`, `.watchman`,
`.watchman-tick`, `.budget.tsv`, `.item-sessions/`, `.plan-room`, `.lock.d/`, and `.lease-lock.d/`; migrate-state adds `/run/` with the move.
