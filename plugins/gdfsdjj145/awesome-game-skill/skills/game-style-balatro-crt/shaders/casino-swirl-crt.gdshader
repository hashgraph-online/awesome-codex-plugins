shader_type canvas_item;

// Godot 4 — Balatro-inspired Domain-Warped Casino Felt Plasma + Subtle CRT Scanlines
// Attach to a fullscreen ColorRect behind your card table.

uniform float speed : hint_range(0.05, 1.0) = 0.25;
uniform float chroma_pulse : hint_range(0.0, 1.0) = 0.0;
uniform float scanline_strength : hint_range(0.0, 0.25) = 0.13;
uniform float barrel_amount : hint_range(0.0, 0.08) = 0.035;
uniform vec3 felt_deep : source_color = vec3(0.035, 0.102, 0.090);
uniform vec3 felt_emerald : source_color = vec3(0.075, 0.255, 0.212);
uniform vec3 felt_crimson : source_color = vec3(0.420, 0.095, 0.195);
uniform vec3 neon_mint : source_color = vec3(0.000, 0.860, 0.750);

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float value_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

vec3 sample_swirl(vec2 uv, float t) {
	vec2 c = uv - 0.5;
	float r = length(c);
	float ang = atan(c.y, c.x);
	float spin = ang + 1.35 * sin(r * 2.6 - t * 1.4) + t * 0.45;
	vec2 p = vec2(cos(spin), sin(spin)) * (r * 2.6);

	float w1 = value_noise(p + vec2(t * 0.6, -t * 0.4));
	float w2 = value_noise(p * 1.65 + vec2(w1 * 2.2, -w1 * 1.8) + t * 0.35);
	vec3 col = mix(felt_deep, felt_emerald, smoothstep(0.18, 0.84, w2));
	col = mix(col, felt_crimson, smoothstep(0.58, 0.92, w1 * w2 * 1.45) * 0.65);

	float rim = smoothstep(0.76, 0.88, w2) * (1.0 - smoothstep(0.88, 0.98, w2));
	col += neon_mint * rim * (0.14 + chroma_pulse * 0.22);
	return col;
}

void fragment() {
	vec2 dc = UV - 0.5;
	vec2 crt_uv = 0.5 + dc * (1.0 + barrel_amount * dot(dc, dc));
	float t = TIME * speed;

	float split = 0.0012 + chroma_pulse * 0.0075;
	vec3 col = vec3(
		sample_swirl(crt_uv + vec2(split, 0.0), t).r,
		sample_swirl(crt_uv, t).g,
		sample_swirl(crt_uv - vec2(split, 0.0), t).b
	);

	float scan = 0.5 + 0.5 * sin(crt_uv.y * (1.0 / SCREEN_PIXEL_SIZE.y) * 1.55);
	col *= 1.0 - (scanline_strength * (1.0 - scan));
	col *= mix(0.42, 1.04, smoothstep(0.82, 0.20, length(dc)));
	COLOR = vec4(col, 1.0);
}
