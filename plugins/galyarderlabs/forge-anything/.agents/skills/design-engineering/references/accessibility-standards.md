# Accessibility Standards

The floor under the motion work in `SKILL.md`. Read this before reviewing a UI or shipping a component.

Motion is craft; accessibility is the floor under it. A polished interface that a keyboard user cannot reach is unfinished, and a review that ignores this approves a regression.

- **Contrast:** body text at 4.5:1, large text at 3:1, and the same ratio while hovered, disabled, or on a photo background. Check the reduced-contrast state too.
- **Focus:** every interactive element is reachable by Tab, has a visible focus ring that survives the theme (never `outline: none` without a replacement), and the ring is visible against both the element and the page.
- **Keyboard parity:** anything a mouse can do, a keyboard can do: open, close, submit, dismiss. Escape closes a modal and returns focus where it came from.
- **Semantics first:** a real `button`, `a`, `label`, and heading order before any `aria-*`. A div with a role is the fallback, not the default.
- **Announcement:** state changes a sighted user sees (errors, toasts, counts) reach assistive tech through a live region, and each form error names its field, not just its color.
- **Targets and text:** 24x24 CSS pixels minimum for a pointer target, body text at least 16px, no text baked into an image.
- **Motion:** reduced motion keeps comprehension and drops travel (`prefers-reduced-motion`), nothing flashes more than three times per second, and no animation is the only signal for a state change.
- **Forms:** visible labels, `autocomplete` set, errors next to the field with the fix stated, and no timeout that loses the work.

Run the keyboard pass and the zoom-to-200% pass before calling the work done. Both take minutes and catch most of what an audit would.


## Research source

addyosmani/agent-skills (frontend-ui-engineering), https://github.com/addyosmani/agent-skills
