// Many things find their order: cut-outs lie in a heap, fly up, and land as a word, a number, or the lines of a list, as the reader scrolls.
import { calm, clamp, ease, mix } from './scene.js';

const chance = seed => () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
};
const sheet = (width, height) =>
  Object.assign(document.createElement('canvas'), { width: Math.max(1, Math.round(width)), height: Math.max(1, Math.round(height)) });
const nearest = (to, from) => to + Math.round((from - to) / Math.PI) * Math.PI; // Nothing spins further than a quarter turn.

/**
 * Give `things`, the addresses of cut-outs, to a box of the page. They are used over and over until there are `count`.
 * `path` lists where they are at each share of the scroll. The page itself is the layout: every place is an element inside the box, so it follows the style sheet to any screen.
 *   [0, { heap: '.drawer' }]              thrown over that element, `size` high
 *   [.3, { word: '34', in: '.figure' }]   laid out as the ink of that text, in the element's own typeface
 *   [.7, { onto: '.rows i' }]             each onto one of those elements, the first onto the first
 * Any stop may add `size`, in pixels or as '12%' of the box's height, and `show`, from 0 to 1. Two stops alike make them rest.
 * Resolves to `live`, or to null when none of the cut-outs can be loaded: set `live.at` from a scene and call `live.stop()` to end it. `each(live)` runs before every frame, with where all of them are in `live.places`, for words that travel along.
 * The box gets the class `gathers` once they are drawn, so that the style sheet can put away the picture that stood there before.
 */
