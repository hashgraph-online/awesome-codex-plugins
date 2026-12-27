# Example: Traxy's per-lead web research with a skip rule

The person asks for Traxy's research here. Without that, you research each lead yourself and write its messages: see `examples/assistant-written-messages.md`.

Based on a real run against the traxy MCP server. Names, companies and ids are changed. Tool inputs and result shapes are the real ones.

## The request

> LinkedIn campaign to my NYC founders, with Traxy's research so it runs for everyone who joins. For each one pick a keyword a buyer would search for their product, search it, and skip them if their company shows up. Otherwise tell them I searched it and did not see them, and that I have an idea that helps in 2 months.

Offer, goal, channel, the check and the message are all given. Ask nothing.

## 1. Context

`traxy_get_campaign_context` with `{}` returns, among others:

```json
{ "id": "f91b…", "name": "Founders in NYC", "leads": 124, "canJoin": 70,
  "cannotJoin": [{ "reason": "Already in another campaign", "count": 54 }], "usedByCampaign": null }
```

and one sender, Dana Levi, with LinkedIn and email connected.

## 2. Draft

`traxy_create_campaign_draft`:

```json
{ "title": "NYC founders - search visibility", "savedViewIds": ["f91b…"],
  "cadence": {}, "senderNames": ["Dana Levi"], "deliveryMode": "HUMAN" }
```

The result says what is missing:

```json
{ "draftId": "d1fd…", "reviewUrl": "https://app.traxy.ai/campaigns/drafts/d1fd…", "ready": false,
  "missing": ["What traxy writes: every step traxy writes needs its prompt in personalization.prompts (or its message in personalization.research.messages), in step order."],
  "next": "Set what is missing with traxy_update_campaign_draft (1 left)." }
```

`traxy_update_campaign_draft`:

```json
{
  "draftId": "d1fd…",
  "personalization": {
    "goal": "Start a conversation about being found when buyers search for what the company offers",
    "research": {
      "webResearch": "Pick the specific 2-4 word phrase a buyer would type to find this lead's company offering, search the web for it, and check whether the company appears in the top 10 results.",
      "details": [
        { "key": "search_keyword", "type": "TEXT",
          "find": "The specific 2-4 word phrase a buyer would search for the company's offering, exactly as it was searched. Not the company's own tagline and not a broad category." },
        { "key": "short_company", "type": "TEXT",
          "find": "The name people use for the company in conversation, without Inc, LLC or a tagline." },
        { "key": "not_in_results", "type": "TEXT",
          "find": "The words \"not in the top results\", only when the company does NOT appear in the top 10 results for search_keyword. Leave empty when the company appears there or when the search could not be checked." }
      ],
      "messages": [
        "Hi {{first_name}}, I searched \"{{search_keyword}}\" and didn't see {{short_company}} at all.\n\nI have an idea that can help with that in about 2 months. Want me to send it over?"
      ],
      "variants": [],
      "whenMissing": "SKIP"
    }
  }
}
```

Why it is built this way:

- `not_in_results` is printed by no message. It is the rule: a company that appears leaves it empty and the lead is skipped.
- The keyword is quoted in the message and its `find` says "exactly as it was searched".
- `short_company` replaces `{{company}}`, so nobody reads "Highview National Insurance Company".

The result has `missing: ["A test of this version: run traxy_test_campaign."]` and an advisory: "No message prints {{not_in_results}}, so it works as a rule: a lead it is not found for is skipped."

## 3. Test, and poll

`traxy_test_campaign` with `{ "draftId": "d1fd…" }`. After about 55 seconds:

```json
{ "status": "running",
  "counts": { "tested": 5, "willMessage": 2, "skippedByRule": 0, "missingData": 0, "failed": 0, "running": 3 },
  "next": "The test is still running: call traxy_test_campaign again with the same draftId to get the results." }
```

Web research per lead takes a few minutes. Call again with the same arguments, no `rerun`, until `status` is `done`:

