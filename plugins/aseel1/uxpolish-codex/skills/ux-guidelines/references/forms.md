# Forms & input

Part of the ux-guidelines skill · rule prefix `FRM` · each rule's Research line says how well published research backs it.

This chapter covers which fields a form asks for, how each field identifies itself (labels, placeholders, required and optional marks), which values arrive prefilled, which control fits a date or an amount, and where help sits. A badly built field either makes people abandon the task or, in data-entry and back-office work, quietly produces wrong data and slows down people who fill the same form many times a day.

## Rules

<a id="frm-01"></a>

### FRM-01 · A label that never disappears

- **Rule:** Give every input a visible label that stays in place while the field is empty, focused, filled and in error, so a completed form can be checked label by label. Do not drop labels to make a dense form look cleaner; win space from layout, column spans and grouping instead. Review and read-only views of the same data (summaries, detail pages, mobile cards) show label-value pairs, never bare values.
- **Research:** Supported
- **Exceptions:** An editor inside a data-grid cell takes its label from the column header, provided the header gives it an accessible name. A checkbox's label sits beside the box rather than above it.
- **How to apply:** Make the label a required property of every field component and associate it in code (label element, or aria-labelledby). Apply it to filter and search forms too, so users can still see which filter holds which value after running the search. When a filter bar or panel feels crowded, take height from spans and grouping, not from labels.
- **How to check:** Fill a form completely: every value still has its visible label. In the accessibility tree, each input's name comes from a visible label. Search the templates for inputs identified only by a placeholder.

<a id="frm-02"></a>

### FRM-02 · Say optional in words, with one convention

- **Rule:** Mark which fields are required and which are optional with one convention across the whole product, drawn by the shared field component rather than typed into label strings screen by screen. Spell out *optional* as a word on optional fields instead of letting a missing marker imply it. In longer forms, also mark required fields with an accessible marker, even when most fields are required; marking only the optional fields suits short pages that ask one or a few questions.
- **Research:** Contested
- **Exceptions:** The source states its convention only for forms where most fields are required. In forms where nearly everything is optional (filters, search), marking the rare required field is enough. Selection groups state their rule in words, required included (FRM-05).
- **How to apply:** Put the marker in the field component and derive it from the validation rules the field already has, so it cannot drift from the real behaviour; set required or aria-required at the same time and give any visual marker text contrast. Keep the optional word as one localized string. In gendered languages, pick a short form that does not agree with a gender (in Hebrew, a noun such as רשות rather than an adjective such as אופציונלי), check its length in every locale on the narrowest field, and decide what gets truncated when label plus marker do not fit. Position the marker with logical start/end placement so it mirrors in RTL.
- **How to check:** No asterisk or optional suffix is typed into a label string. Every required field exposes required or aria-required. Optional fields show the localized word. The convention looks the same on every screen.

<a id="frm-03"></a>

### FRM-03 · Placeholders are examples, rules stay visible

- **Rule:** Keep a field's name, instructions and format rules out of placeholder text. Show format rules and examples as hint text outside the field that stays visible while the user types. If a placeholder is used at all, it holds only a format example that is plainly marked as one (a localized *e.g.* prefix), never a realistic value that could pass for an entry. For a value whose length and shape are truly fixed, an input mask can show the format while typing.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Give the field component a persistent hint slot linked with aria-describedby (FRM-07), and keep task-critical rules out of tooltips. Use masks only for values with a fixed length and shape (a card number, a fixed-format postcode or phone number in one country); never mask variable-length values such as bank account numbers or names, where a mask rejects valid input. Check the caret and separators of any mask in RTL locales. If the team allows example placeholders, give them a localized example prefix in every locale, 4.5:1 contrast, and keep them out of money and date fields.
- **How to check:** No placeholder repeats the label or carries a rule the user needs while typing. Every format rule is visible while the field has focus. Placeholder text meets 4.5:1. Hints are linked to their fields with aria-describedby.

<a id="frm-04"></a>

### FRM-04 · Prefill what is known, leave the rest honestly empty

- **Rule:** Prefill fields with values the system already knows - the user's profile, saved settings, the record in context, answers given earlier in the same flow, a figure that can be computed - and keep them editable. When a second entry usually equals the first, default to one entry and let the user opt into the exception (a pre-ticked *billing same as shipping* box). Do not ask for data users are unlikely to have at hand: derive it, compute it, or replace the lookup with a decision aid. Where an account is needed, offer one-tap options so people type less. Prefill only with a real, likely-correct value, and leave a field empty when no such value exists.
- **Research:** Supported
- **Exceptions:** A store or service where the exception is common (gift orders shipped elsewhere) leaves the same-as box unticked. A consequential personal choice (a size, a payment account) follows SEL-01: preselect only a value that is truly the usual one, and keep it visible.
- **How to apply:** Take defaults first from the user's saved data and settings, then from the record in context, and compute what can be derived (balances, open amounts, next numbers). Read a setting that is not configured as empty, never as zero. Mark fields with standard autocomplete tokens so browsers and password managers can fill them. Carry every answer forward within a multi-step flow. Leave a field empty when there is no real default, so the required check can do its job.
- **How to check:** Walk through a multi-step flow: nothing entered earlier has to be typed again. No required numeric field is seeded with 0 or a dummy value. Every prefilled value is visible and editable; whether it is likely to be correct is judgement.

<a id="frm-05"></a>

### FRM-05 · Say what a selection requires, in words

