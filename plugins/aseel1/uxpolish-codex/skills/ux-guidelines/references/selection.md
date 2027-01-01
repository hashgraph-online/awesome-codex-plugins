# Selection controls

Part of the ux-guidelines skill · rule prefix `SEL` · each rule's Research line says how well published research backs it.

This chapter covers how a user picks a value: whether the options are visible (radio group, option cards, chips, a segmented control) or hidden (dropdown, picker), checkbox or switch, single or multiple choice, what is preselected, and how a multi-row selection says what it covers. A choice that is overlooked, defaulted without being seen or made by accident produces a wrong order, a wrong payment or a wrong record, not just a slower form.

## Rules

<a id="sel-01"></a>

### SEL-01 · Defaults: the usual value, kept visible

- **Rule:** A required single choice may start on its usual value - the most common answer, or one the system genuinely knows (a saved preference, a configured setting, the user's last choice) - but never on an arbitrary one such as the first or alphabetical option. When the choice is consequential (a size, a delivery address, a payment method, a destination account), either leave it empty and required, or keep the default visible on the screen where the user commits and repeat it on the review step; never leave it visible only inside a collapsed section. When the usual value is personal and cannot be known (a clothing size), do not preselect at all.
- **Research:** Contested
- **Exceptions:** A field with no safe usual value, or a setting that has not been configured, stays empty and required. Search and filter forms default to all or none, which is a different case. Badging one plan as recommended is a visual recommendation, not a preselection; keep it honest (see the commerce chapter).
- **How to apply:** For each preselected field, write down where the default comes from; if the answer is "it was first in the list", remove it. Show consequential defaults on the review or summary step, and echo them in the header of any collapsed section that holds them (FLW-09). Reading a missing setting as empty, never as the first option or zero, belongs in the shared settings helper.
- **How to check:** Every preselected value is the usual value (check against data), not the first item. Consequential defaults appear on the review step and are visible without opening anything. Whether a field is consequential is judgement.

<a id="sel-02"></a>

### SEL-02 · A multi-row selection states what it covers

- **Rule:** Wherever rows are selected for a bulk or transfer action, show how many are selected next to the action, ideally against the total (for example 12 of 80 selected), and count the selected rows only, not every row in the list. Make the header select-all act on a set whose size the user can see (the current page, or the rows loaded). Extending the selection to every matching row must be a separate, explicit step offered after select-all, never a side effect of the header checkbox.
- **Research:** Partial
- **Exceptions:** When the whole result is loaded and visible in one list, the count alone is enough and no second step is needed.
- **How to apply:** Put the selected count and the select-all-matching banner in the shared table or list component, so every bulk action gets them. Use one translatable string with count and total placeholders and proper plural rules for each language. Repeat the count in the bulk action's confirmation (see the safety chapter). On mobile card lists, do not show selection checkboxes that nothing acts on.
- **How to check:** Tick some rows: the count updates next to the action and is announced. On a paginated or lazy list, the header checkbox selects only the visible or loaded set and then offers to select all matching rows. A pane footer that totals all rows is not mistaken for the selection count.

<a id="sel-03"></a>

### SEL-03 · Few fixed options: show them; long or growing lists: a picker

- **Rule:** For a small, fixed set of mutually exclusive options in a form, show every option at once - a radio group, option cards, chips or a segmented control - instead of a closed dropdown. Four or fewer is the safe range; five or six is a judgement call on label length and layout. Once the list reaches about five to seven or more, is driven by data, or can grow, use a dropdown or a searchable picker. Two or three modes of one setting suit a segmented control; a handful of date or time slots suit tappable chips.
- **Research:** Supported
- **Exceptions:** A list users can extend stays a picker even when it is short today. Cells in a dense data grid keep a dropdown whatever the count. Long translated labels that break the layout get a vertical layout or more width, not a fallback to a dropdown. The rule is about form fields; row menus are a different case.
- **How to apply:** Offer a radio group with vertical and horizontal layouts, a segmented control and selectable chips in the design system, and let search and filter builders use a radio-style option for small fixed sets. Use the horizontal layout only for two to four short labels, checked against the longest locale (Arabic and German labels often run long). Changing an established dropdown into visible options in an existing product is a visible change worth flagging to its owners.
- **How to check:** A dropdown whose options are a fixed list of four or fewer is a candidate for visible options; a radio group with dozens of options should be a picker. Check horizontal layouts in the longest locale. Whether a list is extensible is judgement.

<a id="sel-04"></a>

### SEL-04 · Radio for one-of-many, checkbox for independent flags

- **Rule:** Use radio buttons when exactly one option can hold, and checkboxes only when each option can be on or off independently. Never present an either/or choice as checkboxes. Use a single checkbox for one on/off option only when its label makes both states clear; otherwise offer two labelled radios.
- **Research:** Supported
- **Exceptions:** An exclusive none-of-these item in a checkbox group may untick its siblings (GOV UK's sanctioned exclusive behaviour; research, not a source).
- **How to apply:** Model the data first: a field that holds one value is edited through one radio group (few options) or one picker (many); a boolean or a set of independent flags uses checkboxes. Do not build mutually exclusive checkboxes with code that unticks the others.
- **How to check:** No single-valued field is written by more than one checkbox, and no checkbox handler clears its siblings except for a none-of-these item.

<a id="sel-05"></a>

### SEL-05 · Checkbox when a button commits; a switch only for an instant effect

- **Rule:** A yes/no that takes effect only when Save, Submit, Apply or Next is pressed is a checkbox. A switch is for a setting that applies the moment it is flipped (dark mode, notifications on, a live filter), with no commit step afterwards. Do not mix switches into a form that ends in a submit button. Label a switch by what its on state does.
- **Research:** Supported
- **Exceptions:** A settings page that saves each change immediately may use switches throughout; a settings page with a Save button uses checkboxes.
- **How to apply:** Offer both controls in the design system and document the instant-effect rule in the switch component's guidance. Before building a switch for RTL locales, confirm which side means on for your platform.
- **How to check:** Any switch inside a form that ends in a submit button is a defect. Flip each switch: its effect is visible immediately.

<a id="sel-06"></a>

### SEL-06 · An unmistakable selected state on a fully clickable option

- **Rule:** Mark the chosen option with a cue that is not colour alone (a filled marker, a check mark) and that contrasts at least 3:1 with its surroundings; a double cue, such as a filled marker plus a heavier border or fill, is stronger. Make the whole option row or card, label included, the click target. Build an option card as one real control that exposes its selected state to assistive technology, with no other interactive element nested inside it.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** Define the selected style once in the design system and measure it in every theme, including dark mode; a primary-coloured ring and dot alone may only just clear 3:1. Build option cards on native radio inputs wrapped in their label (or role radio with an aria-checked state inside a radiogroup). Do not hide the radio marker and leave colour as the only cue, do not nest a second button inside the card, and do not reuse the selected border to mean something else (such as an option that already has data).
- **How to check:** Take a greyscale screenshot: the selection is still obvious. Measure the selected cue's contrast. Click the label text: the option is selected. A screen reader announces the selected state. No interactive element is nested inside an option card.

<a id="sel-07"></a>

### SEL-07 · Options that explain themselves

- **Rule:** When the option labels alone do not make the difference clear, give each option a short plain-language line, or the figure that sets it apart (a price, an amount, a duration, a count), so the user can compare before choosing.
- **Research:** Partial
- **Exceptions:** Short, self-evident labels (yes / no, income / expense) need no hint. A figure does not require a card: one example replaces bordered option boxes with flat rows for three short labels while keeping the price difference on each row.
- **How to apply:** Give the radio and option-card components an optional per-option description line linked with aria-describedby, so screens do not build their own cards. Format money and numbers through the locale's formatter, never by concatenating a currency symbol, and bidi-isolate figures inside RTL option text (WRD-10).
- **How to check:** A user can compare the options without opening anything; each hint is announced with its option. Mostly judgement.

<a id="sel-08"></a>

### SEL-08 · A narrowed field stays visible and refreshes in place

- **Rule:** When one choice narrows another field's options (country then region, bank then branch, colour then size), keep the dependent field on screen in its place, after its parent, and refresh its options there. Make the dependency obvious, for example by keeping the dependent field read-only with a hint until the parent is set. If a value the user chose is no longer valid, reset it and say so; never swap it silently. Do not move focus when the list refreshes, and announce the change.
- **Research:** Partial
- **Exceptions:** A choice that swaps in an entirely different set of fields (card details versus bank-transfer details) may show and hide those fields rather than refresh one list.
- **How to apply:** Support dependent fields in the shared form layer: a declared parent, a read-only state until the parent has a value, a reset with a visible notice when the old value becomes invalid, and a polite live-region announcement when the options change.
- **How to check:** Change the parent: the dependent field stays where it was, its options refresh, an invalid earlier choice is cleared with a message, and focus does not move.

<a id="sel-09"></a>

### SEL-09 · Unavailable options shown in place

- **Rule:** Where users expect to find an option that cannot be chosen right now (a sold-out size, an inactive account, a fully booked slot), show it in the list, marked as unavailable with more than colour (a strike-through, a tag such as Sold out or Back-order), rather than dropping it. Say why when it helps, never on hover only, keep the marked option readable, and where possible offer a way forward (notify me, back-order).
- **Research:** Supported
- **Exceptions:** Records that are irrelevant rather than temporarily unavailable (another customer's accounts, deleted items) stay out of the list.
- **How to apply:** Make sure the dropdown, picker and option components support disabled items with an accessible state and an optional reason, so screens do not build filtered copies of a list. Decide per list whether inactive records are hidden or shown disabled, and apply it consistently.
- **How to check:** Unavailable options appear in place, are announced as unavailable, cannot be selected, and their reason is reachable by keyboard and touch.

<a id="sel-10"></a>

### SEL-10 · Consent and acknowledgements are never pre-ticked

- **Rule:** A checkbox that records consent or agreement (terms, a marketing opt-in, permission to process data) or an acknowledgement (confirming an irreversible step) starts unticked, so submitting reflects a decision the user actually made. Keep separate consents in separate checkboxes.
- **Research:** Supported
- **Exceptions:** Ordinary option flags with a usual default (email me a receipt) are defaults under SEL-01, not consent.
- **How to apply:** For an irreversible step, a confirmation dialog with outcome-labelled buttons is often a better fit than a form checkbox (see ACT-04). If a required acknowledgement checkbox is used, make sure the form can show an error on that checkbox; some form components cannot mark a checkbox invalid, which makes submit fail with no visible reason.
- **How to check:** Consent and acknowledgement boxes are unticked on load. Submitting without ticking a required one shows an error on that box.

