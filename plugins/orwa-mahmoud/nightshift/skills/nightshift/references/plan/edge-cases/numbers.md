# Numbers — an item that calculates, rounds, converts or stores a number

## When it applies

The item computes a total, a share, an average or a rate, handles money, or parses, stores or
prints a number another program will read.

## Cases

- **Rounding** — a value exactly halfway (2.5, 0.125), which rule applies (half up, half even,
  truncate), and whether each row is rounded or only the total.
- **Floating point** — 0.1 + 0.2, a long sum of small values, two results compared for equality.
- **Money** — amounts kept in minor units, a currency with no decimal places or three (JPY, KWD),
  and a split whose shares must add back to the whole.
- **Limits** — the largest and smallest value the type holds, overflow, and an ID or counter past
  2^53, where JavaScript and many JSON parsers lose integer precision.
- **Zero and negative** — division by zero, an average of no rows, a negative where only
  positives were expected, and negative zero.
- **Locale format** — a decimal comma, thousands separators, and a number parsed from or printed
  for another locale.

## Example lines

- WHEN three items at 0.10 are totalled THEN the total is exactly 0.30
- WHEN 100.00 is split three ways THEN the shares are 33.34, 33.33 and 33.33 and add back to 100.00
- WHEN the average is asked of no rows THEN the item says there are no rows instead of printing NaN
