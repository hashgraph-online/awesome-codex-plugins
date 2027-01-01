# Colour, contrast & status styling

Part of the ux-guidelines skill · rule prefix `CLR` · each rule's Research line says how well published research backs it.

This chapter covers what colour may mean in an interface: readable contrast, what the accent colour is kept for, how statuses, links, selection and money direction are coloured, text over images, and why colour never works alone.

## Rules

<a id="clr-01"></a>

### CLR-01 · Readable text contrast

- **Rule:** Give every body-size text at least 4.5:1 contrast against the background it actually sits on, including hover, selected and alternate-row backgrounds. Do not exempt "secondary" text: muted labels, helper lines, placeholders, captions, text shown on hover and empty-state messages are held to the same bar. Large text (at least 24px regular or about 18.5px bold) and meaningful non-text UI need 3:1.
- **Research:** Supported
- **Exceptions:** Text in disabled controls is exempt (SC 1.4.3), as is purely decorative text. Large text needs 3:1.
- **How to apply:** Fix this in the design tokens, not per screen: define the muted, secondary, placeholder and label text colours so that each passes 4.5:1 on every surface it is used on, in every theme and mode. A common trap is using a mid-tone brand colour (many blues and teals) as label or muted text; on white these often land around 2.8-3.3:1. Put information the user must read in the main text colour and keep the muted colour for captions. When a token changes, state its measured ratio with two decimals, unrounded. Check hover text against the hover background, not the resting one.
- **How to check:** Run a contrast checker on each text token against each background it appears on (page, card, panel, hover row, selected row, alternate row) in every theme and mode, and run an automated audit (axe, Lighthouse) on key screens. Look specifically at placeholders, captions and empty-state messages.

<a id="clr-02"></a>

### CLR-02 · Label colour follows the fill

- **Rule:** Choose the text colour on a filled button, chip or badge by its measured contrast with that fill: on a light or pastel fill use dark text, not white. A label on any fill is text and needs 4.5:1 unless it is genuinely large. Pair every fill colour with its own "on" colour in the tokens.
- **Research:** Supported
- **Exceptions:** Large text needs 3:1. Disabled controls are exempt.
- **How to apply:** In the token set, give each fill (primary, secondary, each status background) a paired label colour and record the measured ratio. If the brand primary fails with white labels, darken the button fill (or define an accessible button variant of the brand colour) rather than switching to black text. Screens never hand-colour a button or chip label to compensate.
- **How to check:** For each filled variant (primary, secondary, danger, chips, badges) in every theme and mode, label against fill is at least 4.5:1 (3:1 only if truly large). In code, no screen sets a text colour directly on a button, chip or badge.

<a id="clr-03"></a>

### CLR-03 · Colour never works alone

- **Rule:** When colour tells the user something (state, direction of money, error, success, selection), give the same message a second carrier: an icon, a word, a change of shape, or the number's own sign. A summary verdict reads fastest when icon, short text and position agree.
- **Research:** Supported
- **Exceptions:** none stated. In right-to-left locales the end labels and fill direction of a scale mirror; a plain check mark need not.
- **How to apply:** Status chips carry colour plus the status word (and optionally an icon); errors carry colour plus an icon plus a message. For money, let the number formatter render the sign (a minus, or accounting parentheses where the locale uses them) by passing a negative value, instead of prepending a literal minus, which also risks a double minus. Two states with the same sign (owed vs settled, cancelled vs active) need an icon or a word. Status words come from the data's own localised label. In RTL text, isolate signed or mixed-direction values the formatter does not already isolate (see WRD-10, NUM-08).
- **How to check:** View the screen in greyscale or through a colour-blindness simulator: every state is still distinguishable. In code, each binding that switches a status or money colour sits beside an icon or text, or colours a value whose sign alone already separates the states.

<a id="clr-04"></a>

### CLR-04 · Status styling only for exceptions

