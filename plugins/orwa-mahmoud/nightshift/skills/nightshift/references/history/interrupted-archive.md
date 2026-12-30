# An archive that was cut short

How to finish an archive the owner asked for that stopped part way.

An archive of an ended shift notes its run, its shift and the folder it files into before its
first record moves, and clears that note when nothing it meant to file is left behind. A note
still there is an archive the owner asked for that did not finish: a crash, a full disk, a closed
terminal. Doctor reports it and names the command.

Finishing it is a different act from starting an archive, and has its own command:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" repair archive --run <name> --check   # compare only
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" repair archive --run <name>           # finish it
```

It compares the archive folder with what is still live, record by record, against the shift the
note names. A record already filed is left as filed; one still live is filed; one that differs on
the two sides is kept on both and named, for the owner to choose. Then it completes the same
archive with what it was first asked, so the result is the one an uninterrupted archive leaves.
Running it again after it succeeded changes nothing.

It never starts an archive: with no note it says nothing was interrupted and stops. It applies no
retention, deletes no original an archive would not, and overwrites neither side of a record that
differs. It is refused while the run is armed, while a process still holds its lease, and under a
stop-work order. A diagnosis is never a reason to archive: when Doctor finds an ended run that was
never filed, that is the owner's Archive to ask for, not a recovery.

After it, read the filed run as the owner would: its page, its receipts index and a receipt.
