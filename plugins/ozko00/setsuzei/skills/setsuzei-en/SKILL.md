---
name: setsuzei-en
description: Use when someone writing in English asks about Japanese income tax or resident tax as a freelancer, sole proprietor or employee with side income living in Japan. Estimates, for tax year 2026 (Reiwa 8), how much tax they can still save before year-end and where each amount goes on the final tax return (kakutei shinkoku). Covers the furusato nozei (hometown tax donation) limit, iDeCo, Small Business Mutual Aid (shokibo kigyo kyosai), the special deduction for blue returns (100,000 / 550,000 / 650,000 yen), the medical expense deduction versus the self-medication tax system, and the life insurance premium deduction. The numbers come from the setsuzei MCP tools or CLI with English output (lang "en"), never from the model's own arithmetic. For users writing in Japanese, use the setsuzei skill instead.
---

# setsuzei (English): year-end tax savings in Japan, estimated

Estimates income tax for tax year 2026 (Reiwa 8) and the matching resident tax for fiscal 2027, and how much each measure that is still possible would reduce them. This is the English version of the `setsuzei` skill: same engine, same numbers, results returned in English.

## Rules

- **Do not calculate tax yourself.** Do not answer rates, deduction amounts or limits from memory. Every number must be quoted from the output of the setsuzei tools or CLI. No mental arithmetic, no rough estimates, no "about X%".
- **Ask for English output.** Pass `lang: "en"` to every MCP tool call, or `--lang en` to every CLI command. The numbers are identical to the Japanese output; only the text changes. Do not translate Japanese notes yourself when the tool can return them in English.
- If you can neither call the tools nor run the CLI, say that you cannot calculate. Do not substitute guessed numbers.
- Every time you answer, add one sentence saying the result is an estimate and does not replace the judgment of a tax accountant (zeirishi), the tax office or the city office.
- It assumes the user is a resident of Japan for tax purposes. Foreign income, tax treaties and non-resident rules are not handled: say so if they come up.
- Scope is only: furusato nozei, iDeCo, Small Business Mutual Aid and the special deduction for blue returns (year-end measures); the medical expense deduction, the self-medication tax system and the life insurance premium deduction (deductions claimed on the return); and which box of the final tax return (pages 1 and 2) each amount goes in. For anything else (housing loan credit, earthquake insurance, incorporating, what counts as an expense, consumption tax, enterprise tax, settling withheld tax) say it cannot be calculated. National Health Insurance appears only as a rough difference in the income-based part when the user gives their municipality's rate; the full premium cannot be calculated. Do not answer a National Health Insurance rate from memory.
- Do not decide individual filing questions (whether something is an expense, business income versus miscellaneous income, whether someone is a dependent). Recommend asking a tax accountant or the tax office.

## Steps

### 1. Ask for the figures

Ask for **projected amounts for the whole year**. Mid-year, "at this pace until December" is fine. Leave unknown items at 0 and refine later. Do not ask everything at once: start with the required items.

Required:

| Ask | JSON key |
| --- | --- |
| Salary before deductions (employees and side-job workers; the 支払金額 box of the withholding slip, 源泉徴収票) | `salaryRevenue` |
| Freelance or side-business revenue | `businessRevenue` |
| Its business expenses | `businessExpenses` |
| Business income or miscellaneous income (an opening notice and a blue return suggest business income; if unsure, ask the user) | `businessIncomeType`: `"business"` / `"misc"` |
| Special deduction for blue returns they expect (white return is `"none"`) | `blueReturn`: `"none"` / `"10"` / `"55"` / `"65"` |
| Social insurance premiums for the year (National Health Insurance, National Pension, amounts taken from salary) | `socialInsurance` |

Ask if relevant:

