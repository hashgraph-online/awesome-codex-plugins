# Daily Sales and Traffic trends

Use only validated DAY rows. A date label on a week, month or period total does not establish a daily series. For ASIN × day data, check unique keys and aggregate one product grain per day first. Directly use a single ASIN's daily series for that ASIN. Recompute percentages from sums.

Default to 14 complete calendar days for a trend request without dates. Preserve any requested shorter period. Sort ascending, verify unique dates and flag missing, duplicate or partial days. Resolve duplicates before totals. Never fill a missing date with zero or silently remove a reported zero.

- **Day over day** = 100 × (current − previous) / previous. Use adjacent calendar days only.
- **MA7** = mean of the latest seven days including today. Label a 3–6 day warm-up as partial. Restart after a gap. Flag spikes or drops when 100 × (actual − mean) / mean reaches ±20% or a stated custom threshold. Disclose the threshold and partial baselines.
- **Week over week** = 100 × (latest seven-day sum − prior seven-day sum) / prior seven-day sum. Require 14 distinct consecutive complete days ending on the comparison date. With one week or a gap, give the available totals and explain why the comparison is unavailable.
- **Day of week** — compare average daily sales by weekday in calendar order. Compare Saturday–Sunday average with Monday–Friday average and express the gap relative to the weekday average. Disclose thin or uneven samples.

Zero or unknown denominators yield N/A. Show period total, daily average, best and worst days, anomaly count and the dates that matter. Apply the same comparisons to sessions, units or validated B2B totals where relevant.
