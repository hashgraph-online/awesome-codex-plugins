#!/usr/bin/env python3
"""Compile a shot spec into a still prompt and a motion prompt. Light, lens and blocking are calculated, not adjectives.

  python3 shot_compiler.py shots.json [--id 3] [--out prompts.md]

Optional: restore = exact composition of a source shot; grade = replaces the default low-key grade, use it to keep a source film's palette.
Spec fields (one object per shot; `look` and `characters` may sit at file level, see references/film-system.md):
  id, place, story, hero, others, world, start, end
  focus: who is sharp. foreground: {who, share (0-0.6)}. subject_x: left|center|right. size: ECU|CU|MCU|MS|WS|EWS
  camera: {focal, stop, distance_m, height, move}
  light: {source, azimuth, elevation, kelvin, ratio, under, blocker, fill, sky}
    azimuth: degrees from the lens axis, 0 = behind camera, 90 = camera right, 180 = in front of camera, -90 = left.
    ratio: key to fill in stops. under: stops the face sits below normal.
Exit 1 when a required field is missing or a banned word appears.
"""
import argparse
import json
import math
import sys

BANNED = ['beautiful', 'stunning', 'masterpiece', 'best quality', 'ultra detailed', 'vibrant', 'epic', 'cinematic lighting', '8k', 'neon']
REQUIRED = ['id', 'place', 'story', 'hero', 'others', 'world', 'start', 'end', 'size', 'focus', 'camera', 'light']
SIZES = {'ECU': 0.12, 'CU': 0.3, 'MCU': 0.55, 'MS': 1.0, 'WS': 2.2, 'EWS': 8.0}  # subject height in frame metres
FILM_DIAG = 0.03
LOOKS = {
    'cg': '3D rendered CG characters, clearly high-poly Japanese game models, never photographs of humans, filmed like a real movie.',
    'minifig': 'Toy minifigure models filmed like a real movie, photoreal plastic with seam lines and faint scuffs.',
    'anime': 'Hand-drawn Japanese theatrical anime keyframe, 2D cel animation, not 3D.',
    'toon3d': '3D model rendered to look hand-drawn, toon-shaded 3D with exactly three flat tones and variable ink lines.',
}


def direction(az, empty=False):
    az = (az + 180) % 360 - 180
    side = 'camera right' if az > 0 else 'camera left'
    a = abs(az)
    if a < 25:
        return 'from behind the camera, nearly frontal'
    if a < 70:
        return f'three-quarter front from {side}'
    if a < 110:
        return f'from the side, {side}'
    if a < 155:
        return f'three-quarter back from {side}' + ('' if empty else ', rim on the far cheek')
    return 'from directly behind the subject'


def shadow_len(el):
    return 'very long raking shadows' if el < 10 else 'long shadows' if el < 25 else 'medium shadows' if el < 50 else 'short hard shadows'


def kelvin_word(k):
    return 'deep orange' if k < 2800 else 'warm amber' if k < 3800 else 'soft warm' if k < 5000 else 'neutral daylight' if k < 6200 else 'cool overcast' if k < 8000 else 'cold blue'


def dof(cam):
    f, n, d = cam['focal'] / 1000, cam['stop'], cam['distance_m']
    coc = FILM_DIAG / 1500
    h = f * f / (n * coc) + f
    near = h * d / (h + d - f)
    far = h * d / (h - d + f) if d < h else math.inf
    depth = far - near
    word = 'razor-thin focus, only the near eye sharp' if depth < .05 else 'shallow focus, face sharp, ears soft' if depth < .25 else 'shallow focus, the person sharp, background melting into soft shapes' if depth < 1.5 else 'moderate focus, background recognisable but soft' if depth < 6 else 'deep focus'
    return depth, word


def lint(text):
    low = text.lower()
    return [b for b in BANNED if b in low and f'no {b}' not in low]


