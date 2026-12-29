> The calls below are Candor MCP tool calls. Replace placeholders such as `TRANSACTION_ID` with values from earlier responses; where an `input` names an operation instead of showing an object, `candor_schema` lists its fields.

# Reports

A report is a page you save for the person in Candor. They open it on the
Reports tab, on the web and in the app, labelled as written by you, instead
of a page left behind in a chat. Offer one for an answer they will come
back to or want to explore:
a dashboard of what they watch (live), a projection with controls they can
change, or a review of a period to keep (snapshot). Save it and share the
link only when requested or agreed.
Answer one-off questions in chat. Saving a page keeps it in Reports.
When sharing a report, link to it and focus the conversation on the decision
and any caveats that could change it.
Pin or place it only when requested or covered by an existing preference.

- **Live** reads Candor's figures each time they open it. Compute relative
  dates in the page (this month, the last 90 days).
- **Snapshot** freezes the figures at the save, for a review of what
  happened. List every read the page makes in `reads`, each as its name and
  arguments (`{ "name": "get", "arguments": { "operation": "goals.list" } }`),
  with fixed dates; Candor runs them as part of the save and the page gets
  those stored results.

## Reuse a calculation

Use `measures.list` to find a calculation the person already saved. A live
report can call `candor.query({dataset:"cashflow",filters:{measure:{key:"contractor"}}})`.
The key follows edits. Include `revision` beside the key to keep the original
assumptions while reading current records. Show the version and period from
`data.measure`. If the read fails or the value is withheld, explain what needs
review. Never substitute zero. Removing the page leaves the calculation intact.

For a household or business cash deadline use `available_liquidity` with `through`, a
reserve and dated commitments. Put a purchase in commitments on its payment
date. Use `funding_goal` only for extra cash needed throughout the period.
Show the lowest balance and how much is still needed, with the deadline.
Only compare scenarios when both have status `estimate`. Otherwise
use `measure.review` and the suggested reads to explain what to check.
Ask which card a bank payment covers if the link is unclear. Only record
a link when the person confirms it. Then rerun the calculation.

To try a different cost, query the full definition from the cashflow schema
with that change. Only use `measures.save` when asked to keep the calculation.
Supply a title, key, definition and `expected_revision` (0 for a new key).
After a conflict, read what changed before editing again. Saving a measure
never schedules a check or moves money.

For a watched decision, read `decisions.list` and match its id to the opening's
`decision_id`. The original figures are in `measure_evidence.reading`. A pinned
query uses today's records. Use the key alone for the current plan. Only
`met` and `below` settle the threshold. A provisional figure cannot settle it.

## Start from a template

Check what this workspace offers before writing HTML.

```text
candor_get({
  "operation": "templates.list",
  "reason": "See the available report templates"
})
candor_get({
  "operation": "templates.list",
  "reason": "Find a page for the payoff question",
  "args": {
    "search": "pay off my cards"
  }
})
candor_get({
  "operation": "templates.get",
  "reason": "Read the payoff page and its inputs",
  "args": {
    "template": "debt_payoff"
  }
})
```

Personal offers pages such as `debt_payoff`, `cash_runway`, `checking_ahead`,
`goals_plan`, `spending_creep`, `home_equity`, `spare_cash`, and `period_recap`.

Personal + Wealth also offers `wealth_household_brief`, `wealth_portfolio_xray`,
`wealth_decision_comparison`, `wealth_retirement_simulation`,
`wealth_tax_projection`, `wealth_tax_loss_harvest`, `wealth_cpa_brief`, and
`wealth_estate_summary`.

Business includes `cash_ahead`, `pay_yourself`, and `tax_estimate`.
Use the key and input definitions the workspace returns.

Read the template with `templates.get`. Check its reads, time period, and
assumptions against the question. When it fits and includes a `reference_page`,
start a new `report_key` with `from_template`, a
distinctive `title`, a `summary`, and the owner's inputs in `values`.
The page supplies its mode and snapshot reads. Send targeted `edits` if a
detail needs changing. If the template fits but has no `reference_page`, write
`html` and pass its key in `template`. Use custom HTML for a new question.
Call `reports.preview` before `reports.save` for both custom pages and
`from_template` pages.

