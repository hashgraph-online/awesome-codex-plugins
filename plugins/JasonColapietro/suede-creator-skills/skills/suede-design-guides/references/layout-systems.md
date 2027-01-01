# Layout systems: one lead guide, real numbers

Read this when a project has no layout rules of its own and a surface is being
built, or when a layout is cramped, uneven or misaligned and nothing local says
what the spacing should be. It turns six official design guides into a short set
of numbers and rules to build from.

These numbers are starting points for a build or a fix. They are not review criteria:
in an audit, a value that differs from a guide is a finding only when it breaks
a project convention or visibly harms the task.

## Who decides

Take the first source that answers the question, in this order:

1. An applicable standard or platform requirement (reflow, target size, safe
   areas).
2. The project's own `DESIGN.md`, tokens and components.
3. The guide behind the component library already installed. Check the
   dependencies: `@carbon/*` means Carbon, `antd` means Ant Design,
   `@fluentui/*` means Fluent, `@atlaskit/*` means Atlassian, `@mui/*` or
   Compose Material means Material.
4. A lead guide chosen from the table below.

If steps 1 to 3 settle spacing, grid and breakpoints, stop there. Do not add a
guide to a project that already has a system.

## Choose one lead

| Surface | Lead | Optional second, for a named gap |
|---|---|---|
| iPhone, iPad, Mac, Watch, TV or Vision app | Apple | None. Use Material only for a separate Android build |
| Android app, or one layout spanning phone, foldable and tablet | Material 3 | None |
| Personal, brand or content site | Material 3 for breakpoints and margins | Apple for ordering and grouping content |
| Data-heavy dashboard, SaaS admin, monitoring | Carbon | Ant Design for number columns and form labels |
| Form-heavy back office | Ant Design | Carbon for the larger spacing steps |
| Boards, documents, directories, team tools | Atlassian | Fluent 2 for how regions move between sizes |
| Microsoft 365, Teams or Windows surface | Fluent 2 | None |

Apple's layout page gives principles, safe areas and control sizes but no
general spacing scale or web grid, so it cannot lead a web build alone.

## Keep two guides from clashing

- **One lead, at most one second.** Load the lead's row and rules, plus the
  second's single rule. Never load all six into a build.
- **The lead owns the numbers:** base unit, spacing scale, columns, gutters,
  margins and breakpoints. All of them come from the same guide.
- **The second fills one written gap,** such as "Ant Design: right-align number
  columns". If the lead already covers it, drop the second.
- **Never average or merge scales.** At 700 px Material is in its medium range,
  Carbon is past its 672 breakpoint and Ant Design is still below `md`. Mixed
  breakpoints leave widths where nobody designed the layout.
- **Map, do not import.** Express the values in the project's existing token
  names. A guide's colors, type, corner radii and components stay out unless
  the project already uses that library.
- **Label your own numbers.** When the guide gives no value for something, choose
  one from its steps and say it is your choice, not the guide's.
- **Touch size beats density.** When a dense guide's control is smaller than
  the platform's target, keep the visual size and enlarge the hit area.

## The numbers

Units are the guide's own: pt for Apple, dp for Material, px for the rest. On
the web, treat each as a CSS px.

| Guide | Base | Spacing steps | Grid | Outer margin |
|---|---|---|---|---|
| Material 3 | 8 | Multiples of 8, with 2, 4, 6 and 10 for small gaps [M1] | Column count grows with width, such as 4 on a phone and 8 on an open foldable [M2] | 16 compact; 24 medium and expanded, with 24 between panes [M3] |
| Fluent 2 | 4 | 0, 2, 4, 6, 8, 10, 12, 16, 20, 24, 28, 32, 36, 40, 48, 52, 56 [F1] | Usually 12 columns; gutters are multiples of 4 [F1] | Fixed or percentage, may change per breakpoint [F1] |
| Carbon | 8 | 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96, 160 [C1] | 4, 8, then 16 columns; 32 gutter made of 16 padding on each side [C2] | 0 small, 16 medium to x-large, 24 max [C2] |
| Atlassian | 8 | 0, 2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80 [T1] | 2, 6, then 12 columns; gutter 12, or 16 from 1024 [T2] | 16, or 32 from 1024 [T2] |
| Ant Design | 8 for layout, 4 inside components | 8, 16, 24 between levels, then add 8s [D1]; components use 4, 8, 16, 24, 32 [D2] | 24 columns; gutter 16 plus multiples of 8 [D3] | Set a minimum side margin, then let the content area scale [D4] |

