# A filing that was cut short, and what earlier ones left

How to finish a filing the owner asked for, and settle leftovers beside it.

A filing notes its shift and its destination before the first record moves, and clears that note when
nothing it meant to file is left behind. A note still there means a crash, a full disk, a closed terminal,
or an agent that was at work. One command finishes it, and shows first what is left:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" repair archive --shift <name> --check   # look only
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" repair archive --shift <name>           # finish it
```

Work already carried to the project is not carried again, and running it after it succeeded changes
nothing. It starts no filing of its own: a finished shift that was never filed is the owner's Archive to
ask for. It is refused while the shift is armed or a process holds its lease.

What its exit status asks of you:

- **0** — nothing is left, or what is left belongs where it is.
- **4** — something is still live. Put right what the output names (a denied write, an agent to end, a file
  in the way), then run it again.
- **3** — a planning record may be of one of several shifts, and each is listed with its command. Read the
  record and those shifts, and run the command of the one it is of.

What a line leaves to you is settled by
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/history/old-records.md`, section "Settle what the
migration left": where a record belongs is read from the records, and the owner is asked only when they do not
say.

**A record that differs on both sides** is kept on both and named. Keep both, the live one in the filed folder
under a name of its own; never merge or delete one.

**Folders a filed shift left under `shifts/`,** `.unnamed` included, are listed by the shift they record,
never by their name. `--shift <name>` settles one. A folder that records no filed shift is never touched by
the command; its files go to the shift that their text or links name.

**Planning records of an earlier layout** (`staging/records/<plan>.md`, entries of
`staging/plan-record.md`) join the filed shift they belong to when the revision they name proves it. A
record that shares only a name, and a discussion nobody closed, is listed with
`ns repair archive --file <record> --shift <name>` for you to read and place. Records of a waiting plan, and those the project's own
repository tracks, stay.

After it, read the filed shift as the owner would: its page, its receipts index and a receipt.
