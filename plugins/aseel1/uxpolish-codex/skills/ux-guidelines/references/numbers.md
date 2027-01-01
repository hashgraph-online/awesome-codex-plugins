# Numbers, amounts & truncation

Part of the ux-guidelines skill · rule prefix `NUM` · each rule's Research line says how well published research backs it.

This chapter covers how amounts, identifiers and dates are set, aligned, emphasised and kept safe from truncation, wherever people read, compare, pay or check figures. Placement is described by start and end edges (left and right in a left-to-right layout, right and left in a right-to-left one); digits in Hebrew and Arabic text still run left to right, so where the physical side matters the rule says so.

## Rules

<a id="num-01"></a>

### NUM-01 · Never cut an amount

- **Rule:** When a row, card or chip runs out of width, keep every exact amount, balance and total whole and on one line, and let the descriptive label beside it give way. The label takes an end ellipsis when something else on the row already identifies it (a logo, an identifier, a second line); when the label is the only identifier, it wraps to at most two lines instead. A truncated label must reveal its full text (on hover and focus, on tap, or in a detail view). Never shrink the amount's font to make it fit.
- **Research:** Partial
- **Exceptions:** None for exact values. Approximate counts follow NUM-12 instead.
- **How to apply:** In the shared card, list-row, chip and summary components, give the amount slot no shrink and no truncation, let the label absorb the shortage, and make an ellipsised label reveal its full text; a screen cannot fix this when the shared component truncates. In tables, hide or narrow descriptive columns before money columns get narrow, and give money columns a minimum width. In one-off markup, never put a truncation style on an element that holds an amount. Test at 360 px with the longest realistic name and a seven-digit amount, and at 200% zoom.
- **How to check:** In code, no element bound to a formatted amount carries a truncation or ellipsis style, and none uses shrink-to-fit text. In the running UI at 360 px width and at 200% zoom, every amount shows in full and every truncated label can reveal its full text.

<a id="num-02"></a>

### NUM-02 · Tabular figures for changing and compared numbers

- **Rule:** Use fixed-width (tabular) digits for every number that updates while it is on screen (running totals, counters, timers, sums in a selection pane, amounts inside buttons or chips) and for every numeric table column, footer total and amount input. Numbers in running text, and static numbers that are neither compared nor updated, keep proportional digits. Set it once in the shared numeric text style, not screen by screen.
- **Research:** Partial
- **Exceptions:** Numbers in dialog messages and descriptive sentences, and static numbers that are neither compared nor updated.
- **How to apply:** Add tabular figures to the design system's numeric text style or token (on the web, font-variant-numeric: tabular-nums; iOS and Android have equivalents) and apply it in shared components to table cells, totals, number inputs and amount slots. Confirm that every loaded font, including the fonts for other scripts, actually provides tabular figures; if not, the setting does nothing and the font choice needs revisiting. Once the shared style has it, drop per-screen copies.
- **How to check:** In the running UI, a live total does not change width as it updates, and decimal points line up down a money column. In code, the shared numeric style declares tabular figures, and the loaded fonts include the tnum feature.

<a id="num-03"></a>

### NUM-03 · Money in its own aligned numeric column

- **Rule:** Keep amounts in their own numeric column, never inside a description, with the same number of decimals on every row and the same alignment in every table. Align money so that equal place values stack: with left-to-right digits that means the physical right edge, in a right-to-left layout too (where the right is the start edge). Before styling a list's numbers, decide what the list is for: an aligned column invites comparison, which checking tasks need; a persuasive list such as a restaurant menu may set each price inline after its item to keep attention on the item.
- **Research:** Supported
- **Exceptions:** A persuasive list where comparing prices is not wanted, such as a menu.
- **How to apply:** Declare money columns as numeric in the table configuration, so they sort, filter and align as numbers; type inference from the first loaded rows can treat nulls, strings or mixed values as text. Set alignment and decimals once, in the shared table settings and the shared formatter, not column by column. Never concatenate an amount into a text column or another column's display text. Align each header with its column.
- **How to check:** Money columns are typed numeric, sit on the physical right in both directions, and show the same decimals in every row and in their totals; no amount is interpolated into another column's text; no per-column alignment override fights the shared setting.

<a id="num-04"></a>

### NUM-04 · Breakdowns as label/value rows

- **Rule:** Show a breakdown of amounts, or a read-only summary, as short label/value rows: the label at the start edge, the value (an amount or a short date) at the end edge, and all values in one column. Where explanatory sentences only carry a value, replace them with such rows. Drop the colon after a label when the layout already separates it from its value; keep the colon where label and value run inline (a chip, a sentence). Keep the block narrow, or add row dividers, so each label still visibly pairs with its value.
- **Research:** Partial
- **Exceptions:** Inline pairs where no column exists (filter chips, a profile bar) keep the colon. If a shared component adds the colon for inline display, the translatable label itself never ends in one. Table money columns follow NUM-03. A sentence that introduces a list keeps its colon.
- **How to apply:** Provide one shared label/value (summary list) component in the design system, usable in flows, panels, detail views and printed documents, instead of each screen hand-rolling one. Store labels without trailing colons and let the component add one only in inline mode. In right-to-left layouts, decide once whether the value column lines up decimals (fixed width, physical right) or leftmost digits.
- **How to check:** Read-only breakdowns outside tables use the shared label/value component; no summary uses a bold label and colon followed inline by an amount; values line up in one column.