Carbon text starts at the margin plus the 16 padding, so its inset is 16 small,
32 medium to x-large and 40 at max [C2]. A 0 margin never means text touching the
screen edge.

| Guide | Breakpoints |
|---|---|
| Apple | None by width. Lay out by compact or regular size class, not by device or orientation [A1] |
| Material 3 | Compact under 600, medium 600, expanded 840, large 1200, extra-large 1600 [M4] |
| Fluent 2 | 320, 480, 640, 1024, 1366, 1920 [F1] |
| Carbon | 320, 672, 1056, 1312, 1584 [C2] |
| Atlassian | 320, 480, 768, 1024, 1440, 1768, measured on the viewport [T2] |
| Ant Design | Under 576, then 576, 768, 992, 1200, 1600; version 6.3 adds 1920 [D3] |

| Control target | Value |
|---|---|
| Apple, iPhone and iPad | 44 × 44 default, 28 × 28 minimum. Mac: 28 × 28 and 20 × 20 [A2] |
| Apple, space around a control | About 12 with a visible bezel, about 24 without one [A2] |
| Material 3 | 48 × 48, even when the icon is smaller [M5] |
| Fluent 2 | 44 × 44 on iOS and web, 48 × 48 on Android [F1] |
| Ant Design | Default button, input and select are 32 high [D2], so on touch enlarge the hit area to the platform's row |
| Carbon, Atlassian | None on the pages cited here. Use the platform's row, or the web minimum below |

These are guide recommendations. The web conformance check is separate: WCAG 2.2
target size (2.5.8, AA) asks for 24 × 24 CSS px or one of its exceptions [W1].

## Rules worth borrowing from any of them

These apply under every lead and do not count as a second guide.

1. **Closer means related.** The gap inside a group is smaller than the gap
   between groups, at every level. Carbon, Material and Ant Design all build
   grouping on this [C1] [M6] [D1].
2. **Use size of step for level.** Small steps (2 to 8) sit inside a control or
   between an icon and its text, medium steps (12 to 24) inside cards and
   sections, large steps (32 and up) between page regions [T1].
3. **Space before lines.** Try more space first; add a divider or container
   when the group is still unclear or is itself a click target [C1] [M6].
4. **Few shared edges.** Top-level blocks line up on common vertical lines.
   Titles and body text share one starting edge, and indentation means "belongs
   to the item above" [A1] [C2] [D5].
5. **Align the outer containers, not everything.** Cards, tables, forms and text
   blocks sit on the grid. Buttons, icons and content inside a card use spacing
   steps instead. The grid covers the main content area, not the side
   navigation [T2].
6. **Most important first.** Place it near the top and the leading side, and
   give it more surrounding space than its neighbors [A1] [C1].
7. **Number columns:** right-aligned, with the same number of decimals [D5]. On
   a phone, stack each row or let the table scroll inside its own container.
   Keep the header and cell relationships for screen readers either way.
8. **Density follows the task.** Tighten tables, lists and long forms that
   people scan or compare. Keep menus, dialogs and alerts at normal spacing, and
   leave the page as a whole somewhere for the eye to rest [M5] [C1].
9. **Cap the width of reading.** Aim for 40 to 60 characters a line [M4].
   Atlassian caps long-form pages at 864 and dashboards or directories at 1296,
   and lets only boards and similar surfaces fill the window [T2]. If the lead
   gives no working width, choose one that fits the content, no wider than its
   largest breakpoint, and record it as your own choice.