## The page

One complete HTML document, from a doctype to `</html>`, up to 500 KB. It
runs in a sandbox with no network, so inline every script, style, and image;
a library you need (D3, say) goes inline too. Candor adds a runtime before
your code:

- `candor.query(arguments)`, `candor.get(arguments)`,
  `candor.snapshot(arguments)`, `candor.changes(arguments)`, and
  `candor.visualize(arguments)` read exactly what the matching Candor read
  returns to you: a dataset query, a read operation such as goals.list, a
  multi-dataset snapshot, a period comparison, or a dashboard panel. Each
  takes that read's own arguments, without a reason, and returns the same
  result, so build the page against results you have already seen in this
  conversation: rows are under `result.data.page`, and panels under
  `result.panels`. `candor.callServerTool` returns the raw MCP result, with
  that same envelope in `structuredContent`.
- `candor.watch("query", arguments, onResult)` (or "get", "visualize", and
  so on) calls `onResult` with the first result and again whenever the
  figures change. Use it in live pages that should move with the data.
- On a live page, read a control from `candor.state.key`, falling back to
  `candor.values.key` or the record. Call `candor.setState({ key: value })`
  in the control's input or change handler so it reopens where they left it.
  Drawing the page should never write defaults.
- `candor.money(text)` turns an amount as Candor writes it ("USD -1,234.56")
  into a number for a chart. Keep the original text for anything you print.
- `candor.render(element, result)` draws a `candor.visualize` result with the
  dashboard's own panels. A panel brings its own surface and heading, so put
  it straight in the page or beside a section, never inside one.
- `candor.chart(element, spec)` draws a chart with Candor's chart library
  (below).
- `candor.agent` is your name as Candor shows it ("Claude", say), or null.
  Put it in the tag on your own arithmetic, falling back to "Your agent".
- Link to Candor wherever a figure has detail behind it, with a plain link by
  path or `view_url`: `/transactions?q=Whole%20Foods`,
  `/transactions?category=Dining`, `/budget`, `/recurring`, `/goals`,
  `/accounts`, another report at `/reports/<report_key>`. They open in place.
  A link outside Candor asks the person first, and `#section` links scroll the
  page. `candor.openLink(url)` does the same from a script. Never set
  `location` yourself: Candor stops a page that navigates away.

Never type an amount the reads can supply; read it, so the page cannot drift
from the records. Figures you worked out yourself (a projection, a what-if)
can sit in the page; say they are yours and state the assumptions.

## Looking like Candor

Candor shows the title and author above the page. Never write an `<h1>`.
Give the report a title the person will recognize in their library.

- Lead with `<section class="answer">`. Wrap a short `<p class="eyebrow">`, the
  answer in `<p class="figure">` (tabular figures, optional `<span class="unit">`), and
  a sentence in `<p class="why">` explaining what drives it inside one `<div>`. If a figure needs an
  APR or another missing input, name it. Put the supporting figures beside
  the answer in `.sum`. Use `.sum.plain` for label/value pairs, or add a
  first span with the arithmetic sign. Mark the result row `.total`.
  Use `<span class="swatch blue">Base</span>` and matching tone classes for
  a ledger that doubles as the key. Set `legend: false` on its chart.
- Give the figure one short consequence and two to four supporting rows.
  Keep material caveats and missing records visible. Put the evidence in
  `.picture` before its sibling `.controls`. For four inputs use
  `class="controls inline paired"`. Wrap a field in
  `<span class="amount">$<input type="text" inputmode="decimal"></span>`
  inside its label, or put % after the input. Format on blur. Use
  `.presets` with `aria-pressed` buttons and a `.reset` button that clears
  just those overrides with `candor.setState({pay: undefined})`.
  Put secondary inputs in
  `<details class="assumptions"><summary>Tax assumptions</summary><div class="controls paired">…</div></details>`.
  Show a numeric input once with its unit. Sliders need a live readout.
  Redraw locally on input, debounce saves and costly reads, and discard
  replies from older revisions.
