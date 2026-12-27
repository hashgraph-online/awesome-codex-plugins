#!/usr/bin/env node
/**
 * compute-brand.mjs, derive and validate every chart color from the agency's brand.
 *
 *   node compute-brand.mjs "#1F3A5F" ["#2E7D6F"]
 *
 * Do NOT compute OKLCH steps or WCAG ratios by hand, an eyeballed ramp fails the checks and
 * an eyeballed contrast decision ships unreadable text onto a client deliverable.
 *
 * Prints: the ordinal ramp (light→dark, brand hue held), the --on-primary decision, and every
 * contrast check. Exits non-zero if any required check fails.
 */
const s2l = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4),
  l2s = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
const hex2rgb = (h) => {
  h = h.replace("#", "");
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
};
const rgb2hex = ([r, g, b]) =>
  "#" +
  [r, g, b]
    .map((v) =>
      Math.round(Math.min(1, Math.max(0, v)) * 255)
        .toString(16)
        .padStart(2, "0"),
    )
    .join("");
const relLum = (h) => {
  const [r, g, b] = hex2rgb(h).map(s2l);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a, b) => {
  const [hi, lo] = [relLum(a), relLum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
function rgb2oklab([r, g, b]) {
  const R = s2l(r),
    G = s2l(g),
    B = s2l(b);
  const l = Math.cbrt(0.4122214708 * R + 0.5363325363 * G + 0.0514459929 * B),
    m = Math.cbrt(0.2119034982 * R + 0.6806995451 * G + 0.1073969566 * B),
    q = Math.cbrt(0.0883024619 * R + 0.2817188376 * G + 0.6299787005 * B);
  return [
    0.2104542553 * l + 0.793617785 * m - 0.0040720468 * q,
    1.9779984951 * l - 2.428592205 * m + 0.4505937099 * q,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * q,
  ];
}
function oklab2rgb([L, a, bb]) {
  const l = (L + 0.3963377774 * a + 0.2158037573 * bb) ** 3,
    m = (L - 0.1055613458 * a - 0.0638541728 * bb) ** 3,
    q = (L - 0.0894841775 * a - 1.291485548 * bb) ** 3;
  return [
    l2s(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * q),
    l2s(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * q),
    l2s(-0.0041960863 * l - 0.7034186147 * m + 1.707614701 * q),
  ];
}
const oklch = (h) => {
  const [L, a, b] = rgb2oklab(hex2rgb(h));
  return { L, C: Math.hypot(a, b), h: Math.atan2(b, a) };
};
const fromLCH = (L, C, h) =>
  rgb2hex(oklab2rgb([L, C * Math.cos(h), C * Math.sin(h)]));

const norm = (v) => {
  v = (v || "").trim();
  if (!v) return null;
  if (!v.startsWith("#")) v = "#" + v;
  return /^#[0-9a-fA-F]{6}$/.test(v) ? v.toLowerCase() : null;
};
const PRIMARY = norm(process.argv[2]),
  ACCENT = norm(process.argv[3]) || "#2e7d6f",
  PAPER = "#ffffff",
  INK = "#16181d";
if (!PRIMARY) {
  console.error('usage: node compute-brand.mjs "#RRGGBB" ["#RRGGBB"]');
  process.exit(2);
}

let fail = false;
const { C: pc, h: ph } = oklch(PRIMARY);
const solveL = (t) => {
  let lo = 0.3,
    hi = 0.95;
  for (let i = 0; i < 60; i++) {
    const m = (lo + hi) / 2;
    if (contrast(fromLCH(m, Math.min(0.115, pc * 0.8), ph), PAPER) > t) {
      lo = m;
    } else {
      hi = m;
    }
  }
  return (lo + hi) / 2;
};

console.log(`\nprimary ${PRIMARY}   accent ${ACCENT}`);
const cw = contrast("#ffffff", PRIMARY);
const onPrimary = cw >= 4.5 ? "#FFFFFF" : INK;
const selectedTextContrast = contrast(onPrimary, PRIMARY);
const selectedTextFails = selectedTextContrast < 4.5;
if (selectedTextFails) fail = true;
console.log(
  `\n--on-primary  white-on-primary ${cw.toFixed(2)}:1  ->  ${onPrimary}` +
    `  selected-text-on-primary ${selectedTextContrast.toFixed(2)}:1` +
    (selectedTextFails
      ? "  FAIL <4.5:1: neither white nor ink passes; choose a readable text color before rendering"
      : cw >= 4.5
        ? "  (white text OK)"
        : "  (ink text OK; keep primary on fills and tell the agency)"),
);

const N = 5,
  Lmax = solveL(2.15),
  Lmin = 0.355;
const ramp = Array.from({ length: N }, (_, i) =>
  fromLCH(
    Lmax - ((Lmax - Lmin) * i) / (N - 1),
    Math.min(0.115, pc * (0.62 + 0.09 * i)),
    ph,
  ),
);
console.log("\nordinal ramp (--ord-1 .. --ord-5), light -> dark:");
let prevL = null;
const hues = [];
ramp.forEach((h, i) => {
  const o = oklch(h),
    c = contrast(h, PAPER);
  const dL = prevL === null ? null : prevL - o.L;
  prevL = o.L;
  hues.push((o.h * 180) / Math.PI);
  let flag = "";
  if (i === 0 && c < 2.0) {
    flag = "  FAIL light-end contrast <2:1";
    fail = true;
  }
  if (dL !== null && dL < 0.06) {
    flag += "  FAIL adjacent dL <0.06";
    fail = true;
  }
  console.log(
    `  --ord-${i + 1}: ${h}  L=${o.L.toFixed(3)}  ${c.toFixed(2)}:1${flag}`,
  );
});
const spread = Math.max(...hues) - Math.min(...hues);
if (spread > 3) {
  console.log(
    `  FAIL hue spread ${spread.toFixed(1)}deg, ramp must hold one hue`,
  );
  fail = true;
}

console.log("\ntext tokens on paper:");
for (const [n, c] of [
  ["ink", INK],
  ["muted", "#6b7280"],
]) {
  const r = contrast(c, PAPER);
  const bad = r < 4.5;
  if (bad) fail = true;
  console.log(
    `  ${n.padEnd(6)} ${c}  ${r.toFixed(2)}:1${bad ? "  FAIL <4.5:1" : ""}`,
  );
}

const posneg = [
  ["positive/accent", ACCENT],
  ["negative", "#9a3b3b"],
];
console.log("\ndelta colors on paper (>=3:1 for marks):");
for (const [n, c] of posneg) {
  const r = contrast(c, PAPER);
  const bad = r < 3.0;
  if (bad) fail = true;
  console.log(
    `  ${n.padEnd(16)} ${c}  ${r.toFixed(2)}:1${bad ? "  FAIL <3:1" : ""}`,
  );
}

console.log("\n:root tokens to paste:");
console.log(
  `  --primary:${PRIMARY}; --accent:${ACCENT}; --on-primary:${onPrimary};`,
);
console.log(
  `  --ord-1:${ramp[0]}; --ord-2:${ramp[1]}; --ord-3:${ramp[2]}; --ord-4:${ramp[3]}; --ord-5:${ramp[4]};`,
);
console.log(
  fail
    ? "\nRESULT: FAIL, fix before rendering.\n"
    : "\nRESULT: all checks pass.\n",
);
process.exit(fail ? 1 : 0);