def compile_shot(s, look, characters):
    miss = [k for k in REQUIRED if k not in s]
    if miss:
        raise ValueError(f"镜头 {s.get('id')} 缺：{', '.join(miss)}")
    c, l = s['camera'], s['light']
    for key in ("focal", "stop", "distance_m"):
        if type(c.get(key)) not in (float, int) or not math.isfinite(c[key]) or c[key] <= 0:
            raise ValueError(f"Invalid camera.{key}")
    if c["distance_m"] <= c["focal"] / 1000:
        raise ValueError("Subject must lie beyond the focal length")
    if s["size"] not in SIZES or look not in LOOKS:
        raise ValueError(f"Unknown size or look: {s['size']}, {look}")
    depth, focus_word = dof(c)
    fg = s.get('foreground')
    empty = 'cast' in s and not s['cast']  # no characters: no skin words, and the identity line says environment
    identity = {'cg': '3D rendered CG environment from a Japanese game cinematic, real geometry and physical materials, filmed like a real movie.'}.get(look) if empty else None
    if empty:
        identity = {
            'minifig': 'Miniature set built from physical toy bricks with molded seams and scuffs.',
            'anime': 'Hand-drawn Japanese animation background, cel shading and painted textures.',
            'toon3d': 'Toon-shaded 3D set with stepped lighting and variable ink lines.',
        }.get(look, identity)
    skin = '' if empty else 'Warm reddish shadow terminator on skin. '
    fg_line = f" Foreground: {fg['who']}, large and out of focus, filling {round(fg['share'] * 100)}% of the frame on the {'left' if s.get('subject_x', 'right') == 'right' else 'right'}." if fg else ''
    place_x = {'left': 'left third', 'right': 'right third', 'center': 'centre'}[s.get('subject_x', 'right')]
    fill = l.get('fill', 'dim skylight')
    light = (f"LIGHT: {l['source']}, out of frame, {direction(l['azimuth'], empty)}, {l['elevation']} degrees above the horizon, {kelvin_word(l['kelvin'])} about {l['kelvin']}K, {shadow_len(l['elevation'])}. "
             f"{l.get('blocker', '')} Shadow side {l['ratio']} stops below the key, filled only by {fill}. {skin}" +
             (s.get('grade') or f"Expose for the highlights: the face sits {l['under']} stop under normal, nothing in frame is close to white{', ' + l['sky'] if l.get('sky') else ''}. Shadows lean slightly green, printed Kodak 500T film stock, soft highlight shoulder."))
    base = f"{identity or LOOKS[look]} {('Restore this exact composition: ' + s['restore'] + ' ') if s.get('restore') else ''}{s['place']}. Subject in the {place_x}, {s['size']} framing.{fg_line} {s['focus']} in focus. {s['hero'].rstrip('.')}."
    if characters:
        base += ' ' + ' '.join(characters)
    lens = f"{c['focal']}mm at f/{c['stop']}, camera {c.get('height', 'level with the subject' if empty else 'at eye level')}, {c['distance_m']} m from the subject, {focus_word}, no bokeh circles. {'' if s.get('restore') else 'Not looking at camera.'}"
    neg = 'No neon, no rim light glow, no flare, no text, no logos.' if look in ('cg', 'minifig') else 'No text, no logos.'
    if 'flare' in s.get('restore', '').lower():  # the source shot has a flare: don't ban it
        neg = neg.replace(' no flare,', '')
    if empty:
        light = light.replace("the face sits", "the subject sits")
        lens = lens.replace("Not looking at camera.", "").replace(focus_word, "focus on the specified detail")
    still = f"{base}\n{light}\n{lens} {neg}"
    motion = (f"Hold the look of the reference image. One camera move: {c.get('move', 'static')}.\n"
              f"Starts: {s['start']}\nEnds: {s['end']}\nHero: {s['hero']}\nOthers: {s['others']}\nWorld: {s['world']}\n"
              f"Light stays: {l['source']} {direction(l['azimuth'], empty)}, nothing close to white. No sudden cuts. SFX only, no music, no speech. No text.")
    bad = lint(still) + lint(motion)
    return still, motion, depth, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('spec')
    ap.add_argument('--id')
    ap.add_argument('--out')
    a = ap.parse_args()
    try:
        with open(a.spec, encoding="utf8") as f:
            data = json.load(f)
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
    if not isinstance(data, dict) or not isinstance(data.get("shots"), list) or not data["shots"]:
        sys.exit("Expected a nonempty shots array")
    ids = [str(s.get("id", "")).strip() for s in data["shots"] if isinstance(s, dict)]
    if len(set(ids)) != len(data["shots"]) or "" in ids or "None" in ids:
        sys.exit("Shot IDs must be unique and nonempty")
    if a.id is not None and a.id not in ids:
        sys.exit(f"No shot with ID {a.id}")
    look, chars = data.get('look', 'cg'), data.get('characters', {})
    out, fails = [], 0
    for s in data['shots']:
        if a.id is not None and str(s.get('id')).strip() != a.id:
            continue
        try:
            st, mo, depth, bad = compile_shot(s, s.get('look', look), [chars[k] for k in s.get('cast', [])])
        except (KeyError, AttributeError, TypeError, ValueError) as e:
            print(f"✗ shot {s['id']}: check required camera/light fields and cast: {e}")
            fails += 1
            continue
        if bad:
            print(f"✗ 镜头 {s['id']} 有空话：{', '.join(bad)}")
            fails += 1
        if len(st) > 2000:
            print(f"✗ 镜头 {s['id']} 静态提示词 {len(st)} 字符，超过 2000")
            fails += 1
        depth_label = f"{depth*1000:.1f} 毫米" if depth < .01 else f"{depth:.2f} 米"
        print(f"✓ 镜头 {s['id']} 景深约 {depth_label}，静态 {len(st)} 字符")
        out.append(f"## 镜头 {s['id']}\n\n静态：\n```\n{st}\n```\n动态：\n```\n{mo}\n```\n")
    if fails or not out:
        sys.exit("Invalid shot list. Existing output preserved.")
    if a.out:
        open(a.out, 'w', encoding='utf8').write('\n'.join(out))
    else:
        print('\n'.join(out))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
