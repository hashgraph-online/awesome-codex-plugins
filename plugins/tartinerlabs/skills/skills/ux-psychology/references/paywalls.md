# Paywalls and Subscription Flows

How the rules apply to the screens that ask someone to start a trial or subscribe: the paywall at the end of onboarding, the one in front of a premium feature, the upgrade entry in settings, and the offer shown when someone leaves or cancels. Load this alongside the platform guide.

The source throughout is Mobbin's 2026 study of 2,995 paywalls ("We Studied 2,995 Paywalls. Here's What Actually Converts."). The case-study figures below are as that video reports them; they are not independently verified. Treat them as directions to test, not as results to expect. Note which metric each one moved: the outcome-preview and single-action cases report trial starts, the card-up-front case reports paying customers, and the video gives no paid-conversion figure for the trial-start cases. A gain in trial starts is not a gain in revenue until payments confirm it.

## The Decision Happens Before the Paywall

People often decide to pay before the paywall appears. Onboarding, the first useful result, and the moment a premium feature is wanted do the persuading; the paywall only completes it.

- **Make the paywall the next step of a flow, not a wall across it.** At the end of onboarding it reads as finishing setup ("Your plan is ready"), not as an interruption (`rules/commitment.md`, `rules/goal-gradient.md`)
- **Sell the outcome before the price.** One app in the study showed how many years of screen time a user could get back before asking for money; the video reports trial sign-ups rising from 7% to 17%
- **Prefer a multi-page paywall to a single dense one.** Mobbin's study finds multi-page paywalls almost always beat single-page ones: an outcome screen, then proof, then the plan, so each screen carries one idea (`rules/cognitive-load.md`, `rules/progressive-disclosure.md`)
- **Pick the moment.** A well-designed paywall shown at the wrong time still fails. Show it at the end of onboarding, when the user reaches for a premium feature, or after a first success (`rules/reciprocity.md`). Paywalls tied to a specific feature can speak to what that user just tried to do

## Take the Risk Out of the Trial

Hesitation at a paywall is usually about risk, such as being charged after forgetting to cancel, more than about price.

- **Show a trial timeline.** Today: full access. Day 5: reminder. Day 7: first charge. One app added it after complaints about surprise charges; the video reports more trial starts, fewer complaints, and more push-notification opt-ins, since the timeline gives a reason to allow the reminder
- **Put a reassurance line under the button.** "No commitment, cancel anytime" is one of the most reliable small wins in the study. It must be true: cancellation as easy as sign-up (`rules/deceptive-patterns.md`)
- **Label the button with the action**, such as "Start my free week", rather than "Continue" (`rules/microcopy.md`)
- **Make the offer easy to understand before making it bigger.** The video reports one app almost tripling direct conversions by making the trial and discount clearer, without changing the offer itself
- **Consider removing the paywall entirely.** One app replaced the plan picker with one action, "Redeem your free week", and reports 25% more trial starts

## Friction That Filters

Less friction is not always better. Asking for payment details up front lowers trial starts but filters out people who were never going to pay: the video reports one app's sign-ups falling by more than half while paying customers more than doubled. Another offered a free trial only on the annual plan.

Choose by what you are optimising for. More trial starts with a lower conversion rate, or fewer trials with more of them paying, is a business decision; decide it on purpose rather than by accident.

## Framing and Pricing

- **Proof near the price.** Real ratings, review counts, and attributed reviews (`rules/social-proof.md`). Invented ones are `rules/deceptive-patterns.md`
- **Frame value in the user's terms.** Each app sells a different future, so name the one this user picked during onboarding
- **Anchor the price.** Break it into a weekly amount, or compare it with something the user already pays for. The comparison must be fair, and the billed amount and period must stay the most prominent price (Apple App Review Guideline 3.1.2)
- **Show two plans, usually defaulting to annual.** Annual tends to have the highest lifetime value, but it may not suit every business, so choose the default for this product rather than by habit. Pair the default with one other plan and put the rest behind "View all plans" (`rules/hicks-law.md`, `rules/defaults.md`)
- **Test trial length.** The video reports one app testing 7-, 14-, and 30-day trials; a 14-day trial on the annual plan won, because the longer trial made the bigger commitment feel safer
- **Show what is missing.** A free-vs-premium comparison table, a short video of the product in use, or a plain bullet list all work. Video conveys value faster than static screenshots
- **Offer a smaller step on exit.** When someone dismisses an annual offer, a one-time sheet offering the monthly plan is fair. Show it once and make it easy to close; repeating it after every dismissal is nagging (`rules/deceptive-patterns.md`)
- **Prefer a longer trial to a last-minute discount.** Discounts shown on close teach users to close paywalls and wait for the offer. Keep discounts for real sales such as Black Friday

