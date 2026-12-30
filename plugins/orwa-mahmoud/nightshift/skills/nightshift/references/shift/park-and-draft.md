# Park a decision, keep a draft

Read this the first time a shift parks a decision, or an owner asks to keep something for later.

## Where it goes

| What came up | Where it goes |
|---|---|
| A question only the owner can answer | A decision, with a default chosen, applied and ranked |
| A fact the work needs and only the owner has: a price, a date, a name, a policy | A decision, with the value you used as its default |
| A bug | Fixed on the shift, and a snag with `ns snag add --as fixed --note <commit>`. With the Bugs setting off, one outside the shift's own work is an open snag with `ns snag add`, and its code stays as it is |
| A bug whose fix would change what users rely on | A decision, with the default applied |
| Work the owner wants later | A draft, or an idea when it is not worked out |

## Park a decision

One `- ` bullet below the `---` line of the parking lot, in plain language, then `ns pages`:

```text
- <a title of a few words> · priority: <name> · <the question> · Default: <what the shift does meanwhile, and why>
```

`ns pages` gives it a file of its own in `inbox/decisions/`, where any later change to it goes. When `ns pages` warns that a parked decision has no priority or no default, put that right at once, as the warning says.

## Pick the priority by its words

Run `ns catalog-index --catalog priorities` now, not earlier: each line has the name and when to use it,
and the owner may have changed both. Take the one whose words fit what happens to people if the default
turns out wrong, not how hard the question is or how long it took. When two fit, take the lower: a list
where everything is urgent ranks nothing. Add `tags: <name>, <name>` from `--catalog tags` when one plainly
fits, and none otherwise.

`ns decide <id> label --priority <name> --tags <names>` changes either later.

When the owner rejects a decision of a finished shift, ask once whether the correction goes into a plan (`ns decide <id> reject --plan <name>`) or the drafts (`ns decide <id> reject --draft`). The note goes into that item or draft. While the shift still runs, a reject is sent to it and asks nothing.

When Sign what I do is on and the owner answers in a chat, record the answer as always: the command saves
it, signs that you recorded it for them and prints one question. Write that question last, and wait.
After a plain yes run `ns sign-ask --answered`, which signs it as them. Never write yes yourself.

## Keep a draft, when the owner asks

```bash
ns draft new --title "<title>" --text "<what to build, and a line saying how it is checked>" --priority <name>
```

`--kind idea` is for one that is not worked out yet, and `--after <id>` for one that waits for another. The
priority is picked the same way. `ns draft plan <id>,<id> --plan <name>` puts some into a plan, started when
it is missing. `ns snag draft <id>` keeps an open finding, and `ns decide <id> later` puts off a decision.

A draft, the item it becomes, and the decision or finding it came from link to each other. Never copy one
into another by hand: the link is what lets the owner follow the work back.
