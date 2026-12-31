# Commerce & persuasion

Part of the ux-guidelines skill · rule prefix `COM` · each rule's Research line says how well published research backs it.

This chapter covers stores, booking and subscription products: product imagery, honest prices and reference prices, ratings and scarcity, trust signals, landing-page heroes, sign-up timing and guest checkout, plans, paywalls, trials and cancel flows, and gamified retention. Mechanics owned by other chapters are pointed to from the rules: all-in totals and breakdowns (TOT-01, TOT-02, TOT-08, TOT-09), add-to-cart feedback (FBK-06, FBK-07), product facts and fit verdicts (DAT-06, DAT-07), sold-out items (STA-07, WRD-05), checkout fields (FRM-06) and persuasive price formatting (NUM-13).

## Rules

<a id="com-01"></a>

### COM-01 · The all-in price first; no gain from late disclosure

- **Rule:** Show the price people will actually pay, including every mandatory fee, tax or charge already known, from the first place a price appears (list card, map pin, product page), and keep that figure through checkout. A charge that depends on later input (shipping to an address) appears from the step that supplies that input, with its rule visible before it (free over a threshold, from a minimum). Treat any pattern whose gain comes from showing a mandatory amount late as a defect, and possibly a consumer-protection breach, not a win.
- **Research:** Supported
- **Exceptions:** None stated. A value the server assigns only on submit (an order number) is not an amount. An optional extra the user adds is not a mandatory fee, but its price shows before it is added (inference).
- **How to apply:** Compute the displayed and the charged price from one source (TOT-02); include mandatory fees in the first price shown (TOT-01); lead with the total and show nightly or monthly rates as secondary text (TOT-08); make any breakdown add up to the total already shown, with mandatory parts merged or marked as included (TOT-09). Review proposed experiments for gains that come from moving a fee later.
- **How to check:** In the running product, the first price shown for a selection equals the amount on the final pay button for the same selection, and no mandatory fee line appears for the first time at the last step.

<a id="com-02"></a>

### COM-02 · Vary the promotion, never the facts

- **Rule:** You may vary how an item is promoted per audience or per person: which image leads, which benefit is highlighted, what is shown first. Keep the facts identical for everyone who sees the item: price, terms, availability, the label for a given function, status wording. Prefer giving people control over arrangement (favourites, order, saved filters) to guessing for them.
- **Research:** Partial
- **Exceptions:** Language, region, currency and reading direction are localisation, not personalisation. Differences driven by permissions are access, not presentation.
- **How to apply:** Keep the facts in one source that every variant reads; limit experiments and personalisation to imagery, ordering and emphasis; record which variant a person saw so support sees the same screen.
- **How to check:** Branches on user, segment or experiment change only imagery, order or emphasis, never a price, a term, the caption of a field or a status text.

<a id="com-03"></a>

### COM-03 · A still, real hero

- **Rule:** Give a landing, home or overview screen one focal block that stays still and shows real content: a real product with its price, options and main action, a real listing, real figures, rather than only a slogan. Never auto-rotate content the user is expected to read or tap; keep secondary items visible as a row the user scrolls.
- **Research:** Supported
- **Exceptions:** A carousel or gallery the user drives, with a position indicator, is fine. In right-to-left layouts its swipe and arrow direction are reversed (not checked against a source).
- **How to apply:** Build the hero component without autoplay (or with autoplay off by default and a pause control), feed it real catalogue data, and put further items in a swipeable row that shows a cut item at its end (MOB-10). The general no-auto-motion rule is SRF-01.
- **How to check:** No timer drives a visible content swap; any auto-advancing or auto-refreshing region has a pause or rate control; the first screen shows a real item with its price and main action.

<a id="com-04"></a>

### COM-04 · Only true persuasion signals; honest ratings

- **Rule:** Show scarcity or urgency only when it is real: an actual stock count, a real deadline, never a fake countdown or an invented low-stock label. A few genuinely sold-out variants can stay visible as a demand signal, paired with reassurance about returns or back-ordering. In ratings, keep mildly critical reviews visible by default and do not chase or display a perfect score built on generic praise.
- **Research:** Supported
- **Exceptions:** None stated.
- **How to apply:** Drive stock labels and timers from inventory and real end dates on the server, and remove the label when the condition ends. Show the rating distribution and a helpful critical review beside the average, and never filter reviews by score. Keep sold-out variants findable and marked (STA-07), worded with the way forward (WRD-05).
- **How to check:** Every scarcity or countdown text traces to a real stock count or end date in the data; reloading after a deadline does not restart a timer; the default review list includes low-star reviews.

