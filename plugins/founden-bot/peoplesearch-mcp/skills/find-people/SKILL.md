---
name: find-people
description: Find professionals who fit a description (role, seniority, company, industry, company size, place) with the PeopleSearch.im tools. Use when the user wants a list of leads, candidates or contacts and does not have their names yet.
---

# Find people who fit a description

1. Turn the request into `filters` for `people_search`: job titles, seniority, companies or their websites, industries, company size, and places. Use the plain `query` only when the request does not fit the filters.
2. Run `people_search` first. It costs nothing, returns the total number of matches and shows a masked preview. Tell the user the number.
3. When there are none or far too many, change one filter at a time and say which one you changed.
4. Agree on how many people the user wants before you spend credits. Each person costs 1 credit, and 1 more when a work email is found for them.
5. Run `find_people` with the same filters, the agreed `count`, and `include_email: true` only when the user wants emails.
6. Answer with a table: name, title, company, location, LinkedIn URL, and email with its certainty when there is one. Say how many emails were found and how many credits are left.

Never invent a person, a title or an address. When a field is empty, leave it empty.

The tools only look things up. Writing to the people found is the user's own step.
