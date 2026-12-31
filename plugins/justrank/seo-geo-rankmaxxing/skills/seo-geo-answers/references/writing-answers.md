# Writing answers that can be quoted

AI assistants and search snippets lift one or two sentences out of a page. Each answer has to make
sense on its own, without the question above it and without the rest of the page.

## The answer

- **The fact first.** The first one or two sentences answer the question completely. Details,
  conditions and exceptions come after.
- **The brand in that sentence.** "Studio Nova cuts hair from 80 PLN." A quoted "We start at 80
  PLN" tells the reader nothing about who "we" is.
- **Concrete values.** Prices with currency and "from" when they vary, times in minutes, hours or
  days, the city and district, the number of people or projects when the owner can prove it.
- **Plain words.** The customer's vocabulary, short sentences, no slogans.
- **Length.** 40 to 80 words on the home page FAQ. The page that owns the topic may answer in a full
  section with a heading, a list or a table.
- **True and current.** Every fact has a source: the site, the business profile or the owner, with
  the date it was confirmed.

Bad: "We offer competitive prices tailored to your needs. Contact us to learn more."

Good: "A men's haircut at Studio Nova costs 80 PLN and takes 45 minutes. Beard trimming is 50 PLN.
Prices are the same on weekdays and Saturdays."

Polish example: "Strzyżenie męskie w Studio Nova kosztuje 80 zł i trwa 45 minut. Trymowanie brody
kosztuje 50 zł. Ceny są takie same w dni powszednie i w soboty."

## Grouping

On the home page, 10 to 20 questions grouped by theme, each group with its own heading, for example:
offer, price, how it works, place and time, trust. Put the most asked questions first in each
group. Link each short answer to the page with the full one.

## The HTML

```html
<section id="faq">
  <h2>Questions and answers</h2>
  <h3>Price</h3>
  <details>
    <summary>How much does a haircut cost?</summary>
    <p>A men's haircut at Studio Nova costs 80 PLN and takes 45 minutes. <a href="/pricing">Full price list</a>.</p>
  </details>
</section>
```

The answer text must be in the HTML the server sends. An accordion that loads answers with
JavaScript after a click hides them from many crawlers.

## FAQPage structured data

- One FAQPage block per page, with exactly the questions and answers visible on that page.
- The answer text in JSON-LD is the same as on the page; links may be dropped.
- Do not add FAQPage to a page where the questions are not visible, or for questions the page only
  links to.
- Google shows FAQ rich results only for a narrow set of sites; the block is still a clear,
  machine-readable copy of the answers. Do not promise a rich result.

## Detailed answers on offer pages

On an offer, service or pricing page, the questions about that offer become content sections: a
heading phrased as the question or the topic, the direct answer in the first sentence, then the
details. Add a short FAQ at the end only for the questions left over. Keep one intent per page: a
question that belongs to another service goes on that service's page.

## Keep it current

Mark answers that depend on changing facts (prices, hours, team, offer, delivery times) in
`rankmaxxing/answers.md` with the date confirmed. Update the page and the JSON-LD in the same
change.
