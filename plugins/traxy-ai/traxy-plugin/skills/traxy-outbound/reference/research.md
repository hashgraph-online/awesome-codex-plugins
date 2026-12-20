# Research per lead

This file is about research Traxy runs for every lead. Use it only when the person asked for Traxy to write or research ("use Traxy's research", "let Traxy write them", automation for a big audience). By default you do the research yourself, lead by lead, with the lead tools, and write the messages yourself: see `reference/campaign-design.md`.

Research is how a message gets one true, specific detail about each lead, and how a campaign skips the leads it should not write to. Set it in `personalization.research` on the draft, together with `cadence` (or `emailCadence` for email only). This file is about Traxy's research, when the person asked Traxy to write. When you write (the default), you check each lead yourself and skip with a reason: see `reference/smart-campaigns.md`.

## The parts

```json
{
  "research": [{ "source": "COMPANY_OPEN_JOBS", "keywords": ["sales development"], "windowDays": 60, "extract": "Open sales development roles and when each was posted." }],
  "webResearch": "One instruction run for every lead: what to search and what to check.",
  "details": [{ "key": "open_role", "type": "TEXT", "find": "The title of the newest open sales development role. Leave empty when there is none." }],
  "messages": ["Hi {{first_name}}, saw you are hiring a {{open_role}}. ..."],
  "variants": [],
  "whenMissing": "SKIP"
}
```

- `research`: up to 6 sources from `researchSources` in the campaign context. Each has `source`, optional `keywords` (up to 10) and `windowDays`, and `extract` (what to read from it).
- `webResearch`: one open-web instruction, run for every lead.
- `details`: the facts to find. `key` is lower_snake_case. `type` is `TEXT` or `NUMBER`. `find` says how to decide the value **and when it must stay empty**.
- `messages`: one text per message step, at most 20, each at most 2,000 characters. Placeholders: `{{key}}` for a detail, and `{{first_name}}`, `{{last_name}}`, `{{company}}`, `{{title}}` for the lead. Traxy sends these. They are not the 5 texts `traxy_set_lead_messages` stores when you write.
- `variants`: other message sets for some leads. Each has `key`, `label`, `when` (conditions on details: `EQ`, `NE`, `GT`, `GTE`, `LT`, `LTE`, `PRESENT`, `ABSENT`) and `messages`.
- `whenMissing`: `SKIP` (default) gives nothing to a lead whose detail was not found. `FALLBACK` sends `fallbackMessages` instead (same count, no detail placeholders).
- `writingNotes` and `maxWords`: how the messages should read.

Pass the whole research object every time. It replaces the saved one. `null` removes it.

## The simple way: research per step

When the person wants Traxy to write each message from a prompt, a prompt can research the lead first, with no research object. Each entry of `personalization.prompts` takes:

- `research: true`: before writing, Traxy reads the lead's recent LinkedIn posts and runs one web search for them and their company (fixed sources, about 30 to 60 seconds per lead).
- `writeSubject: true` (email steps): Traxy writes each lead's subject line next to the body. The step's subject is set to the written one.
- `whenNothingFound`: `WRITE` (default) writes from what Traxy already knows (profile, company, job title). `SKIP` skips a lead the research found nothing useful about, with the reason.

```json
{ "prompts": [{ "prompt": "Open with one specific thing you found, one line on the offer, a soft question. Under 120 words.", "research": true, "writeSubject": true, "whenNothingFound": "SKIP" }] }
```

Emails Traxy writes can be up to 2,000 characters (a LinkedIn message 500, a subject Traxy writes 150); the prompt itself is up to 900. In test results each example has `facts` (what was found, with pages), the subject next to the message, and `littleFound: true` when the research found little and Traxy wrote from the profile. Use the research object below when you need other sources, typed details, variants or a precise skip rule.

## Writing research that gives a real signal

A good detail is something you could check yourself in a minute and that is true for some leads and false for others.

