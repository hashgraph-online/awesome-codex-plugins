# Destructive actions & confirmations

Part of the ux-guidelines skill · rule prefix `SAF` · each rule's Research line says how well published research backs it.

This chapter covers how a product asks before it destroys or reverses something (deleting a record, cancelling an order, subscription or document, reversing a payment, discarding edits), how those questions and their buttons are worded, when an undo should replace the question, and how to keep the way out of a panel, flow or dialog honest. For legal commitments, financial transactions and changes to user data, WCAG 2.2 SC 3.3.4 Error Prevention (Legal, Financial, Data, Level AA) requires each submission to be reversible, checked or confirmed; this chapter is mostly about doing the confirmed and reversible routes well.

## Rules

<a id="saf-01"></a>

### SAF-01 · Specific title, one concrete consequence

- **Rule:** When a confirmation is needed, the title names the action and its object (cancel order 4839, delete this invoice), not a generic question such as are you sure. Cut the body to the consequence that changes the decision and state it with the real figure: a fee, an amount, how many items are affected. When the action is irreversible, say plainly that it cannot be undone and what is lost.
- **Research:** Supported
- **Exceptions:** None stated in the sources.
- **How to apply:**
  - Give the shared confirmation component parameters for both the title and the message, so a title can carry the record's number. Do not build the string on each screen.
  - Give each cancel, reversal or approval its own title (never a bare confirm or warning) and a message that receives the identifier and the formatted amount.
  - Keep only the facts that change the decision: which record, the amount, any fee, whether a reversing entry or refund is created, whether it can be undone.
  - Check that every placeholder a message uses is passed, and every value passed is used.
  - Keep the title within two lines in every locale. In gendered languages such as Hebrew and Arabic, avoid a masculine are-you-sure form; name the action instead.
  - Do not open the body with the word warning inside a dialog whose title already signals it.
- **How to check:** In code, each new confirmation for a cancel, reversal or approval uses its own title key and passes the identifier its message expects. In the running UI, read only the title of each confirmation: it says what will happen to which record; the body states the figure and whether it can be undone.

<a id="saf-02"></a>

### SAF-02 · Outcome labels, and no double-meaning dismiss button

- **Rule:** Label each dialog button by its outcome, verb plus object (delete file / keep file, cancel order / keep order), rather than OK, Yes or No. Prefer a specific verb on the confirm button. When the action being confirmed is itself a cancellation, the dismiss button must not carry the same word as the action.
- **Research:** Partial
  - Strongly supported: outcome labels. NN/g (delete file / keep file), Apple (avoid OK; use a specific verb) and Fluent UI agree.
  - Split: the dismiss button. Microsoft says to rename Cancel when it is unclear what is being cancelled; Apple says to always title the dismiss button Cancel and let the specific confirm label carry the meaning. So never-the-action-word-on-dismiss is Microsoft's and NN/g's view, not a universal rule. Most of the fix comes from a specific verb on the confirm button.
  - No authoritative source covers the Hebrew double meaning; that point is an observation.
  - RTL: Apple puts Cancel on the leading side, which is the right in Hebrew and Arabic; Material mirrors button order in RTL. Express button order in start / end so it follows the reading direction.
- **Exceptions:** On native iOS, follow the platform convention of a Cancel dismiss and carry the meaning in the confirm label. A direct yes/no question (add a reason now?) may keep yes / no.
- **How to apply:**
  - Let the shared confirmation component accept confirm and dismiss labels; do not hand-roll a second dialog mechanism to get custom labels.
  - In Hebrew, prefer gender-neutral verbal nouns over imperatives for the labels (for example ביטול ההזמנה / המשך עריכה rather than masculine imperative forms). Write every label in every locale and check that the longer translations fit on one line.
  - Name a row action that cancels a record with verb plus object too (cancel order rather than a bare cancel), so it does not collide with the dialog's dismiss.
