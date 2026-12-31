---
name: kapil-ui
description: Use when asked to apply Kapil UI guidance or match an approved design for a website, portfolio, case study, directory, or conversion flow. Skip routine frontend maintenance and work governed by a fixed external design specification.
---

# Kapil UI

Start with the visitor's decision. Identify what they came to find or buy, the evidence they need, and the shortest useful next step. Follow the brief and the site's existing identity first.

## Use explicit design feedback

Compare the current and previous rendered pages at desktop and phone widths. Read relevant diffs for changes to copy, section order, crops, navigation, and handoffs. Apply explicit corrections within their scope. A commit author alone cannot establish a design preference.

Use preferences supplied by AOPS. In a direct AOPS session, the parent can look up project defaults with `aops kapil-ui show --project "$PWD"`. Only the parent AOPS session records explicit user design choices. Keep project and client preferences local. Use global defaults only for explicit choices that apply across projects. Use `aops kapil-ui set KEY "choice" --project "$PWD"` for an explicit correction and `aops kapil-ui forget KEY --project "$PWD"` for a retraction. Skip one-off tasks, secrets, private data and inferred preferences.

## Lead with real work

For an offer page, name the service and who or where it serves in the headline. Use one short supporting sentence with concrete use cases. Put real evidence near the first action, ahead of a long process explanation. Show a legible working screen with private data removed, the supplier's own plant or equipment, or photography that matches the restaurant and its menu. Verify the sources of claims and portraits.

Give each service a distinct, relevant photo. Use a text link if there is no useful image. Avoid repeated photos, unrelated stock, and rows of substitute icons. Crop for the subject and check the result on a phone. Give each visual a clear destination, such as the relevant case, a tour, or a request with the product selected.

## Choose the layout for the task

Use large, legible type with generous spacing. Start with sans serif and avoid defaulting to narrow italic serif display type. For a portfolio, try Bricolage Grotesque for display, Albert Sans for controls, warm ivory, dark ink, and one cobalt accent where they fit the brand. Match headline weight and width to the existing identity. Use original site screenshots. Pair a featured desktop preview with a phone view of a complementary screen. Give each gallery entry a distinct, clickable screenshot. Try a slight offset on wide screens and stack the previews in reading order on phones.

For a dense buying task, align sans-serif labels, make the catalogue easy to scan, and keep sales contact visible. Preserve the brand's colors and mark. Keep ornament clear of the first useful image. When discovery is the main task, let visitors start browsing without a hero in the way.

## Make directories easy to browse

Where the collection warrants them, consider live keyword search and country, city, and industry filters. Match keywords with or without accents. Offer relevant sorting, grid and list views, and shareable URLs that restore search, filters, sort, and view. Reset a city choice when it no longer belongs to the selected country. Explain empty results and give visitors a way to clear filters. Consider a latest collection and an optional random preview drawn from matching results.

Keep search within reach on long lists and avoid scroll jumps when results shrink. Opening a result and returning with Back should restore filters, layout, and scroll position. On narrow screens, accommodate long country names and show the active filter count. Results should open on the first tap even with filters expanded. In the filter panel, Enter returns to results and Escape closes the panel. Keep core destinations reachable without JavaScript. On localized sites, lead with the local language and offer a switch to a full English version.

## Make contact work

Use a primary verb that names the outcome and a quieter route to inspect the work. Offer contact where visitors decide and show the correct business recipient. On handoff, name the receiving app, show the editable request with a copy option, and say where to press Send. Keep the draft on close. Confirm delivery only when you have evidence.

## Check the rendered result

Check 320 px, 390 px, tablet, and desktop widths. Inspect nav baselines, tap areas, contrast, focus, reduced motion, headline wrapping, and image crops. Exercise the primary action, change a choice, go back, and reopen. Verify the actual recipient and encoded draft without sending. Test distinct navigation paths and media controls. Where directory controls apply, try filtering, opening a result, and returning on narrow screens. Report any unverified behavior. Keep the comparison version separate from its baseline.