- Use a `<section>` with an `<h2>` for supporting detail. Pair sections in
  `.impact-grid` for two outcomes. Use `ol.milestones` for dates and
  `ol.sequence` for steps, with `.value`, `small` and an optional
  `.meter.progress` in each item.
  Use `.split` for unequal columns or `.flats` for equal columns. Use
  `section.flat` for a section under a rule, `ul.rows` for line items,
  `.parts` for a proportional bar, and `.meter` for progress. A `.delta.good` or
  `.delta.bad` pill can give a change its sign and amount. Use `.up` (green)
  for a favorable figure and `.down` (red) for an unfavorable one. Give
  a `.bar-fill` a percentage width and a tone class such as `blue`,
  `progress`, `in`, `out`, `ink`, `ghost`, `accent`, or `chart-1` to `chart-8`.
- Put assumptions in `<details class="figured"><summary>How this is figured</summary>…</details>`.
  Follow it with `.asks` (an `h3` and an `ol`) only when the person can
  supply something missing. End with one quiet line in `footer.whose`.
- A `.tag.agent` beside a figure names your estimate, `.tag.you` marks an
  owner input, and `.tag.hold` names a missing input. Keep tags to 1–3 words;
  put longer caveats or footnotes in `<p class="note">`. Leave record figures
  untagged. Mark a whole estimated column once in its header and explain
  the tags in the footer. Candor supplies the fonts, colors, and phone layout.

A save is refused when the page breaks its sandbox: anything loaded by
address, network calls, code that navigates the page, `vh` units, or a script
that does not parse. The refusal says what to fix. A saved page's warnings say
what would make it read better, and `reports.get` shows `page_error` when the
page threw for the person.

## A starting point

```html
<!doctype html>
<html><head><title>Monthly cashflow</title></head>
<body><main>
  <section class="answer">
    <div><p class="eyebrow" id="month">Monthly cashflow</p>
      <p class="figure" id="lead">Reading cashflow…</p>
      <p class="why">Transfers and card payments are excluded.</p></div>
    <div class="sum plain"><div><span>Earlier month</span><span class="fig" id="earlier"></span></div></div>
    <div class="picture" id="chart"></div>
    <div class="controls paired">
      <label>Months to show <output id="shown" for="count"></output><input id="count" type="range" min="2" max="12"></label>
      <fieldset class="segmented"><legend>Show</legend>
        <label><input type="radio" name="flow" value="spending">Spending</label>
        <label><input type="radio" name="flow" value="income">Income</label>
      </fieldset>
    </div>
  </section>
  <footer class="whose">Figures come from your recorded USD cashflow.</footer>
</main>
<script>
  const el = id => document.getElementById(id);
  const count = el("count");
  count.value = candor.state.count ?? 6;
  const radios = [...document.querySelectorAll('[name="flow"]')];
  radios[candor.state.flow === "income" ? 1 : 0].checked = true;
  let months = [];
  function draw() {
    el("shown").textContent = count.value;
    const flow = radios.find(r => r.checked).value;
    const key = flow + "_by_currency";
    const rows = months.slice(-Number(count.value));
    const latest = rows.at(-1);
    const amount = row => row?.[key]?.USD;
    const money = row => amount(row) == null ? "No USD figure" : candor.formatMoney(amount(row));
    el("lead").textContent = money(latest);
    el("month").textContent = [flow === "income" ? "Income" : "Spending", latest?.month].filter(Boolean).join(" · ");
    el("earlier").textContent = rows.length > 1 ? rows[0].month + " · " + money(rows[0]) : "No earlier month";
    candor.chart(el("chart"), {
      type: "bar", x: "month", highlight: { x: latest?.month ?? "", color: flow === "income" ? "flow-in" : "ink" }, barSize: 40,
      data: rows.map(m => ({ month: m.month, amount: amount(m) == null ? null : candor.money(amount(m)) })),
      series: [{ key: "amount", label: flow === "income" ? "Income" : "Spending", color: "ink" }]
    });
  }
  let save;
  count.oninput = () => {
    draw();
    clearTimeout(save);
    save = setTimeout(() => candor.setState({ count: Number(count.value) }), 120);
  };
  radios.forEach(r => r.onchange = () => { candor.setState({ flow: r.value }); draw(); });
  candor.watch("query", { dataset: "cashflow" }, ({ data }) => {
    if (!data?.result?.months) {
      months = [];
      draw();
      el("lead").textContent = "Cash flow unavailable";
      return;
    }
    const incomplete = data.result.coverage?.incomplete_months ?? [];
    months = data.result.months.filter(m => m.transaction_count > 0 && !incomplete.includes(m.month))
      .sort((a, b) => a.month.localeCompare(b.month));
    draw();
  });
</script>
</body></html>
```