export async function gather(
  box,
  { things, count = things.length, path, at = 0, turn = 0.5, lift = 1, shadow = 0.34, seed = 7, each = () => {} },
) {
  const pictures = (
    await Promise.all(
      things.map(src => {
        const image = new Image();
        image.src = src;
        return image.decode().then(
          () => image,
          () => void console.error(new Error(`gather: ${src} cannot be shown`)),
        );
      }),
    )
  ).filter(Boolean); // One that is lost leaves its place to the others.
  if (!pictures.length) return null;
  const random = chance(seed),
    canvas = sheet(1, 1),
    pen = canvas.getContext('2d'),
    stops = path.map(([p, place]) => ({ p, place }));
  const all = Array.from({ length: count }, (_, i) => ({
      i,
      image: pictures[i % pictures.length],
      late: random(),
      lean: random() * 2 - 1,
      spin: random() * 2 - 1,
      x: random(),
      y: random(),
    })),
    ratios = all.map(one => one.image.naturalWidth / one.image.naturalHeight).sort((a, b) => a - b),
    usual = ratios[count >> 1];
  canvas.setAttribute('aria-hidden', 'true');
  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none';
  // A shadow is drawn once for each cut-out, soft and small, and then moves with it. A canvas filter would do the same, but not in every browser.
  const shades = new Map(
    pictures.map(image => {
      const w = 160,
        h = (w * image.naturalHeight) / image.naturalWidth,
        soft = 14,
        c = sheet(w + soft * 4, h + soft * 4),
        p = c.getContext('2d');
      p.shadowColor = '#000';
      p.shadowBlur = soft;
      p.shadowOffsetX = 1000;
      p.drawImage(image, soft * 2 - 1000, soft * 2, w, h);
      return [image, { c, w, soft }];
    }),
  );

  let W = 0,
    H = 0,
    sharp = 1,
    laid = [],
    drawn = '',
    live = null;
  const inside = element => {
    const a = box.getBoundingClientRect(),
      b = element.getBoundingClientRect();
    return { x: b.left - a.left, y: b.top - a.top, w: b.width, h: b.height };
  };
  const face = look => `${look.fontStyle} ${look.fontWeight} 100px ${look.fontFamily}`;
  const find = name => {
    const element = box.querySelector(name);
    if (!element) throw new Error(`gather: nothing in the box matches ${name}`);
    return element;
  };
  const high = (size, usually) => (size === undefined ? usually : typeof size === 'string' ? (parseFloat(size) / 100) * H : size);
  const fit = (one, w, h) => Math.min(w, (h * one.image.naturalWidth) / one.image.naturalHeight);

  function heap({ heap: name, size }) {
    const { x, y, w, h } = inside(find(name)),
      tall = high(size, Math.sqrt((w * h) / count) * 1.15);
    return all.map(one => {
      const wide = fit(one, tall * usual, tall),
        gap = Math.min(w, h) * 0.5 > wide * 0.5 ? wide * 0.5 : 0;
      return {
        x: x + mix(gap, w - gap, one.x),
        y: y + mix(gap * 0.7, h - gap * 0.7, one.y),
        w: wide,
        r: one.lean * Math.abs(one.lean) * 1.3,
      };
    });
  }

  // The ink of a word in rows; each stretch of ink is filled from end to end, so that the outline stays that of the letters.
  function word({ word: text, in: name, size }) {
    const element = find(name),
      { x, y, w, h } = inside(element),
      look = getComputedStyle(element),
      fine = 4,
      mask = sheet(w / fine, h / fine),
      p = mask.getContext('2d', { willReadFrequently: true });
    p.font = face(look);
    const m = p.measureText(text),
      tw = m.actualBoundingBoxLeft + m.actualBoundingBoxRight,
      th = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent,
      q = Math.min(mask.width / tw, mask.height / th);
    p.setTransform(
      q,
      0,
      0,
      q,
      (mask.width - tw * q) / 2 + m.actualBoundingBoxLeft * q,
      (mask.height - th * q) / 2 + m.actualBoundingBoxAscent * q,
    );
    p.fillText(text, 0, 0);
    const ink = p.getImageData(0, 0, mask.width, mask.height).data,
      top = (mask.height - th * q) / 2,
      on = (i, j) => ink[(Math.min(mask.height - 1, Math.max(0, Math.round(j))) * mask.width + i) * 4 + 3] > 110;
    const rowsOf = tall => {
      // Stretches of ink in rows this high, and how many things each would take.
      const rows = Math.max(1, Math.round((th * q * fine) / tall)),
        step = (th * q) / rows,
        wide = (tall * usual) / fine,
        found = [];
      for (let row = 0; row < rows; row++) {
        const j = top + (row + 0.5) * step;
        let from = -1;
        for (let i = 0; i <= mask.width; i++) {
          const here = i < mask.width && [-0.28, 0, 0.28].filter(d => on(i, j + d * step)).length > 1;
          if (here && from < 0) from = i;
          if (!here && from >= 0) {
            if (i - from > wide * 0.12) found.push({ j, from, to: i, takes: Math.max(1, Math.round((i - from) / wide / 0.92)) });
            from = -1;
          }
        }
      }
      return { found, step, sum: found.reduce((n, one) => n + one.takes, 0) };
    };
    let small = 6,
      large = h,
      best = rowsOf(small);
    for (let k = 0; k < 22; k++) {
      const middle = (small + large) / 2,
        now = rowsOf(middle);
      if (now.sum >= count) {
        small = middle;
        best = now;
      } else large = middle;
    }
    const { found, step } = best,
      room = one => (one.to - one.from) / one.takes;
    for (let extra = best.sum - count; extra > 0; extra--) {
      const one = found.filter(one => one.takes > 1).sort((a, b) => room(a) - room(b))[0];
      if (!one) break;
      one.takes--;
    } // One less where they lie closest.
    const tall = high(size, step * fine * 1.08),
      places = found.flatMap(({ j, from, to, takes }) =>
        Array.from({ length: takes }, (_, k) => {
          const a = (to - from) * fine,
            wide = tall * usual,
            reach = Math.max(0, a - wide);
          return { x: x + from * fine + (reach ? wide / 2 + (takes > 1 ? (reach * k) / (takes - 1) : reach / 2) : a / 2), y: y + j * fine };
        }),
      );
    return { places, tall };
  }

  function lay() {
    W = box.clientWidth;
    H = box.clientHeight;
    sharp = Math.min(2, devicePixelRatio);
    canvas.width = W * sharp;
    canvas.height = H * sharp;
    laid = [];
    let last = all.map(() => ({ x: W / 2, y: H / 2, w: 0, r: 0 }));
    for (const { p, place } of stops) {
      const same = laid.find(one => one.place === place || JSON.stringify(one.place) === JSON.stringify(place));
      let where;
      if (same) where = same.where;
      else if (place.heap) where = heap(place);
      else if (place.onto) {
        const spots = [...box.querySelectorAll(place.onto)].map(inside);
        if (!spots.length) throw new Error(`gather: nothing in the box matches ${place.onto}`);
        where = all.map((one, i) => {
          const spot = spots[Math.min(i, spots.length - 1)],
            tall = high(place.size, spot.h);
          return {
            x: spot.x + spot.w / 2,
            y: spot.y + spot.h / 2,
            w: i < spots.length ? fit(one, place.size === undefined ? spot.w : 1e9, tall) : 0,
            r: nearest(0, last[i].r),
          };
        });
      } else {
        const { places, tall } = word(place),
          free = new Set(all.keys());
        where = Array(count); // Each place is taken by whatever has the shortest way to it.
        for (const spot of [...places].sort((a, b) => b.y - a.y || a.x - b.x)) {
          let best = -1,
            least = Infinity;
          for (const i of free) {
            const far = (last[i].x - spot.x) ** 2 + (last[i].y - spot.y) ** 2;
            if (far < least) {
              least = far;
              best = i;
            }
          }
          if (best < 0) break;
          free.delete(best);
          where[best] = { ...spot, w: fit(all[best], tall * usual, tall), r: nearest(all[best].lean * 0.024, last[best].r) };
        }
        for (const i of free) where[i] = { ...last[i], w: 0 };
      }
      laid.push({ p, place, where, show: place.show ?? 1 });
      last = where;
    }
    drawn = '';
  }

  function draw() {
    if (sharp !== Math.min(2, devicePixelRatio)) lay(); // The window has moved to another screen.
    const p = clamp(live.at),
      key = `${p.toFixed(5)} ${W} ${H}`;
    if (key === drawn) return;
    drawn = key;
    let k = 0;
    while (k < laid.length - 2 && p >= laid[k + 1].p) k++;
    const a = laid[k],
      b = laid[Math.min(k + 1, laid.length - 1)],
      t = clamp((p - a.p) / Math.max(1e-6, b.p - a.p)),
      rest = a.where === b.where;
    pen.setTransform(sharp, 0, 0, sharp, 0, 0);
    pen.clearRect(0, 0, W, H);
    live.places = all.map((one, i) => {
      const from = a.where[i],
        to = b.where[i];
      if (rest) return { ...from, up: 0 };
      const u = calm ? +(t >= 0.5) : ease(clamp((t - one.late * turn) / (1 - turn))),
        up = calm ? 0 : Math.sin(Math.PI * u) * lift,
        far = Math.hypot(to.x - from.x, to.y - from.y);
      return {
        x: mix(from.x, to.x, u) + up * one.lean * Math.min(60, far * 0.16),
        y: mix(from.y, to.y, u) - up * Math.min(54, far * 0.14),
        w: Math.exp(mix(Math.log(from.w + 1), Math.log(to.w + 1), u)) - 1,
        r: mix(from.r, to.r, u) + up * one.spin * 0.16,
        up,
      };
    });
    each(live);
    const show = mix(a.show, b.show, calm ? +(t >= 0.5) : t);
    for (const i of all.map(one => one.i).sort((i, j) => live.places[i].up - live.places[j].up || i - j)) {
      const { x, y, w, r, up } = live.places[i],
        image = all[i].image,
        size = w * (1 + up * 0.14),
        h = (size * image.naturalHeight) / image.naturalWidth;
      if (w < 0.6 || show < 0.01) continue;
      const { c, w: whole, soft } = shades.get(image),
        s = (size / whole) * (1 + up * 0.1),
        low = size * (0.012 + up * 0.13);
      pen.globalAlpha = show * shadow * (1 - up * 0.45);
      pen.setTransform(sharp, 0, 0, sharp, (x + low * 0.35) * sharp, (y + low) * sharp);
      pen.rotate(r);
      pen.drawImage(c, -(whole / 2 + soft * 2) * s, -(c.height / 2) * s, c.width * s, c.height * s);
      pen.globalAlpha = show;
      pen.setTransform(sharp, 0, 0, sharp, x * sharp, y * sharp);
      pen.rotate(r);
      pen.drawImage(image, -size / 2, -h / 2, size, h);
    }
  }

  // A word is laid out as its element would write it, in a typeface that nothing on the page may have asked for yet.
  await Promise.all(
    stops
      .filter(({ place }) => place.word)
      .map(({ place }) => document.fonts.load(face(getComputedStyle(find(place.in))), place.word).catch(() => {})),
  );
  await document.fonts.ready;
  let place = at,
    turning = 0;
  const later = () => {
    turning ||= requestAnimationFrame(() => {
      turning = 0;
      draw();
    });
  };
  live = {
    places: [],
    get at() {
      return place;
    },
    set at(value) {
      place = value;
      later();
    },
    stop() {
      watch.disconnect();
      cancelAnimationFrame(turning);
      canvas.remove();
      box.classList.remove('gathers');
    },
  };
  const watch = new ResizeObserver(() => {
    if (box.clientWidth !== W || box.clientHeight !== H) {
      lay();
      draw();
    }
  });
  if (getComputedStyle(box).position === 'static') box.style.position = 'relative';
  lay();
  draw();
  box.append(canvas);
  box.classList.add('gathers');
  watch.observe(box);
  return live;
}
