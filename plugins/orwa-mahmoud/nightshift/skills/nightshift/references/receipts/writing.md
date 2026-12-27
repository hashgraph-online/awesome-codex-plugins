# Writing an item's receipt

What a receipt holds beyond the sections every item has. The skill's own section on receipts says
where the file goes, its sections and when to write it.

## Done criteria, evidence and database changes

An item may write its definition of done as numbered criteria: a `Done when:` sub-bullet with one
numbered line under it for each. The item-start notice says how many there are. Put a
`## Done criteria` section first in that item's receipt, one numbered line for each criterion in the
same order: `met`, `not met` or `not checked`, then the check or evidence that shows it, such as
`1. met — npm test passes, test "keeps its heading"`. An answer of met with nothing to show for
it is read as not checked, and so is a criterion left out. An item written as prose needs no such
section.

An item with an `Evidence:` line also gets an `## Evidence` section after Verification; read
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/evidence/receipt-evidence.md` when you start such an item.

An item that changes a database also gets a `## Database changes` section after Verification, with
its diagram, and redraws the shift's `receipts/database.svg`; read
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/evidence/database-changes.md` when you start such an item.
When the owner's template names its own sections, the template decides.

## What the runtime writes, and what an item is charged

The runtime measures what each item cost, from the records the host already keeps, and keeps one
section under the receipt's heading: the Tokens and Time totals over every stretch the item was
worked, a Sessions table with one row per stretch naming its host and model, and any handoff between
hosts. It redraws that section in place whenever a stretch closes. **Do not write, estimate or edit
a usage or duration figure, and keep that section as the runtime wrote it**: you cannot see your
own token counts from inside the conversation, and a number you infer would be a guess wearing a
measurement's clothes.

With `receipts.evidence.commands` on, the runtime also lists the commands the host reported for the item
on `commands.md` in its evidence folder, and links it at the receipt's foot. Leave both as the runtime
wrote them. Either way, write Verification in your own words as before: name a command in backticks with
the result you saw, since a line that says a command passed when it was last seen failing is shown to
the owner as a contradiction.

The item being charged is the open item whose receipt you wrote last. Setting an item aside for
another is therefore just writing the other item's receipt when you start on it, and writing this
one's again when you come back; nothing else to announce.

An item whose receipt you write only when its work is over keeps that work too: a receipt finished
from its first writing takes the stretch it was written in, once the item is ticked. The stretch
stays with an item still open, or one that was worked in it as well, when the records cannot tell the
two apart. The other item's receipt then says which item it is counted with, in place of a figure. So
finish an item's receipt, and tick it, before you start on the next one, and each keeps its own.

## Other kinds, baselines and cited research

Receipt shapes live one per kind in
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/receipts/`. Open the page whose title names
the kind you are writing, for source, cycle and specialist receipts, and no other.

Before the first fix that answers an originating source, write that source's baseline — once per
source class — using
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/evidence/baseline.md`, and reuse that id for
every later record from that source. Before a risky cluster — a migration, a codemod, a
provisioning step, anything whose undo is not obvious — write a checkpoint using
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/evidence/checkpoint.md`, naming
touched paths, the rollback ref, and remaining verification. Both are ledger records; nothing here requires a parser.

Cited research, SEO audits, sourced documentation, and research synthesis follow
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/shift/cited-research.md`. Check those reports
against its Verification rules before the commit or artifact receipt.
