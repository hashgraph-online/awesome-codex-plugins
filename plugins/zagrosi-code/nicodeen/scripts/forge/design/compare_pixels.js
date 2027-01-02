// Finds where two pictures of one stop differ. compare_pixels.py runs it and pins this file by its digest.
// `places` are compared with each other: x and y in both, width and height, whether something about them is known to have changed, whether they lie at another part of a pixel, 2 where they are
// fields that show the same files, and the boxes in which something else covers them in either picture. In the boxes of `expected` a difference goes without saying.
// Gives how many pixels differ in all and in each place, neither counted further than `least`, and the spots that differ outside the boxes. The count of a place is below zero
// where what lies right around it differs as well: a drawing that moved over a photograph shows another part of it between its lines.
async (a, b, places, expected, least) => {
  // Shades, of 255. A canvas drawn twice may be a few off here and there, and a layer that the browser stretches by a share of the step between two of its pixels, some up and some down.
  // What lies at another part of a pixel is smoothed anew: another colour everywhere, but none that isn't found right beside its place in the other picture.
  // The letters in a field do not keep their distance to its edge, which only lies on whole pixels.
  const SHADES = 3, STRETCHED = 32, STEP = 0.35, SMOOTHED = 6, LETTERS = 48, AROUND = 3;
  const read = async png => {
    const image = await createImageBitmap(new Blob([Uint8Array.from(atob(png), c => c.charCodeAt(0))])), pen = new OffscreenCanvas(image.width, image.height).getContext("2d", { willReadFrequently: true });
    pen.drawImage(image, 0, 0);
    return { data: pen.getImageData(0, 0, image.width, image.height).data, wide: image.width, left: 0, top: 0, right: image.width - 1, bottom: image.height - 1 };
  };
  const [one, two] = await Promise.all([a, b].map(read));
  // The part of a picture that a place takes up. Nothing is compared with what lies beyond it.
  const within = (of, x, y, w, h) => ({ ...of, left: Math.max(of.left, x), top: Math.max(of.top, y), right: Math.min(of.right, x + w - 1), bottom: Math.min(of.bottom, y + h - 1) });
  const dot = (of, x, y) => (Math.min(of.bottom, Math.max(of.top, y)) * of.wide + Math.min(of.right, Math.max(of.left, x))) * 4;
  const mean = (of, x, y, c) => {
    let sum = 0;
    for (let dy = -1; dy < 2; dy++) for (let dx = -1; dx < 2; dx++) sum += of.data[dot(of, x + dx, y + dy) + c];
    return sum / 9;
  };
  const far = (p, i, q, j) => Math.max(Math.abs(p.data[i] - q.data[j]), Math.abs(p.data[i + 1] - q.data[j + 1]), Math.abs(p.data[i + 2] - q.data[j + 2]));
  // The largest step between the pixels around one.
  const step = (of, x, y) => {
    let most = 0;
    for (let c = 0; c < 3; c++) {
      let low = 255, high = 0;
      for (let dy = -1; dy < 2; dy++) for (let dx = -1; dx < 2; dx++) { const own = of.data[dot(of, x + dx, y + dy) + c]; if (own < low) low = own; if (own > high) high = own; }
      most = Math.max(most, high - low);
    }
    return most;
  };
  // How far the colour at a place lies outside all that is found around it in the other picture.
  const outside = (p, x, y, q, u, v) => {
    let most = 0;
    for (let c = 0; c < 3; c++) {
      const own = mean(p, x, y, c);
      let low = 255, high = 0;
      for (let dy = -1; dy < 2; dy++) for (let dx = -1; dx < 2; dx++) { const near = mean(q, u + dx, v + dy, c); if (near < low) low = near; if (near > high) high = near; }
      most = Math.max(most, low - own, own - high);
    }
    return most;
  };
  const differs = (p, x, y, q, u, v, known, parted) => {
    const by = far(p, dot(p, x, y), q, dot(q, u, v)), beyond = () => Math.max(outside(p, x, y, q, u, v), outside(q, u, v, p, x, y));
    if (by <= (known ? 0 : SHADES)) return false;
    return parted ? beyond() > (known ? 1 : parted > 1 ? LETTERS : SMOOTHED) : known || by > Math.min(STRETCHED, STEP * Math.max(step(p, x, y), step(q, u, v))) || beyond() > SHADES;
  };

  // How many pixels differ between two places of one size. `hole` is the width of the frame that alone is compared, for what lies around a place.
  const differing = ([ax, ay, bx, by, w, h], known, parted, covered, hole = 0) => {
    const under = new Uint8Array(covered.some(boxes => boxes.length) || hole ? Math.max(0, w * h) : 0), hide = (x0, y0, x1, y1) => {
      const from = Math.max(0, Math.floor(x0)), to = Math.min(w, Math.ceil(x1));
      if (to > from) for (let y = Math.max(0, Math.floor(y0)); y < Math.min(h, Math.ceil(y1)); y++) under.fill(1, y * w + from, y * w + to);
    };
    for (const [side, [x0, y0]] of [[ax, ay], [bx, by]].entries()) for (const [cx, cy, cw, ch] of covered[side] ?? []) hide(cx - x0, cy - y0, cx + cw - x0, cy + ch - y0);
    if (hole) hide(hole, hole, w - hole, h - hole);
    const p = within(one, ax, ay, w, h), q = within(two, bx, by, w, h), rim = !hole && parted && Math.min(w, h) > 12 ? 2 : 0;  // Its edge may hold a line of what lies beside it.
    let count = 0, sum = 0, whole = 0;
    for (let y = Math.max(rim, p.top - ay, q.top - by); y < h - rim && ay + y <= p.bottom && by + y <= q.bottom; y++)
      for (let x = Math.max(rim, p.left - ax, q.left - bx); x < w - rim && ax + x <= p.right && bx + x <= q.right; x++) {
        if (under[y * w + x]) continue;
        if (differs(p, ax + x, ay + y, q, bx + x, by + y, known, parted)) { if (++count >= least) return count; continue; }
        const i = dot(p, ax + x, ay + y), j = dot(q, bx + x, by + y);
        if (!parted && far(p, i, q, j) > SHADES) for (let c = 0; c < 3; c++) { sum += p.data[i + c] - q.data[j + c]; whole += Math.abs(p.data[i + c] - q.data[j + c]); }
      }
    return whole > 16 * SHADES * least && Math.abs(sum) > whole / 2 ? least : count;  // Thin lines in another ink are off by little, but all of them the same way.
  };
  const counts = places.map(([...place]) => {
    const [ax, ay, bx, by, w, h] = place.map(Math.round), [known, parted, covered = []] = place.slice(6), count = differing([ax, ay, bx, by, w, h], known, parted, covered);
    if (known || count < least) return count;
    const wider = [...[ax, ay, bx, by].map(edge => edge - AROUND), w + 2 * AROUND, h + 2 * AROUND];
    return differing(wider, known, parted, covered, AROUND) < least ? count : -count;
  });

  const W = Math.min(one.right, two.right) + 1, H = Math.min(one.bottom, two.bottom) + 1, told = new Uint8Array(W * H);
  for (const [x, y, w, h] of expected) {
    const from = Math.max(0, Math.floor(x)), to = Math.min(W, Math.ceil(x + w));
    if (to > from) for (let row = Math.max(0, Math.floor(y)); row < Math.min(H, Math.ceil(y + h)); row++) told.fill(1, row * W + from, row * W + to);
  }
  const CELL = 8, across = Math.ceil(W / CELL), cells = new Map();
  let all = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const known = told[y * W + x];
    if (known && all >= least || !differs(one, x, y, two, x, y)) continue;
    all++;
    if (known) continue;
    const key = Math.floor(y / CELL) * across + Math.floor(x / CELL), cell = cells.get(key);
    if (cell) { cell[0] = Math.min(cell[0], x); cell[1] = Math.min(cell[1], y); cell[2] = Math.max(cell[2], x + 1); cell[3] = Math.max(cell[3], y + 1); cell[4]++; } else cells.set(key, [x, y, x + 1, y + 1, 1]);
  }
  // Cells that lie close together are one spot.
  const spots = [];
  for (const [key, first] of cells) {
    cells.delete(key);
    const spot = [...first], waiting = [key];
    while (waiting.length) {
      const from = waiting.pop();
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
        const next = from + dy * across + dx, cell = Math.abs((next % across) - (from % across)) <= 2 && cells.get(next);
        if (!cell) continue;
        cells.delete(next);
        waiting.push(next);
        for (const i of [0, 1]) spot[i] = Math.min(spot[i], cell[i]);
        for (const i of [2, 3]) spot[i] = Math.max(spot[i], cell[i]);
        spot[4] += cell[4];
      }
    }
    if (spot[4] >= least) spots.push(spot);
  }
  return { all, counts, spots: spots.sort((p, q) => q[4] - p[4]).slice(0, 20) };
}