- **Be specific.** "Pick the 2 to 4 word phrase a buyer would type to find this company's product, the way a buyer says it" beats "pick a keyword". Broad keywords ("venture capital", "insurance") make every company invisible and every lead pass.
- **Ask for facts that can be verified.** A dated post, an open role with a title, a funding round with an amount, a page that exists, a search result. Not "seems to be growing" or "probably cares about".
- **Say when the value must stay empty.** Every `find` ends with the empty case: "Leave empty when there is no post in the last 30 days", "Leave empty when the search could not be run".
- **Ask for the words you will print.** If the message says `"{{search_keyword}}"`, the detail's `find` says "exactly as it was searched".
- **Clean names in research, not in the message.** Lead companies can read "Acme Holdings LLC" or "Acme: the future of payroll". Add a detail such as `short_company`: "The name people use for the company in conversation, without Inc, LLC or a tagline", and print that instead of `{{company}}`.
- **One research idea per campaign.** Two or three details that support one message. Not ten.

Try a source on a few leads before you depend on it: `traxy_probe_campaign_research` runs one source on up to 5 sample leads and reports what it finds ("4 of 5 have open roles"). It spends connector requests, so never repeat the same call.

## Skip rules

The campaign's rule is a detail.

- With `whenMissing: "SKIP"`, a lead is skipped when any detail a message prints was not found.
- A detail that **no message prints** works as a rule only: the lead is skipped when it is not found. Use this for the condition itself.

Example: write only to companies that do not show up in search.

```json
{ "key": "not_in_results", "type": "TEXT",
  "find": "The words \"not in the top results\", only when the company does not appear in the top 10 results for search_keyword. Leave empty when the company appears there, or when the search could not be checked." }
```

No message prints `{{not_in_results}}`. A company that does appear leaves it empty, so that lead is skipped. The draft result confirms it in `advisories`: "No message prints {{not_in_results}}, so it works as a rule".

For a number, use a variant or state the threshold in `find` ("The number of open roles, only when it is 3 or more. Leave empty otherwise.").

With `whenMissing: "FALLBACK"` an unprinted detail changes nothing. Use `SKIP` for a rule.

## Reading test results

`traxy_test_campaign` returns `counts` and up to 5 `examples`.

- `counts`: `tested`, `willMessage`, `skippedByRule`, `missingData`, `failed`, `running`.
- Each example: `outcome` (`will_message`, `skipped_by_rule`, `missing_data`, `failed`, `running`), `messages` (the exact text), `found` (what the research concluded), `values` (each detail with its `sourceUrls`), `facts` (each with a URL and a quote), `skipReason`, `sourceUrls`.
- A check against search results may also return `searches`, one entry per check: `query`, `lookedFor`, `appears`, `position`, `corrected` and `results` (each with `position`, `title`, `url`). The result list is the proof of a "not found".

Read every example before you show any:

1. Is the found value true? Read `facts` and their quotes. A value with no source is not a fact.
2. Does the message read like a person wrote it? Check names, quotes and length.
3. Is the skip reason the rule you meant?

Sources are your proof. When you show an example, say where the fact comes from ("from their careers page"). Never state a found value as certain when its `sourceUrls` is empty.

### Everyone passes

`willMessage` equals `tested`, with a rule. The tool says so in `next`. The rule is probably too weak. Do not hand over yet.

- Read each example's `values` and `found`. If the rule really is true for all five, test it on a lead that should fail: pass `leadIds` with a lead you know breaks the rule (a company that clearly ranks, a founder who clearly posts).
- If that lead passes too, sharpen `find`: make the keyword more specific, define "appears" exactly (the company's own site anywhere in the top 10), widen or narrow the window.
- Update the draft and test again.

### Everyone is skipped

`willMessage` is 0. The rule is too strict, the data is not there, or the audience is wrong.

- `skipped_by_rule` for all: loosen the rule, or pick an audience where it is true more often.
- `missing_data` for all: the source does not have this for these leads. Check with `traxy_inspect_campaign_leads` (do the companies have websites?) and `traxy_probe_campaign_research`. Change the source, or use `FALLBACK` with honest fallback messages.
- `failed`: run the test again once with `rerun: true`. If it fails again, tell the person in plain words.

### A healthy result

Some pass, some are skipped, every passing message has a sourced detail. Tell the person the split ("3 of 5 would get a message, 2 are skipped because their company already shows up") and show 3 examples.

A test of 5 leads is a sample. Say so when the split matters: "On 5 sample leads".