<a id="num-05"></a>

### NUM-05 · The figure that matters is the boldest

- **Rule:** In a statistic, KPI, total or summary card, make the value the most prominent element of its row (the heaviest weight, and a larger size where it is the single key figure of a screen) and set its label smaller and muted, though still readable. Inside a breakdown, only the grand total takes the emphasis (TOT-05). When a reference value goes with the main figure (an original price before a discount, a previous figure), place it right beside the main value but subordinate, so the figure that counts is read first; what makes a reference honest, and its basis line, is owned by TOT-07. A non-money unit beside a number (km, a count's noun) may be smaller and muted.
- **Research:** Supported
- **Exceptions:** Dense tables, where every row has equal weight and the footer total is the emphasised line.
- **How to apply:** Encode the hierarchy in shared components (stat tile, summary row, card amount slot) so screens do not restyle values. In commerce, a was-and-now price keeps the current price dominant, the old price smaller beside it, a visually hidden text equivalent for screen readers, and a basis line. In finance and accounting, prefer a labelled secondary line (original amount) over strikethrough. Where one table cell must hold two amounts (payable and original), stack them with the payable first and caption both; where the two are compared row by row, two columns are better.
- **How to check:** In each KPI or summary, the value outranks its label in weight or size; labels pass 4.5:1 contrast; a struck-through reference has a text equivalent; only one figure per block is emphasised.

<a id="num-06"></a>

### NUM-06 · Keep the part that tells rows apart

- **Rule:** Before letting a label truncate in a list, card or picker, find the part that tells one row apart from its neighbours and make sure it stays visible. Do not count on a secondary line (a date, a size) to rescue rows that truncation made identical; fix the title itself.
- **Research:** Supported
- **Exceptions:** Short fixed-length identifiers that fit their column never need truncating; give them the width instead (the guide's suggestion).
- **How to apply:** Where you control the text, put the distinguishing words first. Keep codes and identifiers in their own column, or show code and name together in pickers (code, then description), rather than appending them to a name that can be truncated. Where many names share an opening word (common for account, category or product names), allow two lines or use middle truncation (NUM-10). On cards derived from table columns, make sure the identifying field reaches the card. Prefer visible structure over per-screen tooltips, while keeping the full text reachable.
- **How to check:** With realistic data at phone width, no two neighbouring rows look the same, and the identifier is visible on every row or card.

<a id="num-07"></a>

### NUM-07 · An amount is one formatted run at one size

- **Rule:** Show an exact amount as the single string the shared formatter produces, at one size and weight: no superscript currency sign or cents, no shrunken decimals, no separately muted currency sign, in tables, forms, summaries, receipts and statements. The one tolerated exception is a single hero figure on a consumer screen (an account balance) whose decimals or sign are set smaller for emphasis; build it from the formatter's parts, never by slicing the formatted string, and keep the small part readable.
- **Research:** No source
- **Exceptions:** Non-money units beside a number may be quieter (NUM-05). The single hero figure described in the rule.
- **How to apply:** Route every amount through one shared formatter owned by the design system. If the team wants a styled hero figure, build one shared hero-amount component on the formatter's part-by-part output (on the web, for example, Intl NumberFormat's formatToParts), so separators, sign and direction marks survive; never style it per screen. Never write a currency sign by hand beside a number.
- **How to check:** No template splits a formatted amount (a split on the decimal point, separate spans for cents or symbol) or adds a hand-written currency sign; any hero-amount component builds from formatter parts.

<a id="num-08"></a>

### NUM-08 · Neutral transaction amounts; sign or column carries direction

- **Rule:** Show transaction and document amounts in rows in the neutral text colour, and let the sign the shared formatter renders (a minus, or accounting parentheses where the product uses them), or separate debit and credit columns, carry the direction. If the product colours balances (owed versus in credit), use one colour meaning everywhere, take the colours from status tokens, and make the sign, column or a word say the same thing as the colour. Never prefix a literal minus to a formatted amount; format the negative value instead.
- **Research:** Partial
- **Exceptions:** A single deduction or exception line in a summary may add the danger colour on top of its deduction label or minus sign.
- **How to apply:** Make neutral amounts the default in shared table and card styles. Choose explicitly whether negatives show a minus or accounting parentheses (some formatters default to parentheses in some locales) and use the same choice on every surface and in every UI language. Do not force a direction on amounts screen by screen when the formatter already handles it; identifiers and composite values do need bidi isolation (see WRD-10). Treat neutral amounts as the default for new screens and check with users before removing colour they rely on in existing ledgers.
- **How to check:** No colour literal on an amount; any colour comes from status tokens and repeats what a sign, column or word says; no literal minus is prefixed to a formatted amount; in a right-to-left locale a negative renders with the minus attached to its digits; a table and a summary show the same negative the same way.

<a id="num-09"></a>

### NUM-09 · State what the amounts include

- **Rule:** State at list or column level what the figures include and the period they cover (totals for four nights with taxes included, prices excluding VAT, a balance as of a given date). Where items are also seen one at a time (cards on a phone, a shared single item), repeat a short inclusion note on each value.
- **Research:** Partial
- **Exceptions:** None stated.
- **How to apply:** Put the basis where it covers the whole list: the page or table caption, a column header, or the total row's caption (TOT-11 owns stating the basis beside a total). A column header disappears when a table turns into cards on a phone, so repeat the basis in the list header or on each card there. Captions grow in translation and can be truncated in auto-sized columns; keep them short and add every language. In commerce, say whether listed prices include tax and fees on the listing itself, not only at checkout (TOT-01).
- **How to check:** Each list of amounts says what they include and which period they cover, visibly at desktop and phone widths and in every language.

<a id="num-10"></a>

### NUM-10 · Where the ellipsis goes

- **Rule:** Choose where to truncate by where identity lives. Identifiers with a shared start and a unique ending (file names, numbered documents, serial numbers, paths) are cut in the middle, keeping the start and the ending, and a file name keeps its extension. Natural-language text (remarks, descriptions, message previews) is cut at the end. In every case the full string stays reachable.
- **Research:** Partial
- **Exceptions:** Short identifiers: give the column enough width instead of truncating at all (the guide's suggestion).
- **How to apply:** CSS offers only end truncation, so middle truncation needs a shared component (a head and a tail fragment, or measuring and cutting in script); build it once in the design system and use it for file names, reference codes and paths. Test it in both scripts: in a right-to-left container the end-edge ellipsis falls on the left, so a right-to-left name loses its ending while a left-to-right run (a Latin file name or code) loses its start and keeps its extension.
- **How to check:** Lists of similar identifiers keep both the shared start and the unique ending visible; file names keep their extensions; free text truncates at the end; both right-to-left and left-to-right names were tested.

<a id="num-11"></a>

### NUM-11 · Dates, not durations

- **Rule:** Express future events (due dates, billing dates, the end of a trial, instalments, post-dated payments, the end of a period) as calendar dates rather than durations or counts. Where a deadline is imminent, a relative cue may sit beside the date, never in its place.
- **Research:** No source
- **Exceptions:** An imminent deadline may add a relative cue beside the date.
- **How to apply:** Show a schedule as dated rows (each instalment with its date and amount) rather than a count of payments. Use the product's shared date formatter and a format the audience cannot misread (month names, or one fixed numeric pattern per locale), so 03/04 is never ambiguous. For trials and subscriptions, show the date and the amount of the first charge (TOT-08, TOT-10).
- **How to check:** Every schedule and future event shows a date; relative phrases appear only beside dates.

<a id="num-12"></a>

### NUM-12 · Compact notation only for approximate counts

- **Rule:** When an approximate value is enough (play or view counts, followers, a count of records on a dashboard tile), it may be abbreviated with compact notation (K, M, B) to free width for its label. Money, balances, identifiers and document numbers are never abbreviated.
- **Research:** Supported
- **Exceptions:** Everything financial.
- **How to apply:** Use the platform's locale-aware compact formatter rather than hand-built K/M suffixes, and check each locale's output; prefer the long display where the short form would put foreign letters into the text. Offer the exact value on hover, focus or in the detail view.
- **How to check:** No compact notation is applied to money, balances or identifiers; compact counts come from the locale formatter.

<a id="num-13"></a>

### NUM-13 · Trimming the currency sign and .00 on persuasive price lists

- **Rule:** On a persuasive price list where the currency is obvious from context (a restaurant menu, a single-currency catalogue), you may state the currency once rather than on every row, and drop a trailing .00 when every price in the list is a whole number. Never do either on statements, invoices, receipts, carts, checkouts, tables people reconcile, multi-currency screens, or anywhere price-display rules require the currency on each price: there every amount keeps its symbol and the same decimals.
- **Research:** Partial
- **Exceptions:** Everything listed in the rule's never clause.
- **How to apply:** Treat this as a deliberate pricing-design choice for persuasive surfaces only, made once in the shared price component or menu template, with the currency stated visibly once (in a header or legend). Keep the full format in the cart, checkout, receipt and anything printed for the customer. Use it to remove noise, never to hide what something costs, and check local price-display regulations before adopting it.
- **How to check:** Any screen that drops the currency symbol or .00 is a persuasive list that states the currency once and holds only whole prices; carts, checkouts, statements and tables show every amount in the full format.

