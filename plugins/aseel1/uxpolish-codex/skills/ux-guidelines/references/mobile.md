# Mobile, touch & resilience

Part of the ux-guidelines skill · rule prefix `MOB` · each rule's Research line says how well published research backs it.

This chapter covers how screens hold up on phones and tablets, with large text and with long translations: how big a tap target is, where frequent actions sit, which part of a row may be cut, which containers must grow with their content, and which keypad an input brings up. Placement is described by start and end edges so it mirrors in right-to-left layouts, and most fixes here belong in shared components (buttons, list rows and cards, toolbars, inputs) rather than on single screens.

## Rules

<a id="mob-01"></a>

### MOB-01 · The amount stays whole; the name takes the ellipsis

- **Rule:** NUM-01 owns the rule: never cut an amount; the label beside it gives way. This entry adds the narrow-screen recipe for a label-plus-amount row. Exactly one side may shrink, and it is the name; the amount keeps its full width on one line. If even the full amount does not fit at the narrowest width, move it to its own line rather than cut or shrink it.
- **Research:** Partial
- **Exceptions:** Approximate counts may be abbreviated instead (NUM-12). Never money.
- **How to apply:** Build it once in the shared list-row and card components: the amount slot neither shrinks nor wraps, and the name slot may shrink (in a flex layout it needs a zero minimum width) and ends in an ellipsis, with the full name reachable by opening the record or through a tooltip. Render the amount as the single string the formatter returns; wrapping it in `<bdi>` is allowed, forcing it left-to-right is not (NUM-08, WRD-10). In native lists use the platform's equivalent of shrink priority (for example content-compression resistance on iOS, or constraints and weights on Android).
- **How to check:** In code, the amount element in a row carries no ellipsis or truncation and cannot shrink, while its name sibling can. In the running UI at 320-360 px, with the longest realistic name and the largest realistic amount, every amount is whole.

<a id="mob-02"></a>

### MOB-02 · Touch targets of 44 px, made with padding rather than bigger icons

