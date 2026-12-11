# Fidelity: when a yardstick may be believed

A yardstick is believed only while it orders code states the way the full benchmark does. That is measured, never assumed, and measured again every time the full benchmark adds a state. The thresholds below follow DuoDiscover (arXiv:2610.17184).

## Terms

- **State**: one version of the code, identified by its commit.
- **Full score of a state**: the median of its full-benchmark runs. **Yardstick score**: the median of its yardstick runs.
- Work in logarithms of the scores throughout. A log difference is a ratio, so a 5 % gain means the same thing on a fast workload and on a slow one.

## Noise: `sigma`

`sigma` is the run-to-run spread of the full benchmark, estimated from states that were run more than once.

1. For each state with two or more full runs, take the log of each run, subtract that state's mean log, and keep the residuals.
2. Pool the residuals of all such states and compute their sample standard deviation `s`, with `n - k` degrees of freedom (`n` residuals across `k` states).
3. Use the upper end of a 95 % confidence bound on the standard deviation rather than `s` itself: `sigma = s * sqrt(df / q)`, where `q` is the 5th percentile of the chi-square distribution with `df` degrees of freedom. With few repeats this bound is much larger than `s`, and that is the point: a noise estimate from three runs deserves little trust.

No yardstick can be validated until at least one state has been run twice; before that, `sigma` is unknown and every yardstick stays *untested*.

## Resolved pairs

Two states form a **resolved pair** when their full scores differ by more than the noise can explain: the absolute difference of their log full scores exceeds `2 * sigma`, and the states differ by at least 1 %. Only resolved pairs enter the test. A pair the full benchmark cannot tell apart says nothing about whether the yardstick ranks correctly, and counting it adds noise to the statistic.

A pair the yardstick scores as a tie is left out as well.

## The test

Over the resolved pairs, compute Kendall's tau between the yardstick scores and the full scores: count the pairs the two order the same way (concordant) and the pairs they order oppositely (discordant), then

```text
tau = (concordant - discordant) / (concordant + discordant)
```

`tau = 1` means the yardstick never disagrees on the order of a resolved pair; `0` means it does no better than chance; negative means it tends to prefer the slower state.

Significance, by permutation: shuffle the yardstick scores across the same states, recompute tau, repeat a few thousand times, and take `p` as the share of shuffles whose tau is at least the observed one. This is one-sided because only a yardstick that agrees with the objective is useful.

## Status

| Status | Condition | What the search may do with it |
|---|---|---|
| Untested | Fewer than 6 states in resolved pairs, or `sigma` not yet measured | Climb it, and promote to the full benchmark earlier than usual, because those full runs are its calibration |
| Validated | At least 6 states in resolved pairs, `tau >= 0.5`, permutation `p < 0.05` | Climb it, and use it to decide what deserves a full run |
| Invalidated | Was validated or untested, and the evidence now puts tau below 0.5 | Stop using it to promote. Rebuild it or move to the next target |
| Invalidated, negative | tau significantly below zero | Change its kind (see `yardsticks.md`), not its inputs |

Re-run the test after every full-benchmark run. Drift is normal: as the code changes, the target's share of the time moves, an edit outside the target starts to matter, and a yardstick that ranked well at the start stops doing so. In the paper's runs, a little over 40 % of the yardsticks were invalidated at some point. An invalidated yardstick costs budget; it does not cost correctness, because every reported gain was a full-benchmark number anyway.

## Getting resolved states early

A yardstick needs six states before it can be validated, and states come from full runs, which are the budget. Two ways to get there without wasting runs:

- The baseline and every promoted candidate count, whichever target they came from, as long as the yardstick can score them.
- Candidates that the yardstick ranked very differently make better calibration states than near neighbours, because the full benchmark is more likely to resolve them.

## What to write in the run log

For each yardstick, after each test: its kind, cost ratio, the states and pairs it was tested on, tau, `p`, its status, and what changed since the last test. The final report quotes the last line for each yardstick.

## Worked shape (invented numbers)

Five states have full scores whose logs are spread wider than `2 * sigma`, and a sixth sits within noise of the baseline, so it drops out. Of the ten resolved pairs among the five, the yardstick orders eight the same way and two the other way: `tau = (8 - 2) / 10 = 0.6`. Five states is below the minimum of six, so the yardstick stays untested even though tau clears 0.5. One more resolved state, with tau still above 0.5 and a permutation `p` below 0.05, validates it.
