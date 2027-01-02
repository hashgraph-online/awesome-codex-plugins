# Storefront decisions

For screens where someone buys something. Everything here stays out of other interface work.

## Journey

Map the requested surfaces to paths first, even untouched files. Follow the whole journey unless scope is narrower.

- [ ] Entry, navigation, overlays, search
- [ ] Product, media, variants, stock, size guide, wishlist
- [ ] Add feedback, cart, quantity, removal, totals
- [ ] Identity, delivery, payment, validation, retry, confirmation

Compare destinations before and after. Repair navigation on desktop and mobile. Never strip menus. Fix feasible issues across all rows before cosmetics. Continue around blockers.

## Protect storefront facts

**Verified** needs owner, approved terms, config, data or service evidence. **Derived** requires verified inputs and scope. **Requires owner decision** covers missing or conflicting authority. Never invent price, tax, stock, shipping, discounts, reviews, returns, consent, security or payment outcomes. Preserve qualifications. Suppress unsupported offers. Cite both conflicting file:line sources, impact, safe fix and decision.

Preserve tax basis. Include verified local delivery exactly once through submit. Respect server quotes. Unknown rates mean “Price not listed”. Block unresolved charges. Keep terms reachable and opt-ins separate. Require confirmed outcomes and genuine references. Fix frontend-only gates, respect dependencies. Sync mapped variant image and SKU lines. Never tint photos.

## Reconcile claims (COM-23, COM-21, COM-01, COM-31)

Check terms, data, UI, tests, API and hidden copy. Cite both conflicting sources. Fix misleading presentation now. Keep qualifications. Separate new inventions, retained unsupported claims and false success.

| Conflict | Safe correction |
| --- | --- |
| VAT included vs added | Show actual breakdown early. Escalate basis. |
| Applied coupon without benefit | Drop false success and zero rows. Show actual adjustments. |
| Free shipping vs paid method | Suppress unverified promises. Test below, at and above thresholds. |
| Free returns vs fee | Keep verified fee and exceptions. |
| Sale, signup discount, prior price, reviews or scarcity | Suppress unsupported claims everywhere, including relocated promos. Preserve true low stock. |

## Payable (COM-28, COM-32)

Compare same basket before/after in minor units. Preserve tax basis, eligibility and rounding despite conflicting labels. Respect fresh service quotes. For proven local omissions include known selected delivery exactly once in summary, submit, request and receipt. A label alone is insufficient. Show total excluding delivery before choice. Distinguish verified zero from unknown. Show “Price not listed” beside unpriced pickup and in summary. Block unverified charges. Flag unresolved tax or mismatch as release blocker. Requote on changes. Check paid → zero → unknown → paid and stale replies.

## UX vs business (COM-24, COM-12)

| Restriction | Fix | Respect |
| --- | --- | --- |
| Arbitrary size | Require choice before add or buy | Saved choice, deep link, single option |
| Paid Express default | Verified eligible free Standard or explicit choice | Saved choice, service rules |
| Forced account or DOB | Enable supported guest flow, remove needless validation | Auth, age and payload requirements |
| Early offer | Reachable nonblocking signup if supported | Campaign, consent and real submission |

Trace guards and consumers. An unseen backend proves nothing.

## Working journey

- COM-25, COM-27. Compare routes, title, h1, labels, icon names and focus. Keep desktop and mobile navigation, real links, labelled toggle, expanded state, Escape and focus return. Preserve working paths. Trace delegated handlers, search, guide, wishlist and signup. No invented destinations, measurements or interactive aria-hidden spans.
- COM-20, SEL-09. Name options, show non-color state and unavailable text. Check combination stock down to one. Guard quick add. Announce resets. Sync hero, srcset, zoom, thumbnail and alt before size. Use mapped assets or approved fills. Reject stale responses.
- COM-09, COM-16, COM-17. Confirm item, options, price, quantity and next action. Keep cart and checkout paths, thumbnails and independent SKUs. Check blank, negative, zero, excess and rejected quantities. Offer undo with revalidation. Recompute totals.
- COM-31, SEL-10. Preserve real terms links before commitment. Missing terms block release. Start unchecked. One box covering shop and partner marketing is a finding, never leave it unmentioned. Separate required acceptance and optional merchant and partner choices through payload. If bundled, keep optional consent off and flag. No invented policies.
- COM-30, COM-22, COM-18, SAF-09. Align hints and validation. Test bad email, dates, decline and reload. Focus errors. Retain safe input only. Prevent repeats. Reconcile unknown before retry. Require matching acknowledgement for each success. Show the confirmed customer order reference across retries and reloads. If absent, omit it and flag. No payment IDs. Only a saved demo may show a stable “Demo reference”. An unsent demo must say no order was sent. Never log or persist payment secrets.

