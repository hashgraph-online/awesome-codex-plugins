// A technical drawing that lives: solids made in code, inked on paper by WebGL 2, without a library. The scroll turns it, takes it apart and puts it together,
// and lays it over a photograph line by line. Lines come in two weights, as on a draughtsman's sheet: heavy where a thing stands free of what lies behind it,
// light where two faces or two parts meet.

// Paper and lines cross the screen from left to right: they come while a value goes from 0 to 1, and go again the same way from 1 to 2.
const LAID = `float lay(float x, float front) { return smoothstep(soft.x, 0., x - front * (1. + soft.x) + soft.x); }
float laid(float x) { return lay(x, min(fill, 1.)) * (1. - lay(x, max(fill - 1., 0.))); }`;
const FACE = `#version 300 es
precision highp float; in vec3 at, facing; uniform mat4 place, eye; uniform vec3 sun; uniform float ground; out vec3 n;
void main() { vec4 w = place * vec4(at, 1.); n = mat3(place) * facing; if (ground > -99.) w.xyz -= sun * ((w.y - ground) / sun.y); gl_Position = eye * w; }`;
const PAPER = `#version 300 es
precision highp float; in vec3 n; uniform vec3 sun, paper, tint; uniform vec2 screen, soft; uniform float much, fill, shadow, glass, there; out vec4 color;
${LAID}
void main() {
  if (gl_FragCoord.x < glass) discard;
  float lit = dot(normalize(n), sun), shade = there * (shadow > 0. ? shadow : .13 * (1. - smoothstep(-.15, .7, lit))), here = laid(gl_FragCoord.x / screen.x);
  vec3 tinted = tint * mix(vec3(1), min(tint, vec3(.7)), shade * 3.); color = vec4(mix(paper * (1. - shade), tinted, much) * here, here);
}`;
// Every edge is a strip that faces the reader. It shows where it outlines its solid, where two faces meet at an angle (how.x = 1) or always (2).
const EDGE = `#version 300 es
precision highp float; in vec2 corner; in vec3 a, b, n1, n2; in vec2 how; uniform mat4 place, eye; uniform vec3 from; uniform vec2 screen, soft; uniform float pad, ink;
out float along, across, inverse; flat out float reach; flat out vec2 side;
void main() {
  vec3 A = (place * vec4(a, 1.)).xyz, B = (place * vec4(b, 1.)).xyz, m = (A + B) * .5, v = from - m; mat3 turn = mat3(place); float f1 = dot(turn * n1, v), f2 = dot(turn * n2, v);
  bool seen = how.x > 1.5 || (f1 > 0.) != (f2 > 0.) || (how.x > .5 && f1 > 0.);
  // The line grows from one end to the other when the front has reached its middle, and later withdraws the same way.
  vec4 mid = eye * vec4(m, 1.); float x = clamp(mid.x / max(mid.w, .1) * .5 + .5, 0., 1.) + how.y * soft.y; vec2 k = clamp((vec2(max(ink - 1., 0.), min(ink, 1.)) * (1. + soft.y * 2.) - x) / soft.y, 0., 1.);
  gl_Position = vec4(2, 2, 2, 1); if (!seen || k.y <= k.x) return;
  if (how.y > .5) { vec3 swap = A; A = B; B = swap; } vec4 p = eye * vec4(mix(A, B, k.x), 1.), q = eye * vec4(mix(A, B, k.y), 1.); const float near = .05; if (p.w < near && q.w < near) return;
  if (p.w < near) p = mix(p, q, (near - p.w) / (q.w - p.w)); if (q.w < near) q = mix(q, p, (near - q.w) / (p.w - q.w));
  vec2 P = p.xy / p.w * screen * .5, Q = q.xy / q.w * screen * .5, d = Q - P; reach = length(d); vec2 t = reach > 1e-4 ? d / reach : vec2(1, 0); side = vec2(-t.y, t.x); float end = corner.x * 2. - 1.;
  along = corner.x * reach + end * pad; across = corner.y * pad; inverse = mix(1. / p.w, 1. / q.w, corner.x); gl_Position = vec4((mix(P, Q, corner.x) + t * end * pad + side * across) / (screen * .5), 0, 1);
}`;
// It is cut to its width here, hidden behind what stands before it, and in the tint for as long as a photograph lies under it.
const INK = `#version 300 es
precision highp float; in float along, across, inverse; flat in float reach; flat in vec2 side; uniform sampler2D deep; uniform vec2 screen, soft, range, haze; uniform vec3 colour, fresh; uniform float heavy, light, dash, strength, fill, glass; out vec4 color;
${LAID}
float far(vec2 px) { return range.x * range.y / (range.y - texture(deep, px / screen).r * (range.y - range.x)); }
void main() {
  float own = 1. / inverse; vec2 c = gl_FragCoord.xy - side * across; float l = far(c + side * 1.7), r = far(c - side * 1.7), m = far(c); if (min(own - l, min(own - r, own - m)) > own * .0013 + .008) discard;
  float free = smoothstep(.012, .05, (max(l, r) - own) / own), clear = gl_FragCoord.x < glass ? 1. : 0., width = mix(mix(light, heavy, free), light, clear), d = along < 0. ? length(vec2(along, across)) : along > reach ? length(vec2(along - reach, across)) : abs(across);
  float a = clamp(width * .5 - d + .5, 0., 1.) * strength * (1. - clear * .45) * mix(1., haze.y, smoothstep(haze.x, haze.x * 3., own)); if (dash > 0. && fract(along / dash) > .55) discard;
  color = vec4(mix(fresh, colour, laid(gl_FragCoord.x / screen.x)) * a, a);
}`;