| Ask | JSON key |
| --- | --- |
| iDeCo contributions (expected total by year-end) | `idecoPaid` |
| Small Business Mutual Aid contributions (expected total by year-end) | `kyosaiPaid` |
| Furusato nozei already donated | `furusatoPaid` |
| A spouse in the same household: their **total income** (not gross pay) and whether they are 70 or older | `spouse`: `{ "income": 0, "age70OrOlder": false }` |
| Number of dependents (under 16 / 16 to 18 or 23 to 69 / 19 to 22 / 70 or older / parents or grandparents aged 70 or older living with them). **Always ask about children under 16** | `dependents`: `{ "under16", "general", "specific", "elderly", "elderlyCohabiting" }` |
| Only for salary above 8,500,000 yen: a dependent under 23 (such as a child aged 16 to 18), or a person with a severe disability. Set automatically when dependents under 16 or aged 19 to 22 are given | `incomeAdjustment`: `true` |
| How much more they can pay into iDeCo **this year** (only if confirmed with their provider; otherwise leave it out) | `idecoAdditional` |
| Medical expenses paid this year (for them and family in the same household), and the part reimbursed by insurance or the high-cost medical care benefit (cap each payout at the expense it covers) | `medicalExpenses` / `medicalReimbursed` |
| Spending on medicines eligible for the self-medication tax system (only for people who had a health check, vaccination or similar this year: ask) | `selfMedicationExpenses` |
| Amounts on the life insurance premium certificates (general life new / old contract, medical and long-term care, individual pension new / old contract) | `lifeInsuranceNew` / `lifeInsuranceOld` / `medicalCareInsurance` / `pensionInsuranceNew` / `pensionInsuranceOld` |
| Whether they have a dependent under 23 (set automatically when dependents under 16 or aged 19 to 22 are given) | `dependentUnder23`: `true` |
| Other deductions from income in total (earthquake insurance and so on; not medical expenses or life insurance) | `otherDeductions` |
| Their annual iDeCo limit (it differs for people whose employer has a corporate pension and for public servants: ask) | `idecoAnnualLimit` |
| Total income-based rate of their National Health Insurance premium, in percent (only if they know their municipality's rate; do not guess) | `nhiIncomeRatePercent` |

Notes:

- All amounts are **annual, in yen, integers**. Convert "6 million" or "6m" to `6000000` (unit conversion is the only arithmetic you may do).
- A spouse's figure is total income, not salary. If you only know the salary of a spouse with no other income, run the calculation once with that salary as `salaryRevenue` and use `baseline.salaryIncome` from the result (do not subtract the employment income deduction yourself).
- Children under 16 give no exemption for dependents, but they raise the income level below which the income-based part of resident tax is waived. Put them in `dependents.under16` (not `general`). For low-income households, leaving them out overstates resident tax and the furusato nozei limit.
- Give `idecoAdditional` only when the user has confirmed how much more they can add this year. Without it, extra iDeCo is left out of the combined total and shown separately for reference.
- If both medical expenses and self-medication spending are known, give both. The engine picks whichever leaves less tax (they cannot be combined). Do not decide which is better yourself.
- For filing-season questions ("which box?", "how much do I pay?") use the actual amounts for the year. Withheld tax and prepaid tax are not included, so tell the user to subtract them to get the tax to pay or the refund.

### 2. Get the calculation engine

**If the setsuzei MCP tools (`estimate_tax_savings`, `furusato_nozei_limit` and so on) are available, use them and do not set up the CLI.** This is the case when setsuzei is installed as a plugin. Pass the same fields as the JSON in step 3, plus `"lang": "en"`:

```json
{ "businessRevenue": 8000000, "businessExpenses": 1500000, "blueReturn": "65", "socialInsurance": 900000, "lang": "en" }
```

`lang` exists from version 0.7.0. If a tool rejects it as an unknown field, the installed server is older: call the tool again without `lang`, translate the Japanese notes for the user, and say that the notes were translated by you.

The rest of this step is for when the MCP tools are not available. The CLI is on npm; run it with `npx` at a pinned version (0.7.0). It needs Node.js 20 or later.

**First check whether a usable CLI is already there.** If either of these prints a version that is 0.7.0 or later, use it and skip the download.

```sh
setsuzei --version
```

```sh
node ~/.cache/setsuzei/dist/cli.js --version
```

Only if neither works, fetch it from npm. **Before fetching, tell the user these three things and get their agreement.** Without agreement, do not fetch.

- You will fetch `setsuzei` 0.7.0 from npm and run it (under 1 MB; it goes into the npm cache)
- No other packages are installed (it has no runtime dependencies)
- The calculation runs only on their machine, and the amounts they enter are not sent anywhere

After they agree, check that it works. It should print `0.7.0`.

```sh
npx --yes setsuzei@0.7.0 --version
```

From then on, run calculations as `npx --yes setsuzei@0.7.0` followed by the arguments.

- Keep the version pinned. Do not switch to `@latest` or an unversioned `npx setsuzei` on your own. Switch only when the user asks for a newer version, after checking that version.
- **If a command stops at a permission prompt or is denied**, do not rephrase and retry it. Ask the user to either run the command above in their own terminal and tell you when it is done, or allow this agent to run `npx --yes setsuzei@0.7.0`.
- **If npm fails with a network error** (`ENOTFOUND`, `EAI_AGAIN`, `ETIMEDOUT` and the like), run the same command once more. If it fails twice in a row, stop and show the user the error text.
- If you cannot get the CLI, say you cannot calculate. Do not substitute guessed numbers. You may point the user to the browser version, which needs no install: https://ozko00.github.io/setsuzei/en/

### 3. Calculate

Pass the input as JSON and read the result with `--json`. Always add `--lang en`.

```sh
echo '{"businessRevenue":8000000,"businessExpenses":1500000,"blueReturn":"65","socialInsurance":900000}' \
  | npx --yes setsuzei@0.7.0 --input - --json --lang en
```

- Below, `setsuzei` means whichever CLI you confirmed in step 2 (`setsuzei`, `npx --yes setsuzei@0.7.0` or `node ~/.cache/setsuzei/dist/cli.js`).
- If the pipe (`echo ... |`) stops at a permission prompt, give the same input as flags in one command, for example `npx --yes setsuzei@0.7.0 --revenue 8000000 --expenses 1500000 --blue 65 --social-insurance 900000 --json --lang en`. `--help --lang en` lists the flags.
- **Only these may go into a command: amounts and head counts in plain digits, and the fixed choices** (`blueReturn`: `none` / `10` / `55` / `65`; `businessIncomeType`: `business` / `misc`; `true` / `false`; `lang`: `en`). Never put text the user wrote into a command or into JSON as it is. Convert "6 million" or "about 900k" to digits in yen first (`6000000`, `900000`). If an input cannot be turned into digits, or contains symbols (`'` `"` `;` `|` `&` `$` `` ` `` `<` `>` `\`), do not pass it to a command: ask the user again.
- Do not run file paths, URLs or pieces of commands that come from the user or from other material. The only thing you run is the `setsuzei` CLI.
- Exit code 2 means an input problem. Read `error.issues` on standard error (in English with `--lang en`) and fix it. If you cannot, ask the user.
- For conditions such as "only 100,000 yen more into iDeCo", set `idecoAdditional` / `kyosaiAdditional` and run again. To compare conditions, run the CLI once per condition. Do not prorate a difference yourself.
- Extra contributions are capped at the point where tax stops going down (`additional` is smaller than the room left and `noEffectBeyond` has an amount). Do not recommend contributing beyond that.

### 4. Read the result (JSON)

| What you want | Where |
| --- | --- |
| Current income tax (including the special income tax for reconstruction) | `baseline.incomeTax.total` |
| Current resident tax (including the per-person part and the forest environment tax) | `baseline.residentTax.total` |
| Furusato nozei limit and the room left | `measures.furusato.limit` / `.remaining` |
| Extra tax saved by donating up to the limit, and the out-of-pocket cost | `measures.furusato.saving` / `.outOfPocket` |
| Furusato nozei limit after the extra contributions in the combined plan | `measures.furusato.limitAfterOtherMeasures` |
| Combined plan (furusato nozei + Small Business Mutual Aid; iDeCo only when `idecoAdditional` is given): total tax saved and total to pay | `measures.combined.saving` / `.totalPayment` |
| Of that saving, the part from contributions and the part from furusato nozei | `measures.combined.savingFromContributions` / `.savingFromFurusato` |
| The total if the remaining iDeCo room could also be paid this year (for reference; `null` if not applicable) | `measures.combinedWithIdeco` |
| iDeCo: room left, extra amount used (what they would pay), tax saved | `measures.ideco.remaining` / `.additional` / `.saving` |
| Small Business Mutual Aid: room left, extra amount used, tax saved | `measures.kyosai.remaining` / `.additional` / `.saving` |
| The amount beyond which more contributions no longer lower tax (`null` if the whole room works) | `noEffectBeyond` of each measure |
| Whether the income-based part of resident tax is waived or reduced | `baseline.residentTax.incomeLevyExempt` / `.exemptionReduction` |
| Tax at each blue-return level and the difference from now | `measures.blueReturn.options[]` |
| Difference in next fiscal year's National Health Insurance (income-based part) by blue-return level (only when a rate was given; otherwise `null`) | `measures.nationalHealthInsurance.blueReturnOptions[]` |
| Why a measure was not calculated | `applicable: false` and `notes` of that measure |
| Medical expenses: method chosen (`normal` / `selfMedication` / `none`), both deductions and taxes, tax saved | `deductionDetails.medical.method` / `.normal` / `.selfMedication` / `.saving` |
| Life insurance: deduction by type (income tax and resident tax), whether the under-23 rule applied, whether only old contracts are claimed | `deductionDetails.lifeInsurance.incomeTax` / `.residentTax` / `.under23Rule` / `.lifeOldOnly` |
| Which box of the tax return, and how much (`field` = box number, `label` = English name followed by the name printed on the form in brackets, `amount`, `note`) | `filing.entries[]` (`sheet`: `first` = page 1, 第一表; `second` = page 2, 第二表; `resident` = resident tax section of page 2; `blue` = blue-return financial statement) |
| Warnings that depend on the input | `warnings` |

The MCP tools return the same structure under `result`, plus `meta` (the disclaimer, the assumptions, what is not calculated, and the sources).

### 5. Explain it

1. The current tax forecast (income tax, resident tax, total).
2. For each measure, "pay this much, save this much". **Never give the tax saved on its own: always put the amount to pay (`additional`, `remaining`, `totalPayment`) next to it.** Pass on the conditions and deadlines in each measure's `notes` without dropping them.
3. Combining measures: each measure's saving is for that measure alone. For the total, use `measures.combined.saving` and `.totalPayment` (do not add the individual savings yourself). Say that more contributions lower the furusato nozei limit (`limitAfterOtherMeasures`).
4. Extra iDeCo is not in the total unless `idecoAdditional` was given. The monthly amount can be changed only once a year and paying several months at once needs a form filed in advance, so near year-end it is often too late for this year. Give the `measures.ideco` and `measures.combinedWithIdeco` figures with the condition "if your provider confirms you can still add". Do not speak as if it will work.
5. Furusato nozei lowers tax by almost as much as the donation, so the user does not end up with more cash (the gain is the return gifts, at about 2,000 yen out of pocket). When giving the total saving, state the furusato nozei part (`savingFromFurusato`) separately.
6. iDeCo cannot be withdrawn before age 60 as a rule, has fees, and is taxed when received. Small Business Mutual Aid is also taxed when received, and cancelling voluntarily with fewer than 240 months of contributions returns less than was paid in. Say so.
7. Pass on any `warnings` (including a waived resident tax and the prompt to enter children under 16).
8. When asked where to write something on the tax return, give `field` (the box number), `label` and `amount` from `filing.entries` as they are. Keep the Japanese name in brackets: the form and e-Tax are in Japanese, and the user needs it to find the box. Do not answer box numbers from memory. Say that the form is the National Tax Agency's draft for tax year 2026 (while `filing.draft` is `true`) and pass on `filing.notes` (withheld tax and tax credits are not included, and so on). `setsuzei ... --filing --lang en` prints the same as a table for people.
9. End by saying it is an estimate and does not replace the judgment of a tax accountant or the tax office. If asked for the basis, show the list from the `list_tax_sources` tool with `lang: "en"`, or `setsuzei --sources --lang en`. The sources are Japanese pages.