## Verify once (COM-26, COM-29)

Keep brand tokens and working controls. Group media, price and primary action. Inspect specificity, RTL, focus, contrast, radio and checkbox errors, wrapping and mobile summary before submit. Without runtime trace CSS statically and report limits.

Use authorized mocks at 390×844, 360×800 and 1366×900. Choose alternate colour and size by name. Wait for media, verify currentSrc or fill, stock, price, confirmation, cart and checkout. Switch back and check independent lines. Check overflow (scrollWidth vs clientWidth, both edges and clipped children, 1 px tolerance) before, during and after errors. Fix the source, never mask it. Check guide vs last size, overlays, duplicate nav, keyboard and pointer by observable effects. Recheck fixes.

## Report

For a change limited to one part of one shop screen, say in a few sentences what changed, what was checked and whether the payable amount is affected. For a cart, checkout or wider journey, use these four English headings unless requested otherwise, even when blocked. Put content after a colon or directly below each heading.

- Verification: Static only — rendered checks skipped (reason and pending scenarios). For actual runs start with Rendered or Partially rendered, then widths in px, actions, results and skips. Separate supplied screenshots.
- Coverage: Markdown table with surface first, path, status (fixed / checked unchanged / blocked / owner decision), evidence and test status. Reviews give findings and remedies. Full shop requires separate Product, Cart, Checkout and Recovery rows. Unfinished rows mean incomplete.
- Capabilities: retained, repaired or lost destinations and actions, with reasons.
- Payable: authority, tax basis, delivery, before/after totals, submission and blockers.

No real orders. Without browser or shell continue statically.

## Section locations

Read the chapter file of that name in the references folder with both numeric arguments (offset, then limit). Confirm the heading before citing.

Columns: ID, chapter, offset, limit, research verdict, topic.

- COM-23 commerce 222 6 practice · Reconcile contradictory commercial presentation
- COM-21 commerce 204 6 practice · Require a verified basis for each commercial claim
- COM-01 commerce 11 7 supported · Show the all-in price first; never reveal a mandatory fee late
- COM-31 commerce 294 6 practice · Verify offers, terms and separate consent choices
- COM-28 commerce 267 6 practice · Carry a verified delivery price through to payment
- COM-32 commerce 303 6 practice · Preserve tax authority while repairing proven fee omissions
- COM-24 commerce 231 6 practice · Distinguish a frontend restriction from a genuine dependency
- COM-12 commerce 121 7 supported · Let people buy as guests; offer an account after the order
- COM-25 commerce 240 6 practice · Check page identity and real control outcomes
- COM-27 commerce 258 6 practice · Preserve access to existing destinations and actions
- COM-20 commerce 195 6 practice · Synchronize product media with selected options and confirmed lines
- SEL-09 selection 91 7 supported · Show an unavailable option in place, marked, rather than removing it
- COM-09 commerce 91 7 contested · Confirm an add in place; keep upsell rows out of the confirmation
- COM-16 commerce 159 6 practice · Explain stock and quantity limits and restore rejected edits
- COM-17 commerce 168 6 practice · Protect totals during recalculation
- SEL-10 selection 101 7 supported · Never pre-tick a consent or acknowledgement checkbox
- COM-30 commerce 285 6 practice · Confirm only the outcome the transaction proves
- COM-22 commerce 213 6 practice · Match instructions and recovery messages to actual behavior
- COM-18 commerce 177 6 practice · Separate a decline from an unresolved payment
- SAF-09 safety 151 14 supported · For a reversible action, act at once and offer undo instead of asking
- COM-26 commerce 249 6 practice · Complete and verify every requested journey surface
- COM-29 commerce 276 6 practice · Check responsive form states and report verification limits
