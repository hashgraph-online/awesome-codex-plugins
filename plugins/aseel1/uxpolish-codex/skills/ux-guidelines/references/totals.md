# Totals, amounts & summaries

Part of the ux-guidelines skill · rule prefix `TOT` · each rule's Research line says how well published research backs it.

This chapter covers how a product shows the amount someone is about to commit, in a cart, checkout, booking, payment, invoice or bookkeeping document: when the real total first appears, keeping it identical everywhere, ranking a summary block, showing the gap to a target, and honest comparison values. Its frame is WCAG 2.2 SC 3.3.4 Error Prevention (Legal, Financial, Data), Level AA: a financial submission must be reversible, checked or confirmed, and a total that is visible and consistent throughout supports checking and confirming.

## Rules

<a id="tot-01"></a>

### TOT-01 · The real total from the step it is known

- **Rule:** Every amount that changes what will be charged or committed (shipping, taxes, fees, deductions, discounts, rounding, carried balances) appears in the running total from the step where it is determined, so the total people see while working is the total that will be charged or posted. Never show a deferred placeholder where the amount, or the rule that sets it (a fee and the threshold above which it is waived), could stand. On listing and product screens, show the all-in price wherever an amount first appears, not a teaser unit price with mandatory extras added later.
- **Research:** Supported
- **Exceptions:** An amount that genuinely depends on later input (a delivery address, a payment method) appears from the step that supplies that input; until then show its rule, or an estimate labelled as one. A value the server assigns only on submit (a document number) is not a total and is outside this rule.
- **How to apply:** Derive the running total from the same state the submit uses, and put each component line in the visible summary as soon as it is known, including zero-rate lines, so nothing appears for the first time later. Keep the running figure visible as people move between steps (a summary panel, the open step's header, a sticky bar on phones), and check it stays visible on small screens where side panels are hidden. In commerce, show shipping cost or its threshold in the cart and all-in prices on listings. Never write placeholder text that defers an amount to a later step when the rule could be stated now.
- **How to check:** Walk the flow and note the total on every step: the commit step introduces no amount that was not visible earlier, and every amount sent on submit was already rendered from the same source.

<a id="tot-02"></a>

### TOT-02 · One total, one figure, everywhere

- **Rule:** When the same total appears in more than one place (list card, summary panel, step header, table footer, confirmation dialog, commit button, printed or emailed document, the list row afterwards), show the identical figure in the same currency format and precision, read from one source value.
- **Research:** Partial
- **Exceptions:** None stated.
- **How to apply:** Format every amount with the one shared currency formatter, including in dialogs, alerts, emails and exports; a hand-rolled fixed-decimals call with a hand-added currency sign drops the grouping separators and drifts from every other surface. Set total precision once in the shared table settings (some table libraries format footer totals with a different precision from cells unless told). Derive the displayed and the submitted total from the same computed value or the same rows, not two separate sums. Use one negative style in every UI language (NUM-08). When the product prints or exports documents, make them total with the same decimals and rounding (TOT-09).
- **How to check:** For one transaction, compare the total on every surface and in every UI language: identical digits, decimals, symbol position and negative style. In code, display and submit read the same source, and no dialog formats amounts by hand.

<a id="tot-03"></a>

### TOT-03 · Show the remaining gap as its own live number

- **Rule:** When people have to reach a target amount (payment lines adding up to an invoice total, allocations equal to an amount paid, a cart toward a free-shipping threshold, spending against a budget), show the exact remaining amount or difference as its own value, with the target named, live while they work, instead of two totals to subtract. Where a rule has an allowance or limit, show how much of it is left beside the related figure. Carry the gap's direction with a sign or a word (remaining, over by), never with colour alone; a progress bar with labelled ends may accompany the number.
- **Research:** Supported
- **Exceptions:** Required versus optional goals: for a required, exact target the remaining amount is always shown, whatever the distance. For an optional goal used to persuade (free shipping), the source shows the nudge only when the goal is near, claiming a distant goal discourages; that is unsourced and near is not quantified, and goal-gradient research supports only the weaker finding that effort rises close to a goal, so test it rather than assume it. Flows where the system distributes the amount automatically have no user target.
- **How to apply:** Compute the difference as one derived value from the target and what has been allocated, and render it in the summary beside the target. Pass the signed number to the shared formatter rather than prefixing a minus (NUM-08); if direction needs words, use one translatable message per direction. Keep a final validation that states the exact same gap. A progress bar belongs in the design system as a shared component; settle its direction in right-to-left layouts first (see Open questions). Announce live changes politely to screen readers, debounced.
- **How to check:** In a flow validated against a target, the difference is visible before commit and matches the validation message; its direction is readable without colour; screen readers hear changes without being flooded.

<a id="tot-04"></a>

### TOT-04 · Count and total at the commit action

- **Rule:** In a flow that commits something, keep the count and total of what will be committed visible at the commit action, on the button or right beside it, and recompute them on every change. Just above the commit, show itemised lines small and the total dominant. If the amount goes inside the button label, it must be exact and live, and the button's accessible name must contain its visible label.
- **Research:** Partial
- **Exceptions:** None stated. When the commit label is fixed (a product convention, a legally required wording, a translation that would grow too long), put the count and total beside the button instead of in it.
- **How to apply:** Give the shared flow shell or action bar a slot for count and total (sticky on small screens), so screens never hand-roll their own bars beside the commit. Read the figures from the same source as the summary and the submit. On phones, make sure the total is visible somewhere when the panels that show it on desktop are hidden. If amounts go inside button labels, test the longest language.
- **How to check:** On every step, including at phone width, the count and total are visible at the commit action and match the summary; an in-button amount updates live and matches the accessible name.

<a id="tot-05"></a>

### TOT-05 · Emphasis only on the grand total

- **Rule:** In a summary block, give visual emphasis only to the final figure (the amount to pay, receive or deposit). Subtotal, fee and tax lines stay in the regular row style with quieter labels, and the total gets no added colour. One emphasised figure per block, identified by its text label (and, in a table, by a footer row), not by bold alone. At screen level, a single key figure (a dashboard KPI, an account balance) may be the largest element on the screen.
- **Research:** Supported
- **Exceptions:** The screen-level key figure described in the rule; inside a breakdown, the sources differ on whether the total also grows in size.
- **How to apply:** Define the summary row styles once in a shared summary component (regular row, deduction row, grand row) that works wherever summaries appear: flows, side panels, dialogs, detail views and printed documents, so screens do not invent local sizes and colours. A deduction row carries a label or sign that says it is a deduction; colour is optional on top. Where a table shows several footer totals, ask whether all are needed, since equally loud totals cancel each other out.
- **How to check:** Each summary block has exactly one emphasised row, labelled as the total; no screen restyles summary rows or footer totals locally; deduction rows read correctly without colour.

<a id="tot-06"></a>

### TOT-06 · Recompute dependent totals as soon as a value is committed

- **Rule:** When a choice or an entered amount changes a dependent value (a running sum, a remaining amount, a deduction, the price on the button, the count being committed), derive it so it updates as soon as the value is committed: on change for a choice, after a short pause while typing in a text field, on row save in a table that edits one row at a time. Never defer it to Next, Submit or a manual update button.
- **Research:** Supported
- **Exceptions:** In a table that edits one row at a time, the value is committed when the row is saved, and totals may update then, provided the save moment is obvious (some grid libraries can also recalculate totals while a row is still open).
- **How to apply:** Derive totals as computed state from the inputs and rows (reactive or derived state, selectors, computed properties), and never assign a total inside a Next, validation or submit handler. Debounce text-field recalculation by about 200-300 ms. Announce changing totals through a polite status region that says what changed.
- **How to check:** Change an input and the totals update without pressing Next; in code, no total is assigned inside a navigation or submit handler; a status region announces the change politely.

<a id="tot-07"></a>

### TOT-07 · An honest reference beside the amount

- **Rule:** When an amount has to be judged (a price after a discount, spending against a budget, a deposit against what was expected, an annual plan against monthly billing), show its reference value beside it, together with the difference (TOT-03). The reference must be real: a stored record, or computed only from stored records, never a figure inflated or computed for effect. Where the basis is not obvious, add one short line naming it (which discount, which period). In commerce, a was-price must also meet price-reduction law where it applies (in the EU, the lowest price over at least the prior 30 days).
- **Research:** Supported
- **Exceptions:** An amount with no meaningful reference does not get an invented one.
- **How to apply:** Place the reference in an adjacent column, as a captioned secondary line, or as a labelled reduction row in the summary. In finance prefer a labelled row to strikethrough; if you strike through, add a text equivalent. Show a reduction with a label that says so, or pass a negative value to the formatter; never prefix a minus literal (NUM-08). In code, take the reference from data fields, never from a constant or a multiplier applied to the displayed price, and make the basis line translatable text.
- **How to check:** Every reference value traces to a stored field or to arithmetic on stored fields; a was-price matches the applicable price-history rule; a basis line is present wherever the basis is not obvious.

<a id="tot-08"></a>

### TOT-08 · The payable total leads

- **Rule:** When a row, card or summary has both a unit or per-period amount and a total (per night against the stay, per week against the yearly bill, per instalment against the plan, net against gross), make the amount that will actually be charged or printed the leading figure. Show the unit amount as secondary, and next to any per-period figure show the full amount and when it is billed. When two amounts share a card, caption each.
- **Research:** Supported
- **Exceptions:** None stated.
- **How to apply:** In card and list templates, give the payable total the amount slot and put unit or per-period amounts on a secondary line. If cards are derived from table columns, declare which column is the card's amount, so a unit price never takes the slot by position. In industries covered by all-in pricing rules, comply with them on every screen where a price first appears.
- **How to check:** On every card with two amounts, the payable or printed total leads and both amounts are captioned; every per-period figure sits beside the full amount and its billing date.

<a id="tot-09"></a>

### TOT-09 · A breakdown adds up to the known total

- **Rule:** Wherever an itemised breakdown is shown at confirmation (the last step, a confirmation dialog, a receipt, an invoice, a printed document), make it visibly add up to the total the flow has shown all along. Merge mandatory parts into the lines or mark them as included; never add them on top. Decide which value is the source of truth when lines are rounded (round each line then sum, or sum then round) and use the same rule on screen, on the server and in print.
- **Research:** Partial
- **Exceptions:** None stated.
- **How to apply:** Compute the grand total from the same line values the breakdown shows, so the two cannot drift. Write down the rounding rule and share it between the screens, the server and document templates. When a printed or exported document is added, test that its lines sum to the total that was charged or posted, with the same decimals (TOT-02).
- **How to check:** For sample transactions with awkward cents, the shown lines sum to the shown total on screen and in print; in code, the total is computed from the lines, not fetched or summed separately.

<a id="tot-10"></a>

### TOT-10 · Summary first at the commit point

- **Rule:** At the point of commitment, lead with a read-only summary of what is being committed (who or what, which account, the date, the total, the number of lines or items), above any input that is still open, and state plainly what will happen on commit (what is charged, saved, sent or printed, and when). Show a missing required value as a visible gap in that summary, not by leaving it out.
- **Research:** Partial
- **Exceptions:** Do not add a separate confirmation dialog to a routine, reversible commit; keep extra confirmation for consequential or irreversible actions. Benefit lists and reassurance copy belong to sales screens (trials, subscriptions), not to work tools.
- **How to apply:** Build the summary into the commit screen or the flow's header (who, account, date, total, count), visible while the remaining inputs are filled; collapsed steps carry their values (DAT-12). For trials and subscriptions, show the price with its billing total, a dated timeline of what happens next (NUM-11), one action and how to cancel. Make the commit label say what happens (pay, save, save and print).
- **How to check:** The commit screen shows the summary above any remaining input; missing required values appear as gaps; the commit label names the outcome; no routine modal confirmation was added.

<a id="tot-11"></a>

### TOT-11 · Count and scope behind a total

- **Rule:** Give a total the context needed to judge it: the number of records it covers and the period or filter it is for, stated beside the total or kept visible near it. Where it helps, add a comparison with the previous period. Show an average rating with the number of ratings beside it. This rule owns stating the basis (record count, period or filter scope) beside a total; DAT-07 and NUM-09 cross-reference it.
- **Research:** Partial
- **Exceptions:** None stated.
- **How to apply:** Add a count beside the sum wherever the number of records matters (items in a shipment, payments in a batch). Rely on visible filter chips for scope only while they stay near the total, and carry the scope (period, filters) into exports and printouts. Show rating averages with their count, and the distribution where space allows. Keep period-over-period comparisons for dashboards and reports.
- **How to check:** Each total states, or shows nearby, its count and scope; exported and printed totals carry their scope; ratings show their counts.

