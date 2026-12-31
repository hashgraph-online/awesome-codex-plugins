// One take: a camera flies through pictures that lie inside each other, from a cup to a planet and down to a farm, without a cut.
// Needs WebGL 2 and nothing else. Without it the same stops are plain pictures, one after the other. When the first picture cannot load, nothing is drawn and the <img> underneath stays.

const VERTEX = `#version 300 es
in vec2 at; out vec2 uv; void main() { uv = vec2(at.x * .5 + .5, .5 - at.y * .5); gl_Position = vec4(at, 0, 1); }`;
const NOISE = `float noise(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float soft(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(noise(i), noise(i + vec2(1, 0)), f.x), mix(noise(i + vec2(0, 1)), noise(i + 1.), f.x), f.y); }`;
// One picture: where each point of the screen falls on it, melted into its surroundings at the edges. Another state of it can spread from a point, as ink does.
// Up to eight places in it are alive. Each works in its own measure, from -1 to 1, so that all the pictures that show a place move it alike.
const PICTURE = `#version 300 es
precision highp float; in vec2 uv; out vec4 color;
uniform sampler2D map; uniform vec2 centre, scale, turn; uniform vec3 tone; uniform vec4 cut, grow; uniform float tall, melt, show, later, ratio, clock; uniform bool clear; uniform int lives; uniform vec4 spot[8], how[8], only[8]; ${NOISE}
vec4 seen(vec2 p) {
  vec2 dx = dFdx(p), dy = dFdy(p), move = vec2(0), flow = vec2(0); float glow = 1., veil = 0.; vec3 rest = lives > 0 ? textureGrad(map, p, dx, dy).rgb : vec3(0);
  for (int i = 0; i < lives; i++) {
    vec2 q = (p - spot[i].xy) / spot[i].zw; float far = dot(q, q); if (far > 1.) continue;
    float m = (1. - smoothstep(.3, 1., far)) * how[i].y, t = clock + fract(how[i].x) * 730.; int kind = int(how[i].x); if (only[i].a > 0.) m *= 1. - smoothstep(.14, .32, distance(rest, only[i].rgb));
    if (kind == 1) { // Fire: only what glows licks upwards, and its light flickers on everything near.
      float hot = smoothstep(.45, .85, max(rest.r, rest.g));
      move += spot[i].zw * hot * m * .2 * vec2(soft(q * vec2(5, 3) + vec2(0, t * 2.4)) - .5, (soft(q * vec2(6, 3) + vec2(9, t * 3.1)) - .5) * 1.4);
      glow *= 1. + m * .42 * (soft(vec2(t * 4.6, 1)) * .6 + soft(vec2(t * 12., 5)) * .4 - .5);
    } else if (kind == 2) glow *= 1. + m * .2 * (soft(vec2(t * 1.9, 2)) * .7 + soft(vec2(t * 8., 3)) * .3 - .5); // A lamp or a candle.
    else if (kind == 3) { // Steam and smoke rise and thin out.
      vec2 r = q + vec2(sin(t * .5 + q.y * 2.2) * .22 * (1. - q.y), 0); float puff = soft(r * vec2(2.1, 1.5) + vec2(7, t * .5)) * .6 + soft(r * vec2(4.6, 3.) + vec2(3, t * .85)) * .4;
      veil = max(veil, m * smoothstep(.42, .9, puff) * .55);
    } else if (kind == 4) { // Water that lies or swells: ripples, and light on them.
      move += spot[i].zw * m * .022 * vec2(soft(q * 13. + t * .7) - .5, soft(q * vec2(8, 17) - t * .55) - .5);
      glow *= 1. + m * .3 * (soft(q * vec2(24, 38) + vec2(t * .9, -t * .6)) - .5);
    } else if (kind == 5) flow += how[i].zw * spot[i].zw * m; // Water, fog or smoke that runs one way.
    else if (kind == 6) move += spot[i].zw * m * .02 * vec2(sin(t * 1.2 + q.x * 3. + soft(q * 3.) * 5.) + .5 * sin(t * 2.6 + q.y * 5.), .5 * sin(t * 1.6 + q.x * 4.)); // Leaves, cloth and rope.
    else move -= q * spot[i].zw * m * .016 * sin(t * 1.7); // Something that breathes.
  }
  p += move; vec4 c;
  if (dot(flow, flow) > 0.) { float a = fract(clock * .28); c = mix(textureGrad(map, p - flow * (fract(a + .5) - .5), dx, dy), textureGrad(map, p - flow * (a - .5), dx, dy), 1. - abs(a - .5) * 2.); } // Two runs take turns, so that neither is seen to start again.
  else c = textureGrad(map, p, dx, dy);
  return vec4(mix(c.rgb * glow, vec3(1), veil), c.a);
}
void main() {
  vec2 d = (uv - .5) * vec2(1, tall); vec2 p = centre + vec2(d.x * turn.x - d.y * turn.y, d.x * turn.y + d.y * turn.x) * scale;
  vec2 edge = min(p - cut.xy, cut.zw - p); float near = min(edge.x, edge.y * .667); if (near < 0.) discard;
  vec4 c = seen(p); float a = (melt > 0. ? smoothstep(0., melt, near) : 1.) * (clear ? c.a : 1.);
  a *= (1. - later) / max(1e-4, 1. - a * later); // What another state of it will cover stays away, or it would shine through that one's soft edge.
  if (grow.z > 0.) { float way = (distance(p * vec2(1, ratio), grow.xy * vec2(1, ratio)) - grow.w) / (grow.z - grow.w) + (soft(p * 9.) * .7 + soft(p * 31.) * .3 - .5) * .22, front = mix(-.3, 1.35, show); a *= 1. - smoothstep(front - .16, front, way); } else a *= show;
  color = vec4(c.rgb * tone * a, a);
}`;
// The shadows of clouds that drift across the land.
const SHADE = `#version 300 es
precision highp float; in vec2 uv; out vec4 color; uniform vec3 land; uniform vec2 turn; uniform float time, tall, dark; ${NOISE}
void main() { vec2 d = (uv - .5) * vec2(1, tall) * land.z, p = land.xy + vec2(d.x * turn.x - d.y * turn.y, d.x * turn.y + d.y * turn.x) + time * vec2(.021, .008); color = vec4(1. - smoothstep(.5, .68, soft(p) * .55 + soft(p * 2.1 + 7.) * .3 + soft(p * 4.7) * .15) * dark * vec3(1, .94, .82), 1); }`;
// The finished frame: softened along its own movement, as film is, with a little grain. After a wait it comes through the last one.
const FINISH = `#version 300 es
precision highp float; in vec2 uv; out vec4 color; uniform sampler2D map, past; uniform vec3 speed; uniform float left, grain, time; ${NOISE}
void main() {
  vec2 q = vec2(uv.x, 1. - uv.y), move = (uv - .5) * speed.z + speed.xy; move.y = -move.y; vec3 sum = vec3(0); float jitter = noise(gl_FragCoord.xy + time) - .5;
  if (dot(move, move) < 1e-7) sum = texture(map, q).rgb; else { for (int i = 0; i < 9; i++) sum += texture(map, q + move * ((float(i) + jitter) / 8. - .5)).rgb; sum /= 9.; }
  if (left > 0.) sum = mix(sum, texture(past, q).rgb, left);
  color = vec4(sum + (noise(gl_FragCoord.xy * .7 + fract(time) * 91.) - .5) * grain, 1);
}`;