## Patterns to Avoid

These may raise conversion briefly, but they cost trust, retention, or App Review approval:

- **Rigged games.** A spin-the-wheel whose result is fixed in advance implies chance where there is none: fake urgency under `rules/deceptive-patterns.md`. It can lift short-term weekly revenue but is wrong for a long-term business, and its spread is teaching users to expect a discount whenever they close a paywall
- **Free-trial toggles.** The video reports Apple rejecting trial-toggle paywalls from early 2026 as confusing. Check the current App Review Guidelines (3.1.2) before shipping one
- **Hard-to-find close buttons, hidden billed amounts, and cancellation far longer than sign-up.** The video ends on one service that takes fewer than 5 screens to subscribe and 17 to cancel. That is the roach motel in `rules/deceptive-patterns.md`

## There Is No Best Paywall, Only Tests

An "ugly", dense, aggressive paywall beat every polished redesign tried for one app in the study. Polish and animation do raise the bar (`rules/aesthetic-usability.md`), but they do not replace testing.

- **Test radically different designs first.** Video, bullet list, trial timeline, long-form: big design differences move the numbers more than tweaks. Then test copy, price, and flow
- **Get a simple baseline paywall live before optimising each placement**
- **Judge by retention and lifetime value, not trial starts.** A paywall that converts people who churn or refund has not worked

**Pick the test from where users get stuck:**

| What you see | What to test | Keep fixed |
|---|---|---|
| Users can list features but not say what changes for them | How the value is explained: an outcome preview against a feature list | Price, plan, placement |
| Users get the value but hesitate | How the terms are shown: a timeline of today, trial end, and renewal price against one paragraph | The offer itself |
| Users close the paywall straight away | Where it appears: after onboarding against when a premium feature is tapped | Plan and price |
| Users read the offer but stall on the plans | Two plans plus "View all plans" against every plan at once | The plans and their terms |

**Measure it so the result means something:**

- **Use the same starting group.** Compare first payments per eligible user, not only trial-to-paid. A variant can lose on trial starts and still win on payments. A placement test is skewed when only one variant's audience reaches the paywall, so assign users before the variants differ
- **Let cohorts mature.** Compare paid conversion only after both groups have reached their first charge, and allow longer for a longer trial. The same goes for refunds and renewals
- **Log the events that answer the question:** variant assignment, paywall view, placement, plan selected, trial start, first payment, refund, and first renewal. Report counts next to rates; going from 2 to 4 payments is the same lift as 200 to 400 but much weaker evidence
- **Watch support signals too.** For a test that changes how the terms are explained, billing questions and refund requests show whether users understood what they agreed to

In audit mode, a paywall finding that is not a deceptive pattern is a hypothesis to test, not a defect. Say so in the report.

## Read It as a First-Time User

Before shipping or while auditing, look at the paywall on its own, without the design file or a product demo for context, and check that it answers:

- What will this do for me?
- Can I see the product, or the result I will get?
- What does each plan include?
- How much will I pay, and when is the first charge?
- If I close this, is the next step clear?

A question the screen cannot answer is a finding.

## Neighbouring Skills

This guide decides what the paywall must say, when, and in what order. When installed, defer to:

- a **visual-design skill** for how the paywall looks; it treats paywalls as showcase screens
- a **copywriting or conversion skill** for headline and button wording, and for experiment design
- the platform's subscription documentation (StoreKit, Google Play Billing) and store review rules for what the paywall must disclose
