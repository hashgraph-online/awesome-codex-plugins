"use strict";

// What a colour of the page is on the screen. Chrome tells a computed colour the
// way it was written: rgb() for hex and the older ways, and oklch(), oklab(),
// lch(), lab() and color() as they stand, in which whole sites are written now.

const clamp = (v) => Math.min(1, Math.max(0, v));
const times = (rows, v) => rows.map((row) => row.reduce((sum, k, i) => sum + k * v[i], 0));
// The screen's own light levels from linear ones, and back.
const encode = (v) => (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055);
const decode = (v) => Math.sign(v) * (Math.abs(v) <= 0.04045 ? Math.abs(v) / 12.92 : ((Math.abs(v) + 0.055) / 1.055) ** 2.4);
const turned = ([l, c, h]) => [l, c * Math.cos((h * Math.PI) / 180), c * Math.sin((h * Math.PI) / 180)];

const WHITE_D50 = [0.3457 / 0.3585, 1, (1 - 0.3457 - 0.3585) / 0.3585];
const FROM_D50 = [[3.1341359569958707, -1.6173863321612538, -0.4906619460083532], [-0.978795502912089, 1.916254567259524, 0.03344273116131949], [0.07195537988411677, -0.2289768264158322, 1.405386058324125]];
const FROM_P3 = [[1.2249401762805598, -0.2249401762805598, 0], [-0.0420569547096882, 1.0420569547096882, 0], [-0.0196375545903344, -0.0786360455506319, 1.0982736001409663]];
const FROM_CONES = [[4.0767416621, -3.3077115913, 0.2309699292], [-1.2684380046, 2.6097574011, -0.3413193965], [-0.0041960863, -0.7034186147, 1.707614701]];
const TO_CONES = [[1, 0.3963377774, 0.2158037573], [1, -0.1055613458, -0.0638541728], [1, -0.0894841775, -1.291485548]];

// Each way of writing a colour, as linear red, green and blue.
const LINEAR = {
  srgb: (v) => v.map(decode),
  "srgb-linear": (v) => v,
  "display-p3": (v) => times(FROM_P3, v.map(decode)),
  oklab: (v) => times(FROM_CONES, times(TO_CONES, v).map((cone) => cone ** 3)),
  lab([l, a, b]) {
    const y = (l + 16) / 116;
    const back = (f) => (f ** 3 > 216 / 24389 ? f ** 3 : (116 * f - 16) / (24389 / 27));
    return times(FROM_D50, [a / 500 + y, y, y - b / 200].map((f, i) => back(f) * WHITE_D50[i]));
  },
};
LINEAR.oklch = (v) => LINEAR.oklab(turned(v));
LINEAR.lch = (v) => LINEAR.lab(turned(v));

// Red, green and blue from 0 to 255 and how solid the colour is, from 0 to 1, or
// null for what is no colour or one in a space no site is written in.
function rgbaOf(css) {
  const [, name, inner] = /^\s*(rgba?|color|oklch|oklab|lch|lab)\(([^()]{1,200})\)\s*$/.exec(String(css || "")) || [];
  if (!name) return null;
  const parts = inner.trim().split(/[\s,/]+/);
  const space = name === "color" ? parts.shift() : name;
  // "none" is a part left out, and counts as 0.
  const numbers = parts.map((part) => (part === "none" ? 0 : parseFloat(part) / (/%$/.test(part) ? 100 : 1)));
  if (numbers.length < 3 || numbers.length > 4 || !numbers.every(Number.isFinite)) return null;
  const alpha = numbers.length === 4 ? clamp(numbers[3]) : 1;
  const three = numbers.slice(0, 3);
  if (/^rgba?$/.test(space)) return [...three.map((v) => Math.round(Math.min(255, Math.max(0, v)))), alpha];
  if (!Object.hasOwn(LINEAR, space)) return null;
  return [...LINEAR[space](three).map((v) => Math.round(255 * clamp(encode(v)))), alpha];
}

// The same as "#rrggbb", or "" where it is less solid than `least`, or not there at all.
function hexOf(css, least = 0) {
  const rgba = rgbaOf(css);
  if (!rgba || rgba[3] < least || rgba[3] === 0) return "";
  return `#${rgba.slice(0, 3).map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

module.exports = { rgbaOf, hexOf };
