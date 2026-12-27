# Where the questions come from

Real questions beat guessed ones. Use the sources in this order and note the source of each
question in `rankmaxxing/answers.md`.

## 1. Customers

The best source: the words customers use before they buy.

- E-mails and contact form messages, chats, messenger conversations.
- Phone calls: ask the person who answers the phone for the questions they hear every week.
- Sales and demo calls: notes or transcripts the owner shares.
- Reviews on Google, Facebook and industry sites: questions and doubts hidden in them ("I did not
  know parking was free").
- Support tickets and returns: what went wrong because something was not said up front.

Ask the owner: "Which 10 questions do customers ask most before they buy, and which after?" Use
what they share only to collect questions. Never copy a customer's name, e-mail or other personal
data into the project files or onto the site.

## 2. Search Console

Performance report, Queries, filter by a regular expression with question words, for example:

```text
(?i)^(how|what|where|when|why|which|who|is|are|can|does|do|jak|ile|gdzie|kiedy|czy|co|dlaczego|który|która)\b
```

Look at queries with impressions for the brand and the main services. With the `seo-geo-monitor`
skill connected, ask it for the query list instead of opening the panel.

## 3. Search suggestions

With a browser or web search: "People also ask" boxes and autocomplete for the brand name, the main
service and the service plus the city. Treat them as hints about wording; keep only questions that
fit this business.

## 4. Category fan-out

Customers of every business in a category ask the same kinds of questions. Go through the list and
keep the ones that apply:

| Theme | Questions |
|---|---|
| place | Where are you? Is there parking? Do you come to the customer? Which area do you serve? |
| time | When are you open? How soon can I get an appointment or delivery? How long does it take? |
| price | How much does it cost, from what price? What is included? Are there extra fees? How do I pay? |
| fit | Who is it for? Who is it not for? What do I need to have or prepare? |
| difference | How is it different from the alternatives (doing it yourself, a competitor type, a cheaper option)? |
| start | How do I start or book? Is there a trial or a first consultation? |
| risk | Is there a guarantee? Can I return or cancel? What if something goes wrong? |
| trust | How long have you been doing this? Who does the work? Where can I see results or reviews? |
| contact | How do I reach you, and how fast do you reply? |

Shops add delivery times and costs, returns, sizes and stock. SaaS adds plans, limits, data
security, integrations and how to leave. Local services add the exact address, transport and
whether a booking is needed.

## Turning a source into a question

- Keep the customer's words: "Do I need to book?" rather than "Booking policy".
- One question, one thing. Split "How much does it cost and how long does it take?".
- Leave out questions the business does not want to answer publicly; note them as skipped.