- **How to check:** In code, confirmations pass outcome labels, and a cancellation's dismiss label does not resolve to the same word as its action. In the running UI, read only the buttons of each confirmation: each says what it will do, and in RTL locales the button order mirrors.

<a id="saf-03"></a>

### SAF-03 · Protect unsaved work with an explicit choice

- **Rule:** When leaving a surface would lose edits, ask, and label the choices explicitly: discard the changes, save (where saving is possible) and keep editing. A close X alone does not say what happens to the edits. Ask only when something has actually changed.
- **Research:** Supported
  - The X is ambiguous: NN/g (Harley, 2019) recommends explicit text-labelled buttons and asking, before the view closes, whether to apply or discard.
  - Explicit choices: Apple offers delete draft / save draft / cancel when an edit is cancelled.
  - Ask only when needed: Cloudscape prompts only when unsaved changes exist.
  - Avoiding the question: NN/g's when-in-doubt-save advice means autosaving or keeping a draft can remove the need to ask.
  - Browser navigation: Back, a typed URL and closing the tab trigger the browser's native `beforeunload` prompt, not the app's dialog; an in-app route guard does not cover closing the tab.
  - WCAG: Escape must keep working (2.1.2 No Keyboard Trap, Level A); 2.2.5 / 2.2.6 (AAA) apply if a session expiry can drop a half-filled form.
- **Exceptions:** A view-only surface, or a form whose values have not changed, closes without asking.
- **How to apply:**
  - Track dirtiness once, in the shared form, panel, dialog and wizard shells, not on each screen.
  - Guard every exit with the same prompt: the Cancel button, the X, Escape, a click outside (if it closes), in-app navigation, and browser reload or tab close through `beforeunload` (whose text the browser controls).
  - Where possible, avoid the question entirely by autosaving or keeping a draft the user can return to.
  - A dialog with editable fields uses the same prompt as panels; it never closes silently and loses ticked changes.
  - Label the buttons by outcome (SAF-02), so neither button reads as an ambiguous cancel.
- **How to check:** In code, every surface with editable fields participates in the shared dirty check, and a `beforeunload` handler is registered while it is dirty. In the running UI, edit a field and try every exit (X, Cancel, Escape, outside click, back button, closing the tab): each one asks with labelled choices; with no edits, none of them asks.

<a id="saf-04"></a>

### SAF-04 · Set destructive items apart and mark them

- **Rule:** In a row menu, overflow menu or toolbar dropdown, set the destructive item (delete, cancel order, revert, refund) apart from routine actions, with a divider or its own group, and mark it as dangerous by more than colour: a clear verb label and an icon, plus the danger colour. Put it last in a menu of actions. Last applies to menus, not to a confirmation sheet shown after the action. When a destructive icon sits next to a harmless one, separate them or protect the destructive one (an inference; MOB-04 refers here).
- **Research:** Partial
  - Supported, set apart and marked: NN/g (Laubheimer, 2021) recommends space, making the option slightly harder to hit, and redundant cues of colour, icon and text.
  - Supported for menus, last: Primer places danger items at the end of an action list.
  - Counter-evidence: Apple puts destructive buttons at the top of an action sheet, so last is scoped to menus.
  - Colour: red alone fails WCAG 1.4.1 Use of Color (A); a red that passes 1.4.3 on white may fail on a dark background if it does not follow the theme.
- **Exceptions:** A form footer that places Delete at the opposite edge from Save and Cancel isolates it just as well. Native action sheets follow their platform's order.
- **How to apply:**
  - Give the shared menu component separators and a semantic danger variant backed by a theme token, so screens do not hard-code colour values and the colour keeps its contrast in dark mode. Do not fake a divider with an empty item.
  - Give the destructive item a verb label (delete invoice, cancel order) and an icon, not colour alone.
  - Where compact row icons put delete next to edit, add spacing or move delete into the overflow menu, and keep it guarded by a confirmation or an undo (SAF-05, SAF-09). Touch targets: see MOB-04.
