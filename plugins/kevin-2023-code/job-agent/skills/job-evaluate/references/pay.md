# Pay and demand

A published salary is a signal, not a promise. Decide who is really hiring first, then how far to trust the number.

## Research

Within the evaluation's limit of five web searches in all: current pay for the role (Glassdoor, Levels.fyi, Blind, or the local sources in the market notes), the company's reputation for pay, and the demand for this kind of role. One line on the demand trend, with its source. Every researched figure carries its source and date. What you didn't find is "unavailable", never filled in from memory, from the title or from the company's name.

Local sources and terms by country: `references/markets.md`.

## Who is hiring

Classify the employer, and say how sure you are and on what evidence. When the brand differs from the company that signs the contract (an agency, a subsidiary, a vendor, a partner association), classify the one that signs, and mention the brand separately.

| Company type | How reliable its figures usually are | Signs |
| --- | --- | --- |
| Public or mature tech | high to medium | Public company, structured levels, large engineering organization, repeatable hiring process |
| Growth-stage startup | medium | Funded, competing for people; may mix base, equity and bonus |
| Early startup, before revenue | medium to low | Small team, vague scope, promises heavy on equity, unclear bands |
| Enterprise, traditional corporate | medium | Formal HR process, stable base, slower bands; the bonus may be discretionary |
| Agency, outsourcing, consulting vendor | medium to low | Staff allocated to clients, project work, pressure to be billable, variable bonus |
| Local small business | low | Small company, broad role, informal HR, "comprehensive salary" wording |
| Sales or commission-led | low unless the base is explicit | "OTE", "uncapped", commission, pay tied to targets |
| Recruiter or staffing listing | low to medium | Third-party posting; the range may be the client's budget, not the offer |
| Government, academic, nonprofit | medium to high | Published grades or bands; often less competitive |
| Open-source or education community | medium to low | Community-led; a foundation or association pays; unclear who the employer is |

Can't tell: `unknown`, and reliability is low until evidence improves it.

## How reliable the number is

| Reliability | Means |
| --- | --- |
| high | Stated as base, or backed by structured public bands or several sources that agree |
| medium | A plausible range whose parts aren't fully separated |
| low | It probably includes variable pay, attendance pay, commission, allowances or "up to" money |
| unknown | No usable figure |

Low, unless the fixed base is stated separately: "comprehensive salary", "total package", "up to", "OTE", "uncapped", "including allowances", "performance bonus included", "attendance bonus", "KPI bonus", "base + variable", "base + commission", "13th salary included", or an unusually wide range.

## No figure in the posting

After the demand line, two lines and nothing more: no split, no market table, no questions. Unknown pay doesn't count for or against the role: it is left out of the score, and the rest is scaled up.

- **Company type:** <type or unknown>, <how sure, and the evidence>
- **Reliability:** unknown, no advertised figure

## A figure in the posting

Split it:

- **Advertised:** as the posting states it, word for word.
- **Likely guaranteed base:** a careful estimate of the fixed contract salary, labelled as an estimate.
- **Variable or conditional cash:** bonus, commission, allowances, attendance or KPI pay, overtime, a 13th salary, a sign-on bonus.
- **Expected stable cash:** what is likely to come every month, before tax. No benefits in it.
- **Not cash:** equity, insurance, pension, meals, transport, learning budget, equipment.

Then the table. **Its first row is always the posting's own figure, word for word.** Researched figures go below it, each with its source, and are never blended with it or put in its place.

| | Amount | Source |
| --- | --- | --- |
| Advertised | <word for word> | the posting |
| <market figure for the role, level and place> | | <source, date> |

- When the number may be inflated, say so plainly: "The advertised 5,000 may be a base of 3,000 plus attendance, KPI and allowance money. Confirm the contract base before treating it as a 5,000 job."
- Never call an advertised figure take-home pay unless the source says it is.
- No data beyond the posting's figure: say that.
- Never recommend accepting less than the market pays for the role.

**Three to six questions for HR**, picked for this posting and company type:

- What fixed base salary is written in the employment contract?
- Does the range include bonus, commission, allowances, overtime, attendance or KPI pay?
- Is pay reduced during probation?
- Are social insurance, pension and benefits calculated on the base or on the full package?
- Which parts are guaranteed every month, and which are discretionary or tied to targets?
- For equity or a bonus: what are the vesting schedule, the payout history and a realistic value?

## A number of their own

When the candidate names what they would ask for on **this** application ("I'd ask 95k here"), keep it as a note on this role: `track_application` with `note` when it is tracked<!--local-->, or locally `job-agent track note <id> "asking 95,000 EUR, stated <date>"`<!--/local-->. It is for this role only and doesn't replace their saved range. Never infer it from the posting, the score or an earlier conversation.
