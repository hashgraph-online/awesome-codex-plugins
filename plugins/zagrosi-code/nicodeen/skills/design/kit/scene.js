// Scroll scenes, reveals and lit statements without a library. Scrolling stays the browser's own: only a window that changes makes the page scroll, back to where the reader was. Nothing is written while the page stands still.
export const calm = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false; // A server that renders the page has no screen to ask.
export const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
export const mix = (a, b, t) => a + (b - a) * t;
/** How far `p` has come from `from` to `to`, from 0 to 1. Of two equal moments it is a switch. */
export const span = (p, from, to) => clamp((p - from) / (to - from || 1e-9));
export const ease = t => t * t * (3 - 2 * t);
/** How much of a step shows: it fades in after `from` and is gone by `to`. All are shares of the scene: a step from 0 is there when it begins, and one to 1 stays at its end. */
export const beat = (p, from, to, edge = 0.02) =>
  ease(Math.min(from <= 0 ? 1 : span(p, from, from + edge), to >= 1 ? 1 : 1 - span(p, to - edge, to)));
const heldByScene = new WeakSet(); // Leave controls that were already inert alone.
/** Take whatever can hold the keyboard out of its reach while nobody sees it, and give it back afterwards. Words stay for screen readers: only controls go quiet. */
const reach = (item, away) => {
  for (const control of item.querySelectorAll('a, button, input, select, textarea, iframe, audio, video')) {
    if (away && !control.inert) {
      heldByScene.add(control);
      control.inert = true;
    } else if (!away && heldByScene.delete(control)) {
      control.inert = false;
    }
  }
  for (const other of [item, ...item.querySelectorAll('[tabindex], [contenteditable], summary, area, svg a')])
    if (away && (other.tabIndex >= 0 || (other.isContentEditable && !other.hasAttribute('tabindex')))) {
      other.dataset.reach = other.getAttribute('tabindex') ?? '';
      other.tabIndex = -1;
    } else if (!away && other.dataset.reach !== undefined) {
      if (other.dataset.reach) other.setAttribute('tabindex', other.dataset.reach);
      else other.removeAttribute('tabindex');
      delete other.dataset.reach;
    }
};
/** Show each step of a scene in its turn: the first from `starts[0]` to `starts[1]`, and so on, up to 1, each fading over `edge` of the way. Screen readers have the words all the time; controls work, and the keyboard finds them, only while they show. */
export const steps = (items, starts, p, edge = 0.02) =>
  items.forEach((item, i) => {
    const shown = beat(p, starts[i], starts[i + 1] ?? 1, edge),
      away = shown < 0.5;
    item.style.opacity = shown;
    item.style.pointerEvents = away ? 'none' : '';
    reach(item, away);
  });
/** A value that goes through stops of [progress, value], such as a clock that runs backwards and then on. */
export const along = (p, stops) => {
  let i = 1;
  while (i < stops.length - 1 && stops[i][0] < p) i++;
  const [a, x] = stops[i - 1],
    [b, y] = stops[i] ?? stops[0];
  return mix(x, y, span(p, a, b));
};

const jobs = new Map(); // What runs in every frame, each with its scene if it has one.
let seen = {}, // The page as the last frame left it. `slipped` tells how far the reader's place has slipped, and `from` where the page was before a scroll that is `fresh`.
  turn = 0;
