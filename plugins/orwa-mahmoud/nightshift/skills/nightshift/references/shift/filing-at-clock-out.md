# Filing a shift as it ends

What happens at clock-out when the owner set `archive.automatic`.

If `archive.automatic=true` in the resolved policy, the shift is filed before the session ends,
and the order is the gate's, not yours to arrange:

1. You stop as usual. The gate ends the shift — marker written, site disarmed, policy archived —
   and then holds the session once, telling you filing is due. By that point the shift really has
   ended, which is what makes filing it legitimate.
2. Run the Archive skill now. Decide from the punch list and the records which belong to work that
   is finished with, file those, and delete `$NS/run/.pending-filing` when it is done.
3. Stop again. That releases.

The gate never files: deciding what is finished with reads the punch list and the work, which a
stop hook cannot do. It also never holds you twice — stopping a second time releases whether or
not filing succeeded, so a session that could not file leaves the marker rather than being stuck.
A marker still there at the next Start means exactly that, and the next explicit Archive picks it
up. The default is `false`: filing stays something the owner asks for.
