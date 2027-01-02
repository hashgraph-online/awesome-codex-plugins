# Review analysis contract

What to send to, and read from, `analyze-agency-reviews`. Paths in this file are relative to the `agency-review-analysis` skill folder. Field names are the Actor's own, read from its schemas and README on 2026-12-31. Prices are in `../linkedin-lookup/references/price-table.md`; what may be shown is in `../linkedin-lookup/references/people-rules.md`.

## Whose reviews

The Actor analyzes **review text the user supplies and has the right to process**: CRM notes, survey answers, project feedback, testimonials given to the user, a licensed feed. It does not collect reviews. Records that point to a review directory (Clutch, G2, Trustpilot and others) are skipped and not charged. Never copy reviews from such a site into the input, and never remove a source link so that a record gets through.

Remove names, emails and phone numbers of clients and staff from the review text before sending it.

## Input

```json
{
  "agencyRecords": [
    {
      "name": "Northstar Studio",
      "websiteUrl": "https://example.com",
      "reviews": [
        "The team delivered excellent design work, but weekly communication was sometimes slow.",
        "Strong strategy and quality. The final milestone arrived two weeks late."
      ],
      "sourceReference": "client-survey-2026"
    }
  ],
  "maxAgencies": 1,
  "websiteEnrichment": false,
  "responseFormat": "detailed"
}
```

- `agencyRecords`: one object per agency. `name` and `reviews` (a list of texts) are what the analysis needs; `websiteUrl`, `rating` and `sourceReference` are optional. Never omit `agencyRecords`: the default is a fictional demo agency, and it is billed. Send `rating` only when the user gave one.
- `sourceReference`: a short label of where the text came from, so a result can be traced.
- `sourceDatasetId`: a 17-character Apify dataset ID; it replaces `agencyRecords`. Use it only for a dataset the user says they own and may process. Never point it at a Clutch run.
- `maxAgencies`: 1 to 500, default 25. Send the number of agencies.
- `websiteEnrichment`: default true. Send **false**. Send true only when the user asks for a contact email, with the extra cost in the estimate, and add `maxWebsitePages` (1 to 5, default 3).
- `responseFormat`: `concise` or `detailed`, default `concise`. Send `detailed` to get the sentences behind each theme.
- `maxConcurrency`: 1 to 10, default 4. Leave it out.

The phrase lists are **English**. Reviews in other languages give few or no themes: say so and offer to summarize them in the chat instead.

## Output fields to read

| Field | Meaning |
|---|---|
| `agencyName`, `websiteUrl`, `sourceReference`, `rating` | as supplied |
| `reviewsAnalyzed` | how many texts were used: always show it |
| `painPointScore` | 0 to 100, how dense and severe the negative wording is. **Not a rating** of the agency |
| `painPointThemes` | up to 5 themes, each with `theme`, `mentions`, `severity` (1 to 5) and, in detailed mode, `evidence` |
| `strengthThemes` | themes found in positive sentences |
| `dealbreakerSignals` | up to 3 high-severity sentences from the reviews |
| `quickWins` | standard suggestions for the top themes |
| `contactEmail`, `emailSourceUrl`, `emailConfidence`, `emailVerification` | only with website enrichment |
| `analysisMethod`, `warnings`, `scrapedAt` | method label (`rule-based-nlp-v1`), notes, time |

The nine themes are communication, deadlines, budget, quality, project management, technical reliability, strategy, support and scope alignment.

## Known weak points

- The themes come from phrase lists, not from an AI model. The README reports a miss: a project that "ran two weeks over the deadline" with a budget that "grew" gave a score of 0 and `budget` as a **strength**. Always read the supplied reviews yourself and say where you disagree with the rows.
- Few reviews give a weak signal. Below 5 reviews for an agency (this plugin's own line), say that the themes are examples, not a pattern.

## Contact email

- `emailVerification` is a domain check: `mx_confirmed`, `domain_resolves`, `unverified`, `blocked` or `not_found`. `mx_confirmed` means that the domain accepts mail, **not** that the mailbox exists.
- Show a role mailbox with its `emailSourceUrl`. If the address contains a person's name, leave it out and give the source page.
- The email is delivered only when the run's charge limit covers both events. Otherwise the row has a warning, and no email is charged.

Summary records: key-value store `OUTPUT` (status, stop reason, processed, pushed and skipped counts, charged events, `chargeLimitReached`) and `RUN_SUMMARY`.
