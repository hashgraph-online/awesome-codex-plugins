# Design process & case studies

Part of the ux-guidelines skill · rule prefix `PRC` · each rule's Research line says how well published research backs it.

This chapter covers how a screen gets designed and checked rather than how it looks: what to design first, which paths and content to test before shipping, where a behaviour is specified, how small the visual system stays, and how design disputes are settled. No external research check was run for these rules, so each Research line reads not checked unless a related rule in another chapter was checked.

## Rules

<a id="prc-01"></a>

### PRC-01 · Design the commit path first, with both of its outcomes

- **Rule:** When designing a new flow, document screen or form, build the main entry, its validation feedback and the commit action (Save, Pay, Submit) before the secondary parts. Plan the commit's two outcomes in the same pass: forward to a confirmation that names the result, or back to a usable button with the reason and a way on. The button's own pressed and busy states are ACT-05.
- **Research:** Not checked
- **Exceptions:** None stated.
- **How to apply:** Give each commit action a short outcome table in the spec: on success, where the user lands and what it says; on a validation failure, which fields and which message; on a server failure, the message, the data kept and the retry. Let the shared form, footer or checkout component own that plumbing so each screen only supplies its texts. Report success only after the server confirms it (FBK-02), and keep a failure message the user must read until it is dismissed or fixed, not on a timer (FBK-06).
- **How to check:** Each commit action has a designed success state and a designed failure state. In the running product, force a failure (offline, a server error) and see the button restored, the input kept and a reason shown.

<a id="prc-02"></a>

### PRC-02 · Walk the unhappy path of every gate before shipping it

- **Rule:** Before shipping a gate or required step (sign-in, verification, a required set of fields, an approval rule, a payment step), walk its failure branch end to end: wrong or missing input, the refusal message, recovery (reset, resend), waiting, session expiry and leaving halfway. The happy path alone does not show what the gate costs.
- **Research:** Not checked for this rule
- **Exceptions:** None stated. Whether the gate should exist at all is FLW-05 (and COM-12 for checkout).
- **How to apply:** Add an unhappy-path walk to the review checklist for every gate. Each refusal names what is missing and where to fix it; input survives a failed submit and a re-login; leaving halfway asks before discarding entered data (SAF-03). Fix gaps that a shared component owns (session expiry, the unsaved-changes question) in that component, not on one screen.
- **How to check:** For each gate, the reviewer can list its failure branches and has seen each one in the running product; in code, every refusal path shows a message that says why before it stops.

<a id="prc-03"></a>

### PRC-03 · Specify loading-state timing next to the state - see FBK-03

- Write loading timing (show-after delay, minimum display time, what stays visible meanwhile) as explicit values beside the loading state in the spec or the shared component, so developers do not guess; the values and their reasoning are FBK-03's. 

<a id="prc-04"></a>

### PRC-04 · One shared block per job, never a variant per screen

- **Rule:** When the same kind of block appears on many comparable screens (a summary, an empty state, a dialog footer, a status line, a totals panel), build it once as a shared component and use it everywhere, varying only its content.
- **Research:** Not checked
- **Exceptions:** None stated. A genuinely different job deserves its own component.
- **How to apply:** Before building a block, search the design system and the codebase for one that already does the job. If none exists, add it to the shared library rather than making a local copy, and replace local copies when you next touch those screens.
- **How to check:** No new screen defines its own version of a block the library already has (empty state, dialog footer, totals panel); searching the styles and components finds no near-duplicate of a shared block.

<a id="prc-05"></a>

### PRC-05 · Stress-check with worst-case content before shipping

