#version 300 es
precision highp float;

// Balatro-inspired Domain-Warped Casino Felt Plasma + Subtle CRT Scanlines & Chroma Pulse
// Drop directly into any WebGL2 fullscreen quad pass.

in vec2 v_uv;
out vec4 fragColor;

uniform float u_time;
uniform vec2 u_resolution;
uniform float u_chromaPulse; // 0.0 idle -> 1.0 on score spikes / crit triggers

// Smooth 2D value noise for organic swirling felt
float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

vec3 sampleSwirl(vec2 uv, float t) {
  vec2 centered = (uv - 0.5) * vec2(u_resolution.x / max(1.0, u_resolution.y), 1.0);
  float r = length(centered);
  float ang = atan(centered.y, centered.x);

  // Hypnotic slow spiral warp
  float spin = ang + 1.35 * sin(r * 2.6 - t * 0.45) + t * 0.14;
  vec2 p = vec2(cos(spin), sin(spin)) * (r * 2.4);

  // Two-octave domain warp
  float w1 = noise(p + vec2(t * 0.18, -t * 0.12));
  float w2 = noise(p * 1.65 + vec2(w1 * 2.2, -w1 * 1.8) + t * 0.1);
  float band = smoothstep(0.18, 0.84, w2);

  vec3 feltDeep    = vec3(0.035, 0.102, 0.090); // #091a17
  vec3 feltEmerald = vec3(0.075, 0.255, 0.212); // #134136
  vec3 feltCrimson = vec3(0.420, 0.095, 0.195); // #6b1832
  vec3 neonMint    = vec3(0.000, 0.860, 0.750); // #00dbbf

  vec3 col = mix(feltDeep, feltEmerald, band);
  float crimsonRidge = smoothstep(0.58, 0.92, w1 * w2 * 1.45);
  col = mix(col, feltCrimson, crimsonRidge * 0.65);

  // Subtle glowing ribbon edge on high-energy crests
  float rim = smoothstep(0.76, 0.88, w2) * (1.0 - smoothstep(0.88, 0.98, w2));
  col += neonMint * rim * (0.14 + u_chromaPulse * 0.22);

  return col;
}

void main() {
  // Subtle CRT barrel distortion (capped at 0.035 so text stays razor sharp)
  vec2 dc = v_uv - 0.5;
  float r2 = dot(dc, dc);
  vec2 crtUv = 0.5 + dc * (1.0 + 0.035 * r2);

  // Chromatic aberration burst driven by u_chromaPulse
  float split = (0.0012 + u_chromaPulse * 0.0075);
  float r = sampleSwirl(crtUv + vec2(split, 0.0), u_time).r;
  float g = sampleSwirl(crtUv, u_time).g;
  float b = sampleSwirl(crtUv - vec2(split, 0.0), u_time).b;
  vec3 col = vec3(r, g, b);

  // Restrained CRT horizontal scanlines (max 14% darkening)
  float scan = 0.5 + 0.5 * sin(crtUv.y * u_resolution.y * 1.55);
  col *= 1.0 - (0.13 * (1.0 - scan));

  // Soft arcade bezel vignette
  float vig = smoothstep(0.82, 0.20, length(dc));
  col *= mix(0.42, 1.04, vig);

  fragColor = vec4(col, 1.0);
}
