---
name: microinteraction-polish
description: Audit a React interface for missing interaction feedback (async buttons with no pending or success state, destructive actions with no safeguard, tabs that jump, numbers that snap, checkboxes with no response) and fix each gap with a production-ready component from the MicroKit shadcn registry (@microkit). Use when the user asks to polish a UI, make it feel better or more alive, add microinteractions, animations, hover effects, loading or success states, a hold-to-confirm or undo pattern, animated tabs, an animated counter or a theme toggle animation in a React or Next.js project.
license: MIT
---

# Microinteraction polish

A microinteraction is the response an interface gives to one action: the button
that shows it is working, the delete that asks you to mean it, the tab whose
highlight travels instead of teleporting. This skill finds the places where an
interface gives no such response, and fills them with components from
[MicroKit](https://microkit.co), an open source shadcn registry of 59
interactions. Each one ships accessible and copy-owned:
the CLI writes the source into the project and nothing is added to the
dependency tree but what the component itself imports.

The full catalog, with export names and dependencies, is in
[references/catalog.md](references/catalog.md). Read it before choosing.

## Workflow

### 1. Check the project fits

- **React** is required. Next.js App Router, Vite and Remix all work.
- **Tailwind CSS v4** is what the registry ships. Tailwind v3.4 mostly works;
  watch for `light-dark()` colors (see step 4).
- **No Tailwind?** Every component also exists in plain CSS. Take the CSS
  variant from the component's section of `https://microkit.co/llms-full.txt`
  instead of running the CLI.
- Look for `components.json`. If it exists, the shadcn CLI works with no setup.
  If it does not, ask before running `npx shadcn@latest init`, because init
  edits the global stylesheet. The alternative is to fetch
  `https://microkit.co/r/<id>.json` and write `files[0].content` to
  `components/microkit/<id>.tsx` yourself.

### 2. Audit

Read the screens the user pointed at (or the main ones, if they said "the app").
List every moment where the user acts and the interface stays silent or snaps.
Use this map; it covers the cases that matter most.

| Moment in the interface | What is usually missing | MicroKit component |
| --- | --- | --- |
| Button that starts async work (save, complete, submit) | Pending and success states; double submits | `@microkit/complete-spinner-button` |
| Checkout or payment button | Pending state and a trustworthy confirmation | `@microkit/secure-purchase-button` |
| Irreversible destructive action (delete account, drop data) | A safeguard that is not a modal | `@microkit/hold-to-delete-button` |
| Reversible destructive action (archive, remove from list) | An undo window instead of a confirm dialog | `@microkit/fuse-undo-button` |
| Todo or checklist item | Any response to completion | `@microkit/bounce-checkbox` |
| Task with a running status (sync, job) | Progress, then a clear result | `@microkit/progress-ring-check` |
| File upload | A drop target that reacts, progress, and a tap-to-browse path on touch | `@microkit/upload-dropzone` |
| Copy button (API key, command, share link, code) | Proof the copy happened | `@microkit/copy-confirm-button` |
| Saved or completed action with no visible result (settings saved, invite sent) | A confirmation that does not block | `@microkit/stacking-toasts` |
| Editor or form that saves on its own | Saving and saved states the user can trust | `@microkit/autosave-status` |
| Content that loads (profile, feed, card, table row) | A placeholder shaped like the content, then no layout shift | `@microkit/skeleton-reveal` |
| Notifications or inbox entry point | An unread count that reacts when it changes | `@microkit/notification-badge-bell` |
| Settings with on/off options | A switch that responds to the press, not only to the result | `@microkit/squish-toggle-switch` |
| Form submitted with an invalid value | An error that is felt and explained, next to the field | `@microkit/shake-error-field` |
| Sign-up or password change | Live strength and the rules still missing | `@microkit/password-strength-field` |
| One-time code entry (email or SMS verification, 2FA) | Paste and autofill into split boxes, and one verdict for the whole code | `@microkit/verification-code-field` |
| User-ordered list (priorities, playlist, steps) | Reordering by drag and by keyboard | `@microkit/drag-reorder-list` |
| Quantity input (cart, seats, guests) | Feedback on each step; hold to repeat | `@microkit/rolling-number-stepper` |
| Continuous numeric value (size, opacity, spacing) | A faster way than typing | `@microkit/scrub-number-field` |
| Metrics and stats on a landing page | Arrival; numbers just sit there | `@microkit/count-up-number` |
| Tabs with content panels | A selection that travels | `@microkit/sliding-content-tabs` |
| Underline tabs | Same | `@microkit/sliding-underline-tabs` |
| Filter chips or segmented control, maybe overflowing | Same, plus keeping the selection in view | `@microkit/glide-pill-tabs` |
| Icon tab bar (mobile, compact toolbars) | Labels, without the width cost | `@microkit/expanding-icon-tabs` |
| Sidebar navigation | An active indicator that moves | `@microkit/spotlight-indicator` |
| Nested menu (settings, account switcher) | Continuity between levels | `@microkit/blur-glide-menu` |
| Grid of cards | A hover that connects the grid | `@microkit/hover-glide-cards` |
| Media or file preview with actions | Actions that appear on intent | `@microkit/preview-hover-toolbar` |
| Light and dark toggle | A transition instead of a flash | `@microkit/theme-switch-trio` |

Marketing pages also have hover-only CTAs, newsletter, share, download, contact
and social buttons. Those are in the catalog under "Click feedback" and
"Navigation" with the type Hover. Pick by the tone of the page, and use at most
one attention-grabbing CTA per view.

### 3. Propose before installing

Show the user a short table: where (file and element), what is missing, which
component, and its preview link (`https://microkit.co/components/<id>`). Install
only what they accept. Polish is taste, so the user decides.

### 4. Install and adapt

Install with the package manager the project uses:

```bash
npx shadcn@latest add @microkit/<id>      # pnpm dlx / yarn dlx / bunx also work
```

The file lands in `components/microkit/<id>.tsx` (or wherever `components.json`
aliases point) and belongs to the project from then on. **Every component is a
self-contained demo**, so adapting it is part of the job, not an optional extra:

- **Replace simulated work with the real action.** Async components fake their
  work with timers (`LOADING_MS`, `DONE_MS`). Add a prop such as
  `onClick: () => Promise<unknown>`, stay in the pending state while the promise
  runs, go to success when it resolves, and go back to idle when it rejects,
  surfacing the error the way the project already does. Remove a timer that
  stood in for work. Keep a timer that is part of the experience: how long the
  success state lingers, and how long a hold-to-delete must be held, which then
  calls `onConfirm`.
- **Replace hard-coded content with props:** labels, values, items, hrefs,
  `onChange`. Some components already take props (`BounceCheckbox`,
  `CountUpNumber`); the catalog lists every export, including the demo wrappers
  (`BounceCheckboxList`, `CountUpStat`) that show the intended usage.
- **Make it controllable when state lives elsewhere.** Tabs, steppers and
  checkboxes should accept `value` and `onChange` when the parent owns the state.
- **Match the design system.** The accent is MicroKit orange (`#f97316`) and
  surfaces use `light-dark(...)` pairs. Swap them for the project's tokens (for
  example `var(--primary)`) when the project has a brand accent. Match the
  project's control height, radius and font before matching anything else.
- **`light-dark()` follows `color-scheme`, not a `.dark` class.** If the
  project toggles dark mode with a class, make sure dark mode also sets
  `color-scheme: dark` (next-themes does this by default). Otherwise these
  components stay light in dark mode.
- **Keep what makes them safe:** the `motion-safe:` and `motion-reduce:`
  variants, `focus-visible` styles, ARIA attributes, keyboard handlers and the
  `"use client"` directive. Do not strip them to shorten the code.

### 5. Verify

- Run the project's typecheck and lint.
- Exercise each change: the real action succeeds, fails and is retried; it works
  by keyboard; and it still makes sense with reduced motion (DevTools > Rendering
  > Emulate `prefers-reduced-motion`).
- When reporting back, name the MicroKit components used and link each preview,
  so the user can compare the result with the original.

## Restraint

Motion is feedback for something that happened, not decoration. Leave a control
alone when its current behavior is already clear. Never replace the project's
whole Button component with a MicroKit one: wrap or add a variant, so the change
stays where the feedback is missing.