const page = () => document.scrollingElement ?? document.documentElement;
/** How high the screen is. A phone lays its pages out for less while its toolbar is away, and a pinch makes `innerHeight` less. */
const view = () => Math.max(page().clientHeight, innerHeight);
/** How far a section scrolls while the box inside it holds still. */
const way = (box, after) => Math.max(1, box.height - view() * (1 + after));
/** Mark the place in an element that is at the top of the screen: a share of its `length`, past that a share of one screen, and then pixels. Returns a function that tells how far the mark has slipped, or nothing once the element is gone. */
function mark(element, length) {
  const box = element.getBoundingClientRect(),
    read = clamp(-box.top / length(box)),
    past = clamp((-box.top - length(box)) / view()),
    spot = now => now.top + read * length(now) + past * view(),
    was = spot(box);
  return () => {
    const now = element.getBoundingClientRect();
    return now.height ? spot(now) - was : null;
  };
}
const floats = one => !!one && (/fixed|sticky/.test(getComputedStyle(one).position) || floats(one.parentElement));
/** Whether a box is read as a whole: a drawing, or one with text of its own. */
const whole = one => !one.offsetHeight || [...one.childNodes].some(node => node.nodeType === 3 && node.data.trim());
/** The words at the top of the screen, or the next ones where a gap is. What floats over the page will not do, nor will a box around the scene. */
function topmost(there, section) {
  let words,
    next = there.find(one => !floats(one));
  while (next) {
    words = next;
    next =
      !whole(words) &&
      [...words.children].find(one => {
        const { top, bottom, height } = one.getBoundingClientRect();
        return height && bottom > 1 && top < view() && !/absolute|fixed|sticky/.test(getComputedStyle(one).position);
      });
  }
  return words?.contains(section) ? null : words;
}
/** Mark where the reader is: in the scene that began last while it holds its box still, and else in the words, if this window shows any. Above every scene, and at the very top, the page is left alone. */
function bookmark(scenes) {
  const [last] = scenes
    .map(({ section, after }) => ({ section, after, box: section.getBoundingClientRect() }))
    .filter(({ box }) => box.height && box.top < 1)
    .sort((a, b) => b.box.top - a.box.top || a.box.height - b.box.height);
  if (!last || scrollY <= 0) return null;
  const { section, after, box } = last,
    there = document.elementsFromPoint(page().clientWidth / 2, 1),
    holds = one => section.contains(one) && one.clientHeight > view() / 2 && getComputedStyle(one).position === 'sticky',
    held = box.bottom > after * view() && there.some(holds),
    words = held ? null : topmost(there, section),
    inWords = words && mark(words, now => now.height),
    inScene = mark(section, now => way(now, after));
  return () => inWords?.() ?? inScene();
}
const free = one => {
  if (!one?.own) return;
  Object.assign(one.section.style, one.own);
  one.own = null;
};
/** How long a section is by its style, or NaN while it is not shown. */
const long = section => parseFloat(getComputedStyle(section).height);
/** Whether a section is as long as what is in it: then more padding makes it longer. */
function grows(section) {
  const { style } = section,
    { cssText } = style;
  style.boxSizing = 'border-box';
  const before = section.offsetHeight;
  style.paddingBottom = `${parseFloat(getComputedStyle(section).paddingBottom) + 2}px`;
  const grown = section.offsetHeight > before;
  style.cssText = cssText;
  return grown;
}
/** Keep a section as long as it was, unless its content makes its length: that would spill over what follows, or leave a gap. */
function fix(one) {
  const { section, tall } = one,
    { style } = section,
    now = long(section);
  if (now === tall || grows(section)) return;
  one.own ??= { minHeight: style.minHeight, maxHeight: style.maxHeight };
  style.minHeight = style.maxHeight = `${tall}px`;
}
/**
 * A window that changes gives every section another length. One scroll, for all scenes together, takes the reader back to their place.
 * On a touch screen a height that changes alone is a toolbar that makes way for the finger: there the sections keep their length, and nothing scrolls unless the browser moved the reader.
 */
function keep(now, changed, told) {
  const scenes = [...jobs.values()].filter(one => one?.section?.getBoundingClientRect),
    toolbar = changed('clientHeight') && !changed('clientWidth') && matchMedia('(pointer: coarse)').matches,
    by = Math.abs(now.clientWidth - seen.clientWidth) + Math.abs(now.clientHeight - seen.clientHeight),
    resized = toolbar || by > (told ? 0 : 40), // A scrollbar that comes or goes is not another window: a menu that gives scrolling back may have jumped as well.
    cut = now.clientHeight < seen.clientHeight && seen.scrollY > now.scrollHeight - now.clientHeight; // For a moment the page ended above the reader, and the browser moved them.
  let { slipped, from, fresh } = seen;
  if (resized) scenes.forEach(toolbar ? fix : free);
  if (resized && (!toolbar || cut)) {
    const top = slipped?.();
    if (top) {
      [from, fresh] = [scrollY, 4];
      scrollTo({ top: from + top, behavior: 'instant' }); // Safari may add a `scrollBy` to where the page was before the turn. The mark stays: the next size starts from it too.
    }
  } else if (resized || changed('scrollY') || changed('scrollHeight')) slipped = bookmark(scenes); // Not for `innerHeight` alone: in the frame that WebKit is early, the words cannot be found.
  for (const one of scenes) one.tall = long(one.section);
  seen = { ...look(), slipped, from, fresh };
}
const look = () => {
  const { clientWidth, clientHeight, scrollHeight } = page();
  return { scrollY, scrollHeight, clientWidth, clientHeight, innerWidth, innerHeight };
};
function frame() {
  if (!jobs.size) {
    turn = 0;
    seen = {};
    return;
  }
  turn = requestAnimationFrame(frame);
  const now = look();
  if (seen.fresh-- > 0 && now.scrollY === seen.from && now.scrollY !== seen.scrollY) return; // In an app the page may stand for two frames more where it was before the scroll: that is not the reader.
  const changed = key => now[key] !== seen[key],
    moved = Object.keys(now).some(changed),
    told = changed('innerWidth') || changed('innerHeight');
  seen.late = !seen.late && (changed('clientWidth') ? !told : changed('innerWidth') && !changed('scrollY'));
  if (seen.late) return; // A turned phone may give the page its size a frame before the window, as in an app, or a frame after it: look at both in the next one. While only the window changes, whoever scrolls need not wait: that is a pinch.
  if (moved) keep(now, changed, told);
  for (const job of jobs.keys())
    try {
      job(moved);
    } catch (error) {
      drop(job);
      console.error(error);
    } // One broken scene leaves the others running.
}
function every(job, one) {
  jobs.set(job, one);
  seen.scrollY = NaN; // Look anew.
  turn ||= requestAnimationFrame(frame);
  return () => drop(job);
}
function drop(job) {
  free(jobs.get(job));
  jobs.delete(job);
  seen.scrollY = NaN;
}