10. **Change the layout, not only the scale.** At each breakpoint decide what to
    reveal, divide, resize, move or swap. One pane suits narrow and medium
    widths, two suit expanded, three only the widest [M4].

## Write it down

Before building, record the decision in `DESIGN.md` when the scope covers
creating or changing that file. Otherwise put it in the task's plan or reply,
with a one-line comment beside the tokens. Later passes then follow it instead
of choosing again.

```text
Layout lead: <guide> (why it fits this surface)
Second: <none | guide: the one rule it supplies>
Base unit and steps: <values> -> <project token names>
Columns, gutter, margin per breakpoint:
Max content width: <reading> / <working>
Control target: <value and platform>
Exceptions: <value, where, reason>
```

## Check after every layout change

Render first, then measure. Read the real boxes (`getBoundingClientRect()` or
the browser's inspector), not the class names.

- **Edges:** list the left edges of the top-level blocks. Each distinct value
  needs a reason; a stray 2 to 6 px difference is usually a mistake.
- **Gaps:** compare the gap inside each group with the gap around it. Inside
  must be smaller.
- **Steps:** gaps come from the chosen scale or appear under Exceptions. Optical
  corrections are allowed; name them.
- **Breakpoints:** render just below and at each breakpoint the layout uses, and
  at the narrowest supported width. The page never scrolls sideways, and no
  column is orphaned.
- **Lines and targets:** measure a long paragraph and the smallest control on a
  touch width.

Fix the shared token or container, render the same viewport and state again, and
stop when these hold. Then check real content, long strings, and the loading,
empty and error states.

## Sources

Restated in our own words from the official pages, read 2026-12-25. Guides
change, so open the page before relying on a number for a platform release. No
guide text, code or assets are included. The guides and product names belong to
their owners, who did not make, review or endorse this file.

- **[A1]** Apple, Layout: <https://developer.apple.com/design/human-interface-guidelines/layout>
- **[A2]** Apple, Accessibility, control sizes: <https://developer.apple.com/design/human-interface-guidelines/accessibility>
- **[M1]** Material 3, Spacing tokens: <https://m3.material.io/styles/spacing/tokens>
- **[M2]** Material 3, Grids: <https://m3.material.io/foundations/layout/grids-spacing/grids>
- **[M3]** Material 3, Breakpoint pages: <https://m3.material.io/foundations/layout/breakpoints/compact>, <https://m3.material.io/foundations/layout/breakpoints/medium>, <https://m3.material.io/foundations/layout/breakpoints/expanded>
- **[M4]** Material 3, Breakpoints overview: <https://m3.material.io/foundations/layout/breakpoints/overview>
- **[M5]** Material 3, Density: <https://m3.material.io/foundations/layout/grids-spacing/density>
- **[M6]** Material 3, Spacing: <https://m3.material.io/foundations/layout/grids-spacing/spacing>
- **[F1]** Fluent 2, Layout: <https://fluent2.microsoft.design/layout>
- **[C1]** Carbon, Spacing: <https://www.carbondesignsystem.com/building-blocks/foundations/spacing/overview>
- **[C2]** Carbon, 2x Grid: <https://carbondesignsystem.com/elements/2x-grid/overview/>
- **[T1]** Atlassian, Spacing: <https://atlassian.design/foundations/spacing>
- **[T2]** Atlassian, Grid: <https://atlassian.design/foundations/grid>
- **[D1]** Ant Design, Proximity (Chinese page): <https://ant.design/docs/spec/proximity-cn/>
- **[D2]** Ant Design, `design.md`: <https://ant.design/design.md>
- **[D3]** Ant Design, Grid: <https://ant.design/components/grid/>
- **[D4]** Ant Design, Layout: <https://ant.design/docs/spec/layout/>
- **[D5]** Ant Design, Alignment: <https://ant.design/docs/spec/alignment/>
- **[W1]** W3C, Understanding target size (minimum): <https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html>
