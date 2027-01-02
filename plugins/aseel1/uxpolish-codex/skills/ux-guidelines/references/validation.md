# Validation & error recovery

Part of the ux-guidelines skill · rule prefix `VAL` · each rule's Research line says how well published research backs it.

This chapter covers when a field is checked, where and how an error shows, how it clears, how errors are worded, how to prevent them in the first place, and what the user gets back after a failed save or submit. Most of these rules are best implemented once, in the shared form, field and dialog components, so every screen behaves the same way.

## Rules

<a id="val-01"></a>

### VAL-01 · The error lives on the field

- **Rule:** Show a field-level error at the field that caused it, as text plus a visual cue, and let it wait there: while the user moves between fields, do not pull focus back to a field that turned red, and do not block work on other fields. Do not also answer an input fault with a modal dialog. After a blocked submit, moving the user to the problem is VAL-04; on long forms an error summary at the top that links to each field complements the inline errors and never replaces them.
- **Research:** Partial
- **Exceptions:** A check with no single field to mark (a cross-field total that does not balance, an empty selection list, a missing configuration) goes to the error summary or to a dialog that names the fix (VAL-06).
- **How to apply:** Make the shared field component render its error message as persistent text under the field, linked with aria-describedby and flagged with aria-invalid. Keep dialogs for business-rule refusals and server failures, and never fire one for a fault a field already shows. For long forms and multi-section pages, add an error summary component that lists each problem as a link to its field.
- **How to check:** Submit a form with one invalid field: the message is visible at the field without hovering or focusing it, and no modal appears for it. Leave a field invalid and move on: focus is not pulled back. On a long form, each summary link moves focus to its field.

<a id="val-02"></a>

### VAL-02 · Show late, clear early

- **Rule:** Do not mark a field invalid while it is being typed for the first time. Check it when focus leaves it, and check every field again on submit. Once a field shows an error, re-check it on each change and clear the error the moment the value becomes valid. An empty required field that the user merely tabbed through is not an error until submit.
- **Research:** Supported
- **Exceptions:** Per-keystroke masking, digit restriction and grouping are formatting, not error display, and may run while typing. Fixed-length values may be checked as soon as they reach full length (VAL-10).
- **How to apply:** Put the timing in the shared form layer or field component (many form libraries offer validate-on-blur plus revalidate-on-change once a field is invalid). Watch two common traps: a text field that commits its value on every keystroke while validation runs on every value change (errors appear mid-typing), and a component that resets its validity on focus (the error disappears before anything is fixed). Never run validation when a form opens.
- **How to check:** Open a fresh form: no errors show. Type a partial value: no error until you leave the field. Fix an invalid field: the error clears on the fixing keystroke. Focus an invalid field without changing it: the error stays.

<a id="val-03"></a>

### VAL-03 · A failed save loses nothing

- **Rule:** When a save or submit fails (a server-side validation, a network error, a declined payment), retain fields safe to keep, respect provider restrictions, return the buttons to their normal state for a definite failure, and show one message that says why it failed and what to do - persistently, at the field, near the action or in a dialog, never as a toast that vanishes. The user fixes and retries without retyping.
- **Research:** Supported
- **Exceptions:** Fields that security rules require you to clear (a password, a card security code) may be cleared, with the message saying so.
- **How to apply:** Handle failure once in the shared submit flow: on failure, do not reset the form, close the panel or dialog, clear a list or navigate away; re-enable the buttons in a finally block (ACT-05). Make sure a save function signals failure (it throws or returns an error) rather than resolving as if it succeeded, or the shared flow will close the form. Show the server's message through one channel only, so the same error does not appear twice. Protect unsaved work with a leave-page warning.
- **How to check:** Force a server error on submit: every value remains, the buttons are enabled again, exactly one message explains the failure, and the screen does not close or navigate.

<a id="val-04"></a>

### VAL-04 · Take the user to the problem

