# Multi-step flows & wizards

Part of the ux-guidelines skill · rule prefix `FLW` · each rule's Research line says how well published research backs it.

This chapter covers how a long task is cut into named steps, how the user sees where they are, which step comes first, how mistakes are fixed without starting over, how the user stays inside the flow, and what the top of the flow says about the thing being committed. It applies to checkouts, bookings, onboarding, sign-up and data-entry wizards alike; where a rule's form comes from inference rather than from a source, it says so.

## Rules

<a id="flw-01"></a>

### FLW-01 · Show where the user is, in words and in state

- **Rule:** In a multi-step flow, show the position as text (step n of N, with the current step's name). Give every step one of three distinct states, done, current or upcoming, and expose each state in text or programmatically, not only through colour or an icon. Keep some position cue visible on every step and at every width, including when steps are collapsed. Put the forward action only on the current step. Draw a step as locked only when it truly cannot be opened yet.
- **Research:** Partial
- **Exceptions:** A locked state applies only where a step really depends on earlier input. Where later steps can be opened freely, draw them as upcoming, not locked.
- **How to apply:**
  - Build the counter, the three states and a compact narrow-screen indicator into the shared stepper component, so every flow gets them at once. Screens do not add their own counters or progress bars.
  - Expose the states as text: visually hidden labels, and `aria-current="step"` on the current step.
  - Make clickable step markers real buttons with keyboard access.
  - In RTL locales, a horizontal indicator puts step 1 at the inline start (the right), uses logical properties only, and mirrors any directional arrow or chevron.
  - Do not prefix step titles with their number when the indicator already shows it; the number would appear twice.
- **How to check:** In code, the indicator lives in one shared component; the current step carries `aria-current="step"`; step markers are buttons; no step title starts with a step number. In the running UI, move through the flow at desktop and phone widths: the position text and the three states are always visible; a screen reader announces the step and its state; in an RTL locale the sequence runs right to left.

<a id="flw-02"></a>

### FLW-02 · Going back never costs the user their input

- **Rule:** Let the user return to any finished step from the progress indicator or the step itself, with everything they entered still there. When a step is finished, collapse it into a short read-only summary of its key values, bound to what was actually chosen (never a static label), with a clear way to reopen it for editing, instead of leaving the step's editable fields on screen. On a final review, each summary item leads back to the step it came from (an inference beyond the sources).
- **Research:** Supported
- **Exceptions:** None stated in the sources. In a read-only view of a finished record, summaries have nothing to edit.
- **How to apply:**
  - Keep each step's state alive when it collapses: hide the step's content rather than destroying and recreating it, and keep its values in state that survives navigation between steps.
  - Have every step that can collapse provide a summary of the values a reader needs to recognise it (payer or customer, method, total, number of items), bound to the step's data.
  - Give the summary an explicit edit affordance: an Edit link, or a clickable header announced as a button.
  - Prefer collapsed summaries over a separate hand-built review list; where a final review step exists, link each item back to its step.
  - Make the browser Back button move between steps (one history entry per step) or warn before it leaves the flow (SAF-03).
- **How to check:** In code, steps are hidden rather than destroyed on collapse; each collapsible step returns at least one summary value read from its data. In the running UI, fill step 1, move on, reopen step 1: everything is still there; collapse a step and read its summary: it shows the actual values; press the browser Back button mid-flow: no work is lost.

<a id="flw-03"></a>

### FLW-03 · Name every step with a short noun

- **Rule:** Give each step a short, plain title that says what the step asks for (Contact, Delivery, Payment), and show it with the step's marker as well as on the step itself, so the user can see what is coming and not only its number. Mark optional steps as optional.
- **Research:** Supported
- **Exceptions:** When users already know an established name for a step (from a paper form, a regulation or an earlier version of the product), keeping that name can matter more than brevity (inference).
- **How to apply:**
  - Prefer a noun phrase of about one to three words that names what the step asks for; do not repeat the name of the whole flow in each step.
  - Do not prefix the title with its step number (FLW-01).
  - Keep translated titles short enough to share a collapsed header with the step's summary, and check the longest locale.
  - Show the name in the compact narrow-screen indicator too.
- **How to check:** Judgement. In the running UI, read the step names alone, in order: they predict what each step asks for, and optional steps say so.

<a id="flw-04"></a>

### FLW-04 · Put what the user came to do first

- **Rule:** Order a flow so that the step that delivers the user's goal comes before administrative, registration or optional data requests, as long as nothing asked later would invalidate what was entered earlier. Inside a step, put the deciding fields first and notes and optional fields last. When administrative fields are filled with defaults so they do not block the flow, default only values that are safe to assume, never a money amount, and keep every defaulted value visible so a wrong default gets noticed.
- **Research:** Partial
- **Exceptions:** When an established flow's order is familiar to its users, reordering it has a retraining cost; weigh that before changing it (inference). A step that later steps depend on (choosing the customer before their open invoices) has to come first.
- **How to apply:**
  - In consumer onboarding, deliver the core value before asking for an account (see FLW-05 and FLW-08).
  - In a new data-entry flow, put the step the user came for first and optional input last.
  - Seed ids and dates from settings or context (today's date for a new record, the user's default location or account) where that is what users would pick anyway. Leave money amounts and anything the user must decide empty: an empty required field is the signal, and the submit check names what is missing.
  - Keep defaulted and required fields visible even when their section is collapsed (FLW-09).
- **How to check:** In code, no money amount is given a default value; defaulted fields appear in the flow's visible summary or header. Step order is a judgement call: in the running UI, count the fields a user must fill before reaching the step they came for.

<a id="flw-05"></a>

### FLW-05 · Keep the user inside the flow

- **Rule:** Do not put a prerequisite that the task itself does not need in front of the main task: let people buy as a guest by default with sign-in as a secondary link, do not make a password the gate to paying for returning users, and offer account creation after success (FLW-08). When the task does need a related record (a customer, a supplier, an address), let the user create it without leaving the flow. When the goal is blocked only temporarily, let the user proceed now with the delay stated, rather than sending them away to come back later. When a prerequisite cannot be met inside the flow, say so on entry, before any work, and name where to fix it.
- **Research:** Partial
- **Exceptions:** Sign-in is legitimate where the product requires an identity (internal tools, account-bound services). Proceeding with a stated consequence applies only where the business rule allows it; a hard rule still refuses, and the submit check stays the gate. A related record the task genuinely needs (a payer on a receipt) is not an unneeded gate; creating it in-flow is an inference.
- **How to apply:**
  - In checkout, make guest the default path and sign-in a secondary link; offer account creation on the confirmation (FLW-08).
  - Add an add-new option to the shared picker components (customer, supplier, address) rather than hand-building one next to a picker on one screen. A nested dialog keeps the flow's data and returns focus to the picker when it closes (WCAG 2.4.3).
  - Seed defaults that usually satisfy a prerequisite (FLW-04).
  - When a prerequisite can be met only outside the flow (a setting nobody has configured), check it when the flow opens, say what is missing and where to fix it, and do not let the user fill in the flow first.
  - Where a partial result is allowed, do what can be done, then say clearly what was left out and why.
  - When the final submit is refused, name what is missing and how to fix it (FBK-08).
- **How to check:** Judgement for most of it. In code, no screen hand-builds an add-new control beside a shared picker, and an entry check runs before the form for prerequisites that can only be fixed elsewhere. In the running UI, start the flow as a new user or with a missing related record: you can finish without leaving, or you are told on entry what to fix.

<a id="flw-06"></a>

### FLW-06 · Split by structure; keep short content on one screen

- **Rule:** Choose between one screen and several steps by the content's structure: distinct stages become steps; one header plus one working area stays on one screen; a short form stays on one screen. Length is only a secondary hint: when a form runs to several screens of scrolling, splitting it into a few steps (each about one viewport, as the source suggests) can help. Cut unneeded fields before restructuring.
- **Research:** Partial
- **Exceptions:** Short forms stay on one screen. Frequent expert users may be better served by one dense screen than by a wizard.
- **How to apply:**
  - Decide the surface by structure first: a stepped wizard for distinct stages, a single screen with a header and a working area for one-record-plus-lines tasks, a side panel or dialog for editing one record from a list.
  - Remove fields that are not needed before adding steps.
  - When a single-screen form grows past about two viewports, revisit the surface choice rather than adding an in-page section index as a patch.
- **How to check:** Judgement. Count the fields and the steps; check whether each step is a real stage of the task rather than an arbitrary cut.

<a id="flw-07"></a>

### FLW-07 · One decision group per step, and the title says what it needs

- **Rule:** Give each step one clear task, stated briefly; where a hint is needed, it points the way without doing the work. For first-time guided flows (onboarding, setup), one decision per screen works well. For repeat data entry, use one logical decision group per step, with the step title as its instruction, rather than one field per screen. Keep any intro before the first interaction short: a one-line opener, a short list of what the user will get or need, and a time estimate.
- **Research:** Partial
- **Exceptions:** The hint idea is about learning products and carries over to other products only as short help text.
- **How to apply:**
  - Match the granularity to the audience: one decision per screen for first-time guided flows; one decision group per step for repeat work.
  - Use the step's noun title (FLW-03) as its instruction; add a one-line instruction only where the task is not obvious from the title.
  - Group a step's fields so the group's purpose is announced (for example `fieldset` with `legend`, or `role="group"` with a label).
  - Keep any instruction to one line, wrapping rather than truncating in longer locales. In Hebrew and Arabic, prefer an impersonal or gender-neutral instruction over a masculine imperative.
- **How to check:** Judgement. In the running UI, read each step's title and first line: they say what the step needs; a screen reader announces each group of fields with its purpose; no step opens with paragraphs before the first field.

<a id="flw-08"></a>

### FLW-08 · Keep optional extras out of the task form

- **Rule:** Keep optional commitments (creating an account, saving details, saving as a template, remembering filters) out of the form that does the task. Offer them only after the task has succeeded, clearly marked optional, with any opt-in defaulting to off. How a success state presents these offers is owned by FBK-05.
- **Research:** Supported
- **Exceptions:** None stated in the sources. A follow-up that always has to happen (printing a required receipt) can run automatically after success; it is not an optional extra (FBK-05).
- **How to apply:**
  - Move optional checkboxes and fields out of the task form and onto the completion state, reusing what the user already entered (the email for an account, the entered filters for a saved view).
  - Ask for at most one extra field, and always offer a plain decline (FBK-05).
  - Default every opt-in to off.
- **How to check:** In code, the task form has no optional account, save-as-template or remember-me fields; opt-ins default to off. In the running UI, complete the task without touching any optional offer: nothing extra was required.

<a id="flw-09"></a>

### FLW-09 · Show what is being committed at the top

- **Rule:** Show the subject of the transaction at the top of the flow: what is being bought, booked or recorded (product, variant, quantity and price in a checkout; customer, record type, date and key identifiers in a data-entry wizard). Keep that summary visible while the detailed fields below are collapsed, include every defaulted value so it can be checked, and show a required field that is still empty as missing rather than leaving it out.
- **Research:** Not checked
- **Exceptions:** Show only data the record actually carries; do not add a datum to the header that the transaction does not have. In a read-only view there is nothing left to fill.
- **How to apply:**
  - Use one shared header or summary component for flows, fed from the live values so it follows edits; screens do not build their own summary strips.
  - In a flow whose administrative fields sit in a collapsible section, show each required or defaulted field in the header.
  - Give the shared header a missing state for an empty required field (a visible placeholder with text, not colour alone), instead of dropping the item.
- **How to check:** In code, the header is computed from the flow's live state and includes every required or defaulted field. In the running UI, collapse the details and read the header: it says what is being committed, shows the defaults, and marks anything still missing.