- **Rule:** When users pick items from a group or a list, state the rule in words beside the group's title: whether a choice is required or optional and, where a limit applies, how many items may or must be picked (*Required · Choose 1*). Label an optional group as optional too. Word the rule to match the interaction that actually counts, such as ticking rows versus moving them into a second list.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** Mark the group up as a group (fieldset and legend, or role group with a label) with the rule in the legend or in a linked hint. Give card and section components a subtitle or hint line for rules, so screens do not hand-roll one under each title. In gendered languages, phrase rule lines impersonally (in Hebrew, יש לבחור plus the object, rather than an imperative addressed to one gender).
- **How to check:** Every selection group shows its rule before the user acts, the rule text is programmatically associated with the group, and the error for a missing selection names what to choose. Whether the wording matches the real interaction is judgement.

<a id="frm-06"></a>

### FRM-06 · Every field has to earn its place

- **Rule:** Ask only for the fields the task needs, and only the minimum at each step; collect the rest later, or never. Before restructuring a long form into steps or sections, remove every field the task does not strictly need. Keep an optional field only when it has a proven later use, because users guess at optional fields instead of skipping them. Rarely used optional fields may move into a collapsed additional-details section; required fields never sit inside a collapsed region.
- **Research:** Supported
- **Exceptions:** Fields required by law, a payment processor or a downstream system stay, but check whether they can be prefilled or derived (FRM-04).
- **How to apply:** Run a field audit: for each field, name who uses the value and what breaks without it, and drop the fields with no answer. When rebuilding a screen from an older system, do not carry every old field over by default; review actual usage, and propose removals to whoever owns the data. A shared collapsible section is a design-system component, not something each form improvises.
- **How to check:** Each field has a known consumer; count the fields per step against what the task needs; no required field is inside a collapsed section. Mostly judgement.

<a id="frm-07"></a>

### FRM-07 · Help sits beside the decision

- **Rule:** Put what the user needs to fill a field right beside it, not on another screen or behind a tooltip: why the field is asked and what its value changes, the allowed range of a number, the expected format, and any derived figure that informs the choice (a balance, a remaining amount, a fit summary). Keep each hint to one short sentence.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Give the text, number and date field components one persistent hint slot, styled globally, linked with aria-describedby and translated in every locale; this one slot also serves format rules (FRM-03). Full detail (a size chart, a policy) can sit behind a link, as long as the summary stays beside the control. Settings whose value changes later behaviour (a default account, a numbering scheme) are the first candidates for a purpose line. Show derived figures (running totals, remaining amounts) next to the control or list they concern rather than in a separate report.
- **How to check:** A numeric field with limits shows them before any error. No task-critical information lives only in a tooltip. Each hint is linked to its field. Mostly judgement.

<a id="frm-08"></a>

### FRM-08 · Type known dates, pick undecided ones

- **Rule:** When users know a date or can read it off a document (a birth date, a card expiry, an invoice date), let them type it, with the expected format visible in or beside the field and separators inserted or accepted automatically; the calendar is an optional aid. When users are still choosing a date or a range (a hotel stay, a booking, a report period), offer a calendar that shows weekdays and neighbouring days, with a range picked in two taps. If a picker must serve a far-past or far-future value, do not open it on today's month.
- **Research:** Supported
- **Exceptions:** The source itself names the still-choosing case as the exception to typing.
- **How to apply:** Show the format in the locale's own order (day first in most of the world, month first in the US). Accept any common separator, or insert them with a mask. On mobile, check that the date component does not swap in a native picker that makes the field read-only, since that removes typing entirely. In RTL locales, verify that typed digits and separators do not reorder, and isolate the field's direction if they do. Let the date component open its calendar near a plausible value for birth dates and other distant dates.
- **How to check:** Type a known date with the keyboard alone, on desktop and on a phone. The format is visible. In an RTL locale the typed date reads correctly. A birth-date calendar does not open on the current month.

<a id="frm-09"></a>

### FRM-09 · Prefer static labels; floating labels must stay readable

- **Rule:** Where space allows, place a full-size static label above the field rather than a floating label that shrinks onto the border. If the design system uses floating labels, keep them as the single global style rather than mixing modes per form, and make sure the floated text stays legible: at least 4.5:1 contrast and a size that still reads in every script the product supports.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** Choose the label mode once in the design system and set it globally; never override it per form. Fix contrast and size in the shared field styles, then test the floated label at 200% zoom (WCAG 1.4.4) and with Hebrew and Arabic glyphs at the reduced size, which lose legibility faster than Latin text.
- **How to check:** Measure the floated label's contrast against the field background in every theme. Look for per-form overrides of the label mode. Legibility at the reduced size is judgement.

<a id="frm-10"></a>

### FRM-10 · Exact amounts are typed

- **Rule:** Use a number field whenever the user already knows the exact amount (a bill, a rent, a price, a counted sum). Use a slider only when the user is exploring a range and watching an outcome change (a loan calculator, a brightness level). Never make a slider the only way to set a value on a wide range: when a task moves from exploring to committing, pair the slider with an exact field bound to the same value, and label the track's ends.
- **Research:** Supported
- **Exceptions:** The source's own exception is exploration with live consequences, such as a savings calculator or a brightness control.
- **How to apply:** Enter money in a currency field that formats by locale, and quantities in a plain number field. If the design system offers a slider, ship it with a two-way-bound number field beside it and labelled ends, and mirror its direction in RTL after checking the platform's convention.
- **How to check:** No slider stands without a paired input. Try to set a round, exact value (15,000) with the control: it must be possible in one step.