const RAD = Math.PI / 180,
  clamp = (v, low = 0, high = 1) => Math.min(high, Math.max(low, v)),
  mix = (a, b, t) => a + (b - a) * t,
  ease = t => t * t * (3 - 2 * t);
const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255),
  sub = (a, b) => a.map((v, i) => v - b[i]),
  dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  unit = v => {
    const long = Math.hypot(...v) || 1;
    return v.map(x => x / long);
  };

/* ---- Solids. Lengths are in one unit, in which the whole drawing is some 5 to 50 long: metres for a house, decimetres for a machine. A solid stands on its place: x and z are its middle, y is its foot. ---- */

/** A solid from its corners and faces. A face is a loop of corners seen counter-clockwise from outside, with holes as further loops, and `cuts`: how to split it into triangles. Two `soft` faces share a line only where they meet at a sharper angle than that cosine. */
function solid(corners, faces) {
  const points = [],
    normals = [],
    edges = [],
    open = new Map(),
    key = p => p.map(v => Math.round(v * 5000)).join();
  for (const { loops, cuts, soft } of faces) {
    const [a, b, c] = cuts[0].map(i => corners[i]),
      n = unit(cross(sub(b, a), sub(c, a)));
    if (!n.some(Boolean)) continue; // A side without a width, as where two round corners meet.
    for (const i of cuts.flat()) {
      points.push(...corners[i]);
      normals.push(...n);
    }
    for (const loop of loops)
      loop.forEach((i, at) => {
        const p = corners[i],
          q = corners[loop[(at + 1) % loop.length]],
          met = open.get(`${key(q)}|${key(p)}`);
        if (key(p) === key(q)) return;
        if (!met) return open.set(`${key(p)}|${key(q)}`, { p, q, n, soft });
        open.delete(`${key(q)}|${key(p)}`);
        const flat = dot(met.n, n);
        if (flat < 0.9999) edges.push([...met.p, ...met.q, ...met.n, ...n, met.soft && soft && flat > Math.max(met.soft, soft) ? 0 : 1]);
      });
  }
  for (const { p, q, n } of open.values()) edges.push([...p, ...q, ...n, ...n.map(v => -v), 2]);
  return { points, normals, edges };
}
const area = ring =>
  ring.reduce((sum, [x, y], i) => {
    const [u, v] = ring[(i + 1) % ring.length];
    return sum + (x * v - u * y) / 2;
  }, 0);
