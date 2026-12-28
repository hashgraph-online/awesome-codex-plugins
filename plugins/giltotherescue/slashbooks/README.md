![Slashbooks: a bookkeeping engine your AI agent runs. Free and open source. A terminal shows a profit and loss report for the Northstar demo company and the files in its books folder.](docs/images/slashbooks-hero.png)

*Real `books` output for Northstar Metrics LLC, a made-up demo company: its 2025 profit and loss, and the files in its books folder.*

# Slashbooks
[![HOL Guard](https://img.shields.io/badge/HOL%20Guard-Verified-green)](https://hol.org/guard)

Slashbooks is a free, open-source engine that keeps a small business's books.
Your AI agent runs it. Code does the math, so the same input always gives the
same numbers. Your books are files on your own computer, and you keep them if
you stop using Slashbooks.

It works in Claude Cowork, Claude Code, Codex, and other agents. Use the
`/books` skill or just ask in plain English.

**[Try the demo](#try-the-demo)** · **[Install](#install)** · **[Common questions](#common-questions)** · **[Website: slashbooks.org](https://slashbooks.org/)**

The agent does the tedious work. It sets up the books, pulls in bank and card
activity, sorts the repeat transactions, closes the month, answers your
questions, and exports the files your accountant needs. You step in for
unfamiliar transactions, missing documents, and accounting choices that need
your judgment.

> **Why I built this:** I was tired of paying for QuickBooks and an outsourced
> bookkeeper for books that were always behind, so I built a bookkeeper my AI
> agent runs and that I control.

Slashbooks works from QuickBooks exports and live bank/card feeds (via
BankSync) and exports the Excel/CSV files your accountant needs; it does not sync
back to QuickBooks or Google Sheets. Optionally, you and your accountant can share
the same books on an online server that supports the Slashbooks client; see
[Local books and online books](docs/cloud.md).

## Try the demo

Northstar Metrics LLC is a made-up company with sample activity for last year
and this year so far. Try Slashbooks on it before you connect any real accounts.

**In your agent.** [Install the plugin](#install), open a parent books folder
such as `~/Documents/books`, and say:

> Let's setup the books for the demo company.

The agent shows the onboarding questions with Northstar's made-up answers and
asks if you want to change any of them. Then it builds the books and leaves a few
transactions for you to review.

**Watch it first.** [![Slashbooks demo: install, the Northstar books, three items to review, and the profit and loss. Click to play the 73-second silent video.](site/images/demo-video-poster.png)](https://slashbooks.org/#demo-video)

[Play the 73-second video](https://slashbooks.org/#demo-video) (silent, no autoplay; it
plays on the slashbooks.org homepage, which shows it after the next site deploy, because
GitHub cannot play MP4 files from a repository). Every terminal line is real output for the made-up Northstar
company. The step where you ask your agent is a title card, not a recording of an agent.

**In a terminal.** You need Python 3.11 or newer and git. On macOS or Linux, run:

```sh
python3 -c 'import os, sys; sys.exit(sys.version_info < (3, 11) and "Python 3.11 or newer is needed" or os.path.lexists(os.path.expanduser("~/slashbooks-demo-venv")) and "~/slashbooks-demo-venv already exists; move it aside first")' &&
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks &&
python3 -m venv ~/slashbooks-demo-venv &&
~/slashbooks-demo-venv/bin/python -m pip install -e ~/slashbooks'[xlsx]' &&
. ~/slashbooks-demo-venv/bin/activate &&
books demo init ~/Documents/books/northstar-demo &&
cd ~/Documents/books/northstar-demo &&
books report pnl --entity . --from 2025-01-01 --to 2025-12-31 --format text
```

The block stops at the first error. It checks that `python3` is 3.11 or newer
and that `~/slashbooks-demo-venv` is free before building a demo-only
environment. It leaves the plugin's own Python setup alone. If the version
check fails, install a newer Python and replace both `python3` commands with
its name, such as `python3.12`. If the environment path already exists, move
it aside before retrying. If you already cloned Slashbooks into `~/slashbooks`,
omit the `git clone` line when you retry.

The last command prints Northstar's profit and loss for 2025 (expense lines
shortened here):

```text
Profit and Loss  2025-01-01  through  2025-12-31
================================================
Accounting basis: cash

Money In
----------------------------------------
  Income › Consulting                           46,900.00
  Income › Subscriptions                       321,390.00
  Total Revenue                                368,290.00

Money Out
----------------------------------------
  (nine expense lines)
  Total Expenses                                95,944.17

--------------------------------------------------------
Net Income                                     272,345.83
```

Build a second demo company and run the same report, and you get the same
numbers. To see the three transactions waiting for review, run `books queue list --entity .`.

The demo covers last year in full plus this year so far. If your current year
is not 2026, use last year in place of 2025. On Windows, download a copy as in
[Install from a copy on your computer](#install-from-a-copy-on-your-computer),
then set up `books` with
[Use the books command yourself](#use-the-books-command-yourself-optional).

## Install

Slashbooks is a free plugin for your AI app. It is not listed in an app store,
so you add it from this GitHub page. It takes a couple of minutes.

You need:

- Python 3.11 or newer on your computer ([download Python](https://www.python.org/downloads/)).
- One of these apps: Claude Cowork (in the Claude desktop app, on a paid Claude
  plan), Claude Code, or Codex.

Slashbooks runs on Windows, macOS, and Linux. On Windows, read
[Slashbooks on Windows](docs/windows.md) for setup notes.

Install the plugin once. Then keep your books in a separate folder, such as
`~/Documents/books/`, with one subfolder for each company.

To hear about new versions, click **Watch** at the top of the GitHub page,
choose **Custom**, and check **Releases**.

### Claude Cowork

1. Open the Claude desktop app and click the **Cowork** tab.
2. Open **Customize**, then **Plugins**.
3. Click **Add** (it may look like **+**), then **Add marketplace**.
4. Choose **Add from a repository**. Type this, then add it:

   ```text
   giltotherescue/slashbooks
   ```

5. Find **Slashbooks** in the list and click **Install**.

Claude may offer to sync updates for you and ask for access to GitHub. You can
skip that. You do not need it to install. To get a new version later, open the
Slashbooks marketplace and click **Check for updates**.

If you see "URL not found," check that you picked **Add marketplace** and
**Add from a repository**. Then type `giltotherescue/slashbooks` with nothing
before or after it. Still stuck? [Open an issue](https://github.com/giltotherescue/slashbooks/issues)
with a screenshot.

### Claude Code

Type these two lines in Claude Code, one at a time:

```text
/plugin marketplace add giltotherescue/slashbooks
/plugin install slashbooks@slashbooks
```

Then start a new Claude Code session so the plugin loads.

### Codex

Run these two lines in your terminal:

```sh
codex plugin marketplace add giltotherescue/slashbooks
codex plugin add slashbooks@slashbooks
```

Then start a new Codex session so the plugin loads.

### Install from a copy on your computer

Use this if you want to read the code first, or if the steps above do not work
for you. It works in Claude Code and Codex. Cowork adds plugins from GitHub, so
use the Cowork steps above.

First, download a copy:

```sh
git clone https://github.com/giltotherescue/slashbooks ~/slashbooks
```

Claude Code:

```text
/plugin marketplace add ~/slashbooks
/plugin install slashbooks@slashbooks
```

Codex:

```sh
codex plugin marketplace add ~/slashbooks
codex plugin add slashbooks@slashbooks
```

If Codex says `slashbooks` is already added from a different source (for
example, you tried the GitHub steps above first), remove that entry, then run the
two Codex lines again:

```sh
codex plugin marketplace remove slashbooks
```

To update later, run `git -C ~/slashbooks pull`. Then, in Claude Code, run
`/plugin marketplace update slashbooks` and `/plugin update slashbooks@slashbooks`.
In Codex, run `codex plugin add slashbooks@slashbooks` again.

### After you install

Create or choose a parent folder for company books, such as `~/Documents/books`.
Each company gets its own subfolder inside it, such as `~/Documents/books/acme-co`.
Do not use the plugin source repo as the company books folder.

Open the parent folder in Claude Cowork, Claude Code, or Codex and say:

> I want to set up books for this company here.

The agent will ask onboarding questions, confirm the company subfolder, and
create the starter files there. Plugin upgrades should never overwrite company
books.

To try the made-up demo company first, say this instead:

> Let's setup the books for the demo company.

### Use the books command yourself (optional)

The plugin brings its own copy of the `books` command, so most people can skip
this. To run `books` in your own terminal, install it from the copy you
downloaded. Use a virtual environment: Homebrew and some Linux Pythons refuse
`pip install` with `externally-managed-environment`.

```sh
python3 -m venv ~/.slashbooks/venv
~/.slashbooks/venv/bin/python -m pip install -e ~/slashbooks'[xlsx]'
~/.slashbooks/venv/bin/books --help
```

On Ubuntu or Debian, run `sudo apt install python3-venv` first. Without it, `python3 -m venv`
stops with an `ensurepip` error and leaves a half-made `~/.slashbooks/venv`. Move that
folder to a backup (`mv ~/.slashbooks/venv ~/.slashbooks/venv-backup`) and run the steps again.

On Windows (Command Prompt), use `py -3 -m venv "%USERPROFILE%\.slashbooks\venv"`, then
`"%USERPROFILE%\.slashbooks\venv\Scripts\python.exe" -m pip install -e "%USERPROFILE%\slashbooks[xlsx]"`.
Add the environment's `bin` (Windows: `Scripts`) folder to your `PATH` to type
`books` alone.

The `[xlsx]` part adds the Excel export. Without it, exports come out as CSV
files. Slashbooks is not on PyPI, so `pip install` with a package name does not
work. Install from the downloaded copy.

The plugin uses this same environment when it exists, so it gains the Excel
export too. To check which Python the plugin runs and how to add Excel support
to it, run `books xlsx-status` or ask your agent. To make the plugin use another
Python 3.11 or newer, set `SLASHBOOKS_PYTHON` to its path.

## Is it for you?

It fits if you run a straightforward SaaS or service business in one currency
(USD by default), you want current books in your own files, and your accountant
reviews the output before tax filing.

It is outside the scope if you need retail, ecommerce, inventory, job costing,
multi-currency, or complex revenue contracts, or if you want it to run payroll,
file taxes, send invoices, or make payments.

## What You Can Do

- Keep cash books (the default), or accrual books that separate income and expenses from their payments. A cash company can turn accrual on later from a date and keep its cash history.
- Keep each company's books in one currency: USD by default, or the currency of its first bank, Stripe or QuickBooks import.
- Record tax facts for your preparer (tax method, fiscal year, prior return method, deposits) and export a tax-line trial balance.
- Record unpaid bills and customer invoices, then match payments without counting income or expenses twice. Keep overpayments and deposits as credits and apply them to invoices.
- Spread annual software or insurance costs across their service months, record customer prepayments as income when earned, and depreciate equipment straight-line.
- Accrue estimates that reverse themselves or are trued up to the actual bill, and write off uncollectable invoices.
- Record adjustments from payroll or tax provider reports and retain the supporting documents.
- Start accrual books from scratch, from a cash-basis company, or from QuickBooks.
- Keep the books in files you own on your computer, with Beancount-style exports
  when you need plain text.
- Connect Stripe, Mercury, and bank feeds, or have your agent build a connector for anything else.
- Schedule authorized bookkeeping preparation with current books ready for review; final close requires explicit authorization.
- Review unfamiliar transactions before they become trusted rules.
- Ask about recorded income, expenses, unpaid balances, overdue amounts, or what needs attention before close.
- Get financial statements, supporting schedules, charts, and accountant exports without clicking through an accounting app.
- Collect and validate the QuickBooks Online reports needed for a migration or backtest.
- Backtest against QuickBooks exports (see where the numbers match and where they differ) before trusting a migration.
- Export the workbook and CSV files your accountant needs at tax time. Reconcile each bank account first; export needs a saved reconciliation.

For example, ask your agent:

> Record this contractor bill for July; we have not paid it yet.
>
> Spread this annual software payment across the months it covers.
>
> Match this customer receipt to what they owe us.
>
> Prepare July and tell me what still needs attention before we close.

The agent should explain the proposed result, the supporting document, whether a
payment is already recorded, and what balance will remain. You do not need to
choose internal record IDs or prepare accounting input files. See the
[accrual task guide](docs/accrual.md) for examples and supported limits, and
[accrual recipes](docs/accrual-recipes.md) for a tested request for each pattern.

## Status

Slashbooks is beta software. Review its output and use professional judgment for
accounting and tax decisions.

- **One ledger, a default view.** Each company keeps one ledger. Its basis (cash or
  accrual) is the default view for reports, answers and exports; cash is the default.
  `books report ... --basis cash|accrual` shows the other view for one command.
- **Accrual later.** A cash company can turn accrual on from a tracking start date
  (`books accrual enable`), list the invoices and bills still open on that date, and
  then change the default view (`books entity set-view`). Earlier periods stay cash,
  and published statements keep their basis. Accrual covers one company, for services
  and SaaS businesses; see [accrual books](docs/accrual.md).
- **One currency.** Each company keeps its books in one currency, USD unless the first
  import or a person sets another. There is no currency conversion and no
  multi-currency. Currencies with zero or three decimal places (JPY, KWD) are not
  supported yet; see [company currency](docs/company-currency.md).
- **People decide settings.** An agent can preview the currency, the default view,
  accrual tracking, the fiscal year and the tax settings. A person applies them; see
  [agent controls](docs/agent-controls.md).

Slashbooks is not tax, legal, accounting, payroll, inventory, or investment advice.
It doesn't replace professional review, and it isn't designed for businesses
that need payroll or tax calculations, inventory costing, complex revenue contracts,
or enterprise accounting controls. We're open to expanding what it covers; if you'd like to help,
see [CONTRIBUTING.md](CONTRIBUTING.md).

## Common questions

**Does the AI do the math?**
No. Code does the math. The `books` program posts entries, checks balances, and
builds reports. The same entries always give the same totals. The AI agent runs
the steps, suggests categories, and asks you about anything unclear. The model's
temperature does not touch the math, so lowering it is not needed for steady
numbers. See [For accountants](docs/for-accountants.md).

**Can I use it for personal finances?**
Slashbooks is built for a small business. Its accounts, reports, and accountant
files assume a business. It fits well if you freelance, run a side business, or
own a single-member LLC. It has no budgets, and we have not designed or tested
it for household money.

**Does it work with local models?**
The `books` program runs on your computer and does not call any AI model. The
plugin's guided steps are written for Claude Cowork, Claude Code, and Codex. Any
assistant that can run commands on your computer can use the same `books`
command, including one that runs a local model. We have not tested local
models. Try the demo company first and check the results.

**Can I hand my books to my accountant at year end?**
Yes. Slashbooks exports the Excel workbook and CSV files accountants usually
ask for. It can also export a trial balance grouped by tax form line. Your
accountant still reviews the books, and we cannot promise they will sign off.
Slashbooks is not tax advice. See [For accountants](docs/for-accountants.md)
and [Tax handoff](docs/tax-handoff.md).

**Does it handle accruals?**
Cash books are the default. You can turn on accrual books for one company, in
one currency, for a services or SaaS business. They track unpaid bills and
invoices, spread prepaid costs and customer prepayments over time, and record
straight-line depreciation. Slashbooks does not calculate payroll, taxes, tax
depreciation, inventory costs, or complex revenue contracts. Accruals are easy
to get wrong, so have your accountant review them. See
[Accrual books](docs/accrual.md).

**I use QuickBooks. How do I switch?**
There is no one-click move. Export your QuickBooks reports first. Keep the same
basis, cash or accrual. Match your opening balances, then compare Slashbooks to
the QuickBooks reports for the same months before you rely on it. The backtest
shows where the numbers match and where they differ. See
[QuickBooks imports](docs/imports.md) and [Accrual books](docs/accrual.md).

## Docs

To use Slashbooks for a company, read:

- [How to do your books with Slashbooks](docs/doing-your-books.md)
- [Accounting philosophy](docs/philosophy.md)
- [For accountants](docs/for-accountants.md)
- [Accrual books, reports, and close](docs/accrual.md), including how to turn accrual on for a cash company
- [Accrual recipes: a tested request for each pattern](docs/accrual-recipes.md)
- [Supporting documents and request reference](docs/accrual-intake.md)
- [Tax handoff: source coverage, tax method view, and tax-preparer export](docs/tax-handoff.md)
- [Connectors](docs/connectors.md)
- [BankSync setup](docs/banksync.md)
- [CSV, QuickBooks, and file imports](docs/imports.md)
- [Company currency](docs/company-currency.md)
- [QuickBooks Online API reference sync and opening review](docs/quickbooks-sync.md)
- [Work events](docs/work-events.md)
- [Caller controls and person-only settings for connected agents](docs/agent-controls.md)
- [Financial statements: structure, cash flows, comparative periods](docs/statements.md)

## Workflows

Start with `/books` or natural language like “do my books here.” That router
checks whether the current directory already has an entity and sends the agent to
the right workflow.

```text
/books
├── /books-onboard      set up a company, sources, and opening balances
├── /books-qbo-fetch    collect the required QuickBooks Online reports
├── /books-backtest     compare against QuickBooks exports before trusting it
├── /books-checkup      review setup, mappings, and close readiness
├── /books-close        import activity, review unknowns, and finalize a period
├── /books-dashboard    create dashboards, snapshots, and formatted reports
├── /books-review       resume or work through queued transactions
├── /books-ask          answer questions from the ledger
├── /books-feedback     draft an implementation-ready Slashbooks feedback handoff
└── /books-export       export the workbook and CSV files accountants need
```

The agent workflows call the `books` CLI and don't compute financial totals
themselves. Any assistant with CLI/API access can discover `books accrual schema`
and use the same contracts; plugin skills are optional guidance. Persistent or
scheduled assistants need access to the selected books and explicit delegated
authority. Scheduling does not authorize a close, publication, or money movement.
See [source-neutral intake and authority](docs/accrual-intake.md).

## Company Data

Each company has its own folder. [Your company folder](docs/company-folder.md)
explains what is in it, where credentials go, and how to get a Beancount file.

By default, Slashbooks stores company data locally in the company directory you
choose, and the plugin does not host your books. Optionally, during onboarding you can
connect a folder to an online server that supports the Slashbooks client, where you and your
accountant share the same books. The plugin, commands and accounting rules are the
same in both cases. See [Local books and online books](docs/cloud.md).

## Development

### For developers

The command line has no runtime dependencies. The tests import the installed
package, so install the checkout into a virtual environment first, as CI does:

```sh
cd ~/slashbooks
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests
```

The public command is `books`.

To try accrual books locally in a new company folder:

```sh
books entity init ~/Documents/books/acme --name "Acme" --basis accrual --business-type saas --cutover-date 2026-01-01
books accrual accounts --entity ~/Documents/books/acme --format text
books accrual schema
```

[Accrual recipes](docs/accrual-recipes.md) walks through a request for each pattern,
from an unpaid bill to the month-end close.

To test your checkout through an agent, add it as a local marketplace with the
steps in [Install from a copy on your computer](#install-from-a-copy-on-your-computer).
The [development notes](docs/development.md) cover local demo books and plugin testing.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Do not commit API keys, bank exports,
QuickBooks exports, company ledgers, generated reports, or entity directories.
Find operator and developer guides in the [documentation index](docs/README.md).

## Support

For bugs, feature requests, and questions, open a GitHub issue.

## License

Apache-2.0. See [LICENSE](LICENSE).

Project names and logos are not licensed under Apache-2.0. See
[TRADEMARKS.md](TRADEMARKS.md).
