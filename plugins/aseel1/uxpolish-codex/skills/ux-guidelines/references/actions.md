# Actions & buttons

Part of the ux-guidelines skill · rule prefix `ACT` · each rule's Research line says how well published research backs it.

This chapter covers which action is primary and how many actions a screen shows, how buttons are styled, labelled, ordered and sized, what their states tell the user, and how far the main action sits from where the user is working. Two rules are owned by other chapters and stay here only as cross-references (ACT-14, ACT-19).

## Rules

<a id="act-01"></a>

### ACT-01 · One filled primary per button group

- **Rule:** In any group of buttons that belong together (a dialog footer, a form footer, a toolbar, a card's button row, a sticky action bar), give exactly one button the filled accent style: the action you most want taken next. Every other button in the group is outlined, tonal or text-level, and neutral in colour.
- **Research:** Supported
- **Exceptions:** A destructive confirmation takes the danger style instead of the accent (ACT-04). A choice that belongs to the user may get two same-size buttons (ACT-15). In commerce, demoting a second purchase path (Buy now beside Add to cart) may cost sales; test it rather than assume.
- **How to apply:** Settle this in the design system. Make the button component's default variant the neutral one, so a second filled button can only appear by an explicit choice and never because a style property was left out (a common trap when a toolbar item or menu-trigger component renders filled by default). On each screen, decide which action is primary before styling anything; if two actions both feel primary, treat it as a flow question, not a styling one.
- **How to check:** In every button group, count the filled or accent buttons: at most one. In code, look for buttons with no explicit variant where the component's default is filled, and for menu triggers or toolbar items that render filled beside the primary.

<a id="act-02"></a>

### ACT-02 · One button order, written as start and end

- **Rule:** Use one order for the buttons in dialogs, footers and card rows across the whole product, following the convention of the platform you build on, and write that convention in logical start/end terms rather than left/right so it mirrors correctly in right-to-left locales. The order the source keeps - the safe back-out first and the confirming action last, with the group aligned to the end edge - matches Apple platforms and is a sound default on the web.
- **Research:** Partial
- **Exceptions:** Native system dialogs keep the operating system's order. A product embedded in a host (a Windows desktop shell, a plug-in inside another tool) follows the host's convention.
- **How to apply:** Record the order once in the design system in logical terms (secondary at start, primary at end, or the reverse if your platform demands it) and build it into the dialog, form-footer and sheet components so individual screens cannot reorder it. Use logical layout properties (or the platform's leading/trailing equivalents) so the group mirrors automatically in Hebrew, Arabic and other RTL locales. A destructive button in the same row sits apart from the primary (ACT-04).
- **How to check:** Open every dialog and footer in one LTR and one RTL locale: the primary is in the same logical position everywhere. In code, look for left/right positioning, floats or margins on button groups instead of start/end.

<a id="act-03"></a>

### ACT-03 · The way out stays visible, beside the primary

- **Rule:** Keep the way out (Cancel, Back, Not now, Decline) visible, in the flow and next to the primary. When the exit is a secondary path, it may take the lowest visual weight, even a text-style button, as long as it stays legible and is a real control. When the exit is the very thing the user came to do (cancel a subscription, decline an upsell, unsubscribe), it must never be the weakest element on the screen: give it parity (ACT-15). Avoid a second, redundant exit that competes with the primary when a clear way back already exists, but every dialog keeps at least one safe exit.
- **Research:** Supported
- **Exceptions:** Removing a redundant Back fits screens that already offer an obvious way back (a header back arrow, a close icon); a modal dialog still keeps an explicit Cancel or close control.
- **How to apply:** In the design system, give the low-emphasis button variants (text and outlined) label text that meets 4.5:1 in every theme, and make them real buttons or links with keyboard focus, never styled spans. In flows that sell or retain (upsells, trials, cancellation, consent), review the exit's size, contrast and distance against the accept button. Keep the exit in the same row or stack as the primary, never pushed below the content or into fine print.
- **How to check:** In every footer and dialog the exit is a sibling of the primary in the same container and receives keyboard focus. Measure the exit's text contrast. In retention and consent flows, compare the two options' size, colour and position side by side.

<a id="act-04"></a>

### ACT-04 · Destructive actions never take the primary look

- **Rule:** Never style a destructive or costly action (delete, cancel an order or document, revoke access, reset, revert a posting) like the recommended primary. Give it the danger style at lower emphasis (outlined or text), set it apart from the main button, and let its label say what it destroys. In the confirmation that follows, the confirming button may take the filled danger style rather than the neutral accent, names its outcome, and does not receive default focus. Never let red be the only cue.
- **Research:** Partial
- **Exceptions:** A back-out Cancel or Close is not destructive and takes the neutral secondary style. Where the triggering button sits among many neutral actions, the GOV UK pattern (neutral trigger, red final confirm) is a valid alternative; what is never valid is the primary look.
- **How to apply:** Give the button component a danger variant in every emphasis level, coloured from a semantic token that adapts to each theme, so no screen hard-codes a red. Give the confirmation-dialog component a destructive mode with outcome labels (ACT-07) and initial focus on the safe button. Destructive menu items get an icon that says what they do and the danger colour, and sit last and apart (SAF-04).
- **How to check:** No button that deletes, cancels a record or revokes uses the filled accent variant. Open each destructive confirm and press Enter at once: nothing is destroyed. Every destructive button has a text label, not colour alone.

<a id="act-05"></a>

### ACT-05 · A submit button is busy while it runs

- **Rule:** While a state-changing request is in flight, show that the button is working (a spinner or progress label inside it), ignore further presses until the request returns, and in a shared footer block the sibling actions as well. Back the client-side guard with server-side duplicate protection.
- **Research:** Supported
- **Exceptions:** Low-risk actions that nearly always succeed (a like, a star, a row flag, a note, a settings toggle) may be shown optimistically with no blocking spinner, as long as a failure is marked on the item and can be retried (VAL-11). Payments, orders and other money or irreversible actions never qualify.
- **How to apply:** Build the busy state into the shared button and form-footer components (a loading property that shows a spinner, sets an aria-busy state and swallows clicks), so each screen only binds it to its request. Set the busy flag before the call, including any validation that awaits before it, and clear it in a finally block. Give money endpoints an idempotency key.
- **How to check:** Throttle the network and double-click every submit: one request goes out, the button shows progress and its siblings are blocked. In code, every button whose handler awaits a request binds a busy state that clears on both success and failure.

<a id="act-06"></a>

### ACT-06 · Keep the submit enabled; validate on press

- **Rule:** Do not disable Save, Next, Submit or Pay because the form is incomplete. Leave it enabled and, on press, validate and show what is missing (VAL-04). Disable an action only when the input it waits for is visible right beside it and its absence is obvious (a transfer arrow with nothing ticked, a quiz answer not yet chosen), or while it is busy (ACT-05).
- **Research:** Supported
- **Exceptions:** An action the user lacks permission for, or one the record's state forbids, is a different case: hide it, or keep it enabled and explain on press. If it must be shown disabled, put the reason in visible text, because a tooltip on a disabled button is unreachable by touch and often by keyboard.
- **How to apply:** Make validate-on-submit the default behaviour of the shared form component, and give commit buttons no "disable while invalid" option. For permission and state gating, choose one product-wide pattern (hide, or explain on press) and document it.
- **How to check:** No commit button's disabled state is bound to a form-validity expression. Press each submit on an empty form: something tells you what to fix and takes you there.

<a id="act-07"></a>

### ACT-07 · Name the outcome in the label

- **Rule:** Label an action with what it produces - a verb plus its object, or its consequence (*Delete file*, *Place order*, *Save and print*) - rather than a generic OK, Submit, Continue or Yes, or the system's procedure (*Register*). Label both buttons of a confirmation with their outcomes (*Delete file* and *Keep file*). When the cost of an action is not obvious, a second line inside the button can state it (for example the shipping delay on an order button).
- **Research:** Supported
- **Exceptions:** A purely informational message with one button and no choice may use Close or OK. Short fixed labels are a layout concession (ACT-12), not a licence to use Yes and No for a real decision.
- **How to apply:** Keep button labels in the content glossary with one verb form per language. In gendered languages such as Hebrew and Arabic, choose one form for all new labels and never mix it with imperatives; in Hebrew the neutral verbal noun (for example שמירה rather than a masculine imperative) addresses everyone (WRD-02). Keep one translation per source string. Watch for words that double as a domain verb: where the dismiss label also means cancelling a record (Hebrew ביטול covers both), label the dismiss button Back or Keep in that dialog. Give the confirmation-dialog component a way to pass outcome labels instead of a fixed OK/Cancel pair.
- **How to check:** Read every primary button and every dialog button out of context: each one says what it does. Search the strings for generic labels (OK, Yes, No, Submit, Confirm) on buttons that commit something.

<a id="act-08"></a>

### ACT-08 · The main action and navigation icons carry visible text

- **Rule:** When an icon button is the screen's main action, give it a verb-plus-object text label as well (a plus becomes *+ Add expense*). Give navigation icons (tab bars, side navigation) visible text labels. Give every icon-only control an accessible name, and keep icon-only presentation for the few near-universal glyphs.
- **Research:** Supported
- **Exceptions:** Universal icon-only controls inside a component (a close X, a three-dot overflow, a search magnifier, compact per-row commands) may stay icon-only, provided they keep an accessible name and a tooltip on pointer devices.
- **How to apply:** In the toolbar and button components, make a text label the default and icon-only an explicit, rarer variant that cannot be used without an accessible name. If a toolbar collapses labels on narrow screens, keep the main action's text, move other actions into an overflow menu where they appear with text, and keep accessible names on whatever stays icon-only.
- **How to check:** Every icon-only control has an accessible name (inspect the accessibility tree). The main action shows visible text at every breakpoint. Navigation items show text labels.

<a id="act-09"></a>

### ACT-09 · The card or row opens the record; keep per-row buttons light

- **Rule:** When a card or list row has one obvious action (open it), make the whole card or row the target instead of adding a per-item button. Keep any remaining per-row actions few, light and visibly secondary (a quiet pill with icon and label, never a solid primary button), and fold the rest into an overflow menu. Never reveal row actions only on hover.
- **Research:** Partial
- **Exceptions:** Lists whose rows have no record to open (pickers, lists of toggles). Data grids where a single click selects or edits a cell; there, give an explicit open affordance as well. A commerce card may keep a quick add-to-cart button when it is always visible, not hover-only.
- **How to apply:** Build the card and row components so the whole surface is one real link or button (for example a stretched link from the title), with secondary actions as separate focusable controls layered above it rather than nested inside it. If desktop tables open records by double-click because a single click selects, also provide a visible open action and support Enter. Put the overflow menu in the shared component so screens do not invent their own.
- **How to check:** Tap anywhere on a card: it opens. Tab through a list: each row's open target and its secondary actions are reachable and announced. No row action appears only on hover. No solid primary button repeats on every row.

<a id="act-10"></a>

### ACT-10 · The primary is the common, low-effort path

- **Rule:** Give the filled primary to the lowest-effort path that most users need (one-tap sign-in, guest checkout, the usual next step), and present the alternatives in a lighter outlined or text style - unless that path is destructive (ACT-04) or the choice belongs to the user (ACT-15).
- **Research:** Partial
- **Exceptions:** A destructive path never takes the primary, even when it is common. A choice the user owns is not steered by weight.
- **How to apply:** Decide which of two forward actions is primary from task frequency or analytics, and revisit the decision when usage changes. When a screen offers two forward actions (approve versus approve-and-print, buy now versus add to cart), fill the common one and keep the other a clearly labelled secondary.
- **How to check:** For every screen with two forward actions, ask which one most users take; it should be the filled one. Judgement, not checkable in code.

<a id="act-11"></a>

### ACT-11 · Few visible actions, each offered once

- **Rule:** Show only the most important actions in one place and move the rest behind a More or overflow menu, without hiding the frequent ones. Do not offer the same action twice in the same scope: no stack of identical call-to-action buttons down a page, and no floating button that duplicates a control already on the screen.
- **Research:** Partial
- **Exceptions:** The same action may appear in a row's menu and in the detail screen that row opens, since those are different scopes. A floating action button that replaces a desktop action column on small screens is a swap, not a duplicate. On a long scrolling page, a sticky action (ACT-13) is a better answer than repeating the button in every section.
- **How to apply:** Rank each screen's actions by frequency, keep the top few visible with labels, and put the rest in a shared overflow component that lists them with text. On mobile, choose one placement per action (toolbar, floating button or menu) for each breakpoint.
- **How to check:** Look for any action reachable twice from the same screen state (the same label in a toolbar and a floating button, repeated identical calls to action). The number of visible actions per region is judgement.

<a id="act-12"></a>

### ACT-12 · Labels never truncate; pairs wrap, stack and match heights

- **Rule:** Never cut an action label with an ellipsis. When labels can grow (translation, user-entered text, large-text settings), let buttons wrap or stack full width instead of sitting in fixed half-width slots; keep two buttons in one row only when both labels are short and fixed (OK, Yes, No, Close). When one button in a pair grows taller, grow its neighbour to the same height.
- **Research:** Supported
- **Exceptions:** Short, fixed answers (OK, Yes, No, Close) may stay side by side.
- **How to apply:** Allow label wrapping in the button component; some component libraries set no-wrap plus an ellipsis on button text by default, so override that once in the theme rather than per screen. In the footer and dialog components, let the group wrap or stack below a width threshold and stretch siblings to equal height. Never give a labelled button a fixed width or height. Pseudo-localize strings (30-50% longer) during development and test the longest real locale.
- **How to check:** Switch to the longest locale, zoom text to 200% and narrow the viewport to 320px: no button label shows an ellipsis or is clipped, and paired buttons share one height. In styles, look for an ellipsis, no-wrap or a fixed width on buttons and their containers.

<a id="act-13"></a>

### ACT-13 · Keep the commit action in reach

- **Rule:** On a long screen, pin the main action in view (a sticky footer or bottom bar) so it never scrolls away, with the committed total beside it (TOT-04). Keep a persistent bar to one filled primary plus neutral secondaries. On a phone screen with one main task, the primary can span the width at the bottom; on desktop, keep buttons sized to their text at the end of the bar.
- **Research:** Partial
- **Exceptions:** A short screen whose action is always visible needs no sticky bar.
- **How to apply:** Put the pinned footer in the shared page, form or wizard layout (the footer outside the scrolling area, or a sticky element plus matching scroll padding), not in individual screens. Make sure it never covers the focused field, including when the on-screen keyboard is open on mobile.
- **How to check:** Scroll a long form halfway: the commit action and its total are visible. Tab to a field near the bottom: it is not hidden behind the bar.

<a id="act-14"></a>

### ACT-14 · The committed amount at the commit action - see TOT-04

- See TOT-04 (show the count and total beside the commit action); the sources disagree on whether the amount also belongs inside the button label, and no source settles it.

<a id="act-15"></a>

### ACT-15 · A choice the user owns gets two real, same-size buttons

- **Rule:** When both outcomes of a choice are legitimate for the user (keep shopping or check out, keep or cancel a membership, print now or later, save and close or save and add another), give both outcomes real buttons of the same size, placed together. Their styles may be identical or a filled and outlined pair, but never a big button beside a tiny link.
- **Research:** Partial
- **Exceptions:** Not for destructive or irreversible confirmations (ACT-04), and not where one path is clearly the recommended next step (ACT-01).
- **How to apply:** Give the dialog and sheet components a parity layout (two equal-width buttons, optionally both outlined) that takes outcome labels (ACT-07). Review consent, cancellation, upsell and post-add screens against it; these are also the screens regulators look at.
- **How to check:** On consent, cancellation and post-add screens, both options are buttons of equal size and comparable contrast, side by side or stacked together.

<a id="act-16"></a>

### ACT-16 · Every clickable thing is a real control with visible feedback

- **Rule:** Build every action from a real interactive element (a button or a link) and give it visible hover, pressed and focus states, so the user sees the press register at once. The source states this for primary buttons; extending it to every action is the drafter's inference.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Define hover, pressed, focus-visible and disabled styles for every button variant and emphasis level in the design system, and never remove the focus indicator globally without a replacement. Interactive parts of shared components (step headers, cards, chips, overlays) are buttons or links with keyboard handling, not elements with a click handler.
- **How to check:** Tab through the screen: every action shows a visible focus indicator and activates with Enter or Space. Press and hold each button variant: a pressed state appears. In markup, no click handler sits on a div or span that performs an action.

<a id="act-17"></a>

### ACT-17 · Put an action beside the value or state it changes

- **Rule:** Place the action that changes a value or status directly beside it, on the same line where possible (*Auto-refill is off · Turn on*), keeping the value as plain text and only the short action word clickable. When a screen states a gap (an amount still missing, the distance to a free-shipping threshold), put the action that closes it right there, sized to the gap.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Use a text-style button with a visible affordance (colour plus underline or an icon), not bold text alone, since the source's bold link lacked one. Give repeated short actions an accessible name that includes the field (*Change delivery address*). A close-the-gap action computes the exact gap rather than suggesting an arbitrary item or amount.
- **How to check:** Every changeable status or value has its action adjacent to it, and repeated short action words have unique accessible names. Mostly judgement.

<a id="act-18"></a>

### ACT-18 · Name where a step's forward button leads

- **Rule:** In a multi-step flow, label a step's forward button with its destination (*Continue to payment*), or show the next step's name beside it, rather than a bare Next.
- **Research:** Supported
- **Exceptions:** The last step's button is the commit and is named for its outcome (ACT-07).
- **How to apply:** Have the stepper component build the label from the next step's title through a translatable string with a placeholder (*Continue to {step}*), never by concatenating fragments, because word order differs between languages, including RTL ones.
- **How to check:** Each non-final step's forward button names the next step, and the string uses a placeholder in every locale.

<a id="act-19"></a>

### ACT-19 · Executing versus navigating items - see NAV-12 and SAF-04

- See NAV-12 (a drill-in arrow only on items that open a screen, none on items that run an action) and SAF-04 (the destructive item last and set apart, with a distinct icon and not colour alone).