- **Rule:** After a submit, Next or Save is blocked, bring the user to the first thing to fix: move focus to the first invalid field (scrolling it into view and expanding any collapsed section or step that holds it), or to an error summary that links to each field. When a dialog explains the block, make the action that leads to the fix its primary button (*Go to payment details*, *Try again*) rather than offering only OK.
- **Research:** Supported
- **Exceptions:** A problem the user cannot fix on this screen (a setting only an administrator can change) has no field to go to; the message names where the fix lives instead (VAL-06).
- **How to apply:** Build the focus move into the shared form, stepper and panel components, not into individual screens: on a blocked submit, expand the section or step that holds the first error, render it, then focus the field. Give the validation dialog component an optional primary action that opens the step or section to fix.
- **How to check:** Submit an incomplete form using only the keyboard: focus lands on the first invalid field or on the error summary, collapsed sections holding errors open, and a screen reader announces the error.

<a id="val-05"></a>

### VAL-05 · Do not hide a required choice in a closed control

- **Rule:** Keep required and consequential choices in the natural reading path before the primary action, not inside a closed control. Show a small, fixed option set as visible options (SEL-03), keep required fields out of collapsed sections, and keep a consequential default visible or repeat it before commit (SEL-01).
- **Research:** Partial
- **Exceptions:** Collapsing optional fields that most users do not need is fine. A defaulted value is not exempt: users submit a preselected value they never looked at, so a consequential default stays visible or is shown again before commit.
- **How to apply:** If a design collapses a section that holds required fields (a document header, an address block), open it when the form loads incomplete and summarise its values in the collapsed header once filled (NAV-04, FLW-09). Mark required fields before submit (FRM-02).
- **How to check:** Load an incomplete form: every required field is visible without opening anything, and consequential defaults are visible on the commit or review screen.

<a id="val-06"></a>

### VAL-06 · Say what is wrong, what to do, and where

- **Rule:** Word an error as an instruction: what is wrong, what to do and where to do it (*Enter an email address in the format name, then an at sign, then the domain*, *Choose a size*), rather than a bare verdict such as Invalid, Wrong or a generic Required. Mention what is already fine only when that helps the user find the problem.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Replace the component library's default validation messages, which are usually generic verdicts, once at the design-system level with instruction-style text for each rule type, and let field-specific messages name the field. In gendered languages use a neutral form; in Hebrew, יש ל plus an infinitive addresses everyone (WRD-02). Keep each message to one sentence so translations still fit the space. For a problem fixed elsewhere, name the screen or setting where the fix lives.
- **How to check:** Read every error message: each one contains an action and, where one exists, the field, step or screen. Search the strings for bare verdicts (invalid, wrong, error, required) used alone.

<a id="val-07"></a>

### VAL-07 · Warnings are not errors

- **Rule:** Keep an expected, recoverable issue that the user may continue past (a soft limit, missing optional data, an unusual but allowed value, a possible duplicate) visibly apart from a blocking error: a warning treatment (amber, a warning icon and wording) that lets the flow continue, versus the error treatment (red, an error icon) that blocks. Keep red for blocking errors and destructive actions, and never soften a real blocking error into a warning look.
- **Research:** Partial
- **Exceptions:** An invalid field always uses the error treatment; there is no amber state for a field that blocks submission.
- **How to apply:** Give the design system a warning colour token and a warning banner or inline-message component with an icon and text, passing contrast in every theme. For a non-blocking check, either inform and continue, or ask whether to continue with outcome-labelled buttons (ACT-07); for a blocking check, show the error and stop.
- **How to check:** A soft check never blocks once the user chooses to continue. Warning messages carry an icon or word as well as colour and pass contrast in every theme. No blocking error is styled amber.

<a id="val-08"></a>

### VAL-08 · Colour plus icon plus text, from the shared styling

