# Lists, cards, tables & charts

Part of the ux-guidelines skill · rule prefix `DAT` · each rule's Research line says how well published research backs it.

This chapter covers what a list row, compact card, detail view or dashboard shows and in what order, how a list tells people where they are in it, and how summary figures and charts stay honest. It applies to any product where work starts from a list of records, products or items, on the web or on mobile.

## Rules

<a id="dat-01"></a>

### DAT-01 · Card fields: what people recognise, the identifier, then the deciding value

- **Rule:** On a compact card or list row (a phone card, a picker row, a recent-activity list), put what people remember the item by (the counterpart, place, product or person name) together with the identifier experienced users search by (order or document number, reference, ID), then the value they decide by (amount, price). Where people pick the item by that value or by its image (a property's price, a listing's photo), that element may take most of the visual weight and the rest shrinks to a short strip of key facts. Drop decorative icons, generic category glyphs, secondary counts and metadata the context already makes obvious, such as the year on dates that are clearly recent. In a dense desktop table that experts search by identifier, keep the identifier column prominent.
- **Research:** Partial
- **Exceptions:** Keep the year, and any other field, wherever records span years or periods and a shortened date could be ambiguous; trim redundant fields, never shorten dates into ambiguity. Lists whose items have no counterpart (budget lines, configuration tables) are outside the rule. Desktop tables used for expert lookup keep the identifier column where users expect it.
- **How to apply:** Decide per list what an item is picked by (name, identifier, amount, image) and give that field the weight. If your responsive table turns rows into cards automatically by taking the first few columns, give each list a way to declare card roles explicitly (title, identifier, amount, status, detail) in the shared card component; otherwise the card shows whatever the desktop column order happens to start with, and a money column placed last never reaches it. Where names exist in several scripts or languages, show the one that matches the user's language. Keep cards free of decorative icons.
- **How to check:** On a phone-width list whose records have a counterpart, each card shows the counterpart name and the identifier at the top and the deciding amount somewhere on the card; no decorative icon repeats on every card; dates keep the year wherever records span years.

<a id="dat-02"></a>

### DAT-02 · Same structure on every card

