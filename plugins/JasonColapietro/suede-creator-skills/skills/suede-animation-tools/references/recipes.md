# Tested patterns

One pattern for each common row in the tool table. Each was run in Chromium
143 on December 25, 2026, with motion on and with reduced motion. Test in Firefox and
Safari before you ship, and change names, colors and timing to the project's.

The timing values below are placeholders in one place. Replace them with the
project's tokens.

```css
:root {
  --motion-time: 200ms;
  --motion-ease: ease-out;
}
```

## 1. Menu, dialog or toast in CSS

`@starting-style` gives the way in, and `allow-discrete` keeps the element
visible long enough for the way out. Without support for either, it opens and
closes at once. With reduced motion it fades and stays in place.

```css
[popover] {
  opacity: 0;
  transition-property: opacity, translate, overlay, display;
  transition-duration: var(--motion-time);
  transition-timing-function: var(--motion-ease);
  transition-behavior: allow-discrete;
}
[popover]:popover-open {
  opacity: 1;
}
@starting-style {
  [popover]:popover-open {
    opacity: 0;
  }
}
@media (prefers-reduced-motion: no-preference) {
  [popover] {
    translate: 0 -8px;
  }
  [popover]:popover-open {
    translate: 0 0;
  }
  @starting-style {
    [popover]:popover-open {
      translate: 0 -8px;
    }
  }
}
```

```html
<button popovertarget="filters">Filters</button>
<div id="filters" popover>Status, owner, date</div>
```

For a menu that toggles the `hidden` attribute, use the same rules with
`.menu[hidden]` as the closed state and `.menu:not([hidden])` as the open one.
Set `menu.inert = menu.hidden` in the same handler so its controls can't be
tabbed to while it fades.

## 2. One view to another

Name the thing that stays the same on both views. The browser moves it and
cross-fades the rest. A name must be unique on the page at any moment.

```js
function changeView(update) {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!document.startViewTransition || reduce) {
    update();
    return;
  }
  document.startViewTransition(update);
}

function openDetail(card, detail) {
  card.style.viewTransitionName = "selected-card";
  changeView(() => {
    card.style.viewTransitionName = "";
    card.closest("[data-list]").hidden = true;
    detail.style.viewTransitionName = "selected-card";
    detail.hidden = false;
    detail.querySelector("h2").focus();
  });
}
```

Clear the detail's name when the person goes back, and move focus to the card.

The same call removes or reorders an item in a plain list. Give every row its
own name first, and the browser slides the rest into place.

```js
function nameRows(list) {
  for (const row of list.children) {
    row.style.viewTransitionName = `row-${row.dataset.id}`;
  }
}

function removeRow(row, heading) {
  const next = row.nextElementSibling ?? row.previousElementSibling;
  changeView(() => {
    row.remove();
    (next?.querySelector("button") ?? heading).focus();
  });
}
```

Starting a second transition finishes the first at once, so quick presses still
end in the right state. While one runs, the page ignores the pointer, so keep it
short. That also stops a double click from hitting the next row. With reduced
motion nothing stops it, so offer an undo or ignore a click whose `detail` is
above 1. Content below the list needs a name of its own if it should slide too.

## 3. Movement tied to scrolling

The finished state is the normal state. Movement is added only where the browser
supports it and the person allows it.

```css
.progress {
  position: fixed;
  inset: 0 0 auto;
  height: 3px;
  background: currentColor;
  transform-origin: left;
}
@media (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: scroll()) {
    .progress {
      animation: grow linear both;
      animation-timeline: scroll();
    }
    .reveal {
      animation: rise linear both;
      animation-timeline: view();
      animation-range: entry 0% entry 60%;
    }
  }
}
@keyframes grow {
  from {
    transform: scaleX(0);
  }
}
@keyframes rise {
  from {
    opacity: 0;
    translate: 0 24px;
  }
}
```

A progress bar with no scroll support would sit full width, so hide it there:

```css
@supports not (animation-timeline: scroll()) {
  .progress {
    display: none;
  }
}
```

## 4. One element from script, and playing on entry

Good for feedback after an action, such as marking the field that failed. The
message in text carries the meaning; the movement only draws the eye.

```js
function nudge(field) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  field.getAnimations().forEach((animation) => animation.cancel());
  field.animate(
    { translate: ["0", "-6px", "6px", "0"] },
    { duration: 200, easing: "ease-out" },
  );
}
```

