# Surfaces, depth, radius & motion

Part of the ux-guidelines skill · rule prefix `SRF` · each rule's Research line says how well published research backs it.

This chapter covers how layers are told apart (shadow, surface lightness, dimming), how corners nest, how things move, and what must never change on a timer. Most of these decisions belong in the design tokens and shared components (elevation, radius and motion scales), so a screen inherits them instead of choosing its own.

## Rules

<a id="srf-01"></a>

### SRF-01 · Nothing that must be read runs on a timer

- **Rule:** Never auto-advance or rotate content the user is expected to read or act on, and never auto-dismiss an error, a warning or a result that needs action. Whatever changes on its own waits for the user to dismiss it or drive it. A plain success confirmation may time out, provided the information is not lost (inference). On a landing page, prefer one still hero with one message to a rotating carousel.
- **Research:** Supported
- **Exceptions:** Movement the user starts (a swipe, a step they open), the source's own exception. A countdown that is itself the message and offers both choices, such as an idle-logout warning with stay-signed-in and sign-out buttons (inference; WCAG 2.2.1's warn-and-extend mechanism asks for at least 20 seconds and a single action to extend). An undo offer may expire only as SAF-10 allows: it shows its remaining time, meets WCAG 2.2.1, and the change can still be reversed another way; it never carries an error, a result or a warning.
- **How to apply:** Route errors, warnings and results that need action through a persistent channel (a dialog that waits for dismissal, or an inline message that stays until resolved), and show a failed request once, from one place. If the product has a toast or snackbar, limit it to confirmations whose content is also visible elsewhere, announce it, and let users pause or dismiss it. Do not add rotating tips, news or banners to a dashboard or working screen; on marketing pages, use one still hero, or a carousel only the user moves, with a visible position.
- **How to check:** Search the code for timed notifications (toast and snackbar calls, `timer` or `duration` options on dialogs) and intervals that change visible content; each needs a reason, and none may carry an error or a result. In the running UI, trigger a failure and wait: the message stays.

<a id="srf-02"></a>

### SRF-02 · Honour reduced motion; motion never blocks the user

