# Navigation, structure & search entry

Part of the ux-guidelines skill · rule prefix `NAV` · each rule's Research line says how well published research backs it.

This chapter covers how people find their way to a screen, a record or an action: what stays visible and what goes into an overflow menu, how many choices are shown at once, one entry point per job, where search and filters live, how long lists are grouped, and how users get back to where they were.

## Rules

<a id="nav-01"></a>

### NAV-01 · One entry point per job

- **Rule:** When two or more controls on one screen produce the same result (a search button, a search field, a filter button and a floating search pill that all lead to the same results; a refresh button next to a list that already reloads itself), keep one. Put the submit action inside or directly beside the field it submits. Do not give two different functions the same icon.
- **Research:** Supported
- **Exceptions:** Duplicates are justified when there is strong evidence that different user groups look in different places (NN/g). Distinct power features used by experts are not duplicates; the rule targets controls that do exactly the same thing. A multi-field filter form keeps its own run button. A handler that reloads a list after its own action (a status toggle, say) is not a second trigger.
- **How to apply:** List every control on the screen and what it produces; where two produce the same result, keep the one in the most expected place. When a product has both a server-side filter and an in-page quick search, they do different jobs: give them distinct names and distinct icons, and add no third way to reach either. Put this in the shared list toolbar or page header so every screen inherits one entry, rather than deciding it screen by screen.
- **How to check:** In the running UI, no two controls lead to the same result, and no two different functions share an icon. In code, no extra refresh or show-all control sits beside a list that reloads itself after changes, and no second search box sits above a list that already has one.

<a id="nav-02"></a>

### NAV-02 · Applied filters stay visible, with their values

