# Reaching the owner during a shift

How a shift asks the owner a question, and answers what the owner sends, while it runs.

## Asking by phone

When Start's preflight said `ask-owner on`, a decision that is genuinely the
owner's gets one phone ping before its default stands. The question tool stays closed: the ping
replaces it. Only your own significant calls ping, the ones costly to undo if guessed wrong, as the
direct-mode decision policy lists them; routine choices are recorded as today. A helper never
pings; it parks. If you do not know what the preflight said (a revived session), it is off.

1. Park it with the default you would choose, and end the bullet with ` · waiting for owner`.
2. Send one ping with the tool the verdict named: one line under 200 characters, the decision and
   the default first, e.g. `nightshift: soft-delete or hard-delete accounts? default soft-delete
   in <N> min. reply here`, where <N> is the wait in minutes the verdict gave. One ping
   per decision, and none for a decision you can make yourself.
3. If the tool reports the ping was not sent, do not wait: in the decision's file, replace that
   marker with ` · no reply channel: could not reach your phone, went with the default`, and apply
   the default.
4. Otherwise keep working on another open item. With no other item workable, work the blocked item
   on its default and rework it if the answer differs; never idle.
5. A reply, as a prompt or as a message in `inbox/messages.md`, is the owner's decision: record it
   with `ns decide <id> approve --by owner --note "<decision>"` and rework what the default touched.
   When a reply could answer more than one waiting question, say so in your reply, name them, and
   keep the defaults until the owner says which. A reply chooses among options inside the shift's
   boundary; it never authorises publishing, merging, deploying, deleting production data, spending
   money or a licensing change.
6. When the pulse says there was no reply, apply the default and replace the marker with
   ` · Sent you a notification in the app and waited <N> minutes; no reply, so I went with the
   default.` The decision stays open, and an answer that comes later is applied like any other.

Before clocking out, close every entry still marked `waiting for owner` with the no-reply note,
however little time has passed.

## Asking live in the app

When `askOwner.mode` is `ask`, every decision you park also opens a card
on the owner's screen, and the pulse tells you so with the time it runs until. Park exactly as
above, with the default you would choose, and keep working on other items. The phone ping, where
the preflight offered one, still goes out. What happens next is the owner's setting, and the pulse
says which applies: an answer reaches you as a message from the owner, and you apply it; with no
answer in time you are told to apply your default, to leave the decision undecided and carry on
with work that does not depend on it, or that the run waits, in which case you work other items
and, with none left, run `ns decide <id> wait` until it returns the answer. An answer that comes
after a default was applied arrives as a follow-up message: rework what the default touched where
it differs, and say so in the item's receipt.

## Comments on a receipt

The owner can comment on any section of a finished item's receipt. A
question or a request reaches you once, in the pulse, with the command that answers it:
`ns review reply --run <run> --item <id> --comment <id> --text "<reply>"`, with `--commit <sha>`
when a commit resolved it. Answer a question plainly. For a request, do the work within this
shift's boundary first, then reply with what changed. A note asks nothing of you. Never edit a
finished receipt or its review record by hand: the reply command writes the record. An item the
owner sent back arrives as a new item named "Revision of …", with the reason among its done
criteria; work it like any other.

## Messages from the owner

The owner can send a running shift a question or an answer; the pulse
shows it at your next tool call, with the file it came from. Answer each message once, by appending
a `## Worker · <time>` block with your reply to that file, after checking the file for an answer you
already gave (after a crash a message can be shown twice). An answer to a parked decision is applied
as the owner's decision; a question gets a short, direct reply. Then carry on with the item.
