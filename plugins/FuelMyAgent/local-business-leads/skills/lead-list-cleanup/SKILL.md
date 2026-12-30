---
name: lead-list-cleanup
description: Clean, deduplicate, email-validate and export a lead list. Use when the user says "clean this list", "dedupe", "remove duplicates", "validate these emails", "verify emails", "which emails are bad", "export to CSV", "prepare for HubSpot", "Salesforce import", "merge these lists", "combine the Google Maps and Yellow Pages results", "merge the Yelp list", or hands over a CSV, spreadsheet or pasted list of businesses or email addresses.
---

# Lead list cleanup

Builds on the `find-business-leads` skill: read `../find-business-leads/references/actor-contracts.md` (email validator section) and `../find-business-leads/references/lead-schema.md` first. This skill takes lists you built in this conversation or lists the user supplies, and returns one clean, exportable list.

The paid Actors behind this skill are published on Apify by this plugin's author, FuelMyAgent (Apify user `muhammadafzal`), who is paid for every run. Each run is billed to the user's own Apify account.

## Steps

1. **Load the lists.** From results already in the conversation, or from a pasted list, CSV or spreadsheet. Map each list's columns onto the normalized schema in `../find-business-leads/references/lead-schema.md` (name, phone, email, website, address, city, postal code, country, rating, review count, source); it has a mapping for each of the thirteen listing sources, from Google Maps to Yelp and Gelbe Seiten. Keep every extra column the user had so it survives the export.

2. **Deduplicate** with the rules in `../find-business-leads/references/lead-schema.md` (place ID, phone digits, website host, name plus city). Merge duplicates into the fullest row and record the combined `source`. When two sources carry a rating for the same business (Google and Yelp, Yellow Pages or Gelbe Seiten), keep the Google rating in the rating column and note the other with its site name. Drop Yelp redirect links from the website column, and keep a row from the Yelp search-snippet fallback (`_warnings` filled) only as a gap-filler for a fuller row. Report how many were merged.

3. **Validate emails** when the list has an email column and the user wants outreach or asked for validation. Emails from the contractor, real estate, law firm, car dealer, Yellow Pages and Gelbe Seiten sources were never mailbox-checked, so offer validation for them before outreach. Collect the unique addresses, estimate the cost (USD 0.0015 each, about USD 1.50 per 1,000, plus USD 0.006 per run) and, above USD 0.50, confirm first. Run `muhammadafzal--email-address-validator` with `emails` (up to 10,000 per run; split larger lists), wait with `get-actor-run`, read the dataset and the `OUTPUT` record. Join results back by `normalizedEmail`. Set `emailStatus` to `valid`, `risky` or `invalid` and add the first reason to Notes. Keep `risky` rows (consumer-domain and role addresses are normal for small businesses) and flag them; move `invalid` rows to a separate "needs attention" group rather than deleting them.

4. **Flag quality issues** without running anything: missing phone and website, Yellow Pages `isAd` rows, rows whose website host does not match the email domain (a possible stale email), and businesses with a rating under 3 if the user cares about reputation.

5. **Export.** Write the CSV with the column order in `../find-business-leads/references/lead-schema.md`. When you can write files (a coding agent or a desktop workspace), write it next to the input file or in the working folder as `<name>-clean-<YYYY-MM-DD>.csv`; in a chat-only app, give it as a downloadable file, or as a code block if that is not possible. For HubSpot or Salesforce, rename the columns as described in that file and say which columns the CRM will still ask to map.

6. **Report** in this order: a summary line (rows in, duplicates merged, rows out, emails valid/risky/invalid, Apify cost), a short "needs attention" table (invalid emails, missing contact details), then the file.

## Rules

- Never fabricate a validation result. Addresses that were not checked stay "not checked".
- The Apify cost in the summary comes from the price table in `../find-business-leads/references/actor-contracts.md`, never from usage or cost fields in a run response.
- Validation never sends an email and never contacts the person; say so if the user asks.
- Keep personal data minimal: do not add columns the sources did not have, and do not look up individuals.