```json
{
  "status": "done", "current": true,
  "counts": { "tested": 5, "willMessage": 5, "skippedByRule": 0, "missingData": 0, "failed": 0, "running": 0 },
  "examples": [
    { "name": "Matt Lowe", "company": "PlanFit AI", "outcome": "will_message",
      "messages": [{ "slot": 1, "text": "Hi Matt, I searched \"real estate test fits\" and didn't see PlanFit at all.\n\nI have an idea that can help with that in about 2 months. Want me to send it over?" }],
      "found": "PlanFit offers custom test fits, renderings and virtual tours for office landlords. Searched \"real estate test fits\" and inspected the top 10 results; PlanFit did not appear among them.",
      "values": [
        { "key": "search_keyword", "value": "real estate test fits", "sourceUrls": ["https://www.planfit.example/"] },
        { "key": "not_in_results", "value": "not in the top results", "sourceUrls": ["https://www.testfit.example/", "https://arcalogic.example/"] }
      ],
      "facts": [
        { "fact": "For the exact query \"real estate test fits\", the first returned result was another company, not PlanFit.", "url": "https://www.testfit.example/", "quote": "automates the tedious steps in the deal process" }
      ],
      "searches": [
        { "query": "real estate test fits", "lookedFor": "PlanFit", "appears": false, "position": null, "corrected": false,
          "results": [
            { "position": 1, "title": "TestFit: real estate feasibility", "url": "https://www.testfit.example/" },
            { "position": 2, "title": "Arcalogic test fits", "url": "https://arcalogic.example/" }
          ] }
      ],
      "skipReason": null }
  ],
  "next": "Every tested lead passed the campaign's rule (not_in_results): check each example's values and found text, and if the rule skips nobody it should, sharpen its find with traxy_update_campaign_draft. Show the person these examples and reviewUrl. ..."
}
```

## 4. Everyone passed: check before handing over

5 of 5 passed. Do not show this yet. Read each example:

- Are the keywords specific? "real estate test fits", "social media API", "product data API": yes, buyer phrases, not categories.
- Is each "not in results" backed by sources? Yes: `facts` name the sites that did rank. When a result has `searches`, it lists the query and the result list itself; that is the strongest proof.

The evidence is good, but a rule nobody fails has not been shown to work. Test it on a lead that should fail. Find a founder in the view whose company clearly ranks for its own category (`traxy_inspect_campaign_leads` with the `draftId`), then:

`traxy_test_campaign` with `{ "draftId": "d1fd…", "leadIds": ["<that lead>"], "rerun": true }`

- That lead comes back `skipped_by_rule` with a `skipReason` such as "the company appears in the top results": the rule works. Go on.
- That lead also passes: the rule is too weak. Sharpen the `find` of `search_keyword` ("the phrase with the company's city or niche when the plain category is too broad") or of `not_in_results` ("appears means the company's own site or profile anywhere in the top 10"), update the draft and test again.

## 5. Show and hand over

> Tested on 5 NYC founders, then on one whose company I expected to be skipped.
>
> 5 would get a message. The check skipped the one company that does show up in search, as it should.
>
> **Matt Lowe, PlanFit** (searched "real estate test fits"; the top results were other companies)
> "Hi Matt, I searched "real estate test fits" and didn't see PlanFit at all. I have an idea that can help with that in about 2 months. Want me to send it over?"
>
> **(two more examples in the same form)**
>
> 70 of the 124 founders can join; 54 are already in another campaign. It sends from Dana's LinkedIn and each message waits for approval.
>
> Review and launch here: https://app.traxy.ai/campaigns/drafts/d1fd…
> Open it, check the audience and the steps, press Launch campaign, then press Launch campaign again in Saved. Launch the campaign now? Save draft only keeps it for later.

## If the person says "launch it"

That is their yes. Call `traxy_launch_campaign` with `{ "draftId": "d1fd…" }`. When it answers `launched: true` with `campaignUrl`, say it is live and give that link.

Where a person launches, it answers instead:

```json
{ "launched": false, "ready": true, "missing": [],
  "reviewUrl": "https://app.traxy.ai/campaigns/drafts/d1fd…",
  "next": "A person must review and press Launch in Traxy: give them reviewUrl." }
```

Then say: "Launching is yours to press. Here is the page." Give the link once more. Do not try anything else.

## What went wrong in earlier runs, and how this avoids it

- Broad keywords ("venture capital") made every company invisible. The `find` now demands a buyer phrase and forbids categories.
- "I searched workers' compensation insurance and didn't see Highview National Insurance Company at all": no quotes, legal name. Fixed with the quoted placeholder and `short_company`.
- Launch was offered while the test still ran. Here nothing is shown until the test is `done` and read.
- A wrong argument (`cadence` as text) was reported to the person. The error said "`cadence` must be an object, not text. Leave it out if it is optional." Fix it and retry without a word.