/**
 * Call `draw(p)` with how far a tall section has been read, from 0 to 1, while the screen-high, sticky box inside it holds still. A wheel's jumps are smoothed out.
 * `after` keeps that many screens of the section for what slides over its end. Returns a function that stops it.
 * When a phone is turned or a window changes, the reader keeps their place, and the scene is drawn again.
 * Whoever jumps past it leaves it drawn to its end, so that a page can take its colours from it.
 */
export function scene(section, draw, { after = 0, smooth = 0.16 } = {}) {
  let shown = null,
    target = 0,
    size = '',
    drawn = '',
    far = false; // More than a screen away, where nobody sees it.
  return every(
    moved => {
      if (moved) {
        const box = section.getBoundingClientRect();
        size = `${box.width} ${box.height} ${innerWidth} ${innerHeight} ${page().clientHeight}`;
        far = box.bottom < -innerHeight || box.top > innerHeight * 2;
        target = clamp(-box.top / way(box, after));
      }
      if (target === shown && (far || size === drawn)) return;
      drawn = size;
      shown =
        shown === null || calm || far || Math.abs(target - shown) > 0.25 || Math.abs(target - shown) < 0.00005
          ? target
          : mix(shown, target, smooth);
      draw(shown);
    },
    { section, after },
  );
}

/** Call `run` once, shortly before an element comes into view: for pictures, canvases and anything else that costs something. */
export function near(element, run, margin = '100% 0px') {
  const watch = new IntersectionObserver(
    entries => {
      if (entries.some(entry => entry.isIntersecting)) {
        watch.disconnect();
        run();
      }
    },
    { rootMargin: margin },
  );
  watch.observe(element);
}

/** Give each element the class `in` as it arrives, or once the reader has jumped past it. The style sheet hides them under `.js` alone, so that they show when the script fails. */
export function arrive(elements) {
  const left = new Set(elements),
    show = element => {
      element.classList.add('in');
      left.delete(element);
      watch.unobserve(element);
    };
  const watch = new IntersectionObserver(
    entries => {
      for (const entry of entries) if (entry.isIntersecting) show(entry.target);
    },
    { rootMargin: '99999px 0px -9% 0px' },
  );
  for (const element of left) watch.observe(element);
  const stop = every(moved => {
    if (!left.size) stop();
    else if (moved && scrollY + innerHeight >= document.documentElement.scrollHeight - 4) for (const element of left) show(element);
  }); // The last lines never climb any higher.
}

/** Light the words of a statement as it is read: each word becomes a span that gets the class `on`. */
export function light(element, { from = 0.84, to = 0.46 } = {}) {
  const walk = document.createTreeWalker(element, NodeFilter.SHOW_TEXT),
    texts = [],
    words = [];
  while (walk.nextNode()) texts.push(walk.currentNode);
  for (const text of texts)
    text.replaceWith(
      ...text.data.split(/(\s+)/).map(word => {
        if (!/\S/.test(word)) return word;
        const span = document.createElement('span');
        span.textContent = word;
        words.push(span);
        return span;
      }),
    );
  return every(moved => {
    if (!moved) return;
    const box = element.getBoundingClientRect(),
      read = calm ? 1 : span(-(box.top + box.height * 0.3) / innerHeight, -from, -to),
      count = Math.ceil(read * words.length);
    words.forEach((word, i) => word.classList.toggle('on', i < count));
  });
}

/** Draw an SVG path up to `t`, from 0 to 1. */
export const trace = (path, t) => {
  path.setAttribute('pathLength', 1);
  path.style.strokeDasharray = 1;
  path.style.strokeDashoffset = 1 - t;
  path.style.visibility = t > 0.001 ? 'visible' : 'hidden';
};