## Charts

Choose the picture that answers the question.

- **Parts of one positive total** use the template's `partsBar(node, [[label, amount, tone, formattedAmount], …], key)` when present.
  In custom HTML use `.parts` with a positive inline `flex-grow` on each child and a
  matching `.parts-key` list. The helper is local to templates. Never use
  proportions for losses or offsets.
- **Two to four alternatives** use `type: "bar", layout: "vertical", valueLabels: true`.
  For signed amounts add `zeroLine: true` and set `negativeColor: "flow-out"`
  on the series.
- **Change over time** uses evenly spaced dates. Keep missing observations
  null. Use `points` for milestones, `referenceLines` for thresholds and
  `endLabel` on each path to show where it lands.

Draw every chart with `candor.chart`, even when the person names a library:
it is already on the page, needs nothing copied in, and looks like Candor. Do
not hand-draw bars in SVG or CSS, and do not look for a copy of the library.

`candor.chart(element, spec)` draws bar, line, and area charts, mixed in
one chart, with the dashboard's conventions: a hairline grid, rounded bars,
a tooltip on every mark, and Candor's colors.

- `data`: rows of plain numbers; `x`: the key each row is placed by.
- `series` entries take `key`, `label`, and optionally `kind` (bar, line, or
  area), `color`, `stack`, and `axis`. Draw plans, projections, and balances
  ahead in slate blue (`chart-1`). Use `ink` for a competing path and
  reserve `ghost` for a secondary baseline. Use teal
  (`progress`) for progress toward a savings goal, green (`flow-in`) for
  money in, profit, or savings, and muted crimson (`flow-out`) for an
  overrun, shortfall, or loss. Use `ink` for spending beside income. For a
  category breakdown, use `chart-1` through `chart-8`. A bar series can
  set `negativeColor: "flow-out"` to mark losses below zero. Series with the
  same `stack` stack.
  `axis: "right"` uses the second axis.
- Never set `dashed: true` on a data series. Reserve dashes for
  `referenceLines`, such as a budget, cash floor, or zero.
- `points: [{ x, label }]` marks a milestone with a persimmon dot, halo,
  and automatically placed label. Add `series` to name a series by key
  (the first is the default). Use `curve: "step"` for balances that hold
  until a payment. `highlight: { x, color }` singles out a bar and fades
  the rest to ghost. To mark several months, pass their keys as an array
  in `x`. Set `keepOthers: true` to preserve other bars’ colors. Omit `color` to keep its series color. `barSize` caps
  its width in pixels, and `grid: false` quiets a simple trajectory.
- `y` and `y2`: `{ format: "money" | "percent" | "number", currency, hide,
  zero }`. Axes and tooltips read as money unless `format` says otherwise.
- `layout: "vertical"` draws horizontal bars with categories down the side.
  Bars for named things turn that way on their own on a phone.
