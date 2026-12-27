---
name: calendar
description: >-
  Lists what is scheduled to move markets in the days ahead: Fed rate decisions, high impact economic releases with
  forecast and previous figures (CPI, payrolls, PMIs), and days the US stock market is closed. Up to 31 days ahead,
  filed by New York calendar day. Use when the user asks what is coming this week, when the Fed meets, when CPI or jobs
  data is out, or whether the market is open on a date. Not for company earnings dates (Chord has no calendar of them),
  past results, prices or news. Read only; never signs or moves funds.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/calendar
  version: "1.1.0"
---

# Market Calendar

The dated events that move stocks and crypto, from today (New York time) forward. Fed decisions come from the Fed's
published schedule and economic releases from ForexFactory. Market closures are the scheduled NYSE and Nasdaq holidays
(and the bond market's own closures); half days and unscheduled closures are not listed. ForexFactory publishes one week
at a time, so releases after this week appear from Sunday. Dates of future company earnings are not covered.

## Run it

```bash
python3 scripts/market_calendar.py [--days N] [--kind macro,fomc,hours]
python3 scripts/market_calendar.py --days 7 --impact high --currency USD
```

- `--days`: 1 to 31 days from today (default 7).
- `--kind`: keep only some kinds: `macro` (economic releases), `fomc` (Fed decisions), `hours` (market closed).
- `--impact high|medium|all`: also return the full release list at that impact, any currency (one more call).
  `--currency USD` keeps one currency.

Example: `python3 scripts/market_calendar.py --days 7`

## Read the answer

- `days`: one entry per New York calendar day (`date` is YYYY-MM-DD, with `weekday`), each with its `events`.
- Every event has `kind` and `title`. A timed event has `timeUtc` (UTC). `past: true` means it is already out today.
- `macro`: `currency`, `impact` (High or Medium), `forecast` and `previous` as the source writes them (4.1%, 92K).
- `fomc`: the Fed's rate decision; `timeUtc` is the statement time.
- `hours`: a day the US stock market is closed, with the `holiday`.
- `releases` (with `--impact`): the full release list.

## How to answer the user

1. Answer by day, soonest first, and say the day and time zone: release times in UTC (or convert and say so).
2. Name the events that matter most first: Fed decisions, then US CPI and payrolls.
3. Quote forecast and previous figures exactly as given.
4. Asked when a company reports, say this calendar has no earnings dates and point to the company's investor page. Never
   give a date from memory.
5. Do not predict the outcome of a release.

## Cost

One call; `--impact` adds one. 10,000 calls a month are free; then $0.0003 a call from your ChordSI credit. If the script
exits with code 4, show the person the message: their credit is empty or a limit was reached, and chordsi.xyz/me is
where they top up.