- **Rule:** In a list, leave the normal, expected status quiet (plain text, or nothing) and style only the exceptions. A low-stakes exception can be short plain words in the normal text colour; an exception that needs the user's action (a failed payment, an overdue or returned item) earns a small colour cue such as a tinted badge or a dot, together with its word.
- **Research:** Supported
- **Exceptions:** The author removed colour from every exception, FAILED included; two commenters disagreed, and the action-needed condition is a synthesis of their objections. A single-record view (a detail header) is not a list; its state is the content there. Where users' existing tools coloured the normal value and they rely on it, weigh that before removing it.
- **How to apply:** For each status field, decide which values are normal, which are low-stakes exceptions and which need action. Define status tones in the tokens (danger, warning, success, info, neutral), each with light and dark values, so no screen invents a warning colour. Keep tags visually distinct from buttons. Check translated badge text for overflow where badges do not wrap.
- **How to check:** In a screenshot of a typical list, only action-needed rows carry colour, every coloured status also has its word, and normal rows carry no badge.

<a id="clr-05"></a>

### CLR-05 · One meaning for red and green

- **Rule:** Before using red and green for up and down or good and bad, check what those colours mean for your users' locale and domain. Document one meaning for the product (per market, if it serves several), apply it wherever colour already marks money or trends, and always keep the sign or a caption beside the colour.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** Write down what red and green mean for money and trends in each market served (for example, Western accounting: red for owed, deficit or subtraction, green for credit or gain; some East Asian markets reverse this for price movement), and make the colours locale-aware tokens if needed. Colour only amounts that need attention (a balance status, a deduction, a trend), never every amount in a row (NUM-08). Choose the colour by meaning, not by the bare sign: a negative number is not always bad. Keep the sign or caption for print and for colour-blind users.
- **How to check:** Every red or green amount also shows its sign or a caption; the same meaning holds on every screen; a greyscale or printed view still reads correctly.

<a id="clr-06"></a>

### CLR-06 · Each colour has one job

- **Rule:** Give each colour a single job (accent for the primary action, link colour for navigation, status colours for real status) and take colour off plain information: names, amounts, secondary icons and repeated card details stay in neutral text colours. Do not give each icon in a menu or card its own decorative hue, and never let one action take different colours on different screens.
- **Research:** Supported
- **Exceptions:** The authors neutralised status colour too; keeping semantic colour for errors, action-needed statuses and owed amounts is backed by the commenter pushback (urgency, conversion) - see CLR-04, CLR-05. In commerce, a stock or urgency signal can be a genuine status rather than decoration; test before removing it. A consistent category colour is not decoration.
- **How to apply:** Define colour roles in the tokens (accent, link, danger, warning, success, info, neutral) and expose only roles to screens, never raw hex values. Menu and card icons inherit the text colour by default; the destructive item uses the danger role everywhere (SAF-04).
- **How to check:** Search screen code and menu configurations for raw colour literals; the same action has the same colour on every screen; plain values render in neutral text.

<a id="clr-07"></a>

### CLR-07 · Keep the accent for what matters

- **Rule:** Use the accent colour for the primary action, the current or selected item and, at most, one key figure on a surface; keep everything else neutral. Spend the brand colour sparingly rather than tinting every icon, link, separator, label and tile with it.
- **Research:** Supported
- **Exceptions:** Spending the brand colour once as a backdrop (a hero field or header band behind white content, as in the banking example) is a valid alternative on consumer and marketing screens; the shared lesson is restraint.
- **How to apply:** Audit the global styles for decorative accent use (row separators, header rules, floating labels, section titles, hover text, card values) and fix those at theme level. Let shared components colour buttons and selected states; screens do not. A key figure in the accent colour belongs to a shared header or stat component that renders it at large-text size, because many accents fail 4.5:1 at body size (NUM-05, TOT-05).
- **How to check:** In a screenshot, the accent appears only on the primary action, the current or selected item and at most one figure. In code, screen-level styles use the accent token only for links and primary actions.

<a id="clr-08"></a>

### CLR-08 · Tinted badges over solid fills

