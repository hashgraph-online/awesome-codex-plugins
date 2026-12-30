# Responsive viewport audit

Use on request for responsive QA. Keep audits read-only. For each in-scope
route list the layout, supported sizes and reachable states, including open
menus, validation, long labels and sticky actions. Use isolated synthetic data.
Disable live side effects before loading. Fix the theme, clock, font readiness,
image loading and scroll position. Verify the intended state after resizing.

## Measure

Read used media and container queries from the project. Resolve relative units
in the test browser and verify media boundaries with `matchMedia`. Pass the
first integer width on the new side of each boundary. Supply unique selectors
and content-box thresholds for horizontal width queries. Test container changes
against actual container size, including when a sidebar opens.

Use the project's existing Playwright fixture with [viewport.mjs](../scripts/viewport.mjs).
Import from the installed skill path. The helper uses the supplied page, returns
measurements and screenshot bytes in memory, and restores the viewport. It
neither launches a browser nor opens routes.

```js
import { sweep, capture } from './scripts/viewport.mjs';
const rows = await sweep(page, {
  breakpoints: [640, 768, 1024],
  containers: [{selector: 'main', threshold: 520}],
  // Optional settle(page) callback can wait for the app's resize handler.
});
console.table(rows.filter(r => r.overflow > 0));
```

Run once per route and state. The sample covers 320 through 1920 CSS px in
40 px steps, 390 px, both neighbors of each breakpoint, observed container
crossings refined to adjacent pixels, and 844 × 390 landscape. Report the actual
sample. Short failures between samples, nonmonotonic changes, missing containers
(null), vertical writing, iframes and shadow DOM need targeted checks. Add any
supported sizes outside the grid manually. Without Playwright, use available
browser tools on the same edges and list gaps. Source alone cannot pass a route.

## Verify and document

Inspect screenshots around each change, the first, largest and last observed
overflow in a run and at least one working size on either side where possible.
Reload directly there. Trace candidate bounds to the actual element, ruling
out intentional scroll regions. Check clipped text even with zero page overflow,
overlays, focus order, zoom and task completion. Narrow the failing interval
one pixel at a time where needed. Group findings by shared cause.

Before editing, restore the failing size, fixture and scroll, and identify a
stable selector. Save the returned PNG to a new local evidence path outside
the app with the project's artifact writer. Example for a Playwright test:

```js
await page.setViewportSize({width: 767, height: 1024});
// Reopen the same synthetic state and wait for it to settle.
await testInfo.attach('orders-767-before', {
  body: await capture(page, 'main .order-actions', 'before'), contentType: 'image/png'
});
```

For authorized repairs fix the shared cause, then repeat with `after` (green
instead of red) and rerun the sweep, including previously working widths.
Report route, state, dimensions, element, measured impact, evidence paths,
unseen states and any new regressions. For review only, return the baseline.