const LIFE = ['fire', 'lamp', 'steam', 'water', 'stream', 'leaves', 'breath'];
const mix = (a, b, t) => a + (b - a) * t,
  clamp = (v, low = 0, high = 1) => Math.min(high, Math.max(low, v)),
  smooth = (a, b, v) => {
    const t = clamp((v - a) / (b - a));
    return t * t * (3 - 2 * t);
  };

/** The way from one view to another that feels shortest: up until both ends are near, across, and down (van Wijk and Nuij, 2003). A view is [x, y, width]. */
export function flight([x0, y0, w0], [x1, y1, w1], bend = 1.35) {
  const dx = x1 - x0,
    dy = y1 - y0,
    far = Math.hypot(dx, dy),
    b2 = bend * bend;
  if (far / Math.min(w0, w1) < 1e-4) {
    const zoom = Math.log(w1 / w0);
    return Object.assign(t => [mix(x0, x1, t), mix(y0, y1, t), w0 * Math.exp(t * zoom)], { way: Math.abs(zoom) / bend });
  }
  const start = (w1 * w1 - w0 * w0 + b2 * b2 * far * far) / (2 * w0 * b2 * far),
    end = (w1 * w1 - w0 * w0 - b2 * b2 * far * far) / (2 * w1 * b2 * far),
    r0 = -Math.asinh(start),
    r1 = Math.asinh(end),
    way = (-r1 - r0) / bend,
    up = Math.cosh(r0),
    down = Math.cosh(r1);
  // Measured from whichever end is nearer, so that the last metres stay exact.
  return Object.assign(
    t => {
      const s = t * way,
        back = way - s;
      if (t < 0.5) {
        const u = (w0 / (b2 * far)) * (up * Math.tanh(bend * s + r0) - Math.sinh(r0));
        return [x0 + u * dx, y0 + u * dy, (w0 * up) / Math.cosh(bend * s + r0)];
      }
      const v = (w1 / (b2 * far)) * (down * Math.tanh(bend * back + r1) - Math.sinh(r1));
      return [x1 - v * dx, y1 - v * dy, (w1 * down) / Math.cosh(bend * back + r1)];
    },
    { way },
  );
}

/**
 * Give `box` a camera. Resolves to `live`, or to null when the first picture cannot load. Set `live.at` from 0 to 1.
 *
 * pictures  by name: { src, in: 'another', spot: [left, top, width] as shares of that other one, tone: [r, g, b] that turns its colours into the other's }. The widest has no `in`.
 *           `cut: [left, top, right, bottom]` uses only that part of it, where its surroundings differ from those in the wider picture, and `melt` is how much of it fades out at that edge.
 *           `over: 'name'` lays another state exactly over a picture: `live.show.state = .5` shows half of it. It fades in, or spreads from a point with `grows: [x, y]`; a point far to one side makes a straight front.
 *           Every picture has such a share: at night, `live.show.kitchen = 0` hides the room as it was by day. `metres` is how wide a picture is in the world; one in each line is enough.
 *           `beside: 'name'` stands it at the right edge of one of the widest, so that a row of them makes one long street, belt or shore.
 *           `large` is the same picture from `--sharpen`: a sharp laptop gets it once the camera is so close that the smaller file is soft.
 * path      returns the stops for a screen of a given shape, width by height: [progress, { in: 'name', at: [x, y], width }, roll] in shares of that picture. Two equal stops are a rest.
 * at        where to begin.
 * each      called with `live` before every frame, to say what shows and to pin HTML to a picture with `pin` or `place`.
 * clouds    layers that hang in the air: { src, over: 'name', at: [x, y], width, height } in widths of that picture. The camera passes through them at `height`.
 * life      what is alive, by name: { kind, in: 'name', at: [x, y] its middle, size: [width, height] } in shares of that picture. The kinds are fire, lamp, steam, water, stream, leaves and breath;
 *           a stream runs along `way: [x, y]`. `only: [r, g, b]`, from 0 to 1 each, moves nothing but what has about that colour: the canal and not its quays, the trees and not the roofs. `live.life.kettle = .5` moves it half as much, 0 not at all. Whichever pictures show the place, it moves in all of them alike.
 * shade     shadows of clouds on the land: { size: metres from one to the next, from, to: how many metres the screen shows while they are seen, dark: 0 to 1 }.
 * beyond    the colour around the widest picture, from 0 to 1 each. Without one the camera never looks past its edges, whatever the shape of the screen. `grain` and `sway` are the film's grain and the hand that holds the camera.
 */
