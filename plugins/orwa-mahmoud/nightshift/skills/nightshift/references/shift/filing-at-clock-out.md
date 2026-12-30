# Filing a shift as it ends

What happens at clock-out when the owner set `archive.automatic`.

1. You stop as usual. The gate ends the shift and then holds the session once, telling you filing is due.
   Only a finished shift gets here: one with an item open or stopped at its budget is paused, and stays
   whole for Start.
2. Run the Archive skill for this shift.
3. Stop again. That releases, whether or not filing succeeded.

The gate never files and never holds you twice. A session that could not file leaves
`$SHIFT/runtime/.pending-filing` in place, and the next Archive of the shift picks it up.