- **Rule:** When a status earns a badge (CLR-04), prefer a pale tinted background with coloured text to a saturated solid fill, and make sure the coloured text still reaches 4.5:1 on its tint in light and dark mode. A solid fill remains legitimate for a rare urgent or count badge (such as a notification count).
- **Research:** Partial
- **Exceptions:** A rare urgent or count badge may use a solid fill.
- **How to apply:** Define a background-plus-text token pair for each status tone, with separate dark-mode values (a deeper tint with lighter text), and build one badge component on them. Do not run a framework's own badge colours alongside the tokens, which leaves the product with two different reds.
- **How to check:** For each badge pair in every theme and mode, text against tint is at least 4.5:1; dark-mode badges are not light pastel blocks; only one badge system is in use.

<a id="clr-09"></a>

### CLR-09 · One recognisable link style

- **Rule:** Style clickable text the conventional way: blue (or the product's single link colour), underlined in running text, in a shade dark enough for 4.5:1 against every background it appears on, including alternate, hover and selected rows. Keep the link look (link colour, underline) off text that does not navigate.
- **Research:** Supported
- **Exceptions:** The A/B-testing revenue part does not transfer to products without that traffic. Right-to-left scripts do not change the convention.
- **How to apply:** Define one shared link style in the design system (colour token, underline rule, hover, focus and visited states). Navigating cells in a data table use it; values that do nothing on click or tap are never underlined or link-coloured.
- **How to check:** Measure the link colour on every background it appears on; links in running text are underlined (or meet 3:1 plus a non-colour hover and focus cue); no non-link text is underlined; only one link style exists.

<a id="clr-10"></a>

### CLR-10 · Measure contrast, in every theme

- **Rule:** Verify text, link and status colours with a measured contrast ratio rather than by eye, for every theme in light and dark mode (and increased-contrast mode where the platform has one), and also look at them under poor conditions: bright light, a dim or washed-out screen.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Make a contrast matrix part of every token change: each text and status token against each surface, in every theme and mode, with the ratio stated to two decimals and unrounded (4.49:1 fails). Automate the matrix in CI where possible, and add a quick washed-out look (screen brightness down, or a glare simulation) to design review.
- **How to check:** Token changes come with measured ratios; a contrast test runs automatically; dark mode has been reviewed, not assumed.

<a id="clr-11"></a>

### CLR-11 · Selection shown by fill and weight, or by shape

- **Rule:** Mark the selected item in a list, segmented control or category selector with a fill or background change combined with bolder weight, or with a clear shape cue such as a tab underline. Whatever the cue, it is not colour alone and reaches 3:1 against adjacent colours, and unselected items stay fully readable (4.5:1).
- **Research:** Contested
- **Exceptions:** none stated.
- **How to apply:** Define selected states once in the shared components (tabs, segmented controls, list selection, pickers). Avoid red-versus-green or inverted fills for on and off. Keep unselected labels at full text contrast; a pale unselected tab label is a contrast failure, not a hierarchy device.
- **How to check:** Selected and unselected items are distinguishable in greyscale; the indicator reaches 3:1; unselected labels reach 4.5:1; no screen restyles a selected state locally.

<a id="clr-12"></a>

### CLR-12 · Backing for text and icons over images

- **Rule:** When text or an icon sits on an image you do not control, give it its own backing: an opaque circle behind a small icon, or a gradient scrim behind text (about 40% black at the text edge, fading to transparent by the middle, as a starting point), then verify the contrast on the brightest likely image.
- **Research:** Supported
- **Exceptions:** Applies only where content overlays an image.
- **How to apply:** Build the scrim or icon backing into the shared hero, tile or media-card component, with its colour from a token (light and dark values), rather than per screen. Test with worst-case images (white, busy, user-uploaded). Thin strokes need the check most: small text, and scripts such as Hebrew or Arabic at small sizes.
- **How to check:** Place the brightest and busiest likely image under the overlay and measure text against the lightest area behind it (4.5:1) and icons against their surroundings (3:1).