- **How to check:** In code, destructive menu items use the shared danger variant, not a colour literal, and sit last after a separator. In the running UI, open each menu: the destructive item is last, set apart, labelled with a verb and an icon; check it in dark mode and in greyscale.

<a id="saf-05"></a>

### SAF-05 · Confirm rarely, and only once

- **Rule:** Ask for confirmation only before actions that cannot be reversed, including money actions that cannot be cleanly undone (cancelling a paid order, reversing a posted payment). Do not confirm routine saves or reversible steps. Ask at most once for one user action: never chain several are-you-sure or retention screens, and never loop the user back. In a multi-step flow, a review step before the final submit already gives the user the chance to check and confirm; do not add a dialog on top of it (see TOT-10).
- **Research:** Supported
  - Overuse: NN/g says not to confirm routine actions, because overuse makes people stop paying attention; Apple says to use alerts sparingly.
  - Habituation: fMRI studies show that repeated warnings quickly lose attention (CHI 2015; JMIS 2016). The third repeat is a dramatisation, not a measured threshold.
  - The FTC record differs from the source: the June 2023 complaint described a four-page, six-click, fifteen-option flow, so four pages, not six screens. The settlement of 25 September 2025 was $2.5B: a $1B civil penalty plus up to $1.5B in refunds, with no admission of wrongdoing (eMarketer). The 18% progress screens cannot be verified.
  - WCAG 3.3.4 says it does not intend a confirmation for every save or simple edit.
- **Exceptions:** A pre-check that refuses the action (a warning, then stop) is not a second confirmation. When a reason must be recorded, collect it inside the one confirmation, not in a second dialog.
- **How to apply:**
  - Remove confirmations from reversible or low-stakes actions (duplicating a record, toggling a status that can be toggled back) and offer an undo instead where it helps (SAF-09).
  - Keep one confirmation for deletes without recovery and for cancelling, refunding or reversing a committed money record.
  - In consumer cancellation flows, one confirmation ends the flow; a retention offer, if any, never blocks or loops.
- **How to check:** In code, each action handler awaits at most one confirmation before its request. In the running UI, perform each destructive action and count the questions: one at most, none for reversible actions.

<a id="saf-06"></a>

### SAF-06 · An honest, visible way out

- **Rule:** Give every panel, wizard, dialog, popup and offer a real labelled button for leaving or declining, not only a small corner X. Keep it reachable in one step from anywhere in the flow, and name it neutrally for what it does. When leaving is what the user came to do (cancelling a subscription), the exit gets the same size and style as staying, and the option the user came for is never styled as the weakest element. The wording of the decline is covered by WRD-01.
- **Research:** Supported
  - NN/g calls for a clearly marked emergency exit with text labels rather than an X. Guilt-tripping decline labels are confirmshaming (Mathur et al., CSCW 2019).
  - The source's six clicks and fifteen options match the FTC's 2023 complaint.
  - The legal claim is dated: the FTC's general click-to-cancel rule was vacated by the Eighth Circuit on 8 July 2025 (Fenwick). Consumer-subscription cases still carry risk (see SAF-07 for the Amazon settlement), but an internal tool has to stand on the usability argument alone.
  - WCAG 2.1.2 No Keyboard Trap (A) applies; the APG expects Escape to close the dialog and focus to return to the trigger.
- **Exceptions:** Strong wording and the danger colour belong where data really is lost, and there, naming exactly what is lost is the honest form (SAF-01). How much visual weight a decline of an offer gets is unsettled.
- **How to apply:**
  - Provide a shared dialog footer with a labelled cancel or close button before the primary, both at the end edge; start / end mirror automatically in RTL locales.
  - Escape closes the dialog and focus returns to the control that opened it.
  - Keep the danger style off a mere decline, and word declines neutrally (later, not now, keep my plan) rather than as a loss.
  - In a multi-step flow, Cancel is available on every step, not only the first.