- **Rule:** Show an invalid field with the error colour together with an icon and a text message that is visible without hover or focus - never colour alone and never a neutral grey. Apply the same treatment everywhere, including inside data-grid cells, from one shared style and one error colour; extra cues at the field (a tinted label, the message directly beneath) are added consistently for every form, not per screen.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Define one error colour token and one invalid-field treatment in the design system, and let the field component render the icon and message. Check data-grid cells separately: some grid libraries hide the invalid icon or show the message only on hover, which leaves a broken cell signalled by colour alone. Set aria-invalid and link the message with aria-describedby.
- **How to check:** Take a greyscale screenshot of a form with errors: each error is still identifiable. The message is visible without focusing the field. Fields and grid cells use the same red. aria-invalid is set on invalid fields.

<a id="val-09"></a>

### VAL-09 · Calm error text

- **Rule:** Let colour and the icon carry severity. Write error text in sentence case at the normal size, without all capitals, enlarged type or exclamation marks, and without stacking severity words in front of the message.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** Style error messages once, globally, so screens cannot enlarge or restyle them. Ban exclamation marks and uppercase transforms on error text in the content guidelines. In a dialog already titled with a severity word, do not open the body with the same word (WRD-07).
- **How to check:** No error string contains an exclamation mark or markup; no style applies an uppercase transform or an enlarged size to error text.

<a id="val-10"></a>

### VAL-10 · Check digits wait for the whole number

- **Rule:** For a number verified by a check digit (a payment card, a national ID, an IBAN or other bank account number), run the checksum only when the full length has been entered or the field is left; restricting input to digits, masking and grouping may run on every keystroke. If legitimate numbers might fail your check (rules that vary by issuer or bank), warn and let the user continue rather than block.
- **Research:** Supported
- **Exceptions:** none stated.
- **How to apply:** Implement each checksum once in a shared helper. Pad to the full length before computing where the format allows shorter values. Keep numbers that can start with zero as strings, never as numeric fields that drop the zeros. Never attach a checksum to a field that validates on every keystroke.
- **How to check:** Type a valid number digit by digit: no error appears before the last digit. Leading zeros survive saving. A number that fails a soft check can still be submitted after a warning.

<a id="val-11"></a>

### VAL-11 · The failed item stays findable

- **Rule:** When an action on one item fails (sending a message, saving a row, flipping a toggle), show the failure on or beside that item - still visible and identifiable, with the error cue and an inline retry - rather than only in a detached message that disappears. If the item was updated optimistically, mark it failed or roll it back when the server refuses. For money and other irreversible actions, never show the item as done before the server confirms.
- **Research:** Partial
- **Exceptions:** Money documents, payments and server-numbered records are never shown as completed before the server answers; the optimistic pattern is for low-risk actions only (ACT-05).
- **How to apply:** Give the shared list and grid components pending, failed and retry states for rows, so screens do not invent their own. Show the failure once: the item's own state, plus at most one message. When the screen itself refuses an item before calling the server, name that item in the message.
- **How to check:** Simulate a failure on a row action: the row stays, is marked failed and offers a retry. For a payment or money record, nothing is shown as done before the server confirms.

<a id="val-12"></a>

### VAL-12 · Fields that share a domain

- **Rule:** When adding a field, test its label for a second reading, consider how a wrong answer in it could change what users enter in the neighbouring fields, and question whether an optional field is needed at all (FRM-06). Where two fields of the same kind sit near each other (company and bank, payer and account holder, billing and shipping), label them so they cannot be confused.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** Watch real users fill new forms and note every misread label; a quick label-comprehension test catches most second readings. Any advice on field order is an inference; the evidence is about labels and optional fields.
- **How to check:** Judgement, from usability sessions: no field is routinely filled with data meant for its neighbour.

<a id="val-13"></a>

### VAL-13 · Decide success marks once, for every form

- **Rule:** A small success mark at the end edge of a correctly completed field is optional. Decide it once in the design system rather than per form; if adopted, limit it to fields whose validity is not obvious (a check-digit number, an available username, an account lookup) and give it a non-colour cue.
- **Research:** Partial
- **Exceptions:** none stated.
- **How to apply:** If the team adopts success marks, make them a property of the field component, off by default and enabled only for complex fields, so forms stay consistent.
- **How to check:** Success marks appear the same way across forms, only on complex fields, and include a non-colour cue.