/** Rings of corners as rings of their places in one long list. */
const numbered = rings => {
  let next = 0;
  return rings.map(ring => ring.map(() => next++));
};
/** The triangles of a flat outline with holes, as triples of indices into [...outline, ...holes.flat()]: each hole is joined to the outline, then ears are cut off it. */
function split(rings) {
  const all = rings.flat(),
    turn = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]),
    same = (a, b) => Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) < 1e-9;
  const [loop, ...left] = numbered(rings);
  /** Whether a cut from a corner of the loop to `p` begins inside the shape. After a cut some corners stand in the loop twice, and only one of the two looks that way. */
  const opens = (j, p) => {
    const [a, b, c] = [-1, 0, 1].map(o => all[loop[(j + o + loop.length) % loop.length]]),
      [before, after] = [turn(a, b, p) >= 0, turn(b, c, p) >= 0];
    return turn(a, b, c) >= 0 ? before && after : before || after;
  };
  const crosses = (a, b, c, d) =>
    !same(a, c) && !same(a, d) && !same(b, c) && !same(b, d) && turn(a, b, c) * turn(a, b, d) < 0 && turn(c, d, a) * turn(c, d, b) < 0;
  while (left.length) {
    let best = null;
    const walls = [loop, ...left];
    left.forEach((ring, which) =>
      ring.forEach((h, i) =>
        loop.forEach((o, j) => {
          const p = all[h],
            q = all[o],
            far = Math.hypot(p[0] - q[0], p[1] - q[1]);
          if (
            (!best || far < best.far) &&
            opens(j, p) &&
            !walls.some(wall => wall.some((k, n) => crosses(p, q, all[k], all[wall[(n + 1) % wall.length]])))
          )
            best = { which, i, j, far };
        }),
      ),
    );
    if (!best) break;
    const [ring] = left.splice(best.which, 1);
    loop.splice(best.j + 1, 0, ...ring.slice(best.i), ...ring.slice(0, best.i + 1), loop[best.j]);
  }
  const cuts = [],
    three = k => [-1, 0, 1].map(o => loop[(k + o + loop.length) % loop.length]),
    bends = k => turn(...three(k).map(i => all[i]));
  while (loop.length > 2) {
    const ear = loop.findIndex((_, k) => {
      const [a, b, c] = three(k).map(i => all[i]);
      return (
        turn(a, b, c) > 1e-10 &&
        !loop.some(o => {
          const p = all[o];
          return !same(p, a) && !same(p, b) && !same(p, c) && turn(a, b, p) >= -1e-10 && turn(b, c, p) >= -1e-10 && turn(c, a, p) >= -1e-10;
        })
      );
    });
    const k = ear < 0 ? loop.findIndex((_, k) => Math.abs(bends(k)) <= 1e-10) : ear;
    if (k < 0) break;
    if (ear >= 0) cuts.push(three(k));
    loop.splice(k, 1);
  }
  return cuts;
}
/** A sheet that stands like a wall: an outline as [x, y] corners, `deep` along z, with `holes` for windows and doors. */
export function plate(outline, deep, holes = []) {
  const rings = [outline, ...holes].map((ring, i) => (area(ring) > 0 === !i ? ring : [...ring].reverse())),
    flat = rings.flat(),
    count = flat.length,
    front = split(rings),
    z = deep / 2;
  const whole = rings.reduce((sum, ring) => sum + area(ring), 0),
    made = front.reduce((sum, cut) => sum + area(cut.map(i => flat[i])), 0);
  if (Math.abs(whole - made) > Math.abs(whole) * 0.001)
    throw new Error('plate(): a hole crosses the outline or another hole, or the outline crosses itself');
  const loops = numbered(rings);
  const sides = loops.flatMap(loop =>
    loop.map((i, at) => {
      const j = loop[(at + 1) % loop.length],
        [a, b, c, d] = [i, i + count, j + count, j];
      return {
        loops: [[a, b, c, d]],
        cuts: [
          [a, b, c],
          [a, c, d],
        ],
        soft: 0.93,
      };
    }),
  );
  return solid(
    [...flat.map(([x, y]) => [x, y, z]), ...flat.map(([x, y]) => [x, y, -z])],
    [
      { loops, cuts: front },
      { loops: loops.map(loop => loop.map(i => i + count).reverse()), cuts: front.map(([a, b, c]) => [a + count, c + count, b + count]) },
      ...sides,
    ],
  );
}
/** The corners of a rectangle from its lower left one, each rounded by `corner`: an outline for `plate`, or a hole in it. */
export const rect = (x, y, w, h, corner = 0) => {
  const r = Math.min(corner, w / 2, h / 2);
  return [
    [x + w - r, y + r, -1],
    [x + w - r, y + h - r, 0],
    [x + r, y + h - r, 1],
    [x + r, y + r, 2],
  ].flatMap(([u, v, quarter]) =>
    Array.from({ length: r ? 7 : 1 }, (_, i) => [
      u + r * Math.cos(((quarter + i / 6) * Math.PI) / 2),
      v + r * Math.sin(((quarter + i / 6) * Math.PI) / 2),
    ]),
  );
};
/** The corners of a circle, for the same use. */
export const circle = (x, y, r, sides = 48) => round(sides, (c, s) => [x + c * r, y + s * r]);
export const block = (w, h, d) => plate(rect(-w / 2, 0, w, h), d);
/** Rings of corners, each joined to the next, with a lid at both ends; or, when they are `closed`, the last one joined to the first. */
function skin(rings, sides, closed = false) {
  const faces = rings.slice(closed ? 0 : 1).flatMap((_, k) =>
    Array.from({ length: sides }, (_, i) => {
      const next = (k + 1) % rings.length,
        j = (i + 1) % sides,
        [a, b, c, d] = [k * sides + i, k * sides + j, next * sides + j, next * sides + i];
      return {
        loops: [[a, b, c, d]],
        cuts: rings[k].point
          ? [[a, c, d]]
          : rings[next].point
            ? [[a, b, c]]
            : [
                [a, b, c],
                [a, c, d],
              ],
        soft: 0.6,
      };
    }),
  );
  [
    [0, false],
    [rings.length - 1, true],
  ].forEach(([k, up]) => {
    if (closed || rings[k].point) return;
    const ring = Array.from({ length: sides }, (_, i) => k * sides + i);
    if (!up) ring.reverse();
    faces.push({ loops: [ring], cuts: ring.slice(2).map((_, i) => [ring[0], ring[i + 1], ring[i + 2]]) });
  });
  return solid(
    rings.flatMap(ring => ring.corners),
    faces,
  );
}
const round = (sides, corner) =>
  Array.from({ length: sides }, (_, i) => corner(Math.cos((i / sides) * Math.PI * 2), Math.sin((i / sides) * Math.PI * 2)));
/** Something round that stands: radii and heights from its foot to its top, such as [[.2, 0], [.2, 3], [0, 3.4]] for a pointed post. */
export const turned = (profile, sides = 28) =>
  skin(
    profile.map(([r, y]) => ({ point: r < 1e-3, corners: round(sides, (c, s) => (r < 1e-3 ? [0, y, 0] : [c * r, y, -s * r])) })),
    sides,
  );
/** Something round with a hole, such as a tyre or a washer: its section as radii and heights, up along the outside and down along the inside: [[1, 0], [1, .2], [.7, .2], [.7, 0]]. */
export const hoop = (section, sides = 48) =>
  skin(
    section.map(([r, y]) => ({ corners: round(sides, (c, s) => [c * r, y, -s * r]) })),
    sides,
    true,
  );
export const tube = (r, h, sides) =>
  turned(
    [
      [r, 0],
      [r, h],
    ],
    sides,
  );