- **Rule:** Give every animation that moves a panel, sheet, form, list or page a reduced-motion variant (under `prefers-reduced-motion: reduce`: no movement, at most a short opacity fade), and never let an animation delay the moment the user can read or act on the content. Content that moves, pulses or blinks endlessly next to other content needs a way to pause, stop or hide it unless it is essential.
- **Research:** Supported
- **Exceptions:** A loading spinner is not decoration; under reduced motion it may keep spinning (inference). Small hover and press feedback (a slight scale or lift) is not covered.
- **How to apply:** Put the reduced-motion variant in the same stylesheet or component as the animation. Animations configured in script (a component library's animation options, a JS animation call) cannot be reached by a CSS media query: read `matchMedia('(prefers-reduced-motion: reduce)')` once in a shared helper and pass the result to them. Make panels and sheets interactive as soon as they open, not when the animation ends. Do not add endless decorative animation; if a pulse is needed, stop it after a few cycles.
- **How to check:** Turn on the OS reduce-motion setting: panels, sheets and lists appear without sliding (a fade at most). In code, every keyframe animation or transform / height / position transition that moves a layer has a reduced-motion block or helper check; no decorative `animation: ... infinite` exists; spinners and hover feedback are exempt.

<a id="srf-03"></a>

### SRF-03 · Dark themes show depth with lighter surfaces

- **Rule:** In a dark theme, show elevation with surface lightness on a fixed ladder: page background darkest, then cards, then elements on a card, then overlays (side panels, sheets, dialogs, menus) lightest. The source's example values are a starting point: cards #161618 and a sheet #232326 on a near-black page. Shadows may stay as a secondary cue but should not be the only thing separating two layers, and the levels should be named tokens rather than greys picked per component.
- **Research:** Supported
- **Exceptions:** Light themes are unaffected; shadows keep doing the separating there.
- **How to apply:** Define named surface tokens per elevation level (for example page, card, raised, overlay) with a distinct dark value for each, and use each token only for its stated role so a palette change reaches every screen. A common failure is a dark palette where the panel body, its section cards, popups and dialogs all share one value, with stronger shadow opacity standing in for depth. Components never invent a lighter grey to fake a level. After changing the ladder, recheck text contrast on each step.
- **How to check:** In dark mode, a card, a menu over a card, and a dialog over the page are each visibly lighter than what lies beneath. In code, surfaces read only from role tokens; no hex or `rgba()` surface colours sit in component styles (check multi-part values such as gradients and borders too).

<a id="srf-04"></a>

### SRF-04 · One shadow per elevation level, grown by offset and blur

- **Rule:** Give each elevation level its own shadow, and do not reuse the card shadow for a menu, popover, panel or dialog that floats above cards. Make a higher layer's shadow fall further and blur wider; lift a layer by offset and blur, not by a darker halo. The source's demonstration is a starting point: cards at Y 3 / blur 8 / 8%, a menu at Y 12 / blur 32 / 8%. A modest opacity step at the highest levels is accepted practice (Fluent 2); raising opacity in place of offset and blur is not.
- **Research:** Partial
- **Exceptions:** In dark themes shadows cannot carry the separation (see SRF-03).
- **How to apply:** Define a named elevation scale in the tokens (card, popover or menu, panel or sheet, dialog), each with its own offset and blur; Fluent's role-to-level mapping is a usable template. Point every floating component, including the component library's own overlays, at the matching level, and do not let screens set shadows on shared components. A hover lift on a clickable card can step up one level using the same colour token.
- **How to check:** Open a menu over a list of cards: the menu's shadow is visibly longer and softer than the cards'. In code, floating layers use the elevation tokens; no change raises a shadow's opacity to gain contrast; screens set no shadow on shared components or overlays.

<a id="srf-05"></a>

### SRF-05 · Floating layers: tight plus soft shadow; a border is optional

- **Rule:** Build a floating menu's shadow from two layers: a tight one (about Y 2 / blur 4 / 10%) for the edge and a soft one (about Y 12 / blur 32 / 8%) for height. Using the same recipe on panels and dialogs is an inference (one commenter reports doing it on modals). Optionally, where faint shadows can wash out, add a 1px border in a theme colour (a commenter's suggestion, not the author's).
- **Research:** Supported
- **Exceptions:** Resting cards do not need the border; a card can rely on a shadow or whitespace alone.
- **How to apply:** Encode the two-layer shadow in the popover, panel and dialog levels of the elevation scale (SRF-04), with the border as an optional token for floating layers that sit over same-coloured surfaces. Apply it to every overlay type, including the component library's context menus and pickers, so they do not keep mismatched default shadows.
- **How to check:** Judgement: menus and dialogs over white content have a crisp edge and a clear lift; in code, overlay shadows and borders come from the shared tokens, not from screen styles.

<a id="srf-06"></a>

### SRF-06 · Ease out on entry, about 200-300 ms; exits shorter

- **Rule:** Elements entering the screen use a decelerating (ease-out) curve, not linear, and UI transitions last about 200-300 ms rather than 500-600 ms. From research, not the source: exits accelerate away (ease-in) and run a little shorter than entrances, for example 300 ms in and 200-250 ms out. Set durations and curves once as motion tokens in the shared components, never per screen (inference, not in the source).
- **Research:** Partial
- **Exceptions:** Spinners and other continuous indicators are linear by nature (inference). Hover, focus and colour feedback runs shorter, about 100-180 ms. Larger movements (a tall form expanding) may take up to about 400 ms.
- **How to apply:** Define motion tokens (for example a short duration for feedback, a medium one for entrances, a shorter one for exits, an ease-out curve for entering and an ease-in curve for leaving) and use them in every shared panel, sheet, menu and dialog, including animation options set in script. Check that the close animation is not simply the open animation reversed at the same length.
- **How to check:** In shared styles and animation configs, a transition that moves a layer lasts 200-300 ms (up to about 400 ms for large moves), uses an ease-out or decelerating curve on entry and an ease-in on exit, and is not linear; screens add no transitions to shared components. Hover feedback and spinners are exempt.

<a id="srf-07"></a>

### SRF-07 · Dim what is behind a modal layer

- **Rule:** Dim the content behind a modal panel, sheet or dialog with a scrim. Skip the dimming only when the background must stay readable (the source's example: a map), and even then, in a dark theme, keep the layer's surface lighter than the page (SRF-03). Use the same scrim token for every kind of modal layer.
- **Research:** Supported
- **Exceptions:** Non-modal floating layers (context menus, picker popups, toolbar dropdowns) are not dimmed (inference: they close on an outside click and the page stays the subject).
- **How to apply:** Define a scrim token per theme and mode and point every modal surface at it: side panels, bottom sheets, dialogs, and the component library's popups and alert dialogs, which often ship their own default shading. Pair the scrim with real modality: focus moves into the layer, stays there, and the page behind is inert.
- **How to check:** Open each kind of modal layer: the background dims by the same amount, and Tab cannot reach the page behind. In code, no screen clears or recolours a modal backdrop.

<a id="srf-08"></a>

### SRF-08 · One radius family per component

- **Rule:** Inside one component, use one radius family: one larger radius for the outer container and one smaller radius for what is nested in it, defined once in the theme instead of chosen by each element. The source's example: a 16 outer radius with 8 for everything inside. Treat the pair as the token default; where an element sits close to its container's corner, SRF-09's geometry decides the inner value.
- **Research:** Partial
- **Exceptions:** Circles and capsules (avatars, badges, round icon buttons) are a shape, not a radius step (inference, matching Apple's separate shapes).
- **How to apply:** Define a small named radius scale in the tokens (for example control, card, dialog or document, and full for circles and capsules) and make the component library's buttons, inputs, popups and cards agree with it. Screens take radii from the components they use; where a screen-owned element needs a corner, it uses a scale value, never a new one.
- **How to check:** Every `border-radius` in the code is a scale token or a circle / capsule value; no nested element has a larger radius than its container.

<a id="srf-09"></a>

### SRF-09 · Nested corners: outer radius minus padding

- **Rule:** When a rounded element sits close inside a rounded container, with padding smaller than the container's radius, give it the container's radius minus that padding, and never a larger radius than the container. When the padding is at least the outer radius, use the component's inner radius from SRF-08. An element flush with its container (no padding) takes radius 0 at that edge (inference). The rule applies at each nesting level (inference; the source shows one level).
- **Research:** Supported
- **Exceptions:** Where the padding is at least the outer radius, follow the component's inner radius from SRF-08 rather than forcing square corners.
- **How to apply:** In shared components, derive the inner radius from the outer radius and padding (a calculated value or token pair) wherever an image, table or inner block sits near a rounded container's corner. Watch responsive breakpoints: padding often shrinks on small screens while radii stay, which turns a correct nesting into equal radii with too little padding. A table or image flush inside a rounded card gets radius 0 on its flush edges (or the card clips it).
- **How to check:** At every breakpoint, no nested radius is larger than its container's, and where padding is smaller than the outer radius the inner radius equals outer minus padding; per-corner radii use logical properties.

<a id="srf-10"></a>

### SRF-10 · No entrance choreography in working lists

- **Rule:** Do not animate table or list rows on load, on reload or after a search. If a card list or tile page gets an entrance at all (say, a consumer app's first render), stagger only the first screenful by a few tens of milliseconds (the source uses about 45 ms per item), play it once, and never replay it on a data refresh.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Keep working lists, tables and search results static. Put any one-time entrance in the shared list or tile component, capped to the first screenful, with a reduced-motion variant (SRF-02), so screens cannot add their own.
- **How to check:** Run a search twice and reload a list: rows appear without animation. In code, no staggered `animation-delay` or row entrance animation sits on tables, list items or tiles at screen level.

<a id="srf-11"></a>

### SRF-11 · Shadow colour comes from the theme

- **Rule:** Take a shadow's colour from a theme token, never a literal, and keep shadows dark in every theme. Whether that token is neutral black or a tinted dark neutral is a theme decision; the source's advice to tint light-mode shadows navy has no support and is not part of the rule. Never derive a shadow colour from a text-colour token, whose value flips to light in dark mode.
- **Research:** No source
- **Exceptions:** Dark themes, where shadows barely show and separation comes from surfaces (SRF-03).
- **How to apply:** Define a shadow-colour token per theme and mode and build every shadow from it (directly, or by mixing it to the needed opacity). Lint rules that catch a colour literal only at the start of a value miss literals inside `box-shadow`, `border` and gradient values; check those by hand or extend the rule.
- **How to check:** Every `box-shadow` reads its colour from a shadow token, with no hex or `rgb(a)()` anywhere in the value and no text-colour token; in dark mode no shadow renders as a light glow.

<a id="srf-12"></a>

### SRF-12 · Optical centring of asymmetric glyphs

- **Rule:** Centre an asymmetric glyph (a play triangle, an arrow, a chevron) inside a round or square button by its visual weight, not its bounding box: start from the geometric centre, nudge toward the pointed or light side until it looks balanced, and confirm by eye. Where possible build the nudge into the asset's own padding (its SVG `viewBox`), so a mirrored asset carries it along. In right-to-left locales, any CSS nudge must flip whenever the glyph is mirrored.
- **Research:** Supported
- **Exceptions:** Icons from established icon fonts and sets are usually balanced in their own box already.
- **How to apply:** Prefer an icon from the product's icon set. When a custom SVG goes into a round button, check it by eye and put any nudge into the SVG's padding; failing that, use a logical offset (`margin-inline-start`) or a direction-aware transform in the shared component, never a fixed left or right margin.
- **How to check:** Judgement for the visual balance; in code, no physical `margin-left` / `margin-right` nudges an icon, and a mirrored icon's nudge flips with it in an RTL locale.