export async function take(
  box,
  {
    pictures,
    path,
    at = 0,
    each = () => {},
    clouds = [],
    life = {},
    shade = null,
    beyond = null,
    grain = 0.02,
    sway = 0.004,
    calm = matchMedia('(prefers-reduced-motion: reduce)').matches,
  },
) {
  /* The world: every picture has a place and a width in it, and the widest is 1 wide. */
  const all = Object.fromEntries(
    Object.entries(pictures).map(([name, one]) => [name, { ratio: 2 / 3, tone: [1, 1, 1], cut: [0, 0, 1, 1], melt: 0.05, ...one, name }]),
  );
  const settle = one => {
    if (one.w) return one;
    if (one.over) {
      const { in: outer, x, y, w, depth, sum, ratio, cut } = settle(all[one.over]);
      return Object.assign(one, { in: outer, x, y, w, depth: depth + 0.5, sum, ratio, cut });
    }
    if (one.beside) {
      const { in: outer, x, y, w, depth, sum, ratio } = settle(all[one.beside]);
      return Object.assign(one, { in: outer, x: x + w, y, w, depth, sum, ratio });
    }
    if (!one.in) return Object.assign(one, { x: 0, y: 0, w: 1, depth: 0, sum: [0, 0, 0] });
    const outer = settle(all[one.in]),
      [left, top, width] = one.spot;
    return Object.assign(one, {
      x: outer.x + left * outer.w,
      y: outer.y + top * outer.w * outer.ratio,
      w: width * outer.w,
      depth: outer.depth + 1,
      sum: one.tone.map((v, i) => Math.log(v) + outer.sum[i]),
    });
  };
  const list = Object.values(all)
      .map(settle)
      .sort((a, b) => a.depth - b.depth),
    long = Math.max(...list.map(one => one.x + one.w));
  for (const one of list)
    if (one.grows) {
      const [x, y] = one.grows; // With how far the farthest and the nearest point of the picture lie from it.
      one.reach = [
        x,
        y,
        Math.max(
          ...[
            [0, 0],
            [1, 0],
            [0, 1],
            [1, 1],
          ].map(([i, j]) => Math.hypot(i - x, (j - y) * one.ratio)),
        ),
        Math.hypot(x - clamp(x), (y - clamp(y)) * one.ratio),
      ];
    }
  for (const one of [...list].reverse()) if (one.metres && one.in) all[one.in].metres ??= (one.metres * all[one.in].w) / one.w;
  const layers = clouds.map((one, i) => {
    const over = all[one.over];
    return {
      ...one,
      name: `cloud ${i}`,
      ratio: 2 / 3,
      cut: [0, 0, 1, 1],
      x: over.x + one.at[0] * over.w,
      y: over.y + one.at[1] * over.w * over.ratio,
      w: one.width * over.w,
      up: one.height * over.w,
      clear: true,
    };
  });

  const alive = Object.entries(life).map(
    (
      [
        name,
        {
          kind,
          in: where,
          at: [x, y],
          size: [w, h],
          way = [0, -0.5],
          only,
        },
      ],
      i,
    ) => {
      const over = all[where];
      return {
        name,
        kind: LIFE.indexOf(kind) + 1,
        turn: (i % 97) / 100, // Each at its own time, and the same in every picture that shows it.
        way,
        only,
        x: over.x + x * over.w,
        y: over.y + y * over.w * over.ratio,
        w: (w * over.w) / 2,
        h: (h * over.w * over.ratio) / 2,
      };
    },
  );
  if (alive.some(one => !one.kind)) throw new Error(`take: life is one of ${LIFE.join(', ')}`);

  const canvas = document.createElement('canvas'),
    gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' });
  const pinned = new Set(),
    shape = () => box.clientHeight / box.clientWidth || 1; // One that is not shown yet has no size.
  let stops,
    legs,
    cuts = calm || !gl,
    over = false,
    trip = null;
  const world = ({ in: name, at: [x, y] = [0.5, 0.5], width = 1 }) => {
    const one = all[name];
    return [one.x + x * one.w, one.y + y * one.w * one.ratio, width * one.w];
  };
  const plan = () => {
    stops = path(1 / shape()).map(([p, view, roll = 0]) => ({ p, view: world(view), roll }));
    if (stops.length < 2) stops.push({ ...stops[0], p: stops[0].p + 1 });
    legs = stops.slice(1).map((stop, i) => flight(stops[i].view, stop.view));
  };
  const seek = p => {
    let i = 0;
    while (i < legs.length - 1 && p >= stops[i + 1].p) i++;
    const a = stops[i],
      b = stops[i + 1],
      raw = clamp((p - a.p) / Math.max(1e-6, b.p - a.p)),
      t = cuts ? +(raw >= 0.5) : mix(raw, raw * raw * (3 - 2 * raw), 0.7);
    return [...legs[i](t), mix(a.roll, b.roll, t)];
  };
  const keep = view => {
    if (beyond) return view;
    const { ratio } = list[0],
      [c, s] = [Math.cos(view[3]), Math.sin(view[3])].map(Math.abs),
      [across, down] = [c + shape() * s, shape() * c + s], // A frame that leans needs more room.
      w = Math.min(view[2], (0.992 * long) / across, (0.992 * ratio) / down),
      half = w * 0.504;
    return [clamp(view[0], half * across, long - half * across), clamp(view[1], half * down, ratio - half * down), w, view[3]];
  };
  /* Where the camera is now: on the path at `live.at`, or on a trip that somebody asked for with `go`. Once the page is read on it flies home; the last of a smoothed scroll does not count. */
  const fly = t => {
      const end = trip.to();
      return [...flight(trip.from, end)(t), mix(trip.from[3], end[3], t)];
    },
    here = () => {
      const now = performance.now();
      if (trip?.at !== undefined && Math.abs(live.at - trip.at) > 0.01)
        trip = { from: live.view ?? trip.from, to: () => keep(seek(live.at)), start: now, time: 700 };
      const t = trip && !cuts ? clamp((now - trip.start) / trip.time) : 1;
      if (t === 1 && trip?.at === undefined) trip = null;
      return keep(trip ? fly(smooth(0, 1, t)) : seek(live.at));
    };
  /* Which pictures a view touches, from the widest to the nearest, and which of them the others do not hide. */
  const covers = ({ x: left, y: top, w: wide, ratio, cut: [l, t, r, b] }, [x, y], reach, m) =>
    x - reach > left + l * wide + m &&
    x + reach < left + r * wide - m &&
    y - reach > top + t * wide * ratio + m &&
    y + reach < top + b * wide * ratio - m;
  const settled = shows => one => one.map && performance.now() - one.since > 300 && shows[one.name] >= 1;
  const needs = (view, there = settled(live.show)) => {
    const [x, y, w] = view,
      reach = (Math.hypot(1, shape()) * w) / 2,
      seen = list.filter(
        one =>
          one.w / w > 0.035 && one.x < x + reach && one.x + one.w > x - reach && one.y < y + reach && one.y + one.w * one.ratio > y - reach,
      );
    let from = 0;
    seen.forEach((one, i) => {
      if (!one.over && there(one) && covers(one, view, reach, one.in ? 1.1 * one.melt * one.w : 0)) from = i;
    });
    return [seen, seen.slice(from)];
  };
  /* Whether some place of a view would stay empty although a picture for it is still on its way. */
  const awaits = ([x, y, w, roll], shows = live.show) => {
    const [c, s] = [Math.cos(roll), Math.sin(roll)],
      [wide, high] = [w / 2, (w / 2) * shape()],
      spots = [-1, -0.5, 0, 0.5, 1].flatMap(u => [-1, 0, 1].map(v => [x + u * wide * c - v * high * s, y + u * wide * s + v * high * c]));
    for (const one of list) // And the middle of each missing one, however narrow it is on the screen.
      if (!one.map) spots.push([clamp(one.x + one.w / 2, x - wide, x + wide), clamp(one.y + (one.w * one.ratio) / 2, y - high, y + high)]);
    return spots.some(spot => {
      const there = list.filter(one => shows[one.name] > 0 && covers(one, spot, 0, 0)),
        fills = one => one.map && shows[one.name] >= 1 && covers(one, spot, 0, one.in ? 1.1 * one.melt * one.w : 0);
      // A failed fetch is still an empty place, even when a neighbouring image is ready.
      return !there.some(fills) && there.some(one => !one.map);
    });
  };
  /* The finest picture at fifteen places of a view, as they show just then: what decides how sharp it looks. */
  const finest = ([x, y, w], shows, pixels) => {
    const tall = shape();
    return [-0.4, -0.2, 0, 0.2, 0.4].flatMap(u =>
      [-0.4, 0, 0.4].map(v => {
        const [a, b] = [x + u * w, y + v * w * tall];
        return list.reduce((best, one) => {
          const inside =
            shows(one) &&
            a > one.x + one.cut[0] * one.w &&
            a < one.x + one.cut[2] * one.w &&
            b > one.y &&
            b < one.y + one.w * one.ratio * Math.min(1, one.cut[3]);
          return inside && (!best || pixels(one) / one.w >= pixels(best) / best.w) ? one : best;
        }, null);
      }),
    );
  };

  const live = {
    at,
    view: null,
    moving: () => !!trip && performance.now() < trip.start + trip.time,
    /** Fly from here to another view, for a click instead of a scroll. Reading on takes the camera back to its path. */
    go(view, roll = 0) {
      const from = live.view ?? seek(live.at),
        to = [...world(view), roll];
      trip = { from, to: () => to, at: live.at, start: performance.now(), time: clamp(flight(from, to).way * 420, 700, 2600) };
    },
    calm,
    life: Object.fromEntries(alive.map(({ name }) => [name, life[name].much ?? 1])),
    show: Object.fromEntries(list.map(one => [one.name, +!one.over])),
    /** Where a point of a picture is on the screen now, in CSS pixels of the box. */
    place(name, x, y) {
      const one = all[name],
        [cx, cy, w, roll] = live.view,
        dx = (one.x + x * one.w - cx) / w,
        dy = (one.y + y * one.w * one.ratio - cy) / w,
        c = Math.cos(roll),
        s = Math.sin(roll);
      return [(dx * c + dy * s + 0.5) * box.clientWidth, (dy * c - dx * s) * box.clientWidth + box.clientHeight / 2];
    },
    /** Lay an absolutely positioned element on a picture, its upper edge from one point to another, whatever the camera does: a screen, a label, a number on a scale. */
    pin(element, name, from, to, show = 1) {
      pinned.add(element);
      element.style.visibility = show > 0.004 ? 'visible' : 'hidden';
      if (show <= 0.004) return;
      const [ax, ay] = live.place(name, ...from),
        [bx, by] = live.place(name, ...to);
      Object.assign(element.style, {
        left: 0,
        top: 0,
        opacity: show,
        transformOrigin: '0 0',
        transform: `translate(${ax}px, ${ay}px) rotate(${Math.atan2(by - ay, bx - ax)}rad) scale(${Math.hypot(bx - ax, by - ay) / (element.offsetWidth ?? element.clientWidth)})`,
      });
    },
    /** How wide a picture is on the screen now, in CSS pixels. */
    width: name => (all[name].w / live.view[2]) * box.clientWidth,
    /** How many metres the screen shows from left to right, going by the nearest picture in its middle that knows. */
    metres() {
      const [x, y, w] = live.view,
        near =
          list.filter(one => one.metres && x > one.x && x < one.x + one.w && y > one.y && y < one.y + one.w * one.ratio).at(-1) ?? list[0];
      return (near.metres * w) / near.w;
    },
  };

  /* One dropped on its way is asked for again, later each time; one that is not there, not for ever. Without a network nobody can tell. */
  const again = (one, ask, told = navigator.onLine) => {
    one.lost = (one.lost ?? 0) + 1;
    one.missed = (one.missed ?? 0) + told; // What failed without a network says nothing about the picture.
    if (one.missed < 5) setTimeout(ask, 2000 * Math.min(one.lost, 5));
  };
  /* The last whole view, for a window whose shape may have changed: where it would reach past what is there, it shows less. */
  const nearer = ([x, y, w, roll], whole) => {
    const views = Array.from({ length: 16 }, (_, i) => keep([x, y, w * 0.85 ** i, roll]));
    return views.find(whole) ?? views[0];
  };

  /* Without WebGL 2: the nearest picture that fills the screen at each stop, as a plain image. The last one stays as it was until the next has come and faded in over it. */
  let stand = null;
  const plain = () => {
    cuts = true;
    for (const one of ready.splice(0)) one.bits.close();
    stand = box.appendChild(document.createElement('div'));
    const images = {};
    let drawn, front, cut;
    Object.assign(stand.style, { position: 'absolute', inset: 0, overflow: 'hidden', isolation: 'isolate' });
    const add = one => {
      const image = Object.assign(new Image(), { src: one.src, alt: '', onerror: () => again(one, () => (image.src = one.src)) });
      Object.assign(image.style, {
        position: 'absolute',
        left: 0,
        top: 0,
        height: 'auto',
        maxWidth: 'none',
        transformOrigin: '0 0',
        opacity: 0,
      });
      return stand.appendChild(image);
    };
    /* Whether these, side by side when there are several, fill a view. */
    const fills = (names, [x, y, width]) => {
      const [w, h] = [width / 2, (width / 2) * shape()],
        some = names.map(name => all[name]),
        { y: top, w: wide, ratio } = some[0];
      return (
        Math.min(...some.map(one => one.x)) <= x - w * 0.99 &&
        Math.max(...some.map(one => one.x + one.w)) >= x + w * 0.99 &&
        top <= y - h * 0.97 &&
        top + wide * ratio >= y + h * 0.97
      );
    };
    /* The pictures that show a view: the nearest one that fills it or, on a seam, where none does alone, the row it touches. */
    const framed = view => {
      const [x, , width] = view,
        shown = list.filter(one => live.show[one.name] > 0.5),
        best = shown.filter(one => fills([one.name], view)).slice(-1),
        row = shown.filter(one => !one.in && Math.abs(one.x + one.w / 2 - x) < (one.w + width) / 2),
        names = [best, row, [list[0]]].find(some => some.length).map(one => one.name);
      for (const name of names) images[name] ??= add(all[name]);
      return { names, came: names.every(name => images[name].complete && images[name].naturalWidth) };
    };
    return () => {
      let old = live.view;
      live.view = here();
      each(live);
      const next = framed(live.view);
      if (!front && !next.came) {
        // A reader may be faster than the pictures: until theirs has come, this shows the view it opens on.
        old = keep(seek(at));
        const first = framed(old);
        if (first.came) [front, cut] = [first.names, true];
      }
      if (next.came) {
        // The first one has nothing to fade in over, and one that moves cannot also stay as it was for its neighbour.
        if (`${next.names}` !== `${front}`) cut = !front || next.names.some(name => front.includes(name));
        front = next.names;
      } else if (front) {
        live.view = nearer(old, view => fills(front, view));
        each(live);
      }
      const key = `${front} ${live.view} ${box.clientWidth} ${box.clientHeight}`;
      if (!front || key === drawn) return;
      drawn = key;
      stand.style.background = `rgb(${(beyond ?? [0, 0, 0]).map(v => v * 255)})`;
      for (const name of front) {
        const [left, top] = live.place(name, 0, 0);
        Object.assign(images[name].style, {
          width: `${live.width(name) + 1}px`, // Neighbours overlap a little, or a line shows between them.
          transform: `translate(${left}px, ${top}px) rotate(${-live.view[3]}rad)`,
        });
      }
      for (const [name, { style }] of Object.entries(images)) {
        const place = front.indexOf(name) + 1;
        Object.assign(style, { zIndex: place, opacity: +!!place, transition: cut ? 'none' : place ? 'opacity .4s' : 'opacity 0s .4s' });
      }
    };
  };

  /* Pictures arrive when the camera comes near and leave when it is far away; one a frame goes to the graphics memory. A phone has no room for the large ones. */
  const ready = [],
    wide = () => box.clientWidth * Math.min(devicePixelRatio || 1, 2),
    fine = () => wide() > 1800 && list.some(one => one.large),
    soft = (one, view) => one.large && !one.finer && fine() && wide() / view[2] > ((one.pixels ?? 1536) / one.w) * 1.1;
  let running = 0;
  const load = async (one, src = one.src) => {
    one.asked = true;
    one.finer = src === one.large;
    running++;
    try {
      const got = await fetch(src);
      if (!got.ok) throw new Error(`${src}: ${got.status}`);
      one.bits = await createImageBitmap(await got.blob(), { premultiplyAlpha: 'none' });
      if (!ready.includes(one)) ready.push(one);
    } catch (error) {
      console.error(error);
      again(one, () => Object.assign(one, { finer: false, asked: !!(one.map || one.bits) }), !(error instanceof TypeError));
    }
    running--;
  };
  const film = () => {
    const compile = text => {
      const program = gl.createProgram();
      for (const [kind, source] of [
        [gl.VERTEX_SHADER, VERTEX],
        [gl.FRAGMENT_SHADER, text],
      ]) {
        const shader = gl.createShader(kind);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(shader));
        gl.attachShader(program, shader);
      }
      gl.bindAttribLocation(program, 0, 'at');
      gl.linkProgram(program);
      return new Proxy({ program }, { get: (own, key) => (key in own ? own[key] : (own[key] = gl.getUniformLocation(program, key))) });
    };
    const paint = compile(PICTURE),
      dim = compile(SHADE),
      finish = compile(FINISH),
      plate = gl.createTexture(),
      past = gl.createTexture(),
      stage = gl.createFramebuffer();
    let before = null,
      last = 0,
      quality = fine() ? 2 : 1.5,
      slow = 0,
      drawn = '',
      rest = 0,
      stood = 0,
      moved = false,
      waited = false,
      whole = null, // The last view in which nothing was missing, and what showed in it.
      came = -1e4;
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.activeTexture(gl.TEXTURE0);
    const set = pairs => {
        for (const [key, value] of pairs) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${key}`], gl[value]);
      },
      edge = [
        ['WRAP_S', 'CLAMP_TO_EDGE'],
        ['WRAP_T', 'CLAMP_TO_EDGE'],
        ['MAG_FILTER', 'LINEAR'],
      ];
    gl.bindTexture(gl.TEXTURE_2D, past);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    set([...edge, ['MIN_FILTER', 'LINEAR']]);
    gl.useProgram(finish.program);
    gl.uniform1i(finish.past, 1);
    const upload = one => {
      const kind = one.clear ? gl.RGBA : gl.RGB;
      if (one.map) gl.deleteTexture(one.map);
      one.map = gl.createTexture();
      one.pixels = one.bits.width;
      if (one.clear) one.ratio = one.bits.height / one.bits.width;
      gl.bindTexture(gl.TEXTURE_2D, one.map);
      gl.texImage2D(gl.TEXTURE_2D, 0, kind, kind, gl.UNSIGNED_BYTE, one.bits);
      gl.generateMipmap(gl.TEXTURE_2D);
      set([...edge, ['MIN_FILTER', 'LINEAR_MIPMAP_LINEAR']]);
      one.bits.close();
      one.bits = null;
      let under = all[one.over] ?? all[one.in];
      while (under && !under.map) under = all[under.in];
      one.since ??= live.view && (one.clear || under) ? performance.now() : -1e4; // It fades in over what lies under it; over nothing it would come up from black.
      one.used = performance.now();
      drawn = '';
    };
    let allocated = false; // A new canvas can already be 300 × 150 without a texture attached to the framebuffer.
    const size = () => {
      const scale = Math.min(devicePixelRatio || 1, quality),
        W = Math.round(box.clientWidth * scale),
        H = Math.round(box.clientHeight * scale);
      if (!W || !H) return false;
      if (allocated && canvas.width === W && canvas.height === H) return true;
      canvas.width = W;
      canvas.height = H;
      drawn = '';
      waited = false; // The last frame is gone.
      gl.bindTexture(gl.TEXTURE_2D, plate);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      set([...edge, ['MIN_FILTER', 'LINEAR']]);
      gl.bindFramebuffer(gl.FRAMEBUFFER, stage);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, plate, 0);
      allocated = true;
      return true;
    };
    for (const one of ready.splice(0)) upload(one);
    return () => {
      const now = performance.now();
      // A machine that cannot keep up gets a coarser picture; one that stands still draws every other frame.
      if (last && now - last > 45 && now - last < 400) slow++;
      else if (slow) slow -= 0.25;
      if (slow > 30 && quality > 0.75) {
        quality -= 0.25;
        slow = 0;
      }
      if (live.at !== stood || live.moving()) {
        stood = live.at;
        rest = now;
      } else if (now - rest > 1500 && now - last < 28 && !ready.length) return;
      if (!size()) return;
      const W = canvas.width,
        H = canvas.height,
        tall = H / W;
      const still = here(),
        sways = calm ? 0 : sway * still[2];
      let view = keep([
        still[0] + Math.sin(now / 5300) * sways,
        still[1] + Math.sin(now / 4100 + 1) * sways * 0.8,
        still[2] + Math.sin(now / 6700 + 2) * sways,
        still[3],
      ]);
      live.view = view;
      each(live); // First, so that what it shows and hides holds for this very frame.
      // A large one takes a moment to hand over, so it waits until the camera stands still.
      const next = ready.findIndex(one => !one.map || now - rest > 150);
      if (next >= 0) upload(ready.splice(next, 1)[0]);
      const [touched, under] = needs(view),
        visible = (some, shows) => some.filter(one => shows[one.name] > 0);
      let shows = live.show,
        shown = visible(under, shows);
      // A reader may be faster than the pictures: until theirs has come, the camera shows the view it opens on.
      if (!whole && !awaits(keep(seek(at)))) whole = { view: keep(seek(at)), shows: { ...live.show } };
      // While a picture for this view is on its way the camera waits where it was, or a jump would show an empty place. So does the hour, when the next one's picture is late.
      const late = one => one.over && !one.map && all[one.over].map && !(shows[one.over] > 0) && whole?.shows[one.over] > 0,
        waits = !shown.some(one => one.map) || shown.some(late) || (shown.some(one => !one.map) && awaits(view)),
        held = waits && whole ? nearer(whole.view, one => !awaits(one, whole.shows)) : null,
        stays = held ? needs(held, settled(whole.shows))[1] : [];
      // Until somebody scrolls, only the pictures of the first steps are fetched, and of those only what the wider one is not sharp enough for; then all that lie on the way.
      const lacks = (some, w) =>
        some.filter(one => {
          let wider = all[one.in];
          while (wider && !some.includes(wider)) wider = all[wider.in];
          return !wider || W / w > (wider.pixels / wider.w) * 1.15;
        });
      moved ||= !!trip || live.at !== at;
      const ahead = new Set([...stays, ...(moved ? [...touched].reverse() : lacks(shown, view[2]))]),
        sharpen = then =>
          finest(
            then,
            one => live.show[one.name] > 0.5,
            one => one.pixels ?? 1536,
          ).find(one => one?.map && soft(one, then));
      for (const step of [0, 0.012, 0.03]) {
        const one = running < 2 && sharpen(step ? seek(clamp(live.at + step)) : view);
        if (one) load(one, one.large);
      }
      for (const step of [0.012, 0.03, 0.055, -0.02]) {
        const then = seek(clamp(live.at + step));
        for (const one of moved ? needs(then)[0] : lacks(needs(then, () => true)[1], then[2]).filter(one => !one.over)) ahead.add(one);
      }
      if (trip) for (const one of needs(fly(1))[0]) ahead.add(one);
      for (const one of [...ahead, ...layers.filter(one => view[2] > one.up * 0.1 && view[2] < one.w * 40)])
        if (!one.asked && running < 3) load(one);
      const kept = list.filter(one => one.map),
        full = kept.reduce((sum, one) => sum + (one.pixels / 1536) ** 2, 0) > (fine() ? 28 : 12),
        far = full && kept.filter(one => !ahead.has(one)).sort((a, b) => a.used - b.used)[0];
      if (far) {
        gl.deleteTexture(far.map);
        far.map = null;
        far.asked = far.finer = false;
        far.pixels = far.since = undefined;
      }

      if (waits && !whole) return; // The <img> stays until there is a whole view to show.
      if (held) {
        live.view = view = held;
        each(live);
        shows = whole.shows;
        shown = visible(stays, shows);
      } else if (waited && !calm) {
        // The new view comes through the last frame, with all that arrived meanwhile.
        gl.bindFramebuffer(gl.FRAMEBUFFER, stage);
        gl.bindTexture(gl.TEXTURE_2D, past);
        gl.copyTexImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 0, 0, W, H, 0);
        came = now;
        for (const one of shown) if (one.map) one.since = -1e4;
      }
      waited = waits;
      if (!waits) whole = { view, shows: { ...live.show } };
      const key = `${view} ${Object.values(shows)} ${shown.map(one => +!!one.map)}`;
      if (key === drawn && calm) return;
      drawn = key;
      if (!shown.some(one => one.map)) return;

      // The colours of the frame drift from one picture's own to the next one's, so that no edge shows a step in tone.
      const [x, y, w] = view,
        chain = shown.filter(
          one => one.map && Math.abs(one.x + one.w / 2 - x) < one.w * 0.6 && Math.abs(one.y + (one.w * one.ratio) / 2 - y) < one.w * 0.6,
        );
      let tone = [0, 0, 0],
        total = 0;
      for (const one of chain.length ? chain : shown) {
        const close = Math.exp(-2 * Math.log(one.w / w) ** 2);
        total += close;
        tone = tone.map((v, i) => v + one.sum[i] * close);
      }
      tone = tone.map(v => v / (total || 1));

      gl.bindFramebuffer(gl.FRAMEBUFFER, stage);
      gl.viewport(0, 0, W, H);
      gl.clearColor(...(beyond ?? [0, 0, 0]), 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.BLEND);
      const use = (program, ...how) => {
        gl.useProgram(program.program);
        gl.blendFunc(...how);
        gl.uniform1f(program.tall, tall);
        gl.uniform2f(program.turn, Math.cos(view[3]), Math.sin(view[3]));
      };
      use(paint, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      // What lives in this view. A place much larger than the screen would push the whole of it about, so it calms down as the camera goes in.
      const awake = calm
        ? []
        : alive
            .filter(it => Math.abs(it.x - x) < w * 0.72 + it.w && Math.abs(it.y - y) < w * tall * 0.72 + w * 0.2 + it.h && it.w > w * 0.004)
            .map(it => ({ it, much: live.life[it.name] * clamp((w / it.w) * 0.7 - 0.35) }))
            .filter(({ much }) => much > 0.01)
            .sort((a, b) => b.it.w - a.it.w);
      const lay = (one, width, show, melt, colour, later = 0) => {
        gl.bindTexture(gl.TEXTURE_2D, one.map);
        one.used = now;
        gl.uniform2f(paint.centre, (x - one.x) / one.w, (y - one.y) / (one.w * one.ratio));
        gl.uniform2f(paint.scale, width / one.w, width / (one.w * one.ratio));
        gl.uniform3f(paint.tone, ...colour);
        gl.uniform1f(paint.melt, melt);
        gl.uniform1f(paint.show, show);
        gl.uniform1f(paint.later, later);
        gl.uniform1i(paint.clear, +!!one.clear);
        gl.uniform1f(paint.ratio, one.ratio);
        gl.uniform4f(paint.grow, ...(one.reach ?? [0, 0, 0, 0]));
        gl.uniform4f(paint.cut, ...one.cut);
        const tallest = one.w * one.ratio,
          here = one.up
            ? []
            : awake
                .filter(
                  ({ it }) => it.x + it.w > one.x && it.x - it.w < one.x + one.w && it.y + it.h > one.y && it.y - it.h < one.y + tallest,
                )
                .slice(0, 8);
        gl.uniform1i(paint.lives, here.length);
        if (here.length) {
          gl.uniform1f(paint.clock, (now / 1000) % 3600);
          gl.uniform4fv(
            paint.spot,
            here.flatMap(({ it }) => [(it.x - one.x) / one.w, (it.y - one.y) / tallest, it.w / one.w, it.h / tallest]),
          );
          gl.uniform4fv(
            paint.only,
            here.flatMap(({ it }) => (it.only ? [...it.only, 1] : [0, 0, 0, 0])),
          );
          gl.uniform4fv(
            paint.how,
            here.flatMap(({ it, much }) => [it.kind + it.turn, much, ...it.way]),
          );
        }
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      };
      const share = one => (one.map ? (calm ? 1 : smooth(0, 260, now - one.since)) * clamp(shows[one.name]) : 0);
      shown.forEach((one, i) => {
        if (!one.map) return;
        let left = 1;
        for (const other of shown.slice(i + 1))
          if (other.over === (one.over ?? one.name)) left *= 1 - (other.grows ? Math.floor(share(other)) : share(other)); // What the later states leave of it.
        lay(
          one,
          w,
          (one.in ? smooth(0.035, 0.11, one.w / w) : 1) * share(one),
          one.in ? one.melt : 0,
          one.sum.map((v, c) => Math.exp(v - tone[c])),
          1 - left,
        );
      });
      const across = shade && !calm ? live.metres() : 0,
        dark = across && shade.dark * smooth(shade.from, shade.from * 3, across) * (1 - smooth(shade.to / 3, shade.to, across));
      if (dark > 0.003) {
        const unit = across / w / shade.size;
        use(dim, gl.ZERO, gl.SRC_COLOR);
        gl.uniform3f(dim.land, (x * unit) % 512, (y * unit) % 512, w * unit);
        gl.uniform1f(dim.time, (now / 1000) % 600);
        gl.uniform1f(dim.dark, dark);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        use(paint, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      }
      // Clouds hang between the camera and the ground: they grow faster than it does, and are gone once the camera is below them.
      for (const one of layers)
        if (one.map) {
          const width = w - one.up;
          if (width > one.up * 0.02 && width < one.w * 6)
            lay(
              one,
              width,
              smooth(0.02, 0.5, width / one.up) * (1 - smooth(1.6, 5, width / one.w)) * (calm ? 1 : smooth(0, 400, now - one.since)),
              0.12,
              [1, 1, 1],
            );
        }

      // How far the frame has moved since the last one: a shift, and a zoom from its middle.
      const speed =
        before && !calm && now - last < 120
          ? [
              clamp(((x - before[0]) / w) * 0.55, -0.03, 0.03),
              clamp(((y - before[1]) / w / tall) * 0.55, -0.03, 0.03),
              clamp(Math.log(before[2] / w) * 0.55, -0.12, 0.12),
            ]
          : [0, 0, 0];
      before = view;
      last = now;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.disable(gl.BLEND);
      gl.useProgram(finish.program);
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, past);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, plate);
      gl.uniform1f(finish.left, 1 - smooth(0, 320, now - came));
      gl.uniform3f(finish.speed, ...speed);
      gl.uniform1f(finish.grain, grain);
      gl.uniform1f(finish.time, calm ? 0 : (now / 1000) % 60);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      if (canvas.style.visibility) canvas.style.visibility = '';
    };
  };

  let draw,
    seen = false,
    turning = false;
  const loop = () => {
      turning = seen && !document.hidden && !over;
      if (!turning) return;
      requestAnimationFrame(loop);
      draw();
    },
    wake = () => {
      if (!turning && draw) {
        turning = true;
        requestAnimationFrame(loop);
      }
    };
  const watch = new IntersectionObserver(
      entries => {
        seen = entries.at(-1).isIntersecting;
        wake();
      },
      { rootMargin: '10%' },
    ),
    sized = new ResizeObserver(plan);
  live.stop = () => {
    over = true;
    watch.disconnect();
    sized.disconnect();
    document.removeEventListener('visibilitychange', wake);
    canvas.remove();
    stand?.remove();
    for (const { style } of pinned)
      for (const name of ['left', 'top', 'opacity', 'visibility', 'transform', 'transformOrigin']) style[name] = '';
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
  };
  // For `design check`: where the camera rests, and how many pixels of a sharp laptop one pixel of its pictures has to fill there.
  canvas.rests = () =>
    stops.slice(1).flatMap((stop, i) => {
      const from = stops[i].view,
        [x, y, w] = stop.view;
      if (Math.abs(Math.log(w / from[2])) > 0.25 || Math.hypot(x - from[0], y - from[1]) > w * 0.25) return [];
      const pixels = one => (one.large ? 3072 : (one.pixels ?? 1536)),
        blown = finest(stop.view, one => !one.over, pixels).map(one =>
          one ? ((box.clientWidth * 2) / w) * (one.w / pixels(one)) : Infinity,
        );
      return [{ at: (stops[i].p + stop.p) / 2, blown: blown.sort((a, b) => a - b)[7] }];
    });
  plan();
  if (getComputedStyle(box).position === 'static') box.style.position = 'relative';
  const close = needs(seek(at), () => true)[1],
    first = close.filter(one => !one.over && !close.includes(all[one.in]));
  await Promise.all(
    first.map(async one => {
      if (gl && soft(one, seek(at))) await load(one, one.large);
      if (!one.bits) await load(one);
    }),
  );
  if (over || (first.length && !first[0].bits)) return (live.stop(), null);
  if (gl && !gl.isContextLost()) {
    draw = film();
    canvas.addEventListener('webglcontextlost', () => {
      if (over) return;
      canvas.remove();
      draw = plain();
    });
    Object.assign(canvas.style, { position: 'absolute', inset: 0, width: '100%', height: '100%', visibility: 'hidden' }); // Until there is something to see.
    canvas.setAttribute('aria-hidden', 'true');
    box.append(canvas);
  } else draw = plain();
  sized.observe(box);
  document.addEventListener('visibilitychange', wake);
  draw();
  watch.observe(box);
  return live;
}
