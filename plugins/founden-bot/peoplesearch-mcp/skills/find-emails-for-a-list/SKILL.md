---
name: find-emails-for-a-list
description: Find work emails for a list of named people (names with companies, or LinkedIn profile URLs), or check a list of email addresses before sending, with the PeopleSearch.im tools. Use when the user already has the list.
---

# Find work emails for a list

Send only the columns the lookup needs: first name, last name, company or company website, LinkedIn profile URL, or the address to check. Leave the other columns out.

## People to work emails

1. Count the rows. A found email costs 2 credits, or 3 when the row has only a LinkedIn URL. A row without a result costs nothing. For more than 50 people, run `check_credits` and agree on the cost with the user first.
2. Call `find_work_emails` with up to 25 people at a time, each as `{first_name, last_name, company_or_domain}` or `{linkedin_url}`. A company website matches better than a company name.
3. Keep the original order. Add `email`, `confidence` and `linkedin_url` to the user's own columns.
4. Say how many emails were found and list the rows without one. Many people have no work email that can be found, so gaps are normal.

## Addresses to check

Call `verify_emails` with up to 50 addresses at a time and report each verdict: `deliverable`, `undeliverable`, `risky` or `unknown`.

Before writing a file, confirm where it goes. When the user pasted the list in the conversation, answer with a table.
