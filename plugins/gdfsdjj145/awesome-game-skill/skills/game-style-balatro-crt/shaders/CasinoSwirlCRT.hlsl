// Unity URP 2D — Balatro-inspired Casino Swirl & CRT Fragment Shader
// Drop into a URP Unlit / Fullscreen ShaderGraph Custom Function or HLSL pass.

float gs_hash21(float2 p) {
    p = frac(p * float2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return frac(p.x * p.y);
}

float gs_noise(float2 p) {
    float2 i = floor(p);
    float2 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = gs_hash21(i);
    float b = gs_hash21(i + float2(1.0, 0.0));
    float c = gs_hash21(i + float2(0.0, 1.0));
    float d = gs_hash21(i + float2(1.0, 1.0));
    return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
}

float3 gs_sample_swirl(float2 uv, float t, float chromaPulse) {
    float2 c = uv - 0.5;
    float r = length(c);
    float ang = atan2(c.y, c.x);
    float spin = ang + 1.35 * sin(r * 2.6 - t * 0.45) + t * 0.14;
    float2 p = float2(cos(spin), sin(spin)) * (r * 2.5);

    float w1 = gs_noise(p + float2(t * 0.18, -t * 0.12));
    float w2 = gs_noise(p * 1.65 + float2(w1 * 2.2, -w1 * 1.8) + t * 0.1);

    float3 feltDeep    = float3(0.035, 0.102, 0.090);
    float3 feltEmerald = float3(0.075, 0.255, 0.212);
    float3 feltCrimson = float3(0.420, 0.095, 0.195);
    float3 neonMint    = float3(0.000, 0.860, 0.750);

    float3 col = lerp(feltDeep, feltEmerald, smoothstep(0.18, 0.84, w2));
    col = lerp(col, feltCrimson, smoothstep(0.58, 0.92, w1 * w2 * 1.45) * 0.65);

    float rim = smoothstep(0.76, 0.88, w2) * (1.0 - smoothstep(0.88, 0.98, w2));
    col += neonMint * rim * (0.14 + chromaPulse * 0.22);
    return col;
}

void BalatroCasinoCRT_float(
    float2 UV,
    float TimeSec,
    float ScreenHeightPx,
    float ChromaPulse,
    out float3 OutColor
) {
    float2 dc = UV - 0.5;
    float2 crtUv = 0.5 + dc * (1.0 + 0.035 * dot(dc, dc));
    float split = 0.0012 + ChromaPulse * 0.0075;

    float3 col;
    col.r = gs_sample_swirl(crtUv + float2(split, 0.0), TimeSec, ChromaPulse).r;
    col.g = gs_sample_swirl(crtUv, TimeSec, ChromaPulse).g;
    col.b = gs_sample_swirl(crtUv - float2(split, 0.0), TimeSec, ChromaPulse).b;

    float scan = 0.5 + 0.5 * sin(crtUv.y * ScreenHeightPx * 1.55);
    col *= 1.0 - (0.13 * (1.0 - scan));
    col *= lerp(0.42, 1.04, smoothstep(0.82, 0.20, length(dc)));
    OutColor = col;
}