/** A pipe, a rail or a cable through points in space. */
export function pipe(points, r, sides = 12) {
  let up = null;
  return skin(
    points.map((p, i) => {
      const [into, out] = [i && unit(sub(p, points[i - 1])), i < points.length - 1 && unit(sub(points[i + 1], p))],
        way = unit(into && out ? into.map((v, k) => v + out[k]) : into || out),
        slant = into && out ? 1 / Math.max(0.3, dot(way, out)) : 1;
      const guess = up ?? (Math.abs(way[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]),
        right = unit(cross(guess, way));
      up = cross(way, right);
      const bend = into && out ? sub(out, into) : [0, 0, 0],
        long = Math.hypot(...bend),
        outer = long > 1e-6 ? bend.map(v => v / long) : null;
      return {
        corners: round(sides, (c, s) => {
          let v = right.map((x, k) => (x * c + up[k] * s) * r);
          if (outer) {
            const o = dot(v, outer);
            v = v.map((x, k) => x + outer[k] * o * (slant - 1));
          }
          return p.map((x, k) => x + v[k]);
        }),
      };
    }),
    sides,
  );
}
/** Lines alone, such as a measure, a course of bricks or a rope: pairs of points. */
export const wire = pairs => ({ points: [], normals: [], edges: pairs.map(([a, b]) => [...a, ...b, 0, 1, 0, 0, -1, 0, 2]) });

/** Where a thing stands and how it is turned, in degrees about x, y and z, as a matrix. */
function placed([x, y, z] = [0, 0, 0], [rx, ry, rz] = [0, 0, 0], size = 1) {
  const [a, b, c] = [rx, ry, rz].map(v => Math.cos(v * RAD)),
    [d, e, f] = [rx, ry, rz].map(v => Math.sin(v * RAD));
  return [
    ...[b * c + e * d * f, a * f, b * d * f - e * c, 0, e * d * c - b * f, a * c, e * f + b * d * c, 0, e * a, -d, b * a, 0].map(
      v => v * size,
    ),
    x,
    y,
    z,
    1,
  ];
}
const times = (a, b) =>
  Array.from({ length: 16 }, (_, i) => [0, 1, 2, 3].reduce((sum, k) => sum + a[k * 4 + (i % 4)] * b[(i >> 2) * 4 + k], 0));
const move = (m, [x, y, z], w = 1) => [0, 1, 2].map(i => m[i] * x + m[4 + i] * y + m[8 + i] * z + m[12 + i] * w);
/** Several solids as one part: [[solid, at, turn], …]. */
export function joined(list) {
  const points = [],
    normals = [],
    edges = [];
  for (const [one, at, turn] of list) {
    const m = placed(at, turn);
    for (let i = 0; i < one.points.length; i += 3) {
      points.push(...move(m, one.points.slice(i, i + 3)));
      normals.push(...move(m, one.normals.slice(i, i + 3), 0));
    }
    for (const e of one.edges)
      edges.push([
        ...move(m, e.slice(0, 3)),
        ...move(m, e.slice(3, 6)),
        ...move(m, e.slice(6, 9), 0),
        ...move(m, e.slice(9, 12), 0),
        e[12],
      ]);
  }
  return { points, normals, edges };
}

/**
 * Draw in `box`. Returns `live`, or null without WebGL 2: then show still pictures of the drawing. Set `live.at` from 0 to 1 as the page is read.
 *
 * parts    by name: { shape, at: [x, y, z], turn: [x, y, z] in degrees, tint, show, ghost, shadow }. `comes: [from, to, [dx, dy, dz], turn]` brings a part in between two moments, from so far away and so turned. It swings
 *          across, then comes down, and wears the tint while it is in hand. A fifth value, such as [0, 0, 1], is where its last stretch begins instead: a window comes from the front. `goes` takes a part away again.
 *          `apart: [0, 0, .4]` is how far it slides out while `live.apart` goes from 0 to 1: an exploded view, each part on a dashed axis of its own.
 *          `ghost: .8` draws dashes instead, for what is missing, hidden or about to move. `glass` from 0 to 1 turns a part to glass from its left edge to its right one, and what it hides comes to light.
 * path     returns the camera's stops for a screen of a given shape, width by height: [progress, { to: [x, y, z], turn, tilt, far }]: what it looks at, from which side and how steeply in degrees, and from how far.
 *          `shift: [.1, .2]` moves the picture a tenth of the screen to the right and a fifth down, to leave room for words. `lens` is how much it sees from top to bottom, in degrees; a small one draws flat, like an elevation.
 * photos   two elements that lie under the drawing and show its first and its last view as photographs. `live.ink` from 0 to 1 draws the lines over the first, in the tint or in the colour `over`, from the left edge of the screen to the right;
 *          `live.fill` follows, turns the photograph into paper and the lines into ink. From 1 to 2 both withdraw the same way: the second photograph comes, and then the lines go.
 * frame    the shape of those photographs, width by height. In the first and the last stop the drawing is cropped as they are by `object-fit: cover`, and `anchor` is their place from the top, as in `object-position: 50% 30%`: .3.
 *          A stop with `cover: 0` shows its whole height instead, over a photograph that the page crops in no way.
 * each     called with `live` before every frame, for the first time while `draw()` still runs: declare above it whatever `each` uses. `live.parts.door.turn[1] = 70` opens a door, `live.held` names the parts in hand, `live.place([x, y, z])` is where a point is on the screen: pin words and numbers there.
 * paper, ink, tint  are #rrggbb. A deep paper with a pale ink makes a blueprint.
 * drag     lets a hand turn it by so many degrees; it swings back as the page is read on. `says` describes the drawing to those who cannot see it.
 */
export function draw(
  box,
  {
    parts,
    path,
    at = 0,
    each = () => {},
    photos = [],
    frame = 1.5,
    anchor = 0.5,
    lens = 30,
    paper = '#ffffff',
    ink = '#16181a',
    tint = '#f5c32c',
    over = tint,
    heavy = 1.7,
    light = 0.75,
    sun = [0.38, 0.8, 0.46],
    ground = 0,
    soft = [0.06, 0.16],
    haze = [40, 0.4],
    drag = 40,
    says = '',
    calm = matchMedia('(prefers-reduced-motion: reduce)').matches,
  },
) {
  const canvas = document.createElement('canvas'),
    gl = canvas.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: true });
  if (!gl) return null;
  const day = unit(sun),
    colours = { paper: rgb(paper), ink: rgb(ink), tint: rgb(tint), over: rgb(over) },
    apart = name => Math.abs(dot(sub(colours[name], colours.tint), [0.3, 0.6, 0.1])),
    onTint = colours[apart('paper') > apart('ink') ? 'paper' : 'ink'], // What wears the tint has its lines in the colour that shows on it.
    known = new Map(),
    density = () => Math.min(devicePixelRatio || 1, 2);
  let face,
    edge,
    strip,
    depth,
    hidden,
    stops = [],
    covers = [],
    shape = 0,
    room = '',
    W = 0,
    H = 0,
    eye = null,
    drawn = '',
    masked = null,
    fresh = 0,
    chance = 7,
    done = false;
  const program = (...texts) => {
    const made = gl.createProgram();
    texts.forEach((text, i) => {
      const shader = gl.createShader(i ? gl.FRAGMENT_SHADER : gl.VERTEX_SHADER);
      gl.shaderSource(shader, text);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(shader));
      gl.attachShader(made, shader);
    });
    gl.linkProgram(made);
    return new Proxy({ made }, { get: (own, name) => (name in own ? own[name] : (own[name] = gl.getUniformLocation(made, name))) });
  };
  const filled = data => {
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    return buffer;
  };
  const feed = (to, name, size, buffer, stride = 0, offset = 0, per = 0) => {
    const where = gl.getAttribLocation(to.made, name);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.enableVertexAttribArray(where);
    gl.vertexAttribPointer(where, size, gl.FLOAT, false, stride, offset);
    gl.vertexAttribDivisor(where, per);
  };
  const rows = edges => edges.flatMap(e => [...e, (chance = (chance * 16807) % 2147483647) / 2147483647]); // Each line starts at a moment and an end of its own.
  /** Send a solid to the graphics memory, once for all parts made of it. */
  const sent = one => {
    if (known.has(one)) return known.get(one);
    const own = { count: one.points.length / 3, lines: one.edges.length, buffers: [], arrays: [] },
      array = () => {
        const made = gl.createVertexArray();
        own.arrays.push(made);
        gl.bindVertexArray(made);
        return made;
      },
      keep = data => {
        own.buffers.push(filled(data));
        return own.buffers.at(-1);
      };
    if (own.count) {
      own.faces = array();
      feed(face, 'at', 3, keep(one.points));
      feed(face, 'facing', 3, keep(one.normals));
    }
    own.edges = array();
    const ink = keep(rows(one.edges));
    feed(edge, 'corner', 2, strip);
    ['a', 'b', 'n1', 'n2'].forEach((name, i) => feed(edge, name, 3, ink, 56, i * 12, 1));
    feed(edge, 'how', 2, ink, 56, 48, 1);
    known.set(one, own);
    return own;
  };
  /** Everything that lives in the graphics memory; made again when the browser has taken it away. */
  const prepare = () => {
    known.clear();
    W = H = 0;
    drawn = '';
    face = program(FACE, PAPER);
    edge = program(EDGE, INK);
    strip = filled([0, -1, 1, -1, 0, 1, 1, 1]);
    depth = gl.createTexture();
    hidden = gl.createFramebuffer();
  };
  const loose = Object.values(parts).some(one => one.apart),
    AXES = 'axes of what comes apart';
  if (loose)
    parts = {
      ...parts,
      [AXES]: {
        shape: wire([
          [
            [0, 0, 0],
            [0, 1, 0],
          ],
        ]),
        ghost: 0.7,
        show: 0,
        shadow: false,
      },
    };
  const list = Object.entries(parts).map(([name, one]) => {
    const home = { at: one.at ?? [0, 0, 0], turn: one.turn ?? [0, 0, 0], tint: one.tint ?? 0, show: one.show ?? 1 };
    return { ghost: 0, ...one, ...home, name, home, inHand: false };
  });

  /** The lowest and the highest corner of the box a part's solid just fits into. */
  const bounds = one =>
    (one.box ??= [Math.min, Math.max].map(pick =>
      [0, 1, 2].map(k => {
        let end = one.shape.points[k];
        for (let i = k; i < one.shape.points.length; i += 3) end = pick(end, one.shape.points[i]);
        return end;
      }),
    ));

  const live = {
    at,
    ink: 1,
    fill: 1,
    apart: 0,
    hand: [0, 0],
    view: null,
    canvas,
    parts: Object.fromEntries(list.map(one => [one.name, one])),
    get held() {
      return list.filter(one => one.inHand).map(one => one.name);
    },
    /** Where a point of the drawing is on the screen, in CSS pixels of the box, and how far away. */
    place([x, y, z]) {
      const [u, v, , w] = [0, 1, 2, 3].map(i => eye[i] * x + eye[4 + i] * y + eye[8 + i] * z + eye[12 + i]);
      return [((u / w + 1) / 2) * box.clientWidth, ((1 - v / w) / 2) * box.clientHeight, w];
    },
    /** Give a part another solid, such as a house that has grown wider. */
    swap(name, other) {
      const one = live.parts[name],
        old = known.get(one.shape);
      if (old && !list.some(two => two !== one && two.shape === one.shape)) {
        old.buffers.forEach(buffer => gl.deleteBuffer(buffer));
        old.arrays.forEach(array => gl.deleteVertexArray(array));
        known.delete(one.shape);
      }
      one.shape = other;
      one.box = one.says = null;
      fresh = 2;
    },
    /** Lay other lines into a part made of `wire`: a rope that follows what it carries. */
    rope(name, pairs) {
      const one = live.parts[name],
        says = pairs
          .flat(2)
          .map(v => v.toFixed(3))
          .join();
      if (one.says === says) return;
      live.swap(name, wire(pairs));
      one.says = says;
    },
    /** The four corners of the side of a part that looks up, where slings would hold it. */
    top(name) {
      const one = live.parts[name],
        [low, high] = bounds(one),
        m = placed(one.at, one.turn, one.scale);
      const [axis, side] = [0, 1, 2]
          .flatMap(k => [
            [k, low, -m[k * 4 + 1]],
            [k, high, m[k * 4 + 1]],
          ])
          .sort((a, b) => b[2] - a[2])[0],
        [u, v] = [0, 1, 2].filter(k => k !== axis);
      return [
        [0.08, 0.08],
        [0.92, 0.08],
        [0.92, 0.92],
        [0.08, 0.92],
      ].map(([i, j]) => {
        const p = [];
        p[axis] = side[axis];
        p[u] = mix(low[u], high[u], i);
        p[v] = mix(low[v], high[v], j);
        return move(m, p);
      });
    },
    /** Draw again although nothing has moved. */
    wake() {
      fresh = 2;
    },
    stop() {
      done = true;
      near.disconnect();
      canvas.remove();
      for (const photo of photos) photo.style.visibility = photo.style.maskImage = photo.style.webkitMaskImage = '';
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    },
  };

  const seek = p => {
    let i = Math.min(1, stops.length - 1);
    while (i < stops.length - 1 && stops[i][0] < p) i++;
    const [a, from] = stops[Math.max(0, i - 1)],
      [b, to] = stops[i],
      t = calm ? +(p >= (a + b) / 2) : ease(clamp((p - a) / (b - a || 1))),
      between = name => mix(from[name], to[name], t),
      far = from.far * (to.far / from.far) ** t,
      // What it looks at moves as fast as the view grows; a camera that draws back would leave its subject behind otherwise.
      along = Math.abs(to.far / from.far - 1) < 0.01 ? t : (far - from.far) / (to.far - from.far);
    return {
      to: from.to.map((v, k) => mix(v, to.to[k], along)),
      turn: between('turn'),
      tilt: between('tilt'),
      far,
      lens: mix(from.lens ?? lens, to.lens ?? lens, t),
      shift: [0, 1].map(k => mix(from.shift?.[k] ?? 0, to.shift?.[k] ?? 0, t)),
      cover: mix(covers[Math.max(0, i - 1)], covers[i], t),
    };
  };
  /** Put a part where it is at this moment: at home, on its way in or on its way out. */
  const carry = (one, p) => {
    Object.assign(one, { at: [...one.home.at], turn: [...one.home.turn], tint: one.home.tint, show: one.home.show, inHand: false });
    for (const [way, comes] of [
      [one.comes, true],
      [one.goes, false],
    ]) {
      if (!way) continue;
      const [a, b, off = [0, 4, 0], spun = [0, 0, 0], last = [0, off[1], 0]] = way,
        t = calm ? +(p >= a) : clamp((p - a) / (b - a || 1e-9)),
        away = comes ? 1 - t : t,
        swing = ease(clamp((away - 0.34) / 0.66)),
        enter = ease(clamp(away / 0.66));
      one.at = one.at.map((v, i) => v + (off[i] - last[i]) * swing + last[i] * enter);
      one.turn = one.turn.map((v, i) => v + spun[i] * enter);
      one.inHand ||= t > 0 && t < 1;
      if (away === 1) one.show = 0;
      one.tint = Math.max(one.tint, comes ? (t > 0 ? 1 - ease(clamp((p - b) / ((b - a) * 0.8 || 1e-9))) : 0) : ease(clamp(t * 4)));
    }
  };
  const fit = () => {
    const wide = box.clientWidth,
      high = box.clientHeight;
    if (!wide || !high) return false;
    if (`${wide} ${high}` !== room) {
      room = `${wide} ${high}`;
      shape = wide / high;
      stops = path(shape);
      // The views of the photographs are cropped as these are; every other one shows its whole height on the widest screen.
      const ends = photos.length ? [stops[0][1], stops.at(-1)[1]] : [];
      covers = stops.map(
        ([, view]) =>
          view.cover ?? +ends.some(end => ['to', 'turn', 'tilt', 'far', 'lens'].every(name => `${end[name]}` === `${view[name]}`)),
      );
      fresh = 2;
    }
    const w = Math.round(wide * density()),
      h = Math.round(high * density());
    if (w === W && h === H) return true;
    [canvas.width, canvas.height] = [W, H] = [w, h];
    fresh = 2;
    gl.bindTexture(gl.TEXTURE_2D, depth);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, W, H, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
    for (const [name, value] of [
      ['MIN_FILTER', gl.NEAREST],
      ['MAG_FILTER', gl.NEAREST],
      ['WRAP_S', gl.CLAMP_TO_EDGE],
      ['WRAP_T', gl.CLAMP_TO_EDGE],
    ])
      gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${name}`], value);
    gl.bindFramebuffer(gl.FRAMEBUFFER, hidden);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, depth, 0);
    gl.drawBuffers([gl.NONE]);
    return true;
  };
  /** Slide every part out along its own axis, and draw the axis from where it came to where it is. */
  const open = () => {
    const moved = list.filter(one => one.apart && one.show > 0),
      axes = live.parts[AXES];
    axes.show = +(live.apart > 0.01);
    const lines = moved.map(one => {
      const [low, high] = bounds(one),
        middle = move(
          placed(one.at, one.turn, one.scale),
          low.map((v, k) => (v + high[k]) / 2),
        );
      one.at = one.at.map((v, k) => v + one.apart[k] * live.apart);
      return [middle, middle.map((v, k) => v + one.apart[k] * live.apart)];
    });
    if (axes.show) live.rope(AXES, lines);
  };
  /** Cut the photographs along the edge of the paper. While the browser has taken the drawing away, the one nearer to this place in the page shows whole. */
  const mask = () => {
    const fill = !gl.isContextLost() ? live.fill : (live.fill === 1 ? live.at > 0.5 : live.fill > 1) ? 2 : 0;
    if (fill === masked) return;
    masked = fill;
    photos.forEach((photo, i) => {
      const f = clamp(fill - i),
        [a, b] = [f * (1 + soft[0]) - soft[0], f * (1 + soft[0])].map(v => `${(v * 100).toFixed(2)}%`),
        [left, right] = i ? ['#000', '#0000'] : ['#0000', '#000'],
        cut = f > 0 && f < 1 ? `linear-gradient(90deg, ${left} ${a}, ${right} ${b})` : '';
      photo.style.visibility = f === 1 - i ? 'hidden' : 'visible';
      photo.style.maskImage = photo.style.webkitMaskImage = cut;
    });
  };
  function render() {
    if (!fit()) return;
    const view = (live.view = seek(live.at));
    view.turn += live.hand[0];
    view.tilt = clamp(view.tilt + live.hand[1], -4, 89);
    for (const one of list) carry(one, live.at);
    const [az, el] = [view.turn * RAD, view.tilt * RAD],
      back = [Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)],
      from = view.to.map((v, i) => v + back[i] * view.far),
      right = unit(cross([0, 1, 0], back)),
      up = cross(back, right),
      close = Math.max(0.02, view.far * 0.04),
      range = [close, view.far * 12 + 60];
    const tall = Math.tan((view.lens * RAD) / 2),
      ty = tall * mix(1, Math.min(1, frame / shape), view.cover),
      tx = ty * shape,
      slide = (anchor - 0.5) * 2 * (tall / ty - 1);
    eye = times(
      [
        1 / tx,
        0,
        0,
        0,
        0,
        1 / ty,
        0,
        0,
        -view.shift[0] * 2,
        view.shift[1] * 2 - slide,
        -(range[1] + range[0]) / (range[1] - range[0]),
        -1,
        0,
        0,
        (-2 * range[1] * range[0]) / (range[1] - range[0]),
        0,
      ],
      [...[0, 1, 2].flatMap(i => [right[i], up[i], back[i], 0]), ...[right, up, back].map(v => -dot(v, from)), 1],
    );
    each(live);
    if (loose) open();
    mask();
    if (gl.isContextLost()) return;
    const now = [
      live.ink,
      live.fill,
      ...eye.map(v => v.toFixed(5)),
      ...list.flatMap(one =>
        [one.show, one.tint, one.ghost, one.glass ?? 0, one.ink ?? 1, ...one.at, ...one.turn].map(v => Math.round(v * 2000)),
      ),
    ].join();
    if (now === drawn && !fresh) return;
    drawn = now;
    fresh = Math.max(0, fresh - 1);
    const px = density(),
      shown = list.filter(one => one.show > 0).map(one => ({ one, own: sent(one.shape), m: placed(one.at, one.turn, one.scale) })),
      solids = shown.filter(({ one, own }) => own.count && !one.ghost);
    /** How far across the screen a part has turned to glass: from its own left edge to its right one. */
    const clear = (one, m) => {
      if (!one.glass) return -1;
      const [low, high] = bounds(one),
        across = Array.from(
          { length: 8 },
          (_, i) =>
            live.place(
              move(
                m,
                [0, 1, 2].map(k => ((i >> k) & 1 ? high[k] : low[k])),
              ),
            )[0],
        );
      return mix(Math.min(...across) - 3, Math.max(...across) + 3, one.glass) * px;
    };
    const faces = (what, dress = () => {}) => {
      for (const { one, own, m } of what) {
        gl.uniformMatrix4fv(face.place, false, m);
        gl.uniform1f(face.glass, clear(one, m));
        gl.uniform1f(face.there, clamp(one.show));
        dress(one);
        gl.bindVertexArray(own.faces);
        gl.drawArrays(gl.TRIANGLES, 0, own.count);
      }
    };
    gl.viewport(0, 0, W, H);
    gl.useProgram(face.made);
    gl.uniformMatrix4fv(face.eye, false, eye);
    gl.uniform3fv(face.sun, day);
    gl.uniform3fv(face.paper, colours.paper);
    gl.uniform3fv(face.tint, colours.tint);
    gl.uniform2f(face.screen, W, H);
    gl.uniform2fv(face.soft, soft);
    gl.uniform1f(face.fill, live.fill);
    gl.uniform1f(face.ground, -100);
    gl.uniform1f(face.shadow, 0);
    // First how far away everything is, so that the lines know what hides them; then shadows on the ground and faces; then the lines.
    gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.CULL_FACE);
    gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER, hidden);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    faces(solids);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (live.fill > 0 && live.fill < 2) {
      if (ground !== null) {
        gl.disable(gl.CULL_FACE);
        gl.depthMask(false);
        gl.uniform1f(face.ground, ground + 0.004);
        gl.uniform1f(face.shadow, 0.06);
        gl.uniform1f(face.much, 0);
        faces(
          solids.filter(({ one }) => one.shadow !== false),
          () => gl.uniform1f(face.glass, -1),
        );
        gl.enable(gl.CULL_FACE);
        gl.depthMask(true);
        gl.uniform1f(face.ground, -100);
        gl.uniform1f(face.shadow, 0);
      }
      faces(solids, one => gl.uniform1f(face.much, one.tint));
    }
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(edge.made);
    gl.bindTexture(gl.TEXTURE_2D, depth);
    gl.uniformMatrix4fv(edge.eye, false, eye);
    gl.uniform3fv(edge.from, from);
    gl.uniform2f(edge.screen, W, H);
    gl.uniform2fv(edge.range, range);
    gl.uniform2fv(edge.haze, haze);
    gl.uniform2fv(edge.soft, soft);
    gl.uniform1f(edge.fill, live.fill);
    gl.uniform3fv(edge.fresh, colours.over);
    gl.uniform1f(edge.pad, heavy * px * 0.5 + 1.5);
    for (const { one, own, m } of shown) {
      gl.uniformMatrix4fv(edge.place, false, m);
      gl.uniform1f(edge.ink, live.ink * (one.ink ?? 1));
      gl.uniform1f(edge.heavy, (one.ghost ? light : (one.heavy ?? heavy)) * px);
      gl.uniform1f(edge.light, (one.light ?? light) * px);
      gl.uniform1f(edge.dash, one.ghost ? 7 * px : 0);
      gl.uniform1f(edge.strength, one.ghost || clamp(one.show));
      gl.uniform1f(edge.glass, clear(one, m));
      gl.uniform3fv(
        edge.colour,
        colours.ink.map((v, i) => mix(v, onTint[i], clamp(one.tint))),
      );
      gl.bindVertexArray(own.edges);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, own.lines);
    }
    gl.bindVertexArray(null);
  }

  let held = null,
    was = at,
    seen = true;
  canvas.addEventListener('pointerdown', event => {
    if (!drag || event.button || held) return; // A second finger changes nothing.
    held = { id: event.pointerId, x: event.clientX, y: event.clientY, hand: live.hand };
    canvas.setPointerCapture(event.pointerId);
    canvas.style.cursor = 'grabbing';
  });
  canvas.addEventListener('pointermove', event => {
    if (held?.id === event.pointerId)
      live.hand = [
        clamp(held.hand[0] - (event.clientX - held.x) * 0.25, -drag, drag),
        clamp(held.hand[1] + (event.pointerType === 'touch' ? 0 : (event.clientY - held.y) * 0.15), -drag / 3, drag / 2),
      ];
  });
  for (const name of ['pointerup', 'pointercancel'])
    canvas.addEventListener(name, event => {
      if (held?.id !== event.pointerId) return;
      held = null;
      canvas.style.cursor = drag ? 'grab' : '';
    });
  // A browser may take the graphics memory away, and paints such a canvas white, with a sad face in its corner. Out of sight until it is given back.
  canvas.addEventListener('webglcontextlost', event => {
    if (!done) event.preventDefault();
    canvas.style.opacity = 0;
  });
  canvas.addEventListener('webglcontextrestored', () => {
    prepare();
    canvas.style.opacity = '';
  });
  const near = new IntersectionObserver(
    entries => {
      seen = entries.at(-1).isIntersecting;
    },
    { rootMargin: '20%' },
  );
  const loop = () => {
    if (done) return;
    requestAnimationFrame(loop);
    if (!seen) return;
    if (!held && live.at !== was) live.hand = live.hand.map(v => (Math.abs(v) < 0.02 ? 0 : v * 0.9));
    was = live.at;
    render();
  };
  canvas.className = 'drawing';
  Object.assign(canvas.style, {
    position: 'absolute',
    inset: 0,
    width: '100%',
    height: '100%',
    touchAction: drag ? 'pan-y pinch-zoom' : '',
    cursor: drag ? 'grab' : '',
  });
  if (says) {
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', says);
  } else canvas.setAttribute('aria-hidden', 'true');
  if (getComputedStyle(box).position === 'static') box.style.position = 'relative';
  box.append(canvas);
  prepare();
  near.observe(box);
  render();
  requestAnimationFrame(loop);
  return live;
}