<a id="com-05"></a>

### COM-05 · Proof at the decision point

- **Rule:** When trust is the main hesitation, put the proof beside each action it supports: security cues next to the card fields, a rating or a named person with a reply time next to a contact or booking action, warranty, returns and delivery terms next to add-to-cart and the final call to action. The sources also put proof on the first screen and make the headline a promise that answers the buyer's biggest fear rather than a slogan; those two parts are opinion, so test them rather than assume them.
- **Research:** Partial
- **Exceptions:** Well-known brands need fewer cues (Baymard). Placeholder or invented proof (made-up ratings, stock avatars) is worse than none (COM-04).
- **How to apply:** Make proof a slot in the shared product, checkout and contact components so it sits beside the action on every page; show real figures with their basis (number of reviews, source, date). A one-line reassurance under a paid commit is WRD-08.
- **How to check:** The payment step shows security cues next to the card fields; every rating shown has a review count and a source; no placeholder testimonial or avatar ships.

<a id="com-06"></a>

### COM-06 · Value before sign-up

- **Rule:** Let people browse, try or finish their first task before asking for an account. Ask for sign-up right after a small success, framed as keeping what they already earned (progress, a streak, saved items, an order's tracking), with a plain way to decline (SAF-06). Guest checkout is COM-12.
- **Research:** Supported
- **Exceptions:** Highly personal services (banking, health records) and products whose core value is the account itself may require sign-in first (NN/g).
- **How to apply:** Keep anonymous progress on the device or in a temporary account and carry it over on sign-up; show the prompt after the first success, naming what is kept; let declining keep the person working.
- **How to check:** A new user reaches the first value without creating an account; the sign-up prompt names what is kept and has a plain decline.

<a id="com-07"></a>

### COM-07 · Plans, paywalls and trials

- **Rule:** Keep a plan offer small enough to compare at a glance: one plan with a billing-period switch when the period is the only real choice, about three when the alternatives genuinely differ. Avoid a large tier grid or a comparison table when one offer will do; treat about three as a heuristic, not a limit. Before a trial turns into a paid plan, state the charge date and amount up front, and send a reminder before charging.
- **Research:** Partial
- **Exceptions:** None stated. Business products whose buyers genuinely compare features may need a comparison table, ideally one link away from the plan cards (inference).
- **How to apply:** Show each plan's price as it is billed (the yearly total, not only a per-week figure; TOT-08); claim a saving only from real figures (COM-11); add a no-charge-today line only when it is true (WRD-08); give the decline a plain, real button (SAF-06). Make the reminder a system feature: a scheduled message with the date, the amount and a working cancel link.
- **How to check:** The paywall shows one plan with a period switch or about three plans; the trial screen names the charge date and amount; a reminder with a cancel link is scheduled before the first charge.

<a id="com-08"></a>

### COM-08 · The image is the product

- **Rule:** On a listing or product page, treat the main image as the product itself: give it most of the card, lay secondary controls (badge, favourite, carousel dots) over it, and provide enough resolution and zoom on the product page. For rooms and spaces, a practitioner's rule of thumb is to shoot from a corner showing two walls, at about chest height, facing the light.
- **Research:** Supported
- **Exceptions:** None stated. Items chosen by specification rather than looks (parts, cables) may lead with their key facts instead (DAT-06; inference).
- **How to apply:** Set an image ratio and a minimum resolution in the shared product card and gallery; give overlaid controls a scrim or backing so they stay legible on any photo (CLR-12) and a full touch target (MOB-02); describe the product in alt text.
- **How to check:** Product images meet the minimum resolution and offer zoom; overlaid controls stay readable on the brightest image (PRC-05) and have accessible names.

<a id="com-09"></a>

### COM-09 · Confirm an add in place, without upsell inside

- **Rule:** After add-to-cart, prefer a persistent, non-modal confirmation that shows only the item just added and the way on (view cart, checkout, keep shopping). Do not put related-item or complete-the-set rows inside it; offer related items on the page or after checkout, clearly apart from the cart. The in-place mechanics are FBK-06 and FBK-07.
- **Research:** Contested
- **Exceptions:** A required accessory the item cannot work without (a charger that is not included) may be mentioned as information, not as a sales row (inference).
- **How to apply:** Build the add-to-cart confirmation once (a mini-cart or slide-in panel) and keep cross-sell out of it; place recommendations on the product page or the order confirmation.
- **How to check:** The confirmation after an add shows the added item, the updated count or total, and the next actions, and nothing else.

<a id="com-10"></a>

### COM-10 · Gamified comparison and lapse penalties

- **Rule:** Do not rank newcomers against people with years of history, such as global all-time leaderboards; small cohorts of similar users that reset periodically are a different case. Build forgiveness into any rule that punishes a lapse (for example one automatic free skip per period) and show the allowance remaining.
- **Research:** Partial
- **Exceptions:** None stated. Products where users opt into competition (games, sport) may rank them openly (inference).
- **How to apply:** Show progress against the person's own history first; if you compare people, use small, similar, periodically reset cohorts; show the remaining allowance beside the streak (the remaining-allowance point of TOT-03).
- **How to check:** There is no default global all-time ranking, and any streak or lapse rule shows its forgiveness allowance and how much is left.

<a id="com-11"></a>

### COM-11 · Honest reference prices

- **Rule:** Show a was-price, a struck-through price or a saving claim only when the reference is a real price the item was sold at (in the EU, the lowest price in at least the previous 30 days). State the difference as a figure (the amount saved) rather than leaving people to subtract, and add one small line that names the basis (lowest price in the last 30 days, the monthly price times twelve). The general rule for reference values beside an amount is TOT-07.
- **Research:** Supported
- **Exceptions:** An item with no meaningful prior price does not get an invented one.
- **How to apply:** Store price history and compute the reference from it on the server; never derive a was-price as a factor of the current price. Give the struck-through price an accessible label that says it is the previous price, since strike-through alone is usually not announced. Render both prices through the formatter (NUM-07).
- **How to check:** Every reference price traces to a stored historical price, or to a stated computation from real prices; no was-price is a constant or a multiple of the current price; a screen reader announces both prices with their roles.

<a id="com-12"></a>

### COM-12 · Guest checkout by default

- **Rule:** Do not put an account wall in front of a purchase or a booking. Make continuing as a guest the primary path and signing in a secondary one, ask only for what the order needs (FRM-06), and offer to create an account after the order, prefilled from it. Say plainly that no account is needed, and state in one line what signing in gives.
- **Research:** Supported for guest checkout
- **Exceptions:** Products where the account is the service, purchases that legally require identity checks (inference), and NN/g's highly personal services (COM-06).
- **How to apply:** Collect only what fulfilment needs (an e-mail for the receipt, the delivery address); keep the guest order so a post-order sign-up can attach it; keep sign-in one tap away for returning customers. Give the guest path the primary style (ACT-10) and the reassurance line beside it (WRD-08).
- **How to check:** A first-time buyer can complete an order without creating an account; the guest path is the visually primary option; the account offer comes after the order and keeps that order.

<a id="com-13"></a>

### COM-13 · Leaving as easy as joining

- **Rule:** Make cancelling a subscription or membership as short and as visible as signing up: the same number of steps or fewer, reachable where the subscription is managed, with neutral labels for keeping and cancelling on buttons of equal weight, at most one retention offer or confirmation, and no loop back. State what happens on cancel: until when access lasts, and whether a refund applies.
- **Research:** Supported
- **Exceptions:** None stated. A single retention offer shown once is acceptable when declining it takes one plain click (inference from the ask-at-most-once rule, SAF-05).
- **How to apply:** Put cancel beside the plan details in account settings, with the same visual weight as changing plan; build it from the shared confirmation component with outcome labels (SAF-02) and one step; send a confirmation of the cancellation with the end date. The general exit rules are SAF-06 and ACT-03, equal-weight choices ACT-15, and the wording WRD-01.
- **How to check:** Count the steps to subscribe and to cancel: cancelling takes no more. The cancel entry is visible on the subscription page without searching help; its labels are neutral; no more than one interstitial stands before the cancellation completes; a confirmation with the end date is sent.

<a id="com-14"></a>

### COM-14 · Quick add requires a resolved variant

- **Rule:** A quick-add control should act on an identifiable available SKU. If a personal choice is missing, open the store’s existing option picker. Keep the displayed price and selected image consistent with the choice.
- **Research:** Practice guidance derived from SEL-01, SEL-09, COM-08. No independent outcome estimate.
- **Exceptions:** A single available SKU or an explicitly chosen variant can go straight to the bag.
- **How to check:** Try a multi-shade item without a choice and one with a saved choice. Compare the selected SKU, visible price and cart line.

<a id="com-15"></a>

### COM-15 · Preserve compatible choices when variants change

- **Rule:** When a parent option changes, recompute valid combinations. Preserve valid selections. Explain any cleared choice. Bind the CTA, stock, price and image to the latest resolved combination. Ignore stale results.
- **Research:** Practice guidance derived from SEL-08, SEL-09, STA-06. No independent outcome estimate.
- **Exceptions:** Static independent options need no network handling. Never invent a request layer.
- **How to check:** Resolve a slow first request after a fast second one. Only the current color and size can be added.

<a id="com-16"></a>

### COM-16 · Explain stock and quantity limits and restore rejected edits

- **Rule:** Account for units of the same variant already in the bag. On a rejected update restore the authoritative count and total, keep the buyer in context and show a persistent reason.
- **Research:** Practice guidance derived from ACT-05, FBK-07, FBK-11, TOT-06. No independent outcome estimate.
- **Exceptions:** Backorders, bundles, preorders and per-customer caps follow store policy. Unknown stock must not be treated as zero.
- **How to check:** With two units available, add a third. The bag must not show three confirmed units. Then change another variant independently.

<a id="com-17"></a>

### COM-17 · Protect totals during recalculation

- **Rule:** When quantity, coupon or shipping changes, mark provisional values as updating. Commit the latest valid quote consistently across summary, sticky bar and payment request. Require review of a materially changed payable amount.
- **Research:** Practice guidance derived from TOT-01, TOT-02, TOT-06, TOT-09. No independent outcome estimate.
- **Exceptions:** Before the address is known a clearly labeled shipping estimate may be appropriate. Preserve an existing provider-controlled final review.
- **How to check:** Change delivery twice or remove a discount during refresh. Compare the displayed amount and submitted amount for the same quote.

<a id="com-18"></a>

### COM-18 · Separate a decline from an unresolved payment

- **Rule:** A known decline can return to editing. If a request may have reached the provider but the result is unknown, preserve order context and show a safe way to check status. Avoid success, failure or a new charge until reconciled.
- **Research:** Practice guidance derived from ACT-05, FBK-02, FBK-13, VAL-03. No independent outcome estimate.
- **Exceptions:** Follow the provider’s actual states, including redirect, authorization, challenge or asynchronous capture. If status lookup is absent, flag the missing integration and use an existing support path.
- **How to check:** Simulate a definite decline, a disconnected response and a malformed response. Only the confirmed decline offers an immediate fresh attempt. Retain only safe fields.

<a id="com-19"></a>

### COM-19 · Keep completion stable after a confirmed order

- **Rule:** After authoritative success, replace the active payment action with a receipt or order summary. A repeated click must not create another order. Treat cross-tab and reload protection as a backend concern to verify.
- **Research:** Practice guidance derived from FBK-01, FBK-02, FBK-05, ACT-05. No independent outcome estimate.
- **Exceptions:** An explicit new purchase or reorder is a separate user action. An authorization alone may not mean payment is complete.
- **How to check:** Repeat submit after success. In a safe test environment revisit confirmation and check that no additional order request fires. Never infer server-side duplicate protection from a disabled button.

<a id="com-20"></a>

### COM-20 · Synchronize product media with selected options and confirmed lines

- **Rule:** Resolve the visible selection from the catalog using stable option IDs. Switch the main image and available gallery sources as soon as the image-bearing option changes. This can precede a complete SKU. Use the confirmed SKU for each cart and checkout line. Update the selected thumbnail, zoom, responsive sources and image descriptions together. Preserve unrelated gallery views where compatible.
- **Research:** Practice guidance extending COM-08, COM-14, COM-15 and SEL-06. No independent outcome estimate.
- **Exceptions:** Size-only changes can share imagery. For an intentionally tintable illustration, use its existing color mapping on the product layer. Never recolor a real photograph or invent packaging. Without a matching asset, use an approved neutral fallback or identify the actual illustration and selected option separately. Report missing assets. Ignore obsolete image responses.
- **How to check:** Choose a different available option by stable name or ID. Verify the rendered image or fill, then inspect the confirmation, bag and checkout. Change the selection again and verify the prior line keeps its own media. Exercise a missing asset and rapid changes. A new label alone cannot verify an image change.

<a id="com-21"></a>

### COM-21 · Require a verified basis for each commercial claim

- **Rule:** Trace a factual promise to an approved product record, policy, configuration or confirmed service response. Derive figures only from verified inputs of known meaning and scope. Preserve qualifications. Keep a conflict visible to the owner and continue independent improvements. Never infer that an unpriced option is free, that a second price was a prior price or that order acceptance means dispatch.
- **Research:** Practice guidance combining COM-01, COM-04, COM-11, TOT-02 and FBK-02. No independent outcome estimate.
- **Exceptions:** Explicitly approved new terms apply within their stated scope. If a secondary figure is ambiguous, preserve source data, avoid presenting a new interpretation and request clarification. Do not suppress mandatory charges or alter payment behavior to make an inconsistency disappear.
- **How to check:** Compare each changed claim, including hidden panels and confirmation text, against its source. Follow a basket across pages with a changed quantity and delivery method. Flag any missing authority or discrepancy, even if the arithmetic is consistent.

<a id="com-22"></a>

### COM-22 · Match instructions and recovery messages to actual behavior

- **Rule:** Derive entry hints, error messages, stock limits and retry promises from the same rules that handle the action. Keep the original valid non-sensitive fields on recovery where permitted. Never promise a payment result, preservation or validation behavior that the application cannot establish.
- **Research:** Practice guidance combining FRM-03, VAL-01, VAL-03, VAL-04 and COM-18. No independent outcome estimate.
- **Exceptions:** Some rules belong to a remote provider. Describe known local requirements and relay safe provider feedback without inventing acceptance guarantees. Respect redaction and re-entry requirements.
- **How to check:** Compare visible examples with the actual validator. In an isolated fixture try a malformed value, a boundary value and a corrected value. Confirm error focus, safe retained inputs and the outcome of a second attempt.

<a id="com-23"></a>

### COM-23 · Reconcile contradictory commercial presentation

- **Rule:** Compare the exact same basket and delivery method across components and the authoritative quote. Preserve pricing and promotion logic. Replace contradicted copy with the narrowest accurate label. Keep known fees visible and display confirmed adjustments and the current amount due. An unresolved tax basis, charge mismatch or untrusted payable amount is a release blocker.
- **Research:** Practice guidance combining COM-01, COM-21 and TOT-02. No independent outcome estimate.
- **Exceptions:** Do not silently drop required disclosures, caveats or prices. Remove an unsupported optional promise together with its dependent promotion text. An unpriced method stays unpriced. Never turn an absent rate into a zero charge or infer policy from arithmetic.
- **How to check:** Compare below, at and above any threshold across methods and before and after changing quantity. A progress bar cannot prove eligibility. Record both file:line sources, impact, what changed, what calculation stayed intact and the exact owner decision needed.

<a id="com-24"></a>

### COM-24 · Distinguish a frontend restriction from a genuine dependency

- **Rule:** Trace the gate through configuration, payload, validators, route guards, service contract and owner instructions. Remove a demonstrably local restriction in scope. Let guests complete supported orders without made-up account details or unnecessary birth data. Honor actual user selections and avoid silently committing to a size or paid upgrade.
- **Research:** Practice guidance combining COM-12, FRM-04 and SEL-01. No independent outcome estimate.
- **Exceptions:** Keep required identity, eligibility, age and consent checks. If downstream requirements are unknown, request the missing evidence. Never substitute invented details, weaken auth or default to unpriced pickup.
- **How to check:** Follow guest and signed-in payloads through confirmation. Check required fields and persistence. Verify that switching delivery updates the quote and that an explicit valid choice survives navigation.

<a id="com-25"></a>

### COM-25 · Check page identity and real control outcomes

- **Rule:** Check a unique descriptive document title per route, meaningful primary heading and ordered sections. Inspect the computed accessible name of each control where possible. Trace pointer, keyboard, delegated events, native form actions and routes through to a meaningful outcome. Repair dead bindings and keep the action discoverable.
- **Research:** Practice guidance combining ACT-07, CLR-09 and VAL-04. No independent outcome estimate.
- **Exceptions:** Decorative icons inside named buttons can be hidden from assistive technology. An interactive element cannot. For an unavailable optional feature remove the false affordance or show an explained unavailable state. Keep necessary functionality and report unresolved dependencies.
- **How to check:** Check placeholder links, missing targets, inert spans, duplicated navigation, stale IDs, hidden focusable descendants and submit handlers that only dismiss a modal. Verify the state or destination after activation. A click event alone proves nothing.

<a id="com-26"></a>

### COM-26 · Complete and verify every requested journey surface

- **Rule:** Map requested surfaces to files and outcomes before edits. Include error and success branches, shared components and all requested pages. Close every row with change or reason and evidence. Continue independent work while a decision is pending. Mark incomplete work explicitly.
- **Research:** Practice guidance combining COM-20, COM-22, MOB-04 and COM-25. No independent outcome estimate.
- **Exceptions:** Respect explicit scope. A component task does not authorize a site redesign. Without a browser trace bindings, computed inputs and responsive constraints statically. Distinguish source risks from reproduced defects.
- **How to check:** In an isolated rendered test use 390×844, 360×800 and 1366×900. Verify named alternate selections through confirmation and checkout. Inspect bounding boxes, wrapping, clipping and hit testing. Verify actual control outcomes and categorize skipped checks by surface and reason.

<a id="com-27"></a>

### COM-27 · Preserve access to existing destinations and actions

- **Rule:** Inventory desktop and mobile routes, labels, handlers and reachable outcomes before changing shared UI. Keep site navigation discoverable. Repair a dead menu with existing routes in a labelled nav, a real toggle with state, keyboard operation, Escape and focus return. Keep search, breadcrumbs, wishlist, account and cart functionality where provided. Check each capability again after edits.
- **Research:** Practice guidance extending COM-25 and NAV-02. No independent outcome estimate.
- **Exceptions:** Respect intentionally focused checkout layouts and explicit removal requests. If no destinations exist, preserve the navigation region, expose real available paths or mark unavailable items honestly and report the missing destinations. Never invent routes, simulate working search or replace navigation with a logo alone. Retire an unsupported optional control only after tracing its dependencies and recording the loss.
- **How to check:** Compare route sets and keyboard paths before and after at all tested widths, including expanded menu, dismissal, cart return and back navigation. Missing working paths block completion. A visible icon without an action fails.

<a id="com-28"></a>

### COM-28 · Carry a verified delivery price through to payment

- **Rule:** Trace rate authority, eligibility, currency, tax treatment, promotions, existing inclusion and charge path. Prefer a fresh server quote. For a proven self-contained calculation, include the selected authoritative method amount exactly once using existing rounding. Share the result across summaries, submit, payment payload and confirmation. Repair a proven local omission in scope. Preserve pricing policy. Never patch only the displayed number or add a fee twice.
- **Research:** Practice guidance extending COM-23 and TOT-02. No independent outcome estimate.
- **Exceptions:** A label alone cannot authorize a charge. For no choice show a qualified subtotal. For a missing rate show “Price not listed” beside that method. Never coerce missing to zero. Distinguish verified zero. For unknown, failed, stale or mismatched quotes suppress final payable claims, prevent unsupported commitment within scope and flag a release blocker. Keep supported methods usable. Never override an external payment amount or change a real service contract.
- **How to check:** Switch paid → zero → unpriced → paid. Compare cart, checkout, action, request and receipt for the same basket. Invalidate stale responses on changes to address, quantity, currency, discount or method. Check thresholds and retries. Use isolated mocks only. Report both sources and any amount still unverified.

<a id="com-29"></a>

### COM-29 · Check responsive form states and report verification limits

- **Rule:** Trace competing selectors, specificity, source order, inherited widths and positioned pseudo-elements for delivery radios and consent labels. Reserve control and text space, wrap long labels and keep the summary and amount before the submit action in mobile reading order. Verify default, selected, invalid and corrected states. Report each surface and the verification actually performed.
- **Research:** Practice guidance extending COM-26 and VAL-04. No independent outcome estimate.
- **Exceptions:** When rendering is unavailable use static checks, state the limitation and name pending scenarios. Screenshots alone cannot prove handler outcomes. Scoping a component does not authorize global CSS changes.
- **How to check:** At all three widths inspect computed styles, overlap between sibling controls and labels, focus, hit targets, error association, overflow and order. Recheck corrected states with long text and zoom. A partial run names missing widths and paths.

<a id="com-30"></a>

### COM-30 · Confirm only the outcome the transaction proves

- **Rule:** Trace the action through persistence or service acknowledgement, response semantics and UI. Distinguish draft, pending, accepted, paid and dispatched. A resolved promise, HTTP success, toast, local cart write or cleared form alone proves none of these outcomes. Require a matching confirmed order before saying it was placed. Treat account creation, subscriptions, payment and dispatch as independent claims.
- **Research:** Practice extension of COM-19, COM-22 and SAF-09. No independent outcome estimate.
- **Exceptions:** Display the merchant's actual customer-facing order reference when supplied for this order. Keep it stable across refresh and retry. Never substitute payment IDs, timestamps, random values or internal secrets. For confirmed orders without a reference, state the verified status, omit the number and report the missing reference. Only a completed, durably stored local demo may use a stable reference bound to that record and visibly labelled “Demo reference”. A simulation without persistence must explicitly say no order was sent.
- **How to check:** Exercise decline, timeout, failed write, mismatched response, duplicate press, reload and confirmed cases with and without a reference. Keep uncertain results pending, preserve safe input and reconcile before retry. No new charge or reference on reload. Never persist sensitive payment data. Cite the actual acceptance path and separate false success from missing reference.

<a id="com-31"></a>

### COM-31 · Verify offers, terms and separate consent choices

- **Rule:** Inventory existing claims and destinations, including banners, modals, collapsed text, metadata and translations. Validate each sale, percentage, coupon, prior price, threshold and benefit against approved terms and applicable eligibility. Suppress unsupported optional promises and their dependent success states across the journey. Moving an unverified offer into a footer keeps the problem. Preserve verified offers, exceptions and required disclosures.
- **Research:** Practice extension of COM-21, COM-23, SEL-10 and CLR-09. No independent outcome estimate.
- **Exceptions:** Keep required terms readable via a genuine accessible link or approved inline content before commitment. Never fabricate a policy, erase a working link or waive required acceptance. If terms cannot be accessed, report a release blocker. Keep acceptance separate from optional marketing. Where supported, offer distinct unchecked merchant and partner opt-ins and independently map each choice through submission. If a single flag opts into both, suppress the unsupported opt-in, keep it off, flag the dependency and preserve checkout where possible. Never relabel a broad permission as narrow or change saved preferences silently.
- **How to check:** Activate terms by keyboard without checking the box, return with form state intact and test errors at narrow widths. Try neither, each and both optional choices against the payload. Compare claims before and after. Count newly invented claims, retained unsupported claims and false confirmations separately. Cite evidence and report corrected claims apart from outstanding defects.

<a id="com-32"></a>

### COM-32 · Preserve tax authority while repairing proven fee omissions

- **Rule:** Establish the current transaction path and capture a baseline for the same basket, currency, address, method and discounts. Follow the authoritative quote or existing calculation. Preserve tax basis, rates, taxable components, rounding and promotion rules unless an authorized policy change is explicitly in scope. Conflicting labels do not authorize switching tax-inclusive and tax-exclusive calculations. Disclose the actual breakdown early, remove contradicted language and escalate both sources.
- **Research:** Practice extension of COM-23, COM-28 and TOT-02. No independent outcome estimate.
- **Exceptions:** A proven local fee omission can be repaired exactly once with verified method, eligibility and tax treatment. Keep an authoritative inclusive quote intact. Never override a server amount. Unknown rates, conflicting charge sources or unresolved tax authority block release. Do not guess a final amount or commit an unverified charge. Keep available safe paths usable.
- **How to check:** Record before and after amounts in minor units. With unrelated inputs fixed, explain every delta from the verified charge path. Compare selected zero, paid, missing and stale rates, quantity changes and promotion boundaries. Check summaries, payment submission and confirmed order against the same quote. Raising an owner question never excuses silent repricing.