- **Rule:** Give repeated cards an identical internal structure, the same fields in the same positions, so a list of cards can be scanned by position. When a value's meaning is not obvious from the value itself (a date that could be an issue or a due date, two amounts on one card), show its caption on the card and tie caption and value together for assistive technology.
- **Research:** Supported
- **Exceptions:** None stated. A card whose values explain themselves (a person's name and a formatted amount) can skip captions.
- **How to apply:** Fix the card structure once, in a shared card component that places fields by role, not screen by screen. Render each caption with its value, for example as a description list of term and definition pairs, with the caption before or above the value in the reading direction (to its right in a right-to-left layout). A specialised mobile list is justified by a different interaction, such as editing amounts inline, not by restyling cards.
- **How to check:** In the running UI, every card in a list shows the same fields in the same slots; values that need a caption have one; a screen reader announces each caption together with its value.

<a id="dat-03"></a>

### DAT-03 · Status travels with the record, once

- **Rule:** When a list mixes items in different states that people act on (approved, shipped, cancelled, returned), show the state on every row and every card, not only on the detail page, and give a card one status, the single fact that earns attention, rather than several badges. Show the status as text; colour goes only on exceptions (see CLR-04).
- **Research:** Supported
- **Exceptions:** A list that holds only one state (a pick list that loads only open items) needs no status field. Whether the normal state is labelled at all, and how a status is coloured, belongs to the colour chapter (see CLR-04).
- **How to apply:** Include the status among the fields that reach the compact card, whatever position the desktop table gives it. If cards are derived from table columns, make sure the status column's display text (its lookup or formatter) carries over to the card: a card that shows the raw status code is a common failure of auto-derived cards. Compare status values in code against named constants, never against display strings, and take the shown text from the lookup. A styled status slot belongs in the shared card component, not in a badge built on one screen.
- **How to check:** On a mixed-state list at phone width, each card shows a readable status word (not a code), once; nothing conveys the status by colour alone.

<a id="dat-04"></a>

### DAT-04 · Pages for lists people search and come back to

- **Rule:** For lists where people look for a specific item, compare items, return to one they saw, or select many for a bulk action, use numbered pages or a user-triggered load, not auto-appending infinite scroll. Keep continuous scrolling for content people consume and move on from (feeds, recommendations, activity streams). Keep each page stable so an item seen earlier can be found again, and restore the user's place when they come back from a detail view.
- **Research:** Supported
- **Exceptions:** Feeds, recommendations and activity streams nobody needs to re-find.
- **How to apply:** Use the product's shared paginator for find-type lists and configure it once in the shared table settings. If a list shows its whole result without paging, show the record count. For bulk selection, scope select-all to the visible page and offer a separate, explicit select-all-matching action that states its count. Save the page, scroll position and selected item when the user opens a detail view, and restore them on return; after an edit, prefer updating the row in place over reloading the list, which can move the user. Do not replace the pager with virtual or infinite scrolling that removes every landmark. Where items have a second meaningful representation (a map for places, a calendar for dated items), a view toggle can let people choose, keeping the same filters and count (opinion-level evidence only).
- **How to check:** A find-type list shows a pager or a load-more button, not loading at the bottom on its own; an un-paged list shows its count; opening a record and going back returns to the same page and position; select-all says what it covers.

<a id="dat-05"></a>

### DAT-05 · Position and total, and more only on request

- **Rule:** Always show where the user is in a list and how big it is (a range and a total, such as 1-50 of 2,431, or page 1 of 20). When a list loads more items, let the user trigger it with a button that says how many are showing out of the total, and keep whatever sits below the list (a footer, totals) reachable. In a set browsed one item at a time, show the position and total with previous and next controls.
- **Research:** Supported
- **Exceptions:** None stated.
- **How to apply:** Put the count line and the load-more behaviour in the shared list or card component, not on each screen. Watch for paginators that hide themselves when everything fits on one page: they hide the count too, so keep a count visible. A phone card list that loads on scroll should at least show shown-of-total; a load-more button is the stricter option. Announce the new count to screen readers when items are appended (WCAG 4.1.3, Level AA). Mirror previous and next arrows in right-to-left layouts, and bidi-isolate ranges and counters so their numbers keep their order inside right-to-left text. Write a count caption as one translatable message with placeholders and plural forms, never by concatenating words and numbers, so it reads correctly for one item and for many.
- **How to check:** Every list view, desktop and phone, shows a count or range, including short results; no list loads at the bottom on its own without showing shown-of-total; a screen reader hears the new count; in a right-to-left locale the range reads in the right order.

<a id="dat-06"></a>

### DAT-06 · Key facts first, the full detail one labelled step away

- **Rule:** On a record's or product's view, lead with the three to five facts people actually check, ranked by their questions rather than by database or field order (equal value-over-label tiles work well for a small set), and keep the complete data reachable behind one clearly labelled entry that states how much it holds (for example a full-specifications row with its count of 40), grouped under headed sections with visible row separation, neither removed nor dumped open. Repeat the headline facts inside the full detail rather than moving them out of it.
- **Research:** Supported
- **Exceptions:** Expert repeat users who need the whole record at once, such as in an edit form, keep the full form; never hide fields irreversibly. Anything people must check should not live only in a non-default tab. The sources give no method for choosing the key facts.
- **How to apply:** Choose the key facts from users' actual questions (support tickets, search terms, research sessions), not from schema order. Group long attribute lists under titled sections, with striping or dividers between rows. Label the disclosure entry clearly and show its count; tab labels can carry counts too. A tile strip and a collapsible section are design-system components, built once rather than on each screen; icon tiles still need text labels, and in a right-to-left layout the strip flows right to left.
- **How to check:** The view's first screen answers the most common questions without scrolling; the full detail is one labelled step away and states its size; the headline facts also appear in the full detail; nothing people must check lives only in a non-default tab.

<a id="dat-07"></a>

### DAT-07 · Aggregate answers, with their basis and their exceptions

- **Rule:** When people would otherwise scan many records or work a figure out themselves, give them the aggregate or derived answer (a count, a sum, a balance still owed, a summary verdict such as most buyers find it true to size), keep the records as the drill-down, and place a derived answer next to the field or choice it informs (placement detail: see FRM-07). State the basis beside the figure, how many records and which period (see TOT-11, which owns this), and show the unflattering parts (cancelled, returned, skipped, negative reviews) beside the main figure instead of tidying them away.
- **Research:** Partial
- **Exceptions:** None stated. How a total is formatted, rounded and placed belongs to the totals and numbers chapters; how a bulk-operation result is reported belongs to the feedback chapter.
- **How to apply:** Offer a summary line above or below long lists (counts by state, a sum, the exceptions), ideally as a shared slot in the list component. In flows, show the computed consequence (balance after this payment, amount still owed) beside the input it depends on. Give gauges and summary cards a caption that names the basis (the period, or of N records), and make a percentage say what it is a share of. Keep exception counts visible beside the total rather than netting them silently. Write basis captions as one translatable message with placeholders and plural forms, and check that the longest language still fits the caption's space.
- **How to check:** Each summary figure, gauge or KPI states its basis in visible text; exceptions present in the data appear beside the total; a reviewer can reproduce the figure from the drill-down.

<a id="dat-08"></a>

### DAT-08 · A summary figure can open what makes it up

- **Rule:** Where a summary number, tile or chart element stands for records people may need to check, make it a way into those records (a tile counting open orders opens the order list filtered to open orders). Drill-down is an addition: it never replaces a figure that reads on its own at a glance.
- **Research:** Partial
- **Exceptions:** An at-a-glance figure that nobody needs to verify.
- **How to apply:** Make the figure a real link or button whose accessible name names the destination. Carry the filter in the URL so Back works and the view can be shared. Give clickable chart marks a keyboard path (focusable marks, or an accompanying data table with links). Opening another list pre-filtered needs one shared mechanism (route parameters that the target list's filters read); build it once rather than wiring each figure by hand.
- **How to check:** Each drillable figure can be reached and operated by keyboard, announces where it goes, and opens a list whose filter and count match the figure.

<a id="dat-09"></a>

### DAT-09 · Dashboards lead with outcomes that need action

- **Rule:** On a dashboard or summary screen, headline the figures that show what was achieved or what needs doing, as a small set (the sources show about three numbers plus one trend: a heuristic, not a target). List the candidate metrics and cut every one that does not drive a decision or a next action. Where people pass results on to someone else (a manager, a client, an auditor), offer a compact recap they can share, export or print, carrying its period and basis.
- **Research:** Partial
- **Exceptions:** None stated. Analytical dashboards built for exploration follow different rules from operational ones.
- **How to apply:** Choose widgets by the action they lead to (items awaiting approval, overdue payments, stock below its threshold, progress against plan) and drop counters nobody acts on. Each figure states its period (DAT-07, TOT-11). Apply the same test to detail-page cards and table footer totals. Agree the keep-or-cut list as a team with users' input, and never ship a dashboard on generic template counters that do not belong to the domain.
- **How to check:** Someone can name the decision or action behind each dashboard figure; each figure shows its period; a status shown in colour also carries text.

<a id="dat-10"></a>

### DAT-10 · Choose the chart by what the x-axis is

- **Rule:** Pick the chart type from the data, not taste. Separate categories (payment methods, regions, product lines) go in bars, never joined by a line, each bar labelled with its value. A continuous sequence with many time points (daily balances over a month) goes in a line. For a short series (about a week, or three to six periods: the guide's figure), bars are still fine.
- **Research:** Supported
- **Exceptions:** For a short series bars remain readable (see the rule). A small table of formatted values can replace a category chart.
- **How to apply:** Declare the series type explicitly in the chart configuration (some chart libraries draw a line when no type is given). Provide a text alternative or a data table. Take series colours from a theme-aware palette in the design system rather than setting them per chart. Decide once whether time axes run right to left in right-to-left locales, and apply it to every chart, printed and exported ones included.
- **How to check:** Category series are bars with value labels; long time series are lines; each chart has a text alternative; lines and bars meet 3:1 contrast.

<a id="dat-11"></a>

### DAT-11 · Honest chart labelling

- **Rule:** Start bar charts at zero and let a line use a tighter value range; on a dense time series, label only a few axis ticks at consistent increments. Where a chart is paired with a headline figure, make them match (the sum for a category breakdown, the latest or hovered value for a trend). Consider drawing periods not reached yet as dashed placeholders rather than gaps (both last points are heuristics, no source). Format value labels, tooltips and headline figures with the product's shared number and currency formatter.
- **Research:** Partial
- **Exceptions:** None stated.
- **How to apply:** Keep bar value axes at zero (the default in most chart libraries; look for overrides of the axis minimum). Thin the category-axis labels on long series. Make the headline the chart's own total or latest value. Never build a currency sign into a label string by hand: call the shared formatter, so chart labels match every other amount and keep their direction marks in right-to-left locales. Leave layout direction to the global setting rather than setting it per chart.
- **How to check:** No bar chart sets an axis minimum above zero; bar series show value labels; labels and tooltips use the shared formatter, with no hand-built currency strings; the headline and the chart agree.

<a id="dat-12"></a>

### DAT-12 · Show the current value where it is edited

- **Rule:** Show the current value on the row or collapsed item that edits it (a settings row, a collapsed form section or wizard step), so people can check what is set without opening it. On a form that commits something, keep its subject (what is bought or recorded, for whom, when) visible at the top, even while the form is collapsed. When a required value is still missing, show its caption with a visible not-set state instead of leaving it out.
- **Research:** Supported
- **Exceptions:** None stated.
- **How to apply:** Collapsed steps and sections show the values chosen (account, date, total), never a static label. A shared summary or header component should support an empty state (the caption plus a muted not-set value, or a link to the field) instead of silently omitting empty parts; fix that in the component, not with placeholder strings on each screen. A dropdown that switches a mode shows the current mode in its own text.
- **How to check:** Each settings row and collapsed section shows its current value; a missing required value is visible while collapsed; the control that opens a field has an accessible name naming the item.

<a id="dat-13"></a>

### DAT-13 · Attributable records

- **Rule:** Prefer specific, attributable information over anonymous stamps: in reviews and testimonials, a named source with a date and specifics; on business records, who created or last changed the record, shown together with when (a full date and time where order matters).
- **Research:** Partial
- **Exceptions:** Who may see user names is a permission and privacy matter: let roles decide who sees the column, and follow privacy rules for reviewer names.
- **How to apply:** Where the data has who and when, show both together. A column hidden by default still needs its caption so a column chooser can restore it. Format the date with the shared date formatter. Bidi-isolate a name written in one script when it sits next to a username in another, so the two do not reorder.
- **How to check:** Lists and detail views that show a change stamp show both the user and the date; reviews show a source and a date.