- `referenceLines`: `[{ y, label }]` or `[{ x, label }]`, such as a budget.
- `height` in pixels (280 by default), `legend`, `smooth`.
- A range: a series with `kind: "band"`, `low`, and `high` shades between
  two fields of each row, such as the range most simulated outcomes stay
  inside, or the gap between what is owed and what is set aside. Give it its
  own `key`. `tooltip: false` or `legend: false` on any series keeps it out
  of the tooltip or the key.
- `endLabel` on a line or area writes what it comes to beside its last
  point, such as "$3.9M in a typical market". Use it over `points` when two
  lines end close together.
- `paths: { data, alertBelow, label }` draws whole outcomes faintly behind
  the series, such as simulated lifetimes behind the typical one. `data` is
  a list of paths, each a list of values in row order. A path that falls to
  `alertBelow` (0 for money that runs out) ends there in persimmon.
- `valueLabels: true` writes each bar's figure at its end, so `y: { hide:
  true }` can drop the axis. `zeroLine: true` draws a solid line at zero for
  bars that run both ways. `y` also takes `signed: true`, which writes a
  rise with its plus sign, and `suffix`, such as " pts".

Spending by month, stacked by category, against a monthly budget:

```js
candor.chart(document.getElementById("months"), {
  type: "bar",
  data: months, // [{ month: "Aug", groceries: 612, dining: 240, shopping: 180 }, ...]
  x: "month",
  series: [
    { key: "groceries", label: "Groceries", stack: "spend", color: "chart-2" },
    { key: "dining", label: "Dining", stack: "spend", color: "chart-6" },
    { key: "shopping", label: "Shopping", stack: "spend", color: "chart-3" },
  ],
  y: { format: "money" },
  referenceLines: [{ y: 1200, label: "Budget" }],
});
```

Income and spending as bars, with the savings rate as a line on its own
axis:

```js
candor.chart(document.getElementById("flow"), {
  data: cashflow, // [{ month: "Aug", income: 6210, spending: 5720, rate: 0.08 }, ...]
  x: "month",
  series: [
    { key: "income", label: "Income", kind: "bar", color: "flow-in" },
    { key: "spending", label: "Spending", kind: "bar", color: "ink" },
    { key: "rate", label: "Savings rate", kind: "line", axis: "right", color: "progress" },
  ],
  y: { format: "money" },
  y2: { format: "percent" },
});
```

Top merchants as horizontal bars:

```js
candor.chart(document.getElementById("merchants"), {
  layout: "vertical",
  data: merchants, // [{ name: "Trader Joe's", spent: 412 }, ...]
  x: "name",
  series: [{ key: "spent", label: "Spent", color: "ink" }],
  y: { format: "money" },
  height: 40 * merchants.length + 40,
});
```

A payoff projection with a baseline and a milestone:

```js
candor.chart(document.getElementById("projection"), {
  type: "area", x: "month", data: months, curve: "step", grid: false,
  series: [
    { key: "plan", label: "With extra payments", color: "chart-1" },
    { key: "baseline", label: "At current payments", kind: "line", color: "ghost" },
  ],
  points: [{ x: payoffMonth, label: "Debt-free" }],
  y: { format: "money" },
});
```

A simulation as the range most outcomes stay inside, with the typical and
tough outcomes named at their ends:

```js
candor.chart(document.getElementById("outlook"), {
  type: "line", x: "age", data: years, grid: false, zeroLine: true,
  // [{ age: 65, tough: 2400000, typical: 2400000, strong: 2400000 }, ...]
  series: [
    { key: "range", kind: "band", low: "tough", high: "strong", color: "chart-1", label: "8 in 10 markets" },
    { key: "typical", color: "chart-1", endLabel: "$3.9M in a typical market", legend: false },
    { key: "tough", color: "ghost", endLabel: "$450K in a tough one", legend: false, tooltip: false },
  ],
  y: { format: "money", hide: true },
});
```

What changes an answer, as bars both ways from zero:

```js
candor.chart(document.getElementById("changes"), {
  layout: "vertical", x: "change", grid: false, legend: false,
  data: changes, // [{ change: "Spend 10% more", moved: -5.5 }, { change: "Retire at 67", moved: 1.6 }]
  series: [{ key: "moved", label: "Change in markets funded", color: "flow-in", negativeColor: "flow-out" }],
  y: { format: "number", hide: true, signed: true, suffix: " pts" },
  valueLabels: true, zeroLine: true,
  height: 34 * changes.length + 32,
});
```

For anything the spec does not cover, `candor.React`, `candor.Recharts`, and
`candor.ui.ChartContainer` are Candor's own chart library, and
`candor.mount(element, node)` draws a React element:

```js
const { createElement: h } = candor.React;
const { ResponsiveContainer, ScatterChart, Scatter, XAxis, YAxis, Tooltip } =
  candor.Recharts;
