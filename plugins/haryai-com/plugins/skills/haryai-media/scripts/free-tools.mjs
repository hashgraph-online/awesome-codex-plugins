// Generated from haryai.com's source (haryai-geo/build/plugins.mts). Don't edit.

/** A picture's main colours: k-means in OKLab, where distance is close to
 *  what an eye sees. The same function made content/free-tools/palettes.json. */

const linear = (v        ) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const gamma = (v        ) => Math.round(255 * Math.min(1, Math.max(0, v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055)));

export function toLab(r        , g        , b        )      {
  const [R, G, B] = [linear(r), linear(g), linear(b)];
  const l = Math.cbrt(0.4122214708 * R + 0.5363325363 * G + 0.0514459929 * B);
  const m = Math.cbrt(0.2119034982 * R + 0.6806995451 * G + 0.1073969566 * B);
  const s = Math.cbrt(0.0883024619 * R + 0.2817188376 * G + 0.6299787005 * B);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}

function toHex([L, a, b]     ) {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return "#" + [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s]
    .map((v) => gamma(v).toString(16).padStart(2, "0")).join("");
}

// Colour counts for more than brightness: by plain distance the greys of a
// street swallow the one orange thing in it.
const CHROMA = 9;
const far = (p     , q     ) => (p[0] - q[0]) ** 2 + CHROMA * ((p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2);

/** `data` is RGBA. Dark to light. */
export function palette(data                   , n        )           {
  const px        = [];
  const step = Math.max(1, Math.floor(data.length / 4 / 12_000)) * 4;
  for (let i = 0; i < data.length; i += step) if (data[i + 3] > 127) px.push(toLab(data[i], data[i + 1], data[i + 2]));
  if (!px.length) return [];
  // Start from colours far apart, so a small accent gets its own swatch.
  const mean = px.reduce     ((s, p) => [s[0] + p[0] / px.length, s[1] + p[1] / px.length, s[2] + p[2] / px.length], [0, 0, 0]);
  const centers        = [px.reduce((a, p) => (far(p, mean) < far(a, mean) ? p : a))];
  while (centers.length < n) {
    const d = px.map((p) => Math.min(...centers.map((c) => far(p, c))));
    // The 99th percentile rather than the farthest: a stray pixel isn't a colour,
    // one patch in a hundred is.
    const at = [...d.keys()].sort((a, b) => d[a] - d[b])[Math.floor(px.length * 0.99)];
    if (d[at] < 1e-4) break;
    centers.push(px[at]);
  }
  let groups          = [];
  for (let round = 0; round < 14; round++) {
    groups = centers.map(() => []);
    for (const p of px) {
      let best = 0;
      for (let k = 1; k < centers.length; k++) if (far(p, centers[k]) < far(p, centers[best])) best = k;
      groups[best].push(p);
    }
    groups.forEach((g, k) => { if (g.length) centers[k] = [0, 1, 2].map((j) => g.reduce((s, p) => s + p[j], 0) / g.length)       ; });
  }
  return centers
    .map((c, k) => ({ L: c[0], hex: toHex(c), share: groups[k].length / px.length }))
    .filter((c) => c.share > 0)
    .sort((a, b) => a.L - b.L)
    .map(({ hex, share }) => ({ hex, share }));
}

export const HUES = ["black", "grey", "white", "red", "orange", "brown", "yellow", "green", "teal", "blue", "purple", "pink", "beige"]         ;

/** The everyday name of a colour, and whether it is a dark or a light one. */
export function nameOf(hex        )                                              {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const [L, a, bb] = toLab(r, g, b);
  const c = Math.hypot(a, bb);
  const h = ((Math.atan2(bb, a) * 180) / Math.PI + 360) % 360;
  if (L < 0.2) return { hue: "black", tone: null };
  if (L < 0.42 && c >= 0.014 && h >= 35 && h < 95) return { hue: "brown", tone: "dark" };
  if (c < 0.026) return L > 0.93 ? { hue: "white", tone: null } : { hue: "grey", tone: L < 0.42 ? "dark" : L > 0.78 ? "light" : null };
  const warm = h >= 35 && h < 95;
  if (h >= 35 && h < 115 && L > 0.66 && c < 0.075) return { hue: "beige", tone: null };
  if (warm && ((L < 0.62 && (c < 0.13 || L < 0.5)) || (L < 0.67 && c < 0.075))) return { hue: "brown", tone: L < 0.38 ? "dark" : null };
  const hue      = h < 12 || h >= 340 ? "pink" : h < 35 ? "red" : h < 72 ? "orange" : h < 112 ? "yellow" : h < 160 ? "green" : h < 215 ? "teal" : h < 280 ? "blue" : "purple";
  return { hue: hue === "pink" && L < 0.55 ? "red" : hue, tone: L < 0.42 ? "dark" : L > 0.8 ? "light" : null };
}

/** Where a picture made of panels is cut: `from`–`to` is the gap between two
 *  panels, thrown away; the same number twice is a plain cut. */

/** Even cuts along one side, each moved onto the plain strip nearest to it
 *  (the gutter a contact sheet or an AI grid has), when there is one.
 *  `lines` holds how uneven each pixel row (or column) is. */
export function cuts(lines              , n        )        {
  const size = lines.length;
  const cell = size / n;
  const plain = 6;
  return Array.from({ length: n - 1 }, (_, i) => {
    const even = Math.round(cell * (i + 1));
    const reach = Math.floor(cell * 0.42);
    for (let d = 0; d <= reach; d++) {
      for (const at of [even + d, even - d]) {
        if (at <= 0 || at >= size - 1 || lines[at] > plain) continue;
        let from = at;
        let to = at;
        while (from > 0 && lines[from - 1] <= plain) from--;
        while (to < size && lines[to] <= plain) to++;
        // A wide plain area is part of a picture (a sky, a wall), not a gutter.
        if (to - from <= cell * 0.12) return { from, to };
      }
    }
    return { from: even, to: even };
  });
}

/** How far each row and each column is from one flat colour (mean deviation, 0–255). */
export function evenness({ data, width, height }                                              )                                             {
  const measure = (count        , length        , at                                  ) =>
    Float32Array.from({ length: count }, (_, i) => {
      let worst = 0;
      for (let ch = 0; ch < 3; ch++) {
        let sum = 0;
        for (let j = 0; j < length; j++) sum += data[at(i, j) + ch];
        const mean = sum / length;
        let off = 0;
        for (let j = 0; j < length; j++) off += Math.abs(data[at(i, j) + ch] - mean);
        worst = Math.max(worst, off / length);
      }
      return worst;
    });
  return { rows: measure(height, width, (y, x) => (y * width + x) * 4), cols: measure(width, height, (x, y) => (y * width + x) * 4) };
}

/** Cuts to the panels' extents along one side. */
export const spans = (c       , size        )                     =>
  [...c, { from: size, to: size }].map((x, i) => [i ? c[i - 1].to : 0, x.from]);

/** Reading time of a script, line by line, and which lines fit one clip. */

const CJK = /[぀-ヿ㐀-䶿一-鿿豈-﫿가-힣]/g;

/** Languages counted by character, and a normal speaking pace for each:
 *  words a minute, or characters a minute for these. */
export const BY_CHARACTER = ["zh", "zh-hk", "ja", "ko"];
export const PACE                         = { en: 150, es: 150, "pt-br": 150, zh: 240, "zh-hk": 240, ja: 300, ko: 300 };

/** Characters where the language counts them (a Latin word or a number inside
 *  is two), words elsewhere. */
export function count(text        , byCharacter         )         {
  const rest = text.replace(CJK, " ").match(/[\p{L}\p{N}][\p{L}\p{N}'’.,-]*/gu)?.length ?? 0;
  const chars = text.match(CJK)?.length ?? 0;
  return byCharacter ? chars + rest * 2 : rest + chars / 2;
}

/** One sentence each; a line break also ends one. */
export function sentences(text        )           {
  return text.split(/\n+/).flatMap((p) => p.match(/[^.!?。！？…]+[.!?。！？…]*["'”’」』）)]*|[.!?。！？…]+/g) ?? []).map((s) => s.trim()).filter(Boolean);
}

/** Sentences packed in order into clips of at most `max` seconds. A sentence
 *  longer than that stands alone, over the limit. */
export function clips(text        , max        , seconds                       )         {
  const out         = [];
  for (const s of sentences(text)) {
    const t = seconds(s);
    const last = out.at(-1);
    if (last && last.seconds + t <= max) { last.lines.push(s); last.seconds += t; } else out.push({ lines: [s], seconds: t });
  }
  return out;
}

/** A storyboard carried in a link: an agent writes the shot list, the link
 *  opens /storyboard-template with it filled in. It sits after the #, which a
 *  browser never sends to a server. */

export const BOARD_RATIOS = ["16:9", "9:16", "1:1", "2.39:1"];
export const MAX_SHOTS = 60;

export function boardHash(b       )         {
  const bytes = new TextEncoder().encode(JSON.stringify(b));
  return "#board=" + btoa(Array.from(bytes, (x) => String.fromCharCode(x)).join("")).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

/** The board in a page's hash, or null: anything malformed is left out. */
export function readBoard(hash        )               {
  const code = hash.match(/^#board=([\w-]+)$/)?.[1];
  if (!code) return null;
  try {
    const raw = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(code.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0))));
    if (!Array.isArray(raw?.shots)) return null;
    const text = (v         ) => (typeof v === "string" ? v.slice(0, 600) : undefined);
    return {
      project: text(raw.project),
      ratio: BOARD_RATIOS.includes(raw.ratio) ? raw.ratio : undefined,
      shots: raw.shots.slice(0, MAX_SHOTS).map((s                                ) => ({
        framing: text(s?.framing),
        action: text(s?.action),
        seconds: Number(s?.seconds) > 0 ? Number(s .seconds) : undefined,
        // Only pictures made here: a link can't make the page load from elsewhere.
        picture: typeof s?.picture === "string" && s.picture.startsWith("https://media.haryai.com/") ? s.picture : undefined,
      })),
    };
  } catch {
    return null;
  }
}

/** Aspect ratios: sizes, names and how a picture goes into another shape. */

/** The shapes video models and social apps take, plus the cinema one. */
export const SHAPES                     = [[16, 9], [9, 16], [1, 1], [4, 3], [3, 4], [4, 5], [21, 9], [2.39, 1]];
export const shapeName = ([a, b]                  ) => `${a}:${b}`;

/** Video sizes are even numbers: most encoders refuse an odd one. */
export const even = (n        ) => Math.max(2, Math.round(n / 2) * 2);

/** The usual sizes of a shape, by its shorter side (1080 is what "1080p" means). */
export const sizes = (a        , b        ) => [2160, 1440, 1080, 720, 480].map((s) => (a >= b ? [even((s * a) / b), s] : [s, even((s * b) / a)])                    );

/** 1920 × 1080 → 16:9 */
export function reduce(w        , h        )                   {
  let [x, y] = [Math.round(w), Math.round(h)];
  while (y) [x, y] = [y, x % y];
  return [Math.round(w) / x, Math.round(h) / x];
}

/** The named shape closest to a size, and how far off it is (0.02 = 2%). */
export function nearest(w        , h        )                                           {
  const off = ([a, b]                  ) => Math.abs(Math.log(w / h / (a / b)));
  const shape = [...SHAPES].sort((p, q) => off(p) - off(q))[0];
  return { shape, off: Math.expm1(off(shape)) };
}

/** The largest part of a picture with the shape w:h. px and py (0 to 1) say which part. */
export function cropBox(sw        , sh        , w        , h        , px = 0.5, py = 0.5)      {
  const k = Math.min(sw / w, sh / h);
  const [cw, ch] = [Math.min(sw, Math.round(w * k)), Math.min(sh, Math.round(h * k))];
  return { x: Math.round((sw - cw) * px), y: Math.round((sh - ch) * py), w: cw, h: ch };
}
/** Where the whole picture goes in a frame of w × h, centred. */
export function insideBox(sw        , sh        , w        , h        )      {
  const k = Math.min(w / sw, h / sh);
  const [iw, ih] = [Math.min(w, Math.round(sw * k)), Math.min(h, Math.round(sh * k))];
  return { x: Math.round((w - iw) / 2), y: Math.round((h - ih) / 2), w: iw, h: ih };
}

/** Where apps cover a vertical video, in pixels of 1080 × 1920. All four are the
 *  platforms' own numbers for ads, the strictest case: an ordinary post has
 *  fewer buttons over it. Read 2026-12-26:
 *  - TikTok: the In-Feed template on ads.tiktok.com/help/article/tiktok-auction-in-feed-ads
 *    (720 × 1280 there: 160 top, 440 bottom, 80 sides; 200 on the right in the bottom 720).
 *  - Instagram and Facebook Reels: facebook.com/business/ads-guide/update/video/instagram-reels
 *    ("at least 14% of the top, 35% of the bottom, and 6% on each side").
 *  - YouTube Shorts: services.google.com/fh/files/misc/youtubesafezoneoverlay_vertical_final.png */

export const SAFE_W = 1080;
export const SAFE_H = 1920;
/** `corner`: below `from`, the right margin is wider (the column of buttons). */

const ONE                                        = {
  tiktok: { top: 240, bottom: 660, left: 120, right: 120, corner: { from: 840, right: 300 } },
  reels: { top: 269, bottom: 672, left: 65, right: 65 },
  shorts: { top: 288, bottom: 672, left: 48, right: 192 },
};
const each = Object.values(ONE);
const most = (k                                     ) => Math.max(...each.map((z) => z[k]));
export const ZONES                        = { ...ONE, all: { top: most("top"), bottom: most("bottom"), left: most("left"), right: most("right"), corner: ONE.tiktok.corner } };

/** The safe area as corners, clockwise from the top left. */
export function safeShape(z      )                     {
  const [l, t, r, b] = [z.left, z.top, SAFE_W - z.right, SAFE_H - z.bottom];
  if (!z.corner) return [[l, t], [r, t], [r, b], [l, b]];
  const c = SAFE_W - z.corner.right;
  return [[l, t], [r, t], [r, z.corner.from], [c, z.corner.from], [c, b], [l, b]];
}

/** What the app may cover, as boxes that don't overlap: x, y, width, height. */
export function covered(z      )                                     {
  const mid = SAFE_H - z.top - z.bottom;
  return [
    [0, 0, SAFE_W, z.top],
    [0, SAFE_H - z.bottom, SAFE_W, z.bottom],
    [0, z.top, z.left, mid],
    [SAFE_W - z.right, z.top, z.right, mid],
    ...(z.corner ? [[SAFE_W - z.corner.right, z.corner.from, z.corner.right - z.right, SAFE_H - z.bottom - z.corner.from]                                    ] : []),
  ];
}

/** A picture this small is compared, not looked at. */
export const LOOK                   = [32, 18];

/** Whether two pictures, both LOOK in size with the same channels, are the
 *  same one: a clip made from another's last frame starts on it again, a
 *  little changed by the model and the encoder. */
export function samePicture(p                   , q                   , channels        )          {
  let sum = 0;
  for (let i = 0; i < p.length; i++) if (i % channels < 3) sum += Math.abs(p[i] - q[i]);
  return sum / ((p.length / channels) * 3) < 6;
}

/** The moments at which a few frames stand for a whole video. No platform says
 *  which it uses; makers say: the first and last frame, and five early on. */

export const EARLY           = { count: 5, within: 3, every: 0 };

/** In seconds from the start, in order, none twice; the last is just before the end. */
export function moments(duration        , { count, within, every }          )           {
  const end = Math.max(0, duration - 0.05);
  const early = Math.min(within, end);
  const out = [0];
  for (let i = 1; i <= count; i++) out.push((early * i) / (count + 1));
  if (every > 0) for (let t = early; t < end; t += every) out.push(t);
  out.push(end);
  return out.sort((a, b) => a - b).filter((t, i, all) => !i || t - all[i - 1] > 0.04);
}

/** Whether a frame is a copy of one in another video, though it was cropped,
 *  bordered, mirrored, recoloured or drawn over. Two known videos are compared
 *  here, so no trained model is needed: the frame is laid over the other at
 *  many sizes and places, and how well the shapes agree is its score. */

/** Frames are compared as grey pictures this wide and high, whatever their own shape. */
export const SIDE = 48;
/** At this score or more a frame counts as a copy. Our nine clips against each other
 *  reach 0.47 at most; cropped, bordered, mirrored or recoloured copies start at
 *  0.65, and one with all of it and a bar over the picture at about 0.5. */
export const COPY = 0.5;
/** Too flat to say anything about: black, white or one colour. */
const FLAT = 5;

/** A picture of SIDE × SIDE pixels (RGBA) without its large areas of light and
 *  shade, which unrelated pictures share. */
export function look(rgba                   )       {
  const n = SIDE * SIDE;
  const grey = new Float32Array(n);
  let mean = 0;
  for (let i = 0; i < n; i++) mean += grey[i] = 0.299 * rgba[i * 4] + 0.587 * rgba[i * 4 + 1] + 0.114 * rgba[i * 4 + 2];
  mean /= n;
  let spread = 0;
  for (const g of grey) spread += (g - mean) ** 2;
  const R = 6;
  const sum = new Float64Array((SIDE + 1) ** 2);
  for (let y = 0; y < SIDE; y++) for (let x = 0; x < SIDE; x++) sum[(y + 1) * (SIDE + 1) + x + 1] = grey[y * SIDE + x] + sum[y * (SIDE + 1) + x + 1] + sum[(y + 1) * (SIDE + 1) + x] - sum[y * (SIDE + 1) + x];
  const v = new Float32Array(n);
  for (let y = 0; y < SIDE; y++) for (let x = 0; x < SIDE; x++) {
    const [l, t, r, b] = [Math.max(0, x - R), Math.max(0, y - R), Math.min(SIDE, x + R + 1), Math.min(SIDE, y + R + 1)];
    const s = sum[b * (SIDE + 1) + r] - sum[t * (SIDE + 1) + r] - sum[b * (SIDE + 1) + l] + sum[t * (SIDE + 1) + l];
    // A hard edge (a border, a subtitle) shouldn't outweigh the picture.
    v[y * SIDE + x] = Math.max(-40, Math.min(40, grey[y * SIDE + x] - s / ((r - l) * (b - t))));
  }
  return { v, flat: Math.sqrt(spread / n) < FLAT };
}

/** How well `whole` agrees with the part of `part` that starts at (ox, oy) and is `s` of its size. */
function agree(whole              , part              , s        , ox        , oy        , mirror         , step        )         {
  let n = 0, a = 0, b = 0, aa = 0, bb = 0, ab = 0;
  for (let y = step >> 1; y < SIDE; y += step) {
    const row = Math.min(SIDE - 1, Math.round(oy + s * y)) * SIDE;
    for (let x = step >> 1; x < SIDE; x += step) {
      const p = whole[y * SIDE + (mirror ? SIDE - 1 - x : x)];
      const q = part[row + Math.min(SIDE - 1, Math.round(ox + s * x))];
      n++; a += p; b += q; aa += p * p; bb += q * q; ab += p * q;
    }
  }
  const [va, vb] = [aa - (a * a) / n, bb - (b * b) / n];
  return va < 1 || vb < 1 ? 0 : (ab - (a * b) / n) / Math.sqrt(va * vb);
}

const SIZES = [1, 0.94, 0.88, 0.8, 0.72, 0.64, 0.56];

/** 0 to 1: the best agreement of two frames, either one lying whole inside the other, mirrored or not. */
export function frameScore(p      , q      )         {
  if (p.flat || q.flat) return 0;

  let tries        = [];
  for (const swap of [false, true]) for (const mirror of [false, true]) for (const s of SIZES) {
    if (swap && s === 1) continue;
    const room = SIDE * (1 - s);
    const steps = Math.ceil(room / 2.5);
    for (let i = 0; i <= steps; i++) for (let j = 0; j <= steps; j++) {
      const [x, y] = steps ? [(room * i) / steps, (room * j) / steps] : [0, 0];
      const score = swap ? agree(p.v, q.v, s, x, y, mirror, 4) : agree(q.v, p.v, s, x, y, mirror, 4);
      if (tries.length < 8 || score > tries[7].score) { tries.push({ s, x, y, mirror, swap, score }); tries.sort((a, b) => b.score - a.score); tries.length = Math.min(8, tries.length); }
    }
  }
  let best = 0;
  tries = tries.slice(0, 5);
  for (const t of tries) for (const ds of [-0.03, 0, 0.03]) for (const dx of [-1, 0, 1]) for (const dy of [-1, 0, 1]) {
    const s = Math.min(1, t.s + ds);
    const room = SIDE * (1 - s);
    const [x, y] = [Math.max(0, Math.min(room, t.x + dx)), Math.max(0, Math.min(room, t.y + dy))];
    best = Math.max(best, t.swap ? agree(p.v, q.v, s, x, y, t.mirror, 1) : agree(q.v, p.v, s, x, y, t.mirror, 1));
  }
  return best;
}

/** Each frame's best score against the other video's frames, and which one it was. */
export function bestMatch(frame      , others        )                                {
  let [score, at] = [0, -1];
  others.forEach((o, i) => { const s = frameScore(frame, o); if (s > score) [score, at] = [s, i]; });
  return { score, at };
}

/** What a picture or video file says about itself besides the picture, and the
 *  same file without it. The picture and sound aren't touched or encoded again.
 *
 *  Marks that say a file was made with AI stay: Content Credentials (C2PA),
 *  IPTC's digital source type and the AIGC label of China's GB 45438-2025.
 *  China's labelling rules (in force since 2025-09-01, article 10) forbid
 *  removing them and offering a tool that does. */

const latin = (b       ) => { let s = ""; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return s; };
const utf8 = (b       ) => new TextDecoder().decode(b).replace(/\0+$/, "");
const encode = (s        ) => new TextEncoder().encode(s);
const view = (b       ) => new DataView(b.buffer, b.byteOffset, b.byteLength);
const starts = (b       , s        , at = 0) => { for (let i = 0; i < s.length; i++) if (b[at + i] !== s.charCodeAt(i)) return false; return true; };
function concat(parts         )                          {
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) { out.set(p, at); at += p.length; }
  return out;
}
const AIGC = /AIGC["']?\s*[:=>]/;
const isAigc = (s        ) => AIGC.test(s) || /"Label"\s*:\s*"?[123]"?[\s\S]*"(ContentProducer|ProduceID)"/.test(s);

/** Names image tools write: which of ours they are. */
function keyOf(name        , value = "")          {
  const n = name.toLowerCase();
  if (/workflow/.test(n) || /"last_node_id"|"nodes"\s*:/.test(value)) return "workflow";
  if (/prompt|parameters|dream|sd-metadata|invokeai/.test(n) || /Steps: \d+|"class_type"|Negative prompt:/.test(value)) return "prompt";
  if (/gps|location|xyz|loci|©xyz/.test(n)) return "place";
  if (/serial/.test(n)) return "serial";
  if (/lens/.test(n)) return "lens";
  if (/make|model|device/.test(n)) return "device";
  if (/date|time|day|year|creat(e|ion)/.test(n)) return "time";
  if (/author|artist|creator|copyright|owner|by-?line|perf|©art/.test(n)) return "author";
  if (/software|encoder|tool|©too|©swr|source$/.test(n)) return "software";
  if (/descr|comment|title|caption|©cmt|©nam|subject|keyword/.test(n)) return "description";
  return "other";
}

/* EXIF: a small TIFF file, in JPEG, PNG and WebP alike. */

const TAGS                                    = {
  0x010e: ["description", "ImageDescription"], 0x010f: ["device", "Make"], 0x0110: ["device", "Model"], 0x0131: ["software", "Software"], 0x0132: ["time", "DateTime"],
  0x013b: ["author", "Artist"], 0x8298: ["author", "Copyright"], 0x9003: ["time", "DateTimeOriginal"], 0x9286: ["description", "UserComment"],
  0xa430: ["author", "CameraOwnerName"], 0xa431: ["serial", "BodySerialNumber"], 0xa433: ["lens", "LensMake"], 0xa434: ["lens", "LensModel"], 0xa435: ["serial", "LensSerialNumber"],
  0x9c9b: ["description", "XPTitle"], 0x9c9c: ["description", "XPComment"], 0x9c9d: ["author", "XPAuthor"],
};

function readExif(b       )       {
  const out       = { items: [], orientation: 1, aigc: null };
  const le = starts(b, "II");
  if (!le && !starts(b, "MM")) return out;
  const v = view(b);
  const size = [0, 1, 1, 2, 4, 8, 1, 1, 2, 4, 8, 4, 8];
  const gps                                    = {};
  const walk = (at        , isGps         , depth        ) => {
    if (!at || at + 2 > b.length || depth > 3) return;
    const n = v.getUint16(at, le);
    for (let i = 0; i < n; i++) {
      const e = at + 2 + i * 12;
      if (e + 12 > b.length) return;
      const [tag, type, count] = [v.getUint16(e, le), v.getUint16(e + 2, le), v.getUint32(e + 4, le)];
      const length = (size[type] ?? 1) * count;
      const from = length <= 4 ? e + 8 : v.getUint32(e + 8, le);
      if (from + length > b.length) continue;
      const raw = b.subarray(from, from + length);
      if (tag === 0x8769 || tag === 0xa005) { walk(v.getUint32(e + 8, le), false, depth + 1); continue; }
      if (tag === 0x8825) { walk(v.getUint32(e + 8, le), true, depth + 1); continue; }
      if (isGps) {
        if (type === 2) gps[tag] = latin(raw).replace(/\0+$/, "");
        else if (type === 5) gps[tag] = Array.from({ length: count }, (_, k) => v.getUint32(from + k * 8, le) / (v.getUint32(from + k * 8 + 4, le) || 1));
        continue;
      }
      if (tag === 0x0112) { out.orientation = v.getUint16(from, le); continue; }
      const known = TAGS[tag];
      if (!known) continue;
      let value = "";
      if (tag >= 0x9c9b && tag <= 0x9c9d) value = new TextDecoder("utf-16le").decode(raw);
      else if (tag === 0x9286) value = starts(raw, "UNICODE") ? new TextDecoder(le ? "utf-16le" : "utf-16be").decode(raw.subarray(8)) : utf8(raw.subarray(8));
      else value = utf8(raw);
      value = value.replace(/\0/g, "").trim();
      if (!value) continue;
      if (isAigc(value)) out.aigc = value;
      else out.items.push({ key: known[0] === "description" ? keyOf(known[1], value) : known[0], name: known[1], value });
    }
  };
  walk(v.getUint32(4, le), false, 0);
  const degrees = (d         , ref         ) => (Array.isArray(d) && d.length > 2 ? (d[0] + d[1] / 60 + d[2] / 3600) * (/[SW]/.test(String(ref)) ? -1 : 1) : NaN);
  const [lat, lon] = [degrees(gps[2], gps[1]), degrees(gps[4], gps[3])];
  if (Number.isFinite(lat) && Number.isFinite(lon)) out.items.unshift({ key: "place", name: "GPS", value: `${lat.toFixed(5)}, ${lon.toFixed(5)}` });
  return out;
}

/** An EXIF block with what must stay: which way up the picture is, and an AIGC label. */
function smallExif(orientation        , aigc               )               {
  if (orientation === 1 && !aigc) return null;
  const text = aigc ? concat([encode("ASCII\0\0\0"), encode(aigc)]) : new Uint8Array();
  const b = new Uint8Array(aigc ? 56 + text.length : 26);
  const v = view(b);
  b.set([0x49, 0x49, 42, 0, 8, 0, 0, 0]);
  const entry = (at        , tag        , type        , count        , value        ) => { v.setUint16(at, tag, true); v.setUint16(at + 2, type, true); v.setUint32(at + 4, count, true); v.setUint32(at + 8, value, true); };
  v.setUint16(8, aigc ? 2 : 1, true);
  entry(10, 0x0112, 3, 1, orientation);
  if (aigc) {
    entry(22, 0x8769, 4, 1, 38);
    v.setUint16(38, 1, true);
    entry(40, 0x9286, 7, text.length, 56);
    b.set(text, 56);
  }
  return b;
}

/* XMP: XML, wherever it sits. */

const SOURCE = /digitalsourcetype\/((?:trained|composite|algorithmic)\w*)/i;
function readXmp(xml        )                                                                  {
  const items             = [];
  const seen = new Set        ();
  const add = (name        , value        ) => {
    const text = value.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
    if (!text || seen.has(name) || /^(rdf|xml|x|stRef|stEvt|xmlns)(:|$)/.test(name) || /DigitalSourceType|AIGC/.test(name)) return;
    if (!/prompt|creator|author|rights|description|title|tool|date|make|model|lens|serial|gps|city|country|location|comment|parameters|workflow/i.test(name)) return;
    seen.add(name);
    items.push({ key: keyOf(name.split(":").pop() , text), name, value: text });
  };
  for (const m of xml.matchAll(/\b([A-Za-z]\w*:\w+)="([^"]*)"/g)) add(m[1], m[2]);
  for (const m of xml.matchAll(/<([A-Za-z]\w*:\w+)(?:\s[^>]*)?>([\s\S]*?)<\/\1>/g)) add(m[1], m[2]);
  const source = xml.match(SOURCE)?.[1] ?? null;
  const label = xml.match(/\b\w+:AIGC="([^"]*)"/)?.[1] ?? xml.match(/<\w+:AIGC[^>]*>([\s\S]*?)<\/\w+:AIGC>/)?.[1] ?? null;
  if (!source && !label) return { items, keep: null, mark: null };
  const keep = `<?xpacket begin="\uFEFF" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about=""${source ? ` xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" Iptc4xmpExt:DigitalSourceType="http://cv.iptc.org/newscodes/digitalsourcetype/${source}"` : ""}${label ? ` xmlns:TC260="http://www.tc260.org.cn/ns/AIGC/1.0/" TC260:AIGC="${label.replace(/"/g, "&quot;")}"` : ""}/></rdf:RDF></x:xmpmeta><?xpacket end="w"?>`;
  return { items, keep, mark: source ? `IPTC ${source}` : "AIGC" };
}

const mark = (f       , m        ) => { if (!f.marks.includes(m)) f.marks.push(m); };

function jpeg(b       , f       )                          {
  const v = view(b);
  const out          = [b.subarray(0, 2)];
  const XMP = "http://ns.adobe.com/xap/1.0/\0";
  const segment = (body       ) => { const h = new Uint8Array([0xff, 0xe1, 0, 0]); view(h).setUint16(2, body.length + 2); out.push(h, body); };
  let at = 2;
  while (at + 2 <= b.length) {
    if (b[at] !== 0xff) break;
    const type = b[at + 1];
    if (type === 0xff) { at++; continue; }
    if (type === 0xd9) { out.push(b.subarray(at, at + 2)); return concat(out); } // what follows the picture (a phone's extra pictures) goes too
    const end = at + 2 + v.getUint16(at + 2);
    const body = b.subarray(at + 4, end);
    let keep = true;
    if (type === 0xe1) {
      keep = false;
      if (starts(body, "Exif\0\0")) {
        const e = readExif(body.subarray(6));
        f.items.push(...e.items);
        if (e.aigc) mark(f, "AIGC");
        const small = smallExif(e.orientation, e.aigc);
        if (small) segment(concat([encode("Exif\0\0"), small]));
      } else if (starts(body, XMP)) {
        const x = readXmp(utf8(body.subarray(XMP.length)));
        f.items.push(...x.items);
        if (x.keep) { mark(f, x.mark ); segment(concat([encode(XMP), encode(x.keep)])); }
      }
    } else if (type === 0xeb) mark(f, "C2PA");
    else if (type === 0xe2) keep = starts(body, "ICC_PROFILE");
    else if (type === 0xed) { keep = false; f.items.push({ key: "other", name: "IPTC / Photoshop", value: `${body.length} bytes` }); }
    else if (type === 0xfe) {
      const text = utf8(body).trim();
      keep = isAigc(text);
      if (keep) mark(f, "AIGC"); else if (text) f.items.push({ key: keyOf("comment", text), name: "Comment", value: text });
    } else if (type > 0xe2 && type < 0xf0 && type !== 0xee) keep = false;
    if (keep) out.push(b.subarray(at, end));
    at = end;
    if (type === 0xda) {
      // The picture's own bytes, up to the next marker that isn't part of them.
      const from = at;
      while (at + 1 < b.length && !(b[at] === 0xff && b[at + 1] !== 0 && !(b[at + 1] >= 0xd0 && b[at + 1] <= 0xd7) && b[at + 1] !== 0xff)) at++;
      if (at + 1 >= b.length) at = b.length;
      out.push(b.subarray(from, at));
    }
  }
  return concat(out);
}

let table                         ;
function crc(parts         )         {
  table ??= Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
  let c = ~0;
  for (const p of parts) for (const x of p) c = table[(c ^ x) & 255] ^ (c >>> 8);
  return ~c >>> 0;
}
const inflate = async (b       ) => new Uint8Array(await new Response(new Blob([b                           ]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());

async function png(b       , f       )                                   {
  const v = view(b);
  const out          = [b.subarray(0, 8)];
  const chunk = (type        , body       ) => {
    const name = encode(type);
    const [size, sum] = [new Uint8Array(4), new Uint8Array(4)];
    view(size).setUint32(0, body.length);
    view(sum).setUint32(0, crc([name, body]));
    out.push(size, name, body, sum);
  };
  for (let at = 8; at + 12 <= b.length;) {
    const end = at + 12 + v.getUint32(at);
    const type = latin(b.subarray(at + 4, at + 8));
    const body = b.subarray(at + 8, end - 4);
    let keep = true;
    if (type === "tEXt" || type === "zTXt" || type === "iTXt") {
      const nul = body.indexOf(0);
      const name = latin(body.subarray(0, nul));
      let text = "";
      try {
        if (type === "tEXt") text = utf8(body.subarray(nul + 1));
        else if (type === "zTXt") text = utf8(await inflate(body.subarray(nul + 2)));
        else {
          const lang = body.indexOf(0, nul + 3);
          const rest = body.subarray(body.indexOf(0, lang + 1) + 1);
          text = utf8(body[nul + 1] ? await inflate(rest) : rest);
        }
      } catch { /* damaged text: it goes, unread */ }
      if (name === "XML:com.adobe.xmp") {
        keep = false;
        const x = readXmp(text);
        f.items.push(...x.items);
        if (x.keep) { mark(f, x.mark ); chunk("iTXt", concat([encode(`${name}\0\0\0\0\0`), encode(x.keep)])); }
      } else {
        keep = name === "AIGC" || isAigc(text);
        if (keep) mark(f, "AIGC"); else f.items.push({ key: keyOf(name, text), name, value: text });
      }
    } else if (type === "eXIf") {
      keep = false;
      const e = readExif(body);
      f.items.push(...e.items);
      if (e.aigc) mark(f, "AIGC");
      const small = smallExif(e.orientation, e.aigc);
      if (small) chunk("eXIf", small);
    } else if (type === "tIME") { keep = false; f.items.push({ key: "time", name: "tIME", value: `${v.getUint16(at + 8)}-${[...body.subarray(2, 4)].map((n) => String(n).padStart(2, "0")).join("-")}` }); }
    else if (type === "caBX") mark(f, "C2PA");
    if (keep) out.push(b.subarray(at, end));
    at = end;
    if (type === "IEND") break;
  }
  return concat(out);
}

function webp(b       , f       )                          {
  const v = view(b);
  const out          = [b.slice(0, 12)];
  const chunk = (type        , body       ) => { const h = new Uint8Array(8); h.set(encode(type)); view(h).setUint32(4, body.length, true); out.push(h, body, new Uint8Array(body.length & 1)); };
  let flags               = null;
  let [exif, xmp] = [false, false];
  for (let at = 12; at + 8 <= b.length;) {
    const type = latin(b.subarray(at, at + 4));
    const size = v.getUint32(at + 4, true);
    const body = b.subarray(at + 8, at + 8 + size);
    const end = at + 8 + size + (size & 1);
    if (type === "EXIF") {
      const e = readExif(starts(body, "Exif\0\0") ? body.subarray(6) : body);
      f.items.push(...e.items);
      if (e.aigc) mark(f, "AIGC");
      const small = smallExif(e.orientation, e.aigc);
      if (small) { chunk("EXIF", small); exif = true; }
    } else if (type === "XMP ") {
      const x = readXmp(utf8(body));
      f.items.push(...x.items);
      if (x.keep) { mark(f, x.mark ); chunk("XMP ", encode(x.keep)); xmp = true; }
    } else {
      if (type === "C2PA") mark(f, "C2PA");
      const part = b.slice(at, end);
      if (type === "VP8X") flags = part;
      out.push(part);
    }
    at = end;
  }
  if (flags) flags[8] = (flags[8] & ~0b1100) | (exif ? 8 : 0) | (xmp ? 4 : 0);
  const all = concat(out);
  view(all).setUint32(4, all.length - 8, true);
  return all;
}

/** Boxes inside boxes. Nothing moves: what goes is overwritten where it is, so the pictures and sound stay where the index says. */
function mp4(b       , f       )                          {
  const out = new Uint8Array(b);
  const v = view(out);

  const boxes = (from        , to        )        => {
    const list        = [];
    for (let at = from; at + 8 <= to;) {
      let size = v.getUint32(at);
      let head = 8;
      if (size === 1) { size = Number(v.getBigUint64(at + 8)); head = 16; } else if (size === 0) size = to - at;
      if (size < head || at + size > to) break;
      list.push({ type: latin(out.subarray(at + 4, at + 8)), at, from: at + head, to: at + size });
      at += size;
    }
    return list;
  };
  const wipe = (x     ) => { out.set(encode("free"), x.at + 4); out.fill(0, x.from, x.to); };
  const time = (x     , name        ) => {
    const long = out[x.from] === 1;
    const seconds = long ? Number(v.getBigUint64(x.from + 4)) : v.getUint32(x.from + 4);
    if (seconds > 2_082_844_800 && x.type === "mvhd") f.items.push({ key: "time", name, value: new Date((seconds - 2_082_844_800) * 1000).toISOString().slice(0, 19).replace("T", " ") });
    out.fill(0, x.from + 4, x.from + (long ? 20 : 12));
  };
  const text = (x     )         => {
    if (x.type === "loci") { // 3GPP: version, language, a name, a role, then longitude and latitude in 65536ths
      const at = out.indexOf(0, x.from + 6) + 2;
      return at + 8 <= x.to ? `${(v.getInt32(at + 4) / 65536).toFixed(5)}, ${(v.getInt32(at) / 65536).toFixed(5)}` : "";
    }
    const data = boxes(x.from, x.to).find((y) => y.type === "data");
    if (data) return utf8(out.subarray(data.from + 8, data.to));
    const size = v.getUint16(x.from); // QuickTime's own: length, language, text
    return size && x.from + 4 + size <= x.to ? utf8(out.subarray(x.from + 4, x.from + 4 + size)) : "";
  };
  const tags = (x     ) => {
    // `meta` starts with four bytes of version in MP4, not in QuickTime.
    const inside = (m     ) => { const plain = boxes(m.from, m.to); return plain.some((y) => y.type === "hdlr") ? plain : boxes(m.from + 4, m.to); };
    const read = (m     ) => {
      const parts = inside(m);
      const names = parts.filter((y) => y.type === "keys").flatMap((k) => boxes(k.from + 8, k.to).map((y) => utf8(out.subarray(y.from, y.to))));
      for (const list of parts.filter((y) => y.type === "ilst")) for (const item of boxes(list.from, list.to)) {
        const name = names[v.getUint32(item.at + 4) - 1] ?? item.type;
        const value = text(item);
        if (/AIGC/.test(name) || isAigc(value)) { mark(f, "AIGC"); continue; }
        if (value && !/^(major_brand|minor_version|compatible_brands)$/.test(name) && !f.items.some((i) => i.value === value)) f.items.push({ key: keyOf(name, value), name, value });
        out.set(encode("free"), item.at + 4);
        out.fill(0, item.from, item.to);
      }
    };
    if (x.type === "meta") return read(x);
    for (const y of boxes(x.from, x.to)) {
      if (y.type === "meta") { read(y); continue; }
      const value = text(y);
      if (isAigc(value)) { mark(f, "AIGC"); continue; }
      if (value && !/^(name|hnti|hinf)$/.test(y.type)) f.items.push({ key: keyOf(y.type, value), name: y.type, value });
      wipe(y);
    }
  };
  const uuid = (x     ) => {
    const id = [...out.subarray(x.from, x.from + 16)].map((n) => n.toString(16).padStart(2, "0")).join("");
    if (id === "d8fec3d61b0e483c92975828877ec481") return mark(f, "C2PA");
    if (id !== "be7acfcb97a942e89c71999491e3afac") return;
    const r = readXmp(utf8(out.subarray(x.from + 16, x.to)));
    f.items.push(...r.items);
    const keep = r.keep ? encode(r.keep) : null;
    if (!keep || keep.length > x.to - x.from - 16) { if (keep) mark(f, r.mark ); else wipe(x); return; }
    mark(f, r.mark );
    out.fill(32, x.from + 16, x.to);
    out.set(keep, x.from + 16);
  };
  for (const x of boxes(0, out.length)) {
    if (x.type === "uuid") uuid(x);
    if (x.type === "meta" || x.type === "udta") tags(x);
    if (x.type !== "moov") continue;
    for (const y of boxes(x.from, x.to)) {
      if (y.type === "mvhd") time(y, "Created");
      if (y.type === "udta" || y.type === "meta") tags(y);
      if (y.type === "uuid") uuid(y);
      if (y.type !== "trak") continue;
      for (const z of boxes(y.from, y.to)) {
        if (z.type === "tkhd") time(z, "");
        if (z.type === "udta" || z.type === "meta") tags(z);
        if (z.type === "mdia") for (const w of boxes(z.from, z.to)) if (w.type === "mdhd") time(w, "");
      }
    }
  }
  return out;
}

/** Null for a file that isn't a JPEG, PNG, WebP, MP4 or MOV. */
export async function readMeta(b       )                       {
  const f        = { items: [], marks: [] };
  const done = (kind          , clean                         )       => ({ kind, ...f, clean });
  if (b[0] === 0xff && b[1] === 0xd8) return done("jpeg", jpeg(b, f));
  if (starts(b, "\x89PNG\r\n")) return done("png", await png(b, f));
  if (starts(b, "RIFF") && starts(b, "WEBP", 8)) return done("webp", webp(b, f));
  if (starts(b, "ftyp", 4) || starts(b, "moov", 4) || starts(b, "wide", 4) || starts(b, "mdat", 4)) return done("mp4", mp4(b, f));
  return null;
}

export const PALETTE_LINE = "Color palette: {colors}. Keep to these colors throughout.";
