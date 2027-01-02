// Brings a photograph to life: its water, haze, dust and lamps move, a camera drifts through it, and it can pass from one state to the next.
// The <img> in the box stays underneath, for readers without WebGL 2 or with reduced motion. No dependencies.
const VERTEX = `#version 300 es
in vec2 at; out vec2 p; void main() { p = vec2(at.x, -at.y) * .5 + .5; gl_Position = vec4(at, 0, 1); }`;
const FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D a, b, c, d, near; uniform vec2 size, art, focus, eye, water; uniform vec3 mist; uniform vec4 zone; uniform float time, at, deep, haze, dust, lamps, grain, stir; in vec2 p; out vec4 o;
float hash(vec2 q) { q = fract(q * vec2(123.34, 456.21)); q += dot(q, q + 45.32); return fract(q.x * q.y); }
float noise(vec2 q) { vec2 i = floor(q), f = fract(q); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float cloud(vec2 q) { float v = 0., s = .5; for (int i = 0; i < 4; i++) { v += s * noise(q); q = q * 2.03 + 17.; s *= .5; } return v; }
vec2 cover(vec2 q) { float s = size.x / size.y, r = art.x / art.y; vec2 k = s > r ? vec2(1., r / s) : vec2(s / r, 1.); return q * k + focus * (1. - k); }
float specks(float scale, float t) { vec2 q = vec2(p.x * size.x / size.y, p.y) * scale + vec2(sin(t * .11) * .6 + t * .03, -t * .05), i = floor(q), f = fract(q) - .5;
  float h = hash(i), r = .012 + .03 * h; return smoothstep(r, 0., length(f - .7 * (vec2(hash(i + 3.1), hash(i + 7.7)) - .5))) * step(.7, h) * h; }
vec3 state(vec2 u) { vec3 A = texture(a, u).rgb, B = texture(b, u).rgb; if (at <= 1.) return mix(A, B, smoothstep(0., 1., at));
  vec3 C = texture(c, u).rgb; return at <= 2. ? mix(B, C, smoothstep(1., 2., at)) : mix(C, texture(d, u).rgb, smoothstep(2., 3., at)); }
void main() {
  vec2 u = cover((p - .5) * (1. - 2. * max(abs(eye.x), abs(eye.y))) + .5), m = vec2(0);
  if (deep > 0.) { // Walk from the nearest layer to the farthest and take the first surface met there. Where a near thing hid what now shows, take the farthest thing beside it.
    vec2 seen = u, behind = u; float low = 2.; bool met = false;
    for (int i = 0; i <= 40; i++) { float layer = 1. - float(i) / 40.; vec2 q = u - eye * (layer - .4); float z = texture(near, q).r; if (abs(z - layer) < .026) { seen = u - eye * (z - .4); met = true; break; } if (z < low) { low = z; behind = q; } }
    u = met ? seen : behind; }
  if (water.x > 0.) {
    float line = water.y > 0. ? water.y : 1., far = clamp((u.y - water.x) / (line - water.x), 0., 1.), under = water.y > 0. ? smoothstep(line - .004, line + .03, u.y) : 0.;
    float sea = smoothstep(water.x, water.x + .012, u.y) * (1. - under), wide = 1. / max(far, .1);
    m += sea * vec2((noise(vec2(u.x * 22. * wide, time * .8 + far * 7.)) - .5) * .007, (noise(vec2(u.x * 11. * wide + time * .35, far * 8. - time * .55)) - .5) * .012 * far);
    if (water.y > 0.) m.y += (sin(u.x * 9. + time * .8) + .6 * sin(u.x * 21. - time * 1.3) + .5 * sin(u.x * 4.3 + time * .45)) * .0034 * exp(-pow((u.y - line) / .035, 2.));
    m += under * vec2(sin(u.y * 38. + time * .9) + sin(u.y * 17. - time * .6), sin(u.x * 22. + time * .7)) * .0012;
  }
  if (stir > 0.) { vec2 from = abs((u - zone.xy) / zone.zw - .5) * 2.; float inside = (1. - smoothstep(.6, 1., from.x)) * (1. - smoothstep(.6, 1., from.y));
    m += inside * stir * .04 * (vec2(cloud(u * 7. + vec2(time * .06, -time * .05)), cloud(u * 7. + vec2(5. - time * .05, time * .07))) - .47); }
  vec3 col = state(u + m);
  float bright = dot(col, vec3(.3, .6, .1)); col *= 1. + lamps * smoothstep(.6, .95, bright) * (noise(vec2(floor(u.x * 60.) * 7. + floor(u.y * 40.), time * 3.)) - .5);
  col = mix(col, mist, haze * smoothstep(.42, .8, cloud(vec2(u.x * 2.4 - time * .016, u.y * 4.5 + time * .006))) * (water.x > 0. ? 1. - smoothstep(water.x - .03, water.x + .02, u.y) : 1.));
  col += dust * (specks(24., time) * .5 + specks(42., time * .75) * .35) * (.35 + .65 * col / max(max(col.r, max(col.g, col.b)), .001));
  o = vec4(col + (hash(p * size + fract(time) * 91.) - .5) * grain, 1); }`;

// A depth map with hard edges, a little outside the things they belong to: soft ones would float between near and far.
function harden(image) {
  const w = image.naturalWidth >> 1,
    h = image.naturalHeight >> 1,
    canvas = Object.assign(document.createElement('canvas'), { width: w, height: h }),
    pen = canvas.getContext('2d', { willReadFrequently: true });
  pen.drawImage(image, 0, 0, w, h);
  const data = pen.getImageData(0, 0, w, h),
    grey = Uint8Array.from({ length: w * h }, (_, i) => data.data[i * 4]);
  const spread = (from, pick, r) => {
    const pass = (map, step, length, lines, jump) => {
      const out = new Uint8Array(map.length);
      for (let l = 0; l < lines; l++)
        for (let i = 0; i < length; i++) {
          let v = map[l * jump + i * step];
          for (let k = Math.max(0, i - r); k <= Math.min(length - 1, i + r); k++) v = pick(v, map[l * jump + k * step]);
          out[l * jump + i * step] = v;
        }
      return out;
    };
    return pass(pass(from, 1, w, h, w), w, h, w, 1);
  };
  const high = spread(grey, Math.max, 2),
    low = spread(grey, Math.min, 2),
    hard = spread(
      grey.map((v, i) => (high[i] - low[i] < 20 ? v : high[i] - v < v - low[i] ? high[i] : low[i])),
      Math.max,
      2,
    );
  hard.forEach((v, i) => {
    data.data[i * 4] = data.data[i * 4 + 1] = data.data[i * 4 + 2] = v;
  });
  pen.putImageData(data, 0, 0);
  return canvas;
}
const load = async url => {
  const image = new Image();
  image.crossOrigin = 'anonymous';
  image.src = url;
  await image.decode().catch(() => {
    throw new Error(`still: ${url} cannot be shown`);
  });
  return image;
};
// More pixels than a large screen shows only fill the graphics memory.
function fit(image, most = 2560) {
  const scale = most / Math.max(image.naturalWidth, image.naturalHeight);
  if (scale >= 1) return image;
  const canvas = Object.assign(document.createElement('canvas'), {
    width: Math.round(image.naturalWidth * scale),
    height: Math.round(image.naturalHeight * scale),
  });
  canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas;
}

/**
 * Draw living pictures in `box`, an element that holds an <img> and has a size of its own. Resolves to an object to steer them with, or null without WebGL 2 or without one of the pictures: the <img> stays.
 * Call its `stop()` when the page takes the box away. The rest of it may change at any time:
 *   at     which state shows, from 0 to one less than the number of pictures; half values are between two
 *   eye    where the camera has moved, as shares of the width and height: 0.01 is a small step, 0.03 a large one; needs `depth`
 *   stir   how strongly the smoke, steam, silt or leaves in `zone` move, from 0 to 1
 *   focus  what stays in view when the box crops the picture, as in object-position: [0.5, 0.5] is its middle
 * Options: pictures (one to four of one size, the default is the box's own <img>), depth (a grey map, white is near), water ({horizon, line}: heights from 0 to 1 at the top;
 * `line` is where the lens is half under water), zone (left, top, width and height of what stirs, from 0 to 1), stir, haze, dust and lamps (0 to 1), mist (the haze's colour), grain, and moving (false draws once for each change).
 */
export async function still(
  box,
  {
    pictures,
    depth,
    water = {},
    zone = [0, 0, 1, 1],
    stir = 0,
    haze = 0,
    dust = 0,
    lamps = 0,
    mist = [0.6, 0.63, 0.66],
    grain = 0.02,
    focus = [0.5, 0.5],
    moving = !matchMedia('(prefers-reduced-motion: reduce)').matches,
  } = {},
) {
  const canvas = document.createElement('canvas'),
    gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'low-power' });
  if (!gl) return null;
  const under = box.querySelector('img');
  if (!pictures) {
    await under.decode().catch(() => {});
    pictures = [under.currentSrc];
  }
  const lose = error => void console.error(error),
    images = await Promise.all(pictures.map(load)).catch(lose),
    map = images && depth && (await load(depth).then(harden, lose)),
    live = { at: 0, eye: [0, 0], stir, focus },
    free = () => gl.getExtension('WEBGL_lose_context')?.loseContext();
  if (!images || gl.isContextLost()) return (free(), null);
  /** Everything that lives in the graphics memory; made again when the browser has taken it away. Returns where each number goes. */
  const prepare = () => {
    const program = gl.createProgram();
    for (const [kind, text] of [
      [gl.VERTEX_SHADER, VERTEX],
      [gl.FRAGMENT_SHADER, FRAGMENT],
    ]) {
      const shader = gl.createShader(kind);
      gl.shaderSource(shader, text);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(shader));
    }
    gl.linkProgram(program);
    gl.useProgram(program);
    const place = name => gl.getUniformLocation(program, name),
      corner = gl.getAttribLocation(program, 'at');
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(corner);
    gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
    const layers = images.map(image => fit(image)),
      slots = ['a', 'b', 'c', 'd'].map((name, i) => [name, Math.min(i, layers.length - 1)]);
    if (map) layers.push(map);
    slots.push(['near', layers.length - 1]);
    layers.forEach((layer, i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, layer);
      const filter = layer === map ? gl.NEAREST : gl.LINEAR;
      for (const [key, value] of [
        [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_MIN_FILTER, filter],
        [gl.TEXTURE_MAG_FILTER, filter],
      ])
        gl.texParameteri(gl.TEXTURE_2D, key, value);
    });
    for (const [name, i] of slots) gl.uniform1i(place(name), i);
    for (const [name, value] of Object.entries({ haze, dust, lamps, grain, deep: map ? 1 : 0 })) gl.uniform1f(place(name), value);
    gl.uniform2f(place('art'), images[0].naturalWidth, images[0].naturalHeight);
    gl.uniform2f(place('water'), water.horizon || 0, water.line || 0);
    gl.uniform3f(place('mist'), ...mist);
    gl.uniform4f(place('zone'), ...zone);
    return Object.fromEntries(['size', 'focus', 'eye', 'time', 'at', 'stir'].map(name => [name, place(name)]));
  };
  let at = prepare();
  Object.assign(canvas.style, { position: 'absolute', inset: 0, width: '100%', height: '100%' });
  canvas.setAttribute('aria-hidden', 'true');
  let seen = false,
    running = false,
    quality = 1.5,
    slow = 0,
    before = 0,
    drawn = '',
    over = false;
  const draw = now => {
    const scale = Math.min(devicePixelRatio || 1, quality),
      w = Math.round(canvas.clientWidth * scale),
      h = Math.round(canvas.clientHeight * scale),
      key = `${w} ${h} ${live.at} ${live.eye} ${live.stir} ${live.focus}`;
    if (!w || !h || gl.isContextLost() || (!moving && key === drawn)) return;
    drawn = key;
    if (canvas.width !== w || canvas.height !== h) [canvas.width, canvas.height] = [w, h];
    gl.viewport(0, 0, w, h);
    gl.uniform2f(at.size, w, h);
    gl.uniform2f(at.focus, ...live.focus);
    gl.uniform2f(at.eye, ...live.eye);
    gl.uniform1f(at.time, moving ? ((now / 1000) % 900) + 20 : 20);
    gl.uniform1f(at.at, live.at);
    gl.uniform1f(at.stir, live.stir);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (canvas.style.visibility) canvas.style.visibility = '';
  };
  const loop = now => {
    if (!seen || document.hidden || over) {
      running = false;
      before = 0;
      return;
    }
    if (before && now - before > 45) slow++;
    else if (slow) slow -= 0.25;
    before = now; // A machine that cannot keep 25 frames a second gets fewer pixels; one that saves power keeps its 30.
    if (slow > 24 && quality > 0.75) {
      quality -= 0.25;
      slow = 0;
    }
    requestAnimationFrame(loop);
    draw(now);
  };
  const wake = () => {
    if (seen && !running && !document.hidden && !over) {
      running = true;
      requestAnimationFrame(loop);
    }
  };
  const watch = new IntersectionObserver(
    entries => {
      seen = entries.at(-1).isIntersecting;
      wake();
    },
    { rootMargin: '10%' },
  );
  live.stop = () => {
    over = true;
    watch.disconnect();
    document.removeEventListener('visibilitychange', wake);
    canvas.remove();
    free();
  };
  if (getComputedStyle(box).position === 'static') box.style.position = 'relative';
  canvas.style.visibility = 'hidden'; // Until there is something to see.
  box.append(canvas);
  document.addEventListener('visibilitychange', wake);
  // A browser may take the graphics memory away and give it back later: in between the photograph underneath shows.
  canvas.addEventListener('webglcontextlost', event => {
    if (!over) event.preventDefault();
    canvas.style.visibility = 'hidden';
  });
  canvas.addEventListener('webglcontextrestored', () => {
    at = prepare();
    drawn = '';
  });
  requestAnimationFrame(now => {
    if (over) return;
    draw(now);
    watch.observe(box);
  }); // By then the caller has said which state shows.
  return live;
}
