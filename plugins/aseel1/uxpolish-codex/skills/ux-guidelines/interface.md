# Interface checks

Use only relevant rows. Start with the existing design system and a comparable approved screen. Preserve user control, meaning, navigation, brand and business facts. Improve the affected states together.

- Pages and controls (COM-25, COM-27, COM-29). Check distinct route titles, meaningful h1 and heading order, accessible icon names and keyboard focus. Trace real destinations and activation effects across native, delegated and framework handlers. Avoid inert lookalikes or visible actions inside aria-hidden regions.
- Structure and typography (LAY-01, LAY-02, LAY-07). Keep related elements close, associate labels and values, align amounts and emphasize the next decision. Keep panel nesting and visual noise low.
- Actions (ACT-07, ACT-16, CLR-03). Compare competing actions for one clear primary (ACT-01). Distinguish inline links from body text at rest (CLR-09). Use outcome labels, native controls, visible focus and a non-color state cue. Check normal, hover, focus, unavailable, busy and pressed states. Measure contrast when possible.
- Feedback and recovery (FBK-06, VAL-03, VAL-04, SAF-09). Give durable, specific feedback. Preserve safe input, focus errors, avoid duplicate actions and provide a reversible path where available. Distinguish a failed load from no matches.
- Forms (FRM-01, FRM-03, SEL-09). Persist labels and hints, show required choices, explain unavailable options and validate against actual rules. Keep keyboard navigation predictable. For dialogs confirm focus entry, containment, dismissal and return.
- Lists and navigation (NAV-02, STA-02, DAT-06). Expose applied filters and reset, lead with deciding facts and preserve list position. Keep extended details reachable.
- Mobile and localization (MOB-02, MOB-08, WRD-10, SRF-02). Check hit areas independently of icon size. Use comfortable spacing and avoid overlap. Check overflow on both sides, clipped children and long errors. Test narrow and wide widths, increased text size, long translations, directionality, mixed-script values and reduced motion.

## Section locations

Read the chapter file of that name in the references folder with both numeric arguments (offset, then limit). Confirm the heading before citing.

Columns: ID, chapter, offset, limit, research verdict, topic.

- COM-25 commerce 240 6 practice · Check page identity and real control outcomes
- COM-27 commerce 258 6 practice · Preserve access to existing destinations and actions
- COM-29 commerce 276 6 practice · Check responsive form states and report verification limits
- LAY-01 layout 11 7 supported · Keep gaps inside a group clearly smaller than gaps between groups
- LAY-02 layout 21 7 partial · Attach captions and badges to their owner; align amounts meant for comparison
- LAY-07 layout 71 7 partial · Among like rows, mark the key figure by weight; mute secondary details
- ACT-07 actions 71 7 supported · Label buttons with the outcome they produce, not OK, Submit or Yes
- ACT-16 actions 157 7 supported · Build every action from a real control with visible pressed and focus states
- CLR-03 color 31 7 supported · Never let colour carry meaning alone; add an icon, word, shape or sign
- ACT-01 actions 11 7 supported · One filled primary per button group; every other button outlined or text
- CLR-09 color 91 7 supported · Style links one conventional, high-contrast way; nothing else looks like them
- FBK-06 feedback 95 11 supported · Confirm durably and in place, never by a vanishing toast alone
- VAL-03 validation 31 7 supported · After a failed save keep every value, restore the buttons, say why
- VAL-04 validation 41 7 supported · After a blocked submit, take the user to the first problem
- SAF-09 safety 151 14 supported · For a reversible action, act at once and offer undo instead of asking
- FRM-01 forms 11 7 supported · Every field keeps a visible label in every state
- FRM-03 forms 31 7 supported · Placeholders hold only marked examples; format rules stay visible as hints
- SEL-09 selection 91 7 supported · Show an unavailable option in place, marked, rather than removing it
- NAV-02 navigation 21 7 supported · Show applied filters as removable chips with values, even above empty results
- STA-02 states 26 15 supported · Criteria matched nothing: say so, and offer a reset that removes the cause
- DAT-06 data 61 7 supported · Lead with the few facts people check; keep full detail one labelled step away
- MOB-02 mobile 21 7 supported · Touch targets of 44 px, made with padding rather than larger icons
- MOB-08 mobile 81 7 supported · Test at 320 px, at 200% text and beyond, in the longest language
- WRD-10 words 101 7 supported · Isolate left-to-right identifiers inside right-to-left text
- SRF-02 surfaces 21 7 supported · Every animation honours reduced motion and never delays the user