candor.mount(
  document.getElementById("scatter"),
  h(candor.ui.ChartContainer, { config: {}, style: { height: 300 } },
    h(ResponsiveContainer, { initialDimension: { width: 320, height: 300 } },
      h(ScatterChart, null,
        h(XAxis, { dataKey: "day", name: "Day of month" }),
        h(YAxis, { dataKey: "amount", name: "Amount" }),
        h(Tooltip, null),
        h(Scatter, { data: purchases, fill: "currentColor" }))))
);
```

### Three compositions

Use these sample USD numbers only to preview the layout. Replace them with
verified data and label estimates. Keep the ledger and chart in sync.

**One-time pay.** Set `stackTotals: true` on upright bars. Use
`pattern: "hatch"` on a one-time series. An `annotations` entry points at
`x` on `series` (default first), with optional `toX` for the label and
`color` for the leader and text.

```html
<main><section class="answer">
  <div><p class="eyebrow">First-year pay</p><p class="figure">$285,000</p>
    <p class="why">The signing bonus ends after year one.</p></div>
  <div class="sum plain">
    <div><span class="swatch blue">Base</span><span class="fig">$215,000</span></div>
    <div><span class="swatch progress">Annual vest</span><span class="fig">$45,000</span></div>
    <div><span class="swatch hatch chart-3">Signing</span><span class="fig">$25,000</span></div>
  </div>
  <div class="picture" id="pay"></div>
</section></main>
<script>
candor.chart(document.getElementById("pay"), {
  type: "bar", x: "year", stackTotals: true, legend: false, barSize: 48,
  data: [1,2,3,4].map(year => ({year, base:215000, vest:45000, signing:year===1?25000:null})),
  series: [{key:"base",stack:"pay",color:"chart-1"}, {key:"vest",stack:"pay",color:"progress"},
    {key:"signing",stack:"pay",color:"chart-3",pattern:"hatch"}],
  annotations: [{x:1, toX:2, series:"signing", label:"−$25K in year 2"}]
});
</script>
```

**A goal within reach.** Use `differenceBand` for two lines on the left
axis. It switches from `gapColor` to `surplusColor` at the crossing. Both
colors are optional. Paths use straight segments or `curve: "step"`.

```html
<main><section class="answer">
  <div><p class="eyebrow">First year above target</p><p class="figure">2028</p></div>
  <div class="picture" id="path"></div>
</section>
<ol class="milestones"><li>2026<b class="value">$40,000</b></li>
  <li>2027<b class="value">$46,000</b></li><li>2028<b class="value">$52,000</b></li></ol></main>
<script>
candor.chart(document.getElementById("path"), {
  type:"line", x:"year", data:[40000,46000,52000].map((saved,i)=>({year:2026+i,saved,target:50000})),
  series:[{key:"saved",label:"Savings",color:"chart-1"},{key:"target",label:"Target",color:"ink"}],
  differenceBand:{positiveKey:"saved",baselineKey:"target"},
  points:[{x:2028,series:"saved",label:"Goal reached"}]
});
</script>
```

**Monthly paycheck.** Use `type: "arc"` for one row with two nonnegative
parts. Put the part to read first at the start of `series`. Use signed
bars when the parts offset.

```html
<main><section class="answer">
  <div><p class="eyebrow">Monthly withdrawal</p><p class="figure">$4,000</p>
    <p class="why">Set aside $600 for taxes.</p></div>
  <div class="picture" id="check"></div>