- **Rule:** Before shipping a component, try it with the hardest content it will meet, not the friendly demo sample: the longest label in every supported language, the largest value, an empty value, the brightest or busiest image behind text, and the narrowest width combined with the largest amount. The width, zoom and text-size thresholds are MOB-08; sizing a label for the longest locale is WRD-06.
- **Research:** Not checked here
- **Exceptions:** None stated. The fix for text on photos (a scrim) is CLR-12.
- **How to apply:** Keep worst-case fixtures next to each shared component (the longest strings per language, maximum values, empty optional fields, a bright image) and render them in the component catalogue and in visual tests. Review with them, not with placeholder text.
- **How to check:** A component's stories or fixtures include worst-case content, and screenshots with it show nothing clipped, overlapping or unreadable.

<a id="prc-06"></a>

### PRC-06 · Walk the whole flow in the running product, with realistic data and timing

- **Rule:** Before calling a flow done, click through all of it and look at the screens with realistic content. A clickable prototype finds gaps between screens; timing and data behaviour need the running product against a real or realistic backend, including one slow and one failing request. Prototype delays, mock data and usage numbers do not stand in for that.
- **Research:** Not checked
- **Exceptions:** None stated.
- **How to apply:** Walk the first load, create, edit, view, delete, the commit, cancel, a throttled slow request and a forced failing request, with realistic data volumes and text rather than a mock loader. Where an approved design exists, compare the running screens with it crop by crop. The content and width checks are PRC-05 and MOB-08.
- **How to check:** Judgement: the reviewer has run the whole flow with realistic data, with throttling and with a forced error.

<a id="prc-07"></a>

### PRC-07 · A tidier screen is not better if it removes the context people need

- **Rule:** Do not judge a layout or navigation choice by how clean it looks. Check that it still gives people what they need to decide and act: visible destinations, comparison values, captions, labels on icons. Prefer the version that measurably helps the task over the one with fewer elements.
- **Research:** Not checked here
- **Exceptions:** The sources do not argue for clutter. Hidden menus remain right for rarely used items, and a reference value must be real (COM-11).
- **How to apply:** In design reviews, list what a simplification removes (captions, comparison values, visible actions, text on icon buttons) and keep each one unless it is shown to be unused. Prefer a measure (task time, error rate, findability) to taste.
- **How to check:** Judgement: compare the before and after versions for removed captions, comparison values and labelled actions.

<a id="prc-08"></a>

### PRC-08 · Keep the visual system small and apply it everywhere

- **Rule:** Work from a small named system: few colours (at most one accent, a dark and a light neutral, a few status colours), one or two typefaces with fixed roles (optionally a monospaced or tabular cut for figures), and a handful of reusable components, all defined as tokens. Apply it on every screen; never pick a colour, font or size for one screen.
- **Research:** Not checked
- **Exceptions:** None stated. The sources vary in detail (no accent in one, two typefaces in another), so the counts are a range, not a law.
- **How to apply:** In a new product, define colour, type, spacing and radius tokens up front. In an existing product, the design system is the palette: use its tokens, and when something is missing (a warning colour, a step in the type scale), add it to the system rather than writing a literal on one screen. Use tabular figures for numbers that change or are compared (NUM-02).
- **How to check:** Screen-level styles contain no raw colour values, font families or font sizes; every value comes from a token.

<a id="prc-09"></a>

### PRC-09 · Compare alternatives only where nothing decides; record the choice

- **Rule:** Where the interaction model is genuinely open, sketch at least three alternatives cheaply, judge each against the problem, and write down why one was chosen and the others rejected, before building detailed screens. Where an approved design, an established product pattern or the platform convention already decides, follow it instead.
- **Research:** Not checked
- **Exceptions:** A decided design or pattern (see the precedence order in the skill). An agent working in someone else's product lays out the options with their trade-offs and lets the owner choose, rather than picking silently.
- **How to apply:** Record the decision where the team records decisions (a design doc, a decision record, the pull-request description), with the rejected options and why.
- **How to check:** For a new interaction model, the spec or pull request names the alternatives considered and the reason for the choice.

<a id="prc-10"></a>

### PRC-10 · Spend polish where use is most frequent

