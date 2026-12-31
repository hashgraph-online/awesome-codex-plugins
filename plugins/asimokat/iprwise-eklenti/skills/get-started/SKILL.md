---
name: get-started
description: "Use when a user has just connected IPRwise or asks what IPRwise can do, which skill fits a task, or what to ask first. Explains the 36 read-only tools in plain words, how to sign in, and which skill or agent handles which job, with example questions."
---

# Getting started with IPRwise

IPRwise connects brand and patent owners and IP professionals to a global network of verified IP lawyers, trademark attorneys and patent attorneys. Its 36 read-only tools return checked reference data with sources:

- **Country rules and routes:** IP rules for 191 jurisdictions with official sources, and the Paris, PCT, Madrid, Hague and regional filing routes.
- **Dates and fees:** statutory deadlines at 12 offices, official trademark filing fees of 13 offices and the Madrid route, and a check of the official fee on a foreign associate's invoice.
- **Trademarks and designs:** Madrid registrations and refusals, an answer pack for a provisional refusal, U.S. trademark status and proceedings, Nice Classification 2027 checks, goods and services wording from WIPO's Madrid Goods & Services Manager (MGS), and Hague designs.
- **Patents:** worldwide search, patent families and legal events from the EPO, U.S. file wrappers, PCT national phase data, and citation lists for a USPTO Information Disclosure Statement.
- **People and news:** the IPRwise directory of 25,000+ IP lawyers and attorneys, open cross-border IP requests, IP office announcements, and lists for the member's own office.

## First connection

The first time a tool is used, an IPRwise sign-in page opens. The user signs in with an IPRwise account (Google, LinkedIn, Microsoft or e-mail; a free account is enough) and clicks Allow.

## First questions to suggest

- "What is the trademark opposition period in Viet Nam? Cite the official source."
- "Which of Viet Nam, Thailand and Indonesia can we reach through the Madrid Protocol?"
- "Find trademark attorneys in Istanbul."
- "We plan a Madrid filing for the United States and China in classes 9 and 42. What should we fix before we pay?"
- "Our associate billed 1,000 EUR in official fees for an EU trademark in two classes. Is that the official tariff?"
- "Which countries does the family of EP1000000A1 cover?"

## Which skill for which job

| Job | Skill |
|---|---|
| A filing plan across several countries | `filing-strategy` |
| Weak points of a planned trademark filing before fees are paid | `pre-filing-check` |
| Choosing and instructing a local attorney | `foreign-associate` |
| A Madrid provisional refusal or a national office action | `refusal-triage` |
| Auditing a company's IP portfolio or running an office digest | `ip-watch-and-leads` |
| The official fee on a foreign associate's invoice, LEDES lines | `invoice-audit` |
| Family, status, file history or IDS list of a published patent | `patent-dossier` |

Where your assistant can hand work to agents, six read-only agents return one finished report each: `filing-planner`, `pre-filing-auditor`, `refusal-auditor`, `foreign-associate-scout`, `portfolio-watch-auditor`, and `patent-and-uspto-examiner`.

## How to work

- State terms and formalities only from `country_ip_facts`.
- Take the last day to answer a Madrid refusal from `madrid_refusal_pack`, with `ip_deadline` (`madrid_ref_2`) as the second source at the offices it covers. Take any other last day from `ip_deadline`; for an office it does not cover, give the period and say that the last day needs local confirmation.
- Take fees only from `official_fees`, patent family and legal status records only from `epo_patent_dossier` or `epo_patent_search`, and goods and services wording in a filing language only from `madrid_goods_services`.
- Give the source link each tool returns. If a tool has no data, say so instead of filling the gap from memory.
- Keep unpublished inventions and a private client's personal details out of tool calls.
- The answers are reference information, not legal advice.
