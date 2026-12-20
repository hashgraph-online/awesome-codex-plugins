import { handHint } from './cast.mjs';

// A shared, deterministic visible rectangle and ground point for the browser and CLI.
export function cropPose(rgba, width, height) {
  let x0 = width,
    x1 = -1,
    y0 = height,
    y1 = -1;
  const bottom = new Uint16Array(width);
  let transparent = false;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const alpha = rgba[(y * width + x) * 4 + 3];
      if (alpha < 12) {
        transparent = true;
        continue;
      }
      bottom[x] = y + 1;
      x0 = Math.min(x, x0);
      x1 = Math.max(x, x1);
      y0 = Math.min(y, y0);
      y1 = Math.max(y, y1);
    }
  }
  if (!transparent || x1 - x0 < 1 || y1 - y0 < 1)
    throw new Error('Use a transparent PNG containing a visible character.');
  const w = x1 - x0 + 1,
    h = y1 - y0 + 1;
  // The support footprint, not weapon/cloak extent, defines the horizontal pivot.
  const feet = Math.max(2, Math.ceil(h * 0.08));
  let left = x1,
    right = x0;
  for (let y = Math.max(y0, y1 - feet + 1); y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      if (rgba[(y * width + x) * 4 + 3] >= 120) {
        left = Math.min(left, x);
        right = Math.max(right, x);
      }
    }
  }
  // Lower convex hull of the visible silhouette. A wide cape may extend
  // far left of the boot, but its empty bounding-box corner is not a foot.
  const support = [];
  for (let x = x0; x <= x1; x++) {
    if (!bottom[x]) continue;
    const u = x - x0;
    const v = bottom[x] - y0;
    while (support.length >= 2) {
      const [ax, ay] = support.at(-2);
      const [bx, by] = support.at(-1);
      if ((bx - ax) * (v - ay) < (by - ay) * (u - ax)) break;
      support.pop();
    }
    support.push([u, v]);
  }
  return {
    handHint: handHint(rgba, width, { x: x0, y: y0, width: w, height: h }),
    support,
    x: x0,
    y: y0,
    width: w,
    height: h,
    anchor: [(left + right + 1) / 2 - x0, h],
  };
}

// Fit a supplied prone body to the standing actor's footprint, not its height.
export function poseScale(key, width, height) {
  return key === 'death' && width > height
    ? Math.max(0.1, Math.min(1, (1.32 * height) / width))
    : 1;
}