- **How to check:** In code, every dialog that has a commit button also has a labelled cancel or close button; a close X alone does not count. In the running UI, open each dialog and flow: the exit is visible, labelled and one step away; Escape works and focus returns; in a cancellation flow, the leave option is as prominent as the stay option.

<a id="saf-07"></a>

### SAF-07 · Reversals as findable as creation

- **Rule:** Place the action that reverses a record (cancel an order or subscription, refund, reverse a payment, return items) where the record itself is acted on, as plainly as the action that created it, not buried in another screen. Give it its permission check and the safeguards of SAF-01, SAF-04 and SAF-05. An unfinished reversal is covered by STA-03.
- **Research:** Partial
  - Supported in general: users need a visible way back (NN/g); hidden reversal paths are obstruction and erode trust. The 2025 FTC settlement requires cancellation similar to enrollment (The Register). WCAG 3.3.4 accepts reversible as one safeguard.
  - What does not carry over: the symmetry argument comes from consumer subscriptions, where the exit is hidden on purpose. In an audit-logged finance tool, a reversal one step from creation can raise the risk of slips, so findability must come with the safeguards above.
  - No study of enterprise record reversal was found, so the placement advice is extrapolation.
- **Exceptions:** Permission still applies; follow the product-wide policy for actions a user is not allowed to take (STA-06).
- **How to apply:**
  - Put a reversal in the record's own row menu and in its detail page's actions, beside the record's other actions.
  - Check permission on the menu item, in the handler and on the server.
  - In consumer products, put cancel subscription and cancel order on the account or order page, reachable in as few steps as it took to sign up or buy.
- **How to check:** In code, each reversal item carries a permission check and its handler checks it again before calling the server. In the running UI, find the reversal for a record starting from that record: it is in the same place as the record's other actions, and it confirms with the record's identity.

<a id="saf-08"></a>

### SAF-08 · Bulk actions state their count

- **Rule:** Before a destructive or irreversible action on several records, make the scope unambiguous and repeat the exact number of affected records in the confirmation. That number is the records the server will actually touch, not the visible page.
- **Research:** Partial
  - Design-system consensus: PatternFly counts the selection across all pages; Helios requires an extra confirmation for destructive bulk actions; Cloudscape uses a plural title and identifiers but sets no count rule.
  - No study tests repeating the count; NN/g's bulk-actions guidance covers select-all and undo but was not found to require a count in the dialog.
  - WCAG 3.3.4 (AA) applies to bulk financial or data changes.
  - Plural forms: Hebrew and Arabic need plural-aware messages; Arabic has dual and few / many forms.
- **Exceptions:** None stated.
- **How to apply:**
  - Count what the server will touch: all matching records under a select-all across pages, only the ticked ones otherwise. When money is involved, also show the total, formatted by the currency formatter.
  - Let the shared delete confirmation accept a count, so a bulk delete keeps its danger styling instead of switching to a neutral dialog to show the number.
  - Write the message with plural rules (for example ICU MessageFormat) and check it in every locale for the counts it can show.
  - Keep selection consistent across layouts, so a desktop table and a mobile card list never report different scopes.
- **How to check:** In code, a confirmation before a multi-record action passes a count that its message uses, through a plural-aware message. In the running UI, select across pages and trigger the action: the dialog shows the true count (and total), reads correctly for one, two and many, and keeps the danger style for deletes.

<a id="saf-09"></a>

### SAF-09 · Undo instead of a question, for reversible actions