- **Rule:** Decide how much refinement a detail deserves by how often it is used. Polish the most-used surfaces and the main path (first load, the core task, the commit) before rare branches, and prefer a fix in a shared component used on many screens to polishing one rare screen.
- **Research:** Not checked
- **Exceptions:** None stated. A rare path with high stakes (account recovery, a failed payment, deleting data) deserves care whatever its frequency (inference).
- **How to apply:** Rank surfaces by use from analytics, support tickets or observation, and work down that list; raise shared-component fixes first.
- **How to check:** Judgement: the work queue is ordered by frequency and stakes, not by which screen was touched last.

<a id="prc-11"></a>

### PRC-11 · Anchor a new module with its purpose and two or three goals

- **Rule:** Before designing a new module, write its purpose in one sentence and two or three user-facing goals, then check every screen against them.
- **Research:** Not checked
- **Exceptions:** A screen that replaces an existing one inherits its purpose; write it down if it is not recorded anywhere.
- **How to apply:** Put the purpose and the goals at the top of the spec or the pull-request description. Phrase goals as outcomes a user can verify (the total matches the receipt; an order is found in under a minute), and use them when weighing alternatives (PRC-09).
- **How to check:** A new module's spec opens with its purpose and two or three goals, and review comments refer to them.

<a id="prc-12"></a>

### PRC-12 · Settle structure in neutral boxes before colour

- **Rule:** Decide the layout (which sections, in what order, what goes first, where the primary action sits) in plain grey boxes before applying colour or imagery.
- **Research:** Not checked
- **Exceptions:** None stated. In a product with a fixed design system the colours are already decided, so the work is structure only.
- **How to apply:** Review wireframes for content order, grouping and the primary action before visual design starts; when reviewing a finished mockup, judge its structure first and its appearance second.
- **How to check:** Judgement.

<a id="prc-13"></a>

### PRC-13 · Audit how something is presented before rebuilding it

- **Rule:** When a feature is under-used or underperforms, check its presentation against objective criteria first (its label, its image quality, its placement and discoverability, its empty state, whether it responds at all) before reworking the feature itself.
- **Research:** Not checked
- **Exceptions:** None stated.
- **How to apply:** Run a short presentation audit: the label in users' words (WRD-03), the image quality (COM-08), the position in the navigation, the empty state (STA-05), and whether the action works at all (STA-03). Only then propose reworking the feature.
- **How to check:** Judgement: a proposal to rebuild an under-used feature includes the presentation audit.

<a id="prc-14"></a>

### PRC-14 · Settle design disputes with observed behaviour, one change at a time

- **Rule:** When the team disagrees about a detail that affects a key action, or an idea seems obviously better (more, faster, cleaner), check it against how real users behave instead of debating it. Where there is enough traffic and an outcome metric, run a controlled test; where there is not, default to the conventional option and watch a few real users do the task. When comparing variants, change one thing at a time so the difference can be attributed.
- **Research:** Not checked
- **Exceptions:** A controlled test needs traffic and an outcome metric; low-traffic and internal products fall back to the conventional option plus observation. The observation step is this guide's addition; the sources' own substitute is the conventional option.
- **How to apply:** Define the metric before the test and change one element per variant. For a small user base, watch two or three real users do the task (time to find a record, wrong clicks) instead. Compare mockups that differ in one element only.
- **How to check:** Judgement: a decision on a contested detail cites a test result, an observation or the convention, not taste.

<a id="prc-15"></a>

### PRC-15 · When teaching a skill, practise on realistic artefacts

- **Rule:** When a product teaches a skill (onboarding, a tutorial, a course), have people act on a realistic artefact - spot the problem, make the change, use the real control - instead of answering abstract questions about rules.
- **Research:** Not checked; opinion only.
- **Exceptions:** Reference material that people look up rather than learn. A quick knowledge check after the practice is fine.
- **How to apply:** Build tutorial and onboarding steps on the product's real interface, or a faithful replica with realistic data; ask the learner to act, and give feedback on that action.
- **How to check:** Each lesson or onboarding step asks the user to act on a realistic screen or object, not to recall a rule.

