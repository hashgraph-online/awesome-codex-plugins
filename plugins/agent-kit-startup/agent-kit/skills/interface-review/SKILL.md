---
name: interface-review
description: Review a web interface for a generated look (pills, eyebrows, gradients, excess mono, dividers, nested borders) and for missing states, focus, contrast and layout breaks. Use before shipping UI, on a UI diff, or when asked why a page looks AI-made.
version: 0.1.0
category: quality
---

# Interface review

Finds two kinds of problem in HTML, CSS and JSX: signs that nobody made a design decision, and parts that do not work. It reports. It does not restyle unless the user asks.

## When to use

- Before a new page or component ships.
- On a diff that touches markup, styles or interface text.
- When a page "looks generated" and the user wants to know why.

Code quality of the same diff: `clean-code` skill.

## Rules

1. **The project decides first.** Read its design system, tokens and recorded decisions. A choice written there is not a finding. If the user wants it reported anyway, name the decision next to it.
2. **One sign proves nothing.** A pill or a divider is normal. Report repetition, or a sign with no function.
3. **Say how you know.** Mark each finding `code` (file and line), `render` (seen in a screenshot or running page) or `taste` (a suggestion, never a failure).
4. **No screenshot, no render verdict.** List those checks as "not checked", not as passed.
5. **Leave illustrations out.** Content that is `inert` or `aria-hidden`, such as a scaled product sample, is a picture: skip its contrast, size and names. Count on the served page or one source copy, not on a source plus its prerendered copy.
6. **Name the smallest fix.** Remove before you add.

The numbers below are starting points, not standards, except where WCAG is named.

## Part 1: signs of a generated look

Ask of each one: what would the reader lose if it were gone? If nothing, report it.

| # | Sign | Check | How |
|---|---|---|---|
| 1 | Tags and pills | More than one pill in a row or card, or a pill that is neither a status nor a filter | code |
| 2 | Italics | Italic used to decorate headings or single words. Titles of works and quotes are fine | code |
| 3 | Instrument Serif | This typeface, or another display serif on one word of a sans heading, with no brand decision behind it | code |
| 4 | Negative letter spacing | `letter-spacing` below zero on body text or small labels, or below -0.02em on headings | code |
| 5 | Too much detail | Decorative numbers, coordinates, versions, status dots or icons that lead to no action | render |
| 6 | Dividers | A line between items that spacing already separates, or a line above and below the same block | code, render |
| 7 | Shades and opacities | More than about five grays, or text dimmed with `opacity` instead of a named color | code |
| 8 | Bordered containers | A bordered box inside a bordered box, or every section in its own card | code, render |
| 9 | Overloaded diagrams | More than about nine nodes, or labels too small to read at the size shown | render |
| 10 | Verbose text | A sentence that repeats the heading, or a paragraph that can go without losing a fact | taste |
| 11 | Code breadcrumbs | File paths, `//` prefixes, `~/` or fake terminal prompts used as navigation or decoration | code |
| 12 | Section numbers | `01`, `02`, `03` on sections that are not ordered steps | code |
| 13 | Eyebrows | A small label above most headings that repeats the heading or the navigation | code |
| 14 | Dithering | Dither, grain or noise with no link to the subject | code, render |
| 15 | ASCII images | ASCII art used as an illustration | code |
| 16 | Squircles | The same large corner radius on every element, whatever its size or role | code |
| 17 | Monospace | Mono for prose, buttons or navigation. Code, ids and aligned numbers are fine | code |
| 18 | Capitals | `text-transform: uppercase` on subtitles or on labels longer than about two words | code |
| 19 | Gradients | A gradient behind a page or section, or in text, that carries no meaning | code |
| 20 | Periods in titles | A heading or button that ends in a period | code |
| 21 | Accent bar | A colored left bar or a tinted fill that marks the active or selected item. Change the border color instead | code |

To collect the `code` rows, search the changed files first and the whole surface only for a full review:

```bash
grep -rnE 'letter-spacing: *-|text-transform: *uppercase|font-style: *italic|(linear|radial|conic)-gradient|Instrument Serif' <files>
grep -rnE 'border-left:|inset +-?[0-9.]+px +0 +0|border-radius: *(999|[0-9]{4})|opacity: *0?\.[0-9]' <files>
grep -rnE '<h[1-6][^>]*>[^<]*\.</h[1-6]>|(^|[" ])(uppercase|italic|tracking-tight(er)?|font-mono|rounded-full|bg-gradient-to-)' <files>
```

A match is a place to look, not a finding.

## Part 2: does it work

| # | Area | Check | How |
|---|---|---|---|
| 1 | Main action | The first view has one leading element, and you can name its main action | render |
| 2 | Headings | Levels follow the structure and skip none | code |
| 3 | Width | At 320, 390 and 1440 px nothing overflows, overlaps or is cut | render |
| 4 | Targets | Pointer targets are at least 24 by 24 CSS px (WCAG 2.2 AA, with its exceptions); aim for 44 on touch | code, render |
| 5 | Contrast | Text 4.5:1, large text 3:1, meaningful borders and icons 3:1 (WCAG 2.2 AA) | code, render |
| 6 | Color | Status also has a word or a labeled icon | code |
| 7 | Keyboard | Links are links, actions are buttons, and every flow can be done without a pointer | code, render |
| 8 | Focus | No `outline: none` without a visible replacement. Dialogs take focus and return it | code |
| 9 | States | Hover, focus, active, disabled, loading, empty and error exist where they apply | code |
| 10 | Difficult data | Long names, missing values and a count of one do not break the view | render |
| 11 | Risk | An action that destroys data asks first or can be undone | code |
| 12 | Motion | A reduced-motion variant exists, and frequent actions have little or no animation | code |
| 13 | Late content | Images and late data have reserved space | code |
| 14 | Names | Fields have labels, icon-only controls have accessible names, pages have their own titles | code |

## Part 3: text on the interface

- A button names the action and its object: "Delete file", not "Confirm".
- An error says what happened and what to do next. If the cause is unknown, it says that.
- No invented number, customer or quote. Sample data is labeled as sample.
- Cut: praise of the product, "not X, but Y" used as decoration, groups of three made for rhythm, a closing line that repeats the point, an em dash as a connector.
- Punctuation follows the language of the page. In Portuguese, no comma before "e" in a simple list.

## Report

```markdown
Scope: <files or pages> · Rendered: <widths, or no>

| Finding | Where | How | Smallest fix |
|---|---|---|---|

Kept on purpose: <sign, and the decision that covers it>
Not checked: <rows, and why>
```

Put Part 2 findings first: they stop a user. Group repeats of one sign into one row with a count. If nothing was found, say so and list what was not checked.
