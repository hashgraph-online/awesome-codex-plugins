# Item budgets

What a soft and a hard limit on an item ask of the shift.

An item may carry a `Budget:` line — a soft and/or a hard limit in time and/or tokens —
and the shift block's `itemBudget` covers an item that names none. The runtime measures it; you never
do. A soft budget arrives once as a notice: start finishing the item. A spent hard budget leaves only
wrap-up from the next tool call: commit the work in progress, write the receipt, then close the item
as stopped — change its box to `- [-]` and add a `Stopped:` sub-bullet naming the limit, what was
spent and the commit — and move to the next item. A stopped item is never ticked; it stays open work
for the owner.
