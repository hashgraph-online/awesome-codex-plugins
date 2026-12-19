# Frontend playbook

Use it when the route is frontend: the change alters what a user sees or does, and no request, response or stored field changes. The goal is to render every state the change can reach, with real components and mocked data, and to prove each state with a check, a screenshot and a recording.

## 1. Find the unit to render

- Follow the imports of each changed file up to the page or route that renders it. Test that page, not the component alone, when the page is reachable.
- If the repo has Storybook and the changed component has stories, run those stories first, then add stories for the states below.
- If neither the page nor a story can run on this machine, build a throwaway harness page that mounts the real components with the providers the repo's own tests use (theme, i18n, router, query client). Never copy the component.

## 2. List every rendered value

Before you build fixtures, list every value the changed UI renders, with its source, type, limit and whether it is optional. Include the values people forget: counts in headers, plural labels, badge and status text, timestamps, tooltips, button labels that come from data, and the length of each list. Take limits from the validation schema, the database column, the API contract or the form's `maxLength`. When the front end and the back end disagree on a limit, that is a finding. When no limit exists, record "no limit found".

## 3. Mock the data per state

Force each state at the network or query layer, never by editing the component: Playwright `page.route` and `route.fulfill`, MSW handlers, or a seeded query cache. One handler set per state:

| Axis | States |
|---|---|
| Data size | empty, one item, many (a full page and more), very many (500+ rows) |
| Timing | loading that never ends, slow (3 s), fast |
| Errors | 500, 401 or 403, 404, timeout, a dependency that is down (such as a model call) |
| Shape | null fields, missing optional fields, an unknown enum value, a field with the wrong type |
| Text | 200 characters with no spaces, 80 with spaces, emoji, right-to-left text, pseudo-localized strings (30 to 40% longer), leading and trailing spaces |
| Role | viewer, editor, admin, a flag on and off |

Write the fixture for each state into the plan, with its source: the type in the API client, the OpenAPI file, the i18n file, or the spec.

Worst-case values must be plausible or schema-backed. Use a real naming pattern (a hyphenated surname, a long company email, a one-letter name) or the longest value the back end accepts. Random strings and 5,000-character names prove nothing, and the author will rightly ignore them. Spread the failures across the first rows of a list, the way real data mixes them. Check the counts of exactly 0 and 1 too: "1 members" ships more often than overflow does.

Keep the worst-case fixture after the run. It is the regression test for the next change to the component.

## 4. Drive it and record

Record a video of the whole session and save a screenshot per state. For each state:

- **Machine check:** assert on page text, the accessibility tree (Playwright aria snapshot) or a count, such as "3 warnings" when the fixture has 3.
- **Console and network:** fail on `console.error`, unhandled rejections, failed requests and React key warnings.
- **Layout:** check clipped text (`scrollWidth > clientWidth` on labels without an ellipsis or tooltip), overlap, horizontal scroll, and layout shift between loading and loaded.
- **Context matrix:** the component's real container width first (a card in a three-column grid is not a full page), then 1440, 768 and 375; dark mode if the app has one; reduced motion; 200% zoom on the changed region.
- **Layout shift:** load on a slow network (Slow 4G) with the cache off and the CPU slowed, at a phone and a desktop width. Record each shift with the elements that moved. Check shifts after interaction too: a validation message that pushes the submit button, a label that resizes its button, a count going from 9 to 10. Movement the user asked for, at the moment they asked, is not a shift.
- **Keyboard:** Tab through the changed region and record `document.activeElement` at each stop. The order follows the visual order, focus is visible, Esc closes what opened and returns focus, Enter and Space activate.
- **Accessibility:** run axe (`wcag2a`, `wcag2aa`, `wcag21aa`) after each state. Report only violations that are new compared with the base snapshot.
- **Interaction:** hover every tooltip, double-click every submit, toggle fast, reload in the middle of the flow, go offline.

For stable screenshots, disable animations, hide the caret, freeze the clock, fix the locale and time zone, and wait for fonts.

## 5. Compare with the base

Render the same states on the base snapshot and diff the screenshots. A visual change outside the behaviors in the coverage map is a finding. A change inside it is expected, but still needs its machine check.

## 6. Critique the UI

The critique is a separate pass with its own label, "UX issue". It never changes a pass or fail on its own.

- Look at every screenshot. Judge it against the Nielsen Norman Group heuristics (status visible, match with the real world, user control, consistency, error prevention, recognition over recall, minimalism, help with errors), the repo's design system, and the product's own wording rules.
- Each issue names the element, the screenshot, the heuristic, and a concrete fix. No issue without a visible cause.
- Run the critique twice and keep only issues that appear both times. Keep at most 10, ordered by user impact.
- Name the cause with the symptom. Common pairs: text runs past its box because a flex or grid child keeps `min-width: auto`; a trailing action is pushed off the row because the middle content does not shrink; truncated text has no tooltip or other way to read it; numbers jitter because they use proportional figures; "1 members" comes from a hardcoded plural.
- Check the code too: icon buttons have an accessible name, inputs have labels, no `outline: none` without a replacement focus style, colors come from tokens, copy comes from i18n.

## 7. What counts

- **Product defect:** a state renders wrong against a sourced expectation, such as a wrong count, a missing warning, a crash, a broken keyboard path or a new axe violation.
- **UX issue:** the state works but reads badly. Report it, never block the merge on it alone. Grade it broken (content unreadable, action unreachable, wrong data shown), ugly (readable but visibly wrong), or fragile (fine now, one realistic step from breaking, such as no limit or no fallback). A broken UX issue counts as a product defect only against a sourced expectation, such as the design system or the spec.
- **What held up:** list the worst cases the change already handles. It shows the test was real and tells the author what not to touch.
- **Needs confirmation:** the expectation has no source. Ask the author.
