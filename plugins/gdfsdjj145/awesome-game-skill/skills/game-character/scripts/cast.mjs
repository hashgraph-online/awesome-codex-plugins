// Points are in the visible, unmirrored crop, independent of canvas padding.
// Look for the forward hand above the waist. Keep boots, low capes and
// detached specks out of the estimate. Visual review can move either point.
export function handHint(rgba, stride, box) {
  const { x, y, width, height } = box;
  const edges = [];
  const minRun = Math.max(1, Math.round(width * 0.009));
  for (let row = Math.floor(0.13 * height); row < 0.56 * height; row++) {
    let run = 0;
    for (let col = width - 1; col >= 0; col--) {
      run = rgba[4 * ((y + row) * stride + x + col) + 3] >= 110 ? run + 1 : 0;
      if (run >= minRun) {
        edges.push({ u: (col + run) / width, v: (row + 0.5) / height });
        break;
      }
    }
  }
  if (!edges.length) return [0.84, 0.38];
  const byReach = [...edges].sort((a, b) => b.u - a.u);
  const reach = byReach[Math.floor(0.025 * edges.length)].u;
  const front = edges.filter((p) => p.u >= reach - 0.036);
  // When the hand folds against the chest the widest part is usually
  // the lower wrist. Prefer the upper portion of that short silhouette.
  const mid = front[Math.floor(front.length * (reach < 0.9 ? 0.17 : 0.5))];
  return [Math.round(mid.u * 1000) / 1000, Math.round(mid.v * 1000) / 1000];
}

export function checkedPoint(coords, label) {
  if (
    !Array.isArray(coords) ||
    coords.length !== 2 ||
    coords.some((v) => !Number.isFinite(v) || v < 0 || v > 1)
  ) {
    throw new Error(
      label + ' must be a normalized x,y pair within the cropped PNG (0 to 1).'
    );
  }
  return coords;
}

export function deriveCast(poses) {
  const charge = poses.windup ?? poses.idle;
  const release = poses.attack ?? poses.idle;
  const [x, y] = charge.handHint ?? [0.84, 0.38];
  // The orb sits slightly behind the fingers. The beam leaves the leading edge.
  const inset = Math.min(0.075, (0.034 * charge.height) / charge.width);
  return {
    chargeMs: 1200,
    extraReach: 0.3,
    origin: [Math.round(Math.max(0, x - inset) * 1000) / 1000, y],
    contact: release.handHint ?? [0.96, 0.38],
  };
}