- **Rule:** In touch layouts, give every tappable element (icon buttons, a card's overflow menu, chip remove buttons, a close X, carets, checkboxes, chips) a hit area of 44 × 44 px (44 pt on iOS, 48 dp in Material), however small the visible glyph. Reach that size with padding or an invisible hit box, not by enlarging the icon. Give targets in corners and destructive actions the full size or more. For WCAG 2.2 AA use the 24 × 24 CSS px criterion across pointer types with its exceptions. Treat 44 × 44 CSS px as an enhanced design target.
- **Research:** Supported
- **Exceptions:** No source addresses desktop. With a mouse, a smaller visual is acceptable if the padding stays generous (the guide's suggestion); per the research, 24 px is the floor for every pointer and 44 px the touch target.
- **How to apply:** Put hit-area sizing in the design system: one shared icon-button component with a minimum target and the glyph centred, and chips, close buttons and carets built on it. Build anything tappable as a real button or link so it inherits that sizing (ACT-16).
- **How to check:** In code, tappable elements are buttons or links, not plain containers with click handlers, and icon buttons have a minimum target of 44 px in touch layouts (24 px for pointer-only ones). In the running UI on a phone, measure targets in the inspector and tap each corner control and each icon beside another one.

<a id="mob-03"></a>

### MOB-03 · Let buttons and text containers grow with their text

- **Rule:** Size buttons, list rows, cards and other text containers from a minimum height plus padding, never from a fixed height that clips. When a line grows (a larger text setting, browser zoom, a longer translation), the container gets taller. A button label wraps to a second line rather than being clipped, especially when it carries critical content such as an amount, and the button beside it in the same row stretches to the same height.
- **Research:** Supported
- **Exceptions:** None stated. Fixed sizes stay fine for elements that hold no text (icons, avatars, thumbnails).
- **How to apply:** In the design system, buttons use a minimum height and vertical padding and allow their label to wrap; button rows stretch their items to a common height; list rows and cards use a minimum height. On native platforms, support the OS text size with self-sizing cells. Pair a fixed height with hidden overflow only on elements that contain no text.
- **How to check:** In code, no element that contains text combines a fixed height with hidden overflow, and no button label or amount carries an ellipsis. In the running UI at 200% text (the OS setting on native; browser zoom and a larger default font size on the web), every label, subtitle and amount is still visible.

<a id="mob-04"></a>

### MOB-04 · Keep adjacent icon actions apart

- **Rule:** Space adjacent icon actions so that their touch areas do not overlap; one tap should be able to hit only one target. Keep a destructive action away from a harmless one, or move it into a menu where it is confirmed or can be undone.
- **Research:** Supported
- **Exceptions:** None stated.
- **How to apply:** Use one gap token between icon buttons in the shared toolbar, row-action and chip components. Keep only the frequent row actions visible and put the rest, including delete, in an overflow menu (ACT-11), unless delete is the row's main action.
- **How to check:** In code, adjacent icon buttons have a gap and their padding or hit boxes do not overlap. On a phone, a tap at the edge of each icon never triggers its neighbour.

<a id="mob-05"></a>

### MOB-05 · On a phone, keep frequent actions out of small top-corner targets

- **Rule:** On a phone, do not put the screen's most frequently tapped action in a small top-corner target. The bottom edge is a good home for frequent and commit actions (add, send, pay); rarely used actions (settings, export) can stay at the top or in a menu. Do not move everything down. A floating action placed in a corner gets a larger target and sits at the inline-end corner; a bottom-centre placement works for either hand and does not change with reading direction.
- **Research:** Contested
- **Exceptions:** Desktop is not a reach problem. Platform navigation conventions (a top back button, a bottom tab bar) follow the platform. One commenter disputed that people always use their thumb.
- **How to apply:** Decide placement in the shared mobile layout (a bottom action bar or one floating-action component), not screen by screen. Keep commit actions in a bottom bar on phones. Keep a floating button from covering the last list item's controls or a totals footer (pad the end of the list).
- **How to check:** On a phone, the most frequent action on each main screen is not a small top-corner icon, and any floating button leaves the last row's controls tappable.

<a id="mob-06"></a>

### MOB-06 · Two lines for a name only when nothing else identifies the row

- **Rule:** NUM-01 owns the rule: a label truncates when something else identifies the row, and wraps to at most two lines when it is the only identifier. On phone cards, make sure something else identifies the row (a logo, a code, an order number, a secondary line), so the name can stay on one line. At large text sizes prefer wrapping to cutting a name down to a few characters.
- **Research:** Partial
- **Exceptions:** Keep visible the part of a name that tells sibling rows apart (live, acoustic and remix versions of one song); see NUM-06 and NUM-10. Where names share a long common prefix, a second line or the code beside the name is the fix.
- **How to apply:** In the shared card component, declare which field identifies the row and render it on every card. Let the title wrap to two lines automatically when no identifier is configured, or when the text size is large.
- **How to check:** On a 360 px phone, every card shows an identifier besides a possibly truncated name, and opening the card reveals the full name.

<a id="mob-07"></a>

### MOB-07 · The right keypad for numbers, amounts and dates

- **Rule:** On touch devices, typed numeric fields bring up a digit keypad instead of the full keyboard: `inputmode="decimal"` for money and other values with decimals, `inputmode="numeric"` for ids, codes, card numbers and typed date parts. Keep `type="text"` with an input mode rather than `type="number"`. Where negative values are allowed, give a way to enter the minus sign, because numeric keypads may lack one.
- **Research:** Supported
- **Exceptions:** Desktop users type on a physical keyboard and are unaffected. Values that can contain letters (some postcodes, alphanumeric codes) keep the text keyboard.
- **How to apply:** Set the input mode in the shared number, amount, code and date input components, so each kind of field gets it without work on each screen. On native platforms use the matching keyboard type (for example a decimal pad on iOS, or a decimal number input type on Android). Whether dates are typed or picked is FRM-08's decision; this rule covers the typed case.
- **How to check:** In code, numeric inputs carry an input mode (decimal for money, numeric for codes and date parts) and none uses `type="number"`. On an iOS and an Android device, each field opens the expected keypad, and negatives can be entered where they are allowed.

<a id="mob-08"></a>

### MOB-08 · Test with the worst case: narrowest width, high zoom, longest text

- **Rule:** Before calling a list, card, footer or dialog done, check it at the narrowest supported width (320 CSS px on the web, the same as a 1280 px window at 400% zoom), with the longest realistic name, the largest realistic amount and the longest supported language. Check it also at 200% text and beyond, since some platforms allow more. The general habit of testing with worst-case content is PRC-05; this rule sets the mobile thresholds.
- **Research:** Supported
- **Exceptions:** None stated.
- **How to apply:** Put a test matrix in the definition of done: 320 and 360 px, each band where the layout switches (for example where a table becomes cards or a side panel becomes a bottom sheet), 200% and the platform's largest text size, the longest language, and right-to-left if supported. Keep worst-case fixtures (longest names, largest amounts, empty optional fields) for screenshots and visual tests.
- **How to check:** Judgement in the running UI: screenshots at each point of the matrix show no clipped text, no page-level sideways scrolling and no cut amount.

<a id="mob-09"></a>

### MOB-09 · Never lock text size or zoom to protect a layout

- **Rule:** Do not block, cap or ignore the user's text-size or zoom preference to keep a layout tidy. Fix the layout instead.
- **Research:** Supported
- **Exceptions:** None stated.
- **How to apply:** On the web: a viewport meta without `user-scalable=no` and without a `maximum-scale` below 2, no handlers that cancel pinch or Ctrl+wheel zoom, and type sizes in rem so the browser's default size applies. On native platforms: support the OS text size (Dynamic Type on iOS, scalable sp units on Android) and do not cap it to save a layout.
- **How to check:** The viewport meta has no `user-scalable=no` and no `maximum-scale` below 2; no code cancels Ctrl+wheel or pinch gestures; on native, text responds to the OS text-size setting. A root font size fixed in pixels is a preference to raise, not a failure.

<a id="mob-10"></a>

### MOB-10 · A sideways-scrolling strip shows a cut item at its end edge

- **Rule:** When a row of chips, tiles, cards or tabs scrolls horizontally, let it run past the end margin so that the last visible item is partly cut off. The cut sits at the inline-end edge, which is the left in right-to-left layouts. On desktop, add an always-visible control (arrows or a scrollbar) as well.
- **Research:** Supported
- **Exceptions:** A row that does not scroll keeps its symmetric padding. When the items are few and space allows, wrapping is simpler than scrolling.
- **How to apply:** Build it into the shared strip component: size items so that part of one falls at the edge at common widths, rather than fitting an exact count; start the strip at the inline-start edge so it mirrors in right-to-left layouts; keep keyboard focus able to scroll items into view.
- **How to check:** At 360 px, at about 390 px and at tablet width, a scrolling strip shows a partly cut item at its end edge; on desktop a scroll control is visible.

<a id="mob-11"></a>

### MOB-11 · No stray colour band above the header

- **Rule:** A coloured header reaches the top edge of the screen, behind the status bar or safe area, with no band of a different colour above it. On the web, set the browser's theme colour to the header colour for each theme and for light and dark mode.
- **Research:** Partial
- **Exceptions:** The source shows a native phone screen; a web page has no status bar of its own, so on the web the transfer is low (the guide's rating).
- **How to apply:** Native: draw the header background edge to edge, under the status bar and into the safe area, keep the content inside the safe area, and set the status-bar text style to contrast with the header. Web: make the header the first thing at the top of the page, and have the theme switcher set `theme-color` (with light and dark `media` variants) from the active theme's header colour token rather than a hard-coded value.
- **How to check:** On a phone, no band of a different colour sits above the header in any theme or mode; on the web, `theme-color` equals the active theme's header colour.