</section>
<ol class="sequence"><li>Taxable<b class="value">$1,000</b></li>
  <li>Tax-deferred<b class="value">$2,000</b></li><li>Tax-free<b class="value">$1,000</b></li></ol></main>
<script>
candor.chart(document.getElementById("check"), {
  type:"arc", x:"period", data:[{period:"Monthly",net:3400,tax:600}],
  series:[{key:"net",label:"Take-home",color:"progress"},{key:"tax",label:"Reserve",color:"chart-3"}]
});
</script>
```

## Preview

Always call `reports.preview` before `reports.save`, including for
`from_template`. Send the exact body you intend to save. Inspect the desktop
and phone renders, sideways scroll, script errors, blocked requests, and
failed or unfinished reads. Fix any issues and preview again. For a
preview-only request, stop before saving. If the person wants to keep the
page, save the exact draft you checked. Check its answer against the records it used
and see how the answer changes when you move a control. Use the figures from the preview's
rendered text when you summarize the saved page in chat.

```text
candor_preview({
  "operation": "reports.preview",
  "reason": "Check the desktop and phone page before saving",
  "input": "<reports.preview input object; candor_schema lists its fields>"
})
```

## Save

```text
candor_write({
  "operation": "reports.save",
  "reason": "Keep the person's payoff page",
  "input": {
    "report_key": "my-card-payoff",
    "from_template": "debt_payoff",
    "title": "My card payoff",
    "summary": "Compares the current payoff schedule with an extra $200 per month toward the highest-rate card.",
    "values": {
      "extra_payment": {
        "value": 200,
        "source": "owner"
      },
      "strategy": {
        "value": "highest_rate",
        "source": "owner"
      }
    }
  }
})
```

Saving the same `report_key` again adds a revision and keeps the earlier
ones; reuse the key when you update a report. The `summary` is what you and
later runs read instead of the page, so say what it shows and what it
concluded. The opening lists every saved report; check it before you make a
new one that repeats an old one. Pass the returned link to the person in one
line.

## Read, archive, restore

```text
candor_get({
  "operation": "reports.list",
  "reason": "See which reports exist"
})
candor_get({
  "operation": "reports.get",
  "reason": "Read the saved report",
  "args": {
    "report_key": "REPORT_KEY"
  }
})
candor_write({
  "operation": "reports.archive",
  "reason": "The person no longer needs it",
  "args": {
    "report_key": "REPORT_KEY"
  }
})
candor_write({
  "operation": "reports.restore",
  "reason": "The person wants it back",
  "args": {
    "report_key": "REPORT_KEY"
  }
})
candor_write({
  "operation": "reports.pin",
  "reason": "The person wants it in the sidebar",
  "args": {
    "report_key": "REPORT_KEY"
  }
})
candor_write({
  "operation": "reports.unpin",
  "reason": "The person no longer needs it there",
  "args": {
    "report_key": "REPORT_KEY"
  }
})
```

`reports get` returns the page source only with `include_html`. A report
marked `blocked` tried to leave its page and was stopped; read its source,
remove whatever navigates away, and save a new revision.

## On Today

`reports place` puts a report's tile on Today, four at most, and `reports unplace` takes it off:

```text
candor_write({
  "operation": "reports.place",
  "reason": "The owner wants it on Today",
  "args": {
    "report_key": "REPORT_KEY"
  }
})
candor_write({
  "operation": "reports.unplace",
  "reason": "The owner no longer needs it there",
  "args": {
    "report_key": "REPORT_KEY"
  }
})
```

The owner can do the same from the report's page with Add to Today, and
take off any report, yours too. A report shows `placed_by` (`agent` or
`owner`) while it is on Today, and `owner_took_off_at` once the owner took it
off; the opening marks these as `placed_by_owner` and `owner_took_off_at`.
Leave a report the owner took off where they left it unless they ask for it
back.