- **Rule:** Show each applied filter as a chip that carries the chosen value (not just the filter's name) and can be removed on its own. Keep the chips visible whenever the filter form is closed, including above a zero-results state.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Format chips as `label: value`, where the value is the human-readable text (a description, never a raw code or id), so lookup values must be resolved before display. Show a date range as a formatted range, optionally with its length in days or nights. Make the remove control a real button, reachable by keyboard, at least 24x24 px, with an accessible name that names the filter. In right-to-left locales, isolate a value that mixes scripts with numbers, dates or Latin codes (`<bdi>` or `dir="auto"`) so a range or code does not reorder. Build the chips once in the shared filter or list component; screens should never hand-roll or hide them. An empty result should also name the filters that caused it (see STA-02).
- **How to check:** Apply several filters and close the form: each appears as a chip with a readable value; one can be removed by keyboard; a screen reader announces its name; at zero results the chips are still in view; no chip shows a raw id.

<a id="nav-03"></a>

### NAV-03 · The search entry stays visible, named and prominent

- **Rule:** Keep the search or filter entry visible, recognisable and the clearest entry point on a screen where finding things is the main job, including when toolbars collapse for small screens or navigation is reorganised. On desktop and tablet, show a search field or a labelled button rather than a bare magnifier icon.
- **Research:** Supported
- **Exceptions:** A screen with no meaningful search criteria may omit search (say why in the design notes). On phones the field may collapse behind an icon, accepting the cost.
- **How to apply:** When defining responsive breakpoints, write down what each control becomes; search stays a field or a labelled button and is never moved into an overflow menu, a hamburger or a dropdown. If button text has to go at the narrowest width, keep an accessible name and a tooltip, and prefer a short visible label wherever the longest supported locale fits. Decide this once in the shared toolbar or app header, not per screen.
- **How to check:** Resize through every breakpoint: the search entry stays visible; every icon-only button has an accessible name; a navigation redesign diff does not drop the search entry.

<a id="nav-04"></a>

### NAV-04 · What matters goes first, and open

- **Rule:** In a rotating, paged or collapsed set, later positions get far less attention than the first. Put the screen's main job and any required input in the first, open position, or make everything visible at once; never leave something the user must fill in to finish inside a section that starts collapsed.
- **Research:** Partial
- **Exceptions:** A user-driven set with a visible position indicator lessens the effect (see NAV-15). Clearly labelled tabs follow frequency order; later tabs are not invisible. Reordering an established screen has a relearning cost for trained users (NAV-10).
- **How to apply:** Put the most-used tab first and open. On a detail page, put the task block before reference blocks. A form whose header or options can collapse opens them when a required value has no default (see VAL-05). Do not put important content in later carousel slides; on a landing page, one still hero beats a rotation (see SRF-01).
- **How to check:** Open the screen cold: the first visible, open position holds the main task; no required field starts collapsed; no critical message sits in a later slide or tab.

<a id="nav-05"></a>

### NAV-05 · Daily destinations stay visible

- **Rule:** Keep the destinations people use every day permanently visible: in a mobile app a bottom tab bar, on desktop a persistent sidebar or top navigation. Keep hidden menus (hamburger, drawer, overflow) for rarely needed items such as settings, help and legal. By extension, row actions used on most rows stay visible at rest rather than appearing only on hover.
- **Research:** Supported
- **Exceptions:** Settings, help and legal items can stay hidden. Do not overcorrect by cramming everything into view (NAV-06, ACT-11).
- **How to apply:** On mobile, give the 3-5 top destinations a labelled tab bar and put the long tail in a drawer or "More" tab. On desktop, keep the main navigation persistent; where it collapses to a drawer below a breakpoint, consider a persistent bar or a favourites shortcut for daily destinations. Show row actions at rest (muted is fine if they reach 3:1) and reveal any hidden ones on keyboard focus. These are app-shell and shared list-style decisions, not per-screen ones.
- **How to check:** At each breakpoint, each daily destination is one tap away. With touch emulation and with keyboard only, every row action can be found. A resting row-action icon measures at least 3:1 against its row.

<a id="nav-06"></a>

### NAV-06 · Keep the visible set small - see ACT-11

- **Rule:** The general rule for actions is ACT-11 (few visible actions, the rest in overflow, each offered once). For navigation: keep about five always-visible destinations, with text labels, and put rare items in an overflow menu instead of squeezing them into the visible bar.
- **Research:** Partial
- **Exceptions:** A desktop sidebar with titled groups can hold more items; the cap applies to a flat bar.
- **How to apply:** Rank destinations by frequency, show the top five or so with labels, put the rest behind "More" or a drawer, and give a marketing header at most one visually distinct primary action.
- **How to check:** Count the items in each flat navigation bar; more than five needs a reason.

<a id="nav-07"></a>

### NAV-07 · Record count and reset beside the chips

- **Rule:** Next to the applied-filter chips, show how many records matched and a control that resets the filters, even when the list has results. Label the reset by what it does (clear everything, or restore defaults), and offer one reset per screen.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** Put the count at the start of the chip row, update it on every change, and announce only the count through a polite live region. Use proper plural rules per locale (for example ICU plurals: English and Hebrew distinguish one and many, Arabic also has a dual and a few-form). If the reset restores default criteria rather than clearing everything, say so in its label. Do not offer a reset inside the filter panel and another beside the chips with different meanings (NAV-01, STA-02). A card list on phones needs the count too (DAT-05). Build both into the shared list toolbar, not per screen.
- **How to check:** Change a filter: the count updates and a screen reader announces it; plural forms read correctly in every locale; the reset does what its label says; only one reset exists.

<a id="nav-08"></a>

### NAV-08 · Return to the exact place after a side trip

- **Rule:** When a side trip ends (a detail page, a wizard, a drill-down, a help panel), return the user to the exact place they left and name it ("Back to step 3 of 4"), with a secondary option to keep going where they are. Keep a list's position (filters, sort, page and ideally scroll) in the URL or history state, so Back restores it and the view can be shared.
- **Research:** Supported
- **Exceptions:** After a long gap (hours or days), resetting to the top can help users regain context (NN/g). After a save, a changed list needs fresh data: restore the criteria and position, then reload.
- **How to apply:** Keep list state in the URL query or router history state, handled once by the shared list or search component, not by ad-hoc per-screen storage. Prefer an overlay panel for quick edits so the list stays underneath. Return actions name their destination. Restore scroll after the data has loaded, not before.
- **How to check:** Filter, sort, page and scroll a list; open a record; press Back: the same view returns. Paste the URL into a new tab: the same filters and page load. Return buttons name where they go.

<a id="nav-09"></a>

### NAV-09 · Results first, no configuration gate

- **Rule:** Show results right after the user's first query, or as soon as a list opens, using sensible defaults; never put a filter or configuration step before the first results. Advanced criteria come afterwards, beside the results.
- **Research:** Partial
- **Exceptions:** When the data volume does not allow an unfiltered first load (then use default criteria that limit it, such as a recent date range), or when the domain genuinely requires criteria first (state why).
- **How to apply:** Give every required criterion a default so the first load can run without input. Show a loading state until the first response, so an empty area never reads as "no results". Place filters beside the results instead of in front of them, and make sure the first load fires once, not once from the screen and again from the search component.
- **How to check:** Open the list: results appear with no interaction; required criteria have defaults; a loading indicator shows before data arrives; the network log shows one initial request.

<a id="nav-10"></a>

### NAV-10 · Order by frequency, disclose the rare progressively

- **Rule:** Before polishing options, reduce how many are shown at once. Put the most-used filters and actions first, show only the one or two most-used filters inline with the rest behind a low-emphasis "More filters" control, group the rare items, and place destructive items last and apart. In an established product with trained users, reorder and group rather than delete, and let users pin their own shortcuts instead of reordering menus automatically.
- **Research:** Partial
- **Exceptions:** Trained users find commands by position, so reordering a familiar menu has a cost; keep positions stable and announce changes. Personalise order and defaults only, never how a record is presented (see COM-02). A criterion applied out of sight must still show as a chip (NAV-02).
- **How to apply:** Rank filters and actions with usage data or research. Order fields and menu items by frequency; collapse the long tail behind a clearly labelled "More filters" control that shows how many hidden filters are active. Remembering last-used filter values as defaults is an option, provided the remembered values show as chips and one reset restores the defaults. Offer favourites or pinning for personal shortcuts. Build the collapse and any memory into the shared filter component, not into individual screens.
- **How to check:** Judgement: the order matches usage data; destructive items are last and separated; an active hidden filter is visible as a chip or count.

<a id="nav-11"></a>

### NAV-11 · Group long lists under titles, one concern per group

- **Rule:** Split a long list of fields, settings or options into groups under short titles, each covering one concern. Give a very long settings list a search field at the top.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Give each group a title that names its single concern (identity, amounts, bank details), and split a group that mixes concerns; about six rows per group is only a heuristic. In long settings, add a search that filters or jumps to the matching setting. Provide a grouped-section component in the design system that carries the title and the group semantics, so screens cannot produce an untitled group.
- **How to check:** Every group has a non-empty, descriptive title and is exposed as a group in the accessibility tree; a long settings screen has a working search.

<a id="nav-12"></a>

### NAV-12 · A trailing drill-in arrow means "opens another screen"

- **Rule:** Put a trailing drill-in arrow (chevron) on a list row, card or tile only when activating it opens another screen. A row that runs an action in place (delete, log out, toggle) gets no trailing chevron. In right-to-left locales the drill-in chevron is mirrored: it sits at the end (left) edge and points left.
- **Research:** Supported
- **Exceptions:** An arrow showing the direction of a move (transfer arrows between two lists, a "move to" item) is not a drill-in arrow. Up / down chevrons that expand content in place are not drill-in arrows either. Some commenters argue that a row opening a confirmation may carry an arrow; the author never settles the point, and this rule follows the author.
- **How to apply:** In the design system, let the list-row or tile component render the chevron from a "navigates" property, positioned with logical (end) placement and a glyph that mirrors in RTL; a tile whose destination is not available yet hides it.
- **How to check:** Activate every row or tile that shows a trailing chevron: each one navigates; none of the action rows shows one. Switch to an RTL locale: the chevron sits at the left edge and points left.

<a id="nav-13"></a>

### NAV-13 · Features that need context open in context

- **Rule:** Do not give a feature that only makes sense inside a task its own menu entry or tab. Launch it from the place where it is used, already scoped to that screen or step, and show which context it refers to (for example a chip naming the step and the field).
- **Research:** Partial
- **Exceptions:** A feature that also stands on its own (a full help centre, an assistant used across tasks) can have its own entry in addition to the in-context launch.
- **How to apply:** A helper that serves one step or one record (a locator, a picker, a calculator, a help or AI panel) opens from there as a popup or side panel, with the context passed in and shown. A menu entry is for a screen that works on its own.
- **How to check:** No menu item leads to a screen that only works with context passed from another screen. Contextual popups take focus on open, keep it inside, and return it to the launching control on close.

<a id="nav-14"></a>

### NAV-14 · One step to the problem records

- **Rule:** Where users go looking for problem cases (negative reviews, failed or overdue items, returns), give them a direct, visible, one-step way to bring those cases to the top: a sort option, a quick-filter chip, or a clickable rating distribution.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** In commerce, make the rating distribution bars clickable filters and offer a lowest-rated sort. In data lists, keep a visible status column that sorts and filters, and add a visible quick filter for the problem states; do not rely on a hidden column-header funnel alone.
- **How to check:** From the list, a user can surface problem records in one step without opening a menu; the problem state is shown with text or an icon, not colour alone.

<a id="nav-15"></a>

### NAV-15 · Paged content shows its position - see DAT-05, FLW-01, SRF-01

Cross-reference only: list position and total belong to DAT-05, step position in a flow to FLW-01, and "nothing moves on its own" to SRF-01 (a swipeable gallery with a 1 / 4 counter that works because the user starts the movement).

<a id="nav-16"></a>

### NAV-16 · Offer the likely choices before a blank input

- **Rule:** Instead of a blank input (a chat composer, a search box, an empty workspace), offer the two or three most likely next choices as one-click options, and keep free text as a fallback.
- **Research:** Not checked
- **Exceptions:** none stated. (Inference) A search screen whose defaults already run a useful first query (NAV-09) needs no extra presets.
- **How to apply:** Derive the suggestions from context (the current step, recent or common queries), keep them to two or three, and render them as real buttons. For an empty list, the next steps follow STA-02 and STA-05.
- **How to check:** Judgement: every free-text entry point opens with relevant suggestions, and they are reachable by keyboard.

<a id="nav-17"></a>

### NAV-17 · Navigation tiles carry distinct, stable images

- **Rule:** Where navigation is shown as tiles or cards (a launcher, a section overview, menu results in a search), give each one a distinct, stable image or icon, so recognition does not depend on reading the title; siblings that differ only by title get distinguishable images. Keep the image the same for every user and over time.
- **Research:** Not checked
- **Exceptions:** The image supports the title and never replaces it. Navigation imagery is not personalised per user (compare COM-02). For browsable content tiles (products, media), see LAY-16.
- **How to apply:** Assign tile images or icons in the central navigation configuration, not per screen, and avoid one shared fallback icon for a whole group of siblings.
- **How to check:** In every tile group, no two siblings share an image or icon, and every tile has one.