- **Rule:** For a reversible action (delete to trash, archive, remove a line from an unsaved draft, move an item out of a list), do it at once and offer an undo instead of asking first. Keep the up-front question for what cannot be taken back. A non-blocking snackbar or toast with Undo is a valid surface when it is announced as a status message, meets SAF-10's timing criteria (prefer no timer; if timed, visible remaining time and WCAG 2.2.1), and is never used for errors, results the user must read, or warnings (SRF-01). Say where the item went (moved to trash, archived) so the user knows how to get it back.
- **Research:** Supported
  - Apple says not to alert for common, undoable destructive actions, and to alert for uncommon irreversible ones. NN/g says to go to great lengths to provide undo. GNOME and David Platt (MSDN, 2005) agree.
  - Where undo fails: once data is committed externally, undo is no longer possible. That is why committed server deletes without recovery and money reversals keep their confirmation.
  - Accessibility: an undo notice must be announced to screen readers (WCAG 4.1.3 Status Messages, AA) and meet 2.2.1 Timing Adjustable (A; see SAF-10). Without that, a vanishing undo bar is less accessible than the confirmation it replaces.
- **Exceptions:** A server delete with no soft delete or deferred commit, and every reversal of a committed money record, keep their confirmation (SAF-05). The undo and confirmation lessons come from the same source and agree: reversibility decides.
- **How to apply:**
  - Make server deletes recoverable where the domain allows it (soft delete, a trash or archive with restore), so undo becomes possible.
  - Implement the snackbar once, in the shared notification component, with its timing and announcement rules built in.
  - For removals inside an unsaved draft, use undo or nothing; a modal confirmation for a change that is not even saved yet is the overuse SAF-05 warns about. Pick one behaviour and apply it to every editable list.
  - Where an inverse action already exists (move-back arrows in a two-list picker), keep it visible and put no question in front of the forward action.
- **How to check:** In code, reversible actions do not await a confirmation; the undo surface is a polite live region and its timing follows SAF-10. In the running UI, delete or archive an item, then undo it: the item returns where it was; the notice names where the item went and a screen reader announces it.

<a id="saf-10"></a>

### SAF-10 · Undo restores everything, keeps its time limit accessible, and may hold the commit

- **Rule:** An undo restores the complete prior state: every field, attachment, and the item's original position, with any totals recomputed. Prefer an undo that stays until dismissed, or a recovery path with no timer (a trash with restore). If the undo is time-limited, show how long it remains, meet WCAG 2.2.1, and keep the removal reversible another way after it expires. For an action that would be final once committed (sending a message, submitting a transfer), consider holding the commit for a few seconds while the undo is available. SRF-01, SAF-09 and FBK-06 point here for these criteria.
- **Research:** Partial
  - The hold is how Gmail works: Undo Send delays the send. Its default is 5 s, with options of 5, 10, 20 or 30 s, so the source's 2-3 s is shorter than any Gmail setting.
  - The countdown is contested: WCAG 2.2.1 (A) requires a time limit to be removable, adjustable to at least 10 times the default, or extendable after a warning of at least 20 seconds. A 4-10 s self-dismissing undo bar fails this even with a ring. Material 3 / Flutter stopped auto-dismissing snackbars that have an action.
  - Restore-everything is common sense, but no source states it.
  - 4.1.3 (AA) applies to the notice. For money transactions, 3.3.4 can be met by a confirmation instead, so a hold is optional.
- **Exceptions:** Whether to hold a server-committed, audit-logged transaction is a backend decision, not a UI one.
- **How to apply:**
  - When a removed row comes back, reinsert it at its original index with all its values, and recompute any running totals that depended on it.
  - Make a snackbar with Undo stay until dismissed, or offer a way to extend it; show the remaining time if it is timed.
  - Keep a second recovery path (trash, history, restore action) for after the snackbar has gone.
  - Where a commit is held, keep it pending for at least as long as the undo is visible.
- **How to check:** In code, the snackbar with an action does not auto-dismiss (or can be extended), and the restore path reinserts at the original index. In the running UI, remove an item with attachments from the middle of a list and undo: everything returns in place and totals update; wait past the undo and confirm the item can still be restored another way.