To play something once when it comes into view, let the script hide it only while
it is still off screen. A page that loads with the element in view, prints, or
never runs the script shows it finished.

```js
function playOnEntry(root, parts) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (root.getBoundingClientRect().top < innerHeight) return;
  const animations = [...parts].map((part, index) => {
    const animation = part.animate(
      { opacity: [0, 1], translate: ["0 12px", "0 0"] },
      { duration: 300, delay: index * 80, easing: "ease-out", fill: "backwards" },
    );
    animation.pause();
    return animation;
  });
  const observer = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    observer.disconnect();
    animations.forEach((animation) => animation.play());
  }, { threshold: 0.4 });
  observer.observe(root);
  addEventListener("beforeprint", () => animations.forEach((a) => a.finish()));
}
```

For a line that draws itself, set `pathLength="1"` on the path and animate
`strokeDasharray: ["0 1", "1 1"]` the same way.

## 5. React list with exit and reorder

Motion keeps a removed row on screen until its exit ends, and slides the rest
into place. Keys must be stable ids, not array positions.

```jsx
import { AnimatePresence, MotionConfig, motion } from "motion/react";

export function TaskList({ tasks, onDone }) {
  return (
    <MotionConfig reducedMotion="user" transition={{ duration: 0.2 }}>
      <ul>
        <AnimatePresence initial={false} mode="popLayout">
          {tasks.map((task) => (
            <motion.li
              key={task.id}
              layout
              initial={{ opacity: 0, y: -8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
            >
              {task.title}
              <button onClick={() => onDone(task.id)}>Done</button>
            </motion.li>
          ))}
        </AnimatePresence>
      </ul>
    </MotionConfig>
  );
}
```

`reducedMotion="user"` stops the slide and keeps the fade. It jumps a transform
straight to its end value, so an `x` in `exit` would snap the row sideways before
it fades. Fade only, as here.

When the pressed button leaves with its row, move focus to the next row or to
the list heading.

## 6. A sequence with Anime.js

Written for version 5. The SVG is complete in the HTML, so it still shows if the
script never loads.

```js
import { createScope, createTimeline, stagger, svg } from "animejs";

export function playDiagram(root) {
  const scope = createScope({
    root,
    mediaQueries: { reduce: "(prefers-reduced-motion: reduce)" },
  }).add((self) => {
    if (self.matches.reduce) return;
    createTimeline({ defaults: { duration: 400, ease: "outQuad" } })
      .add(svg.createDrawable(".line"), { draw: ["0 0", "0 1"] })
      .add(".node", { opacity: [0, 1], scale: [0.9, 1], delay: stagger(60) }, "-=200");
  });
  return () => scope.revert();
}
```

Call the returned function when the diagram leaves the page.

## 7. A designer's Lottie file

Give the box its final size so nothing shifts while the file loads. Mark it
decorative when nearby text says the same thing; otherwise give it a label.

```html
<div id="success" aria-hidden="true" style="width: 96px; height: 96px"></div>
<p role="status">Payment received</p>
```

```js
import lottie from "lottie-web/build/player/lottie_light";

export function playOnce(container, animationData) {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const player = lottie.loadAnimation({
    container,
    animationData,
    renderer: "svg",
    loop: false,
    autoplay: !reduce,
  });
  if (reduce) player.goToAndStop(player.totalFrames - 1, true);
  return () => player.destroy();
}
```

The import path needs a bundler. On a plain page, build that one import to a file
in the project, then load it and the JSON when the action happens, for example
with `import("./vendor/lottie.js")` and `fetch`. Show the text first.

The last frame is not always the right one to hold. If the file fades out at the
end, pick the frame where the drawing is complete.

With `@lottiefiles/dotlottie-web`, host the player file yourself and set the
frame after loading:

```js
import { DotLottie } from "@lottiefiles/dotlottie-web";

export function playDotLottie(canvas, src, wasmUrl) {
  DotLottie.setWasmUrl(wasmUrl);
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const player = new DotLottie({ canvas, src, autoplay: !reduce, loop: false });
  if (reduce) {
    player.addEventListener("load", () => player.setFrame(player.totalFrames - 1));
  }
  return () => player.destroy();
}
```
