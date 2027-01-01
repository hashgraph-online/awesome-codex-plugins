# Monetisation models

Each model below says who pays, what it needs to work, and where it tends to fail. Use it to shortlist two or three, then pick one in Step 4.

## The models

| Model | Who pays | Needs | Fails when |
|---|---|---|---|
| **One-off purchase** | The user, once | A clear job done at the moment of purchase; low running cost per user | Running costs continue after the sale, or the product needs constant new buyers to survive |
| **Subscription** | The user, repeatedly | Value that keeps arriving (new data, ongoing service, daily use) | The product is used a few times and forgotten; churn then outruns sign-ups |
| **Freemium** | A small share of a large free audience | A free tier that is useful on its own, a paid tier with an obvious step up, and enough free users for a small share to matter | The free tier does everything most people need, or the audience is too small |
| **Usage-based or credits** | The user, in proportion to use | A unit the user understands (messages, exports, API calls) and a cost that grows with it | Users cannot predict their bill and hold back from using the product |
| **Bring your own key** | The user pays a third party directly; the product charges a smaller fee or nothing | Technical users, and a costly upstream service such as a model provider | The audience is not technical enough to get a key |
| **Team or business licence** | A company, per seat or per organisation | A buyer with a budget, plus things companies ask for: invoices, admin controls, support | The product is used by individuals who cannot expense it |
| **API or data access** | Developers or companies | Data or a capability that is hard to rebuild, kept reliably up to date | The data is freely available elsewhere, or the terms of the source forbid resale |
| **Sponsorship** | A company that wants the audience's attention | A defined audience a sponsor wants to reach, and proof of its size | The audience is broad and unfocused, or too small to interest a sponsor |
| **Advertising** | Advertisers, through a network | Large traffic; the product must survive the worse experience | Traffic is modest, so the income is too small to justify the clutter |
| **Affiliate or referral** | A partner, per sale referred | Users who are about to buy something related anyway | Recommendations stop being trusted because they are paid for |
| **Donations or pay-what-you-want** | Grateful users | Goodwill and a visible maker; works as a supplement | It is the only plan; donations rarely cover more than costs |
| **Services around the product** | Clients | Expertise the product demonstrates (setup, customisation, consulting) | The owner wants product income, not client work; it trades time for money |

## Matching the model to the product

- **How often is the value felt?** Daily or weekly use supports a subscription. A task done once or twice a year supports a single payment, or a pass that covers the period of need.
- **Does serving a user cost money each time?** If so, an unlimited flat price is a risk. Use usage pricing, a subscription with a fair-use cap, or bring your own key.
- **Is the audience large or narrow?** A large, casual audience suits advertising or sponsorship. A narrow one with a painful problem suits a direct price, and usually a higher one than the owner first suggests.
- **Is the payer a person or a company?** Companies pay more and stay longer, but expect invoices, a contact, and a slower sale.
- **Is there already a free alternative that is good enough?** Then the paid version has to offer something the free one cannot: time saved, reliability, support, or a guarantee.

Combining two models is common (a free tier plus a subscription, or a paid product plus a sponsor). More than two makes the offer hard to explain and the results hard to read. Start with one and add the second after the first is measured.

## Platform rules

Where the product is sold can decide the model before anything else does. Read the current rules; they change, and they differ by country.

- **Apple App Store.** Digital goods and services used inside an app generally have to be sold through Apple's in-app purchase, with exceptions that vary by region and app type. Start at the [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/), section 3 (Business), and the [business models overview](https://developer.apple.com/app-store/business-models/).
- **Google Play.** Similar rules for digital goods, set out in the [Payments policy](https://support.google.com/googleplay/android-developer/answer/9858738).
- **Browser extension stores.** Payments are handled outside the store, by the developer's own provider. Check the store's current programme policies for what an extension may charge for and how it must be disclosed.
- **Open-source projects.** The licence decides what can be charged for. Common routes are paid hosting, a paid tier of extra features, support contracts, and sponsorship. Check that the licence and any contributor terms allow the route chosen.
- **Data from someone else.** If the product is built on another party's data or API, read their terms before planning to resell access.
