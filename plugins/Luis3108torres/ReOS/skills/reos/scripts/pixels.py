#!/usr/bin/env python3
"""ReOS • comparação RGBA integral por estado e índice das duas revisões."""
import argparse
import io
import json
import struct
import sys
import zlib
from pathlib import Path

from apple import digest, MIB
from evidence import check, plan_rows, png

PROFILE = ('source', 'device', 'os_build', 'orientation', 'scale', 'locale', 'theme',
           'dynamic_type', 'accessibility', 'display_zoom', 'fixture', 'frame')
ROLES = ('ui', 'ux')


def label(value):
    return (isinstance(value, str) and 0 < len(value.strip()) <= 256 and
            value.strip().casefold() not in {'?', '-', 'unknown', 'n/a', 'desconhecido', 'pendente'})


def unique(entries):
    table = dict(entries)
    check(len(table) == len(entries), 'Chave JSON duplicada')
    return table


def limited(path, size):
    check(path.is_file() and path.stat().st_size <= size * MIB, 'Arquivo inválido ou grande demais')
    return path.read_bytes()


def source(path):
    data = limited(path, 4)
    return json.loads(data, object_pairs_hook=unique), digest(data)


def template(plan, plan_hash):
    rows = {}
    for key, step in plan.items():
        row = dict(screen_id=step['screen_id'], state_id=step['state_id'], masks=[], reviews={})
        for side in ('reference', 'candidate'):
            row[side] = dict(file=f'{side}/{key}.png', sha256='', build='', capture_id='',
                             profile=dict.fromkeys(PROFILE, ''))
        rows[key] = row
    return dict(schema=1, plan_sha256=plan_hash, implementer='', states=rows)


def local_file(root, obj, suffix):
    name = obj['file']
    check(label(name) and not Path(name).is_absolute(), 'Use caminho relativo')
    path = (root / name).resolve(strict=True)
    check(root in path.parents and path.suffix.lower() == suffix, 'Caminho fora da pasta ou extensão inválida')
    data = limited(path, 40 if suffix == '.png' else 1)
    check(digest(data) == obj['sha256'], 'SHA-256 divergente ou ausente')
    return path, data


def image(root, obj):
    from PIL import Image
    check(label(obj['build']) and label(obj['capture_id']), 'Build ou ID da captura ausente')
    profile = obj['profile']
    check(isinstance(profile, dict) and set(profile) == set(PROFILE) and
          all(label(profile[k]) for k in PROFILE), 'Perfil incompleto ou desconhecido')
    check(profile['source'] in ('simulator', 'device', 'synthetic-test'), 'Fonte sem pixels nativos')
    check(profile['scale'] in ('1x', '2x', '3x'), 'Escala inválida')
    path, data = local_file(root, obj, '.png')
    width, height = png(data)
    check(data[24] == 8 and data[25] in (2, 6), 'Exige PNG RGB/RGBA de 8 bits')
    with Image.open(io.BytesIO(data), formats=['PNG']) as im:
        check(im.size == (width, height) and not im.is_animated and im.getexif().get(274, 1) == 1,
              'Dimensões, animação ou orientação EXIF inválida')
        rgba = im.convert('RGBA')
        color = {k: im.info.get(k) for k in ('icc_profile', 'gamma', 'srgb', 'chromaticity')}
    return path, rgba, color


def compare(root, row, target):
    from PIL import Image, ImageChops, ImageDraw
    ref, cand = row['reference'], row['candidate']
    check(ref['profile'] == cand['profile'], 'Perfis incompatíveis')
    check(ref['capture_id'] != cand['capture_id'], 'ID de captura reutilizado')
    p, a, ca = image(root, ref)
    q, b, cb = image(root, cand)
    check(not p.samefile(q), 'Mesma captura nos dois lados')
    check(a.size == b.size and ca == cb, 'Resolução ou perfil de cor divergente')
    w, h = a.size
    excluded = Image.new('L', a.size)
    draw = ImageDraw.Draw(excluded)
    masks = row['masks']
    check(isinstance(masks, list) and len(masks) <= 64, 'Informe masks como lista de até 64 retângulos')
    for mask in masks:
        x, y, dw, dh = mask['rect']
        check(label(mask['reason']) and all(type(v) is int for v in (x, y, dw, dh)) and
              0 <= x < x + dw <= w and 0 <= y < y + dh <= h, 'Máscara inválida ou sem justificativa')
        draw.rectangle((x, y, x + dw - 1, y + dh - 1), fill=255)
    masked = excluded.histogram()[255]
    check(masked < w * h, 'Máscara cobre a tela inteira')
    # OR de R, G, B e A. RGBA.getbbox() sozinho pode ignorar diferenças com alfa idêntico.
    channels = ImageChops.difference(a, b).split()
    peak = channels[0]
    for channel in channels[1:]:
        peak = ImageChops.lighter(peak, channel)
    raw = peak.point([0] + [255] * 255)
    changed = ImageChops.subtract(raw, excluded)
    hit_count = changed.histogram()[255]
    diff = Image.new('RGB', a.size, 'black')
    diff.paste((255, 48, 96), mask=changed)
    diff.paste((56, 135, 255), mask=excluded)
    diff.save(target, format='PNG')
    return dict(size_px=[w, h], compared_px=w*h-masked, masked_px=masked, masks=masks,
                changed_px=hit_count, changed_before_masks_px=raw.histogram()[255],
                changed_bbox=changed.getbbox(), max_delta_rgba=peak.getextrema()[1],
                diff=target.name, diff_sha256=digest(target.read_bytes()),
                pixel_result='different' if hit_count else ('partial' if masked else 'equal'),
                profile=ref['profile'], reference_build=ref['build'], candidate_build=cand['build'],
                reference_sha256=ref['sha256'], candidate_sha256=cand['sha256'])


def review(root, row, key, role, plan_hash):
    _, data = local_file(root, row['reviews'][role], '.json')
    doc = json.loads(data, object_pairs_hook=unique)
    match = dict(requirement_id=key, role=role, plan_sha256=plan_hash, screen_id=row['screen_id'],
                 state_id=row['state_id'], reference_sha256=row['reference']['sha256'],
                 candidate_sha256=row['candidate']['sha256'])
    check(all(doc[k] == v for k, v in match.items()), 'Parecer vinculado a outro par, plano ou estado')
    check(label(doc['agent']) and doc['verdict'] in ('pass', 'fail', 'blocked') and
          isinstance(doc['findings'], str) and doc['findings'].strip(), 'Parecer incompleto')
    return dict(agent=doc['agent'].strip(), verdict=doc['verdict'], sha256=digest(data))


def reason(exc):
    return str(exc)[:200] if type(exc) is ValueError else f'{type(exc).__name__} em dados ou arquivos'


ERRORS = (OSError, TypeError, ValueError, LookupError, zlib.error, SyntaxError, AttributeError, EOFError, struct.error, OverflowError)


def run(plan, plan_hash, manifest, output):
    audit, manifest_hash = source(manifest)
    root = manifest.resolve().parent
    check(audit['schema'] == 1 and audit['plan_sha256'] == plan_hash, 'Versão ou hash do plano incompatível')
    states = audit['states']
    check(isinstance(states, dict) and set(states) <= set(plan), 'IDs fora do plano')
    output.mkdir(mode=0o700, exist_ok=False)
    results = []
    for ix, (key, step) in enumerate(plan.items(), 1):
        item = dict(requirement_id=key, screen_id=step['screen_id'], state_id=step['state_id'],
                    flow_id=step['flow_id'], pixel_result='blocked', reviews={}, complete=False)
        results.append(item)
        try:
            check(key in states, 'Estado ausente')
            row = states[key]
            check(all(row[k] == item[k] for k in ('screen_id', 'state_id')), 'Tela ou estado incompatível')
            item.update(compare(root, row, output / f'{ix:03d}-{key}.png'))
        except ERRORS as exc:
            item['reason'] = reason(exc)
            continue
        for role in ROLES:
            try:
                item['reviews'][role] = review(root, row, key, role, plan_hash)
            except ERRORS as exc:
                item['reviews'][role] = dict(verdict='pending', reason=reason(exc))
        reviewers = list(item['reviews'].values())
        identities = [audit.get('implementer')] + [v.get('agent') for v in reviewers]
        distinct = all(label(v) for v in identities) and len({v.strip().casefold() for v in identities}) == 3
        item['distinct_agents_declared'] = distinct
        item['complete'] = (item['pixel_result'] == 'equal' and distinct and
                            all(v['verdict'] == 'pass' for v in reviewers))
    report = dict(schema=1, plan_sha256=plan_hash, manifest_sha256=manifest_hash, planned=len(plan),
                  complete_count=sum(r['complete'] for r in results), functional_verdict=None,
                  scope='Pares fornecidos e pareceres declarados. Sem certificação do aplicativo.',
                  results=results)
    (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('plan', type=Path)
    ap.add_argument('manifest', nargs='?', type=Path)
    ap.add_argument('output', nargs='?', type=Path)
    ap.add_argument('--init', action='store_true', help='Emite modelo JSON para o plano')
    args = ap.parse_args()
    try:
        data, plan_hash = source(args.plan)
        plan = plan_rows(data)
        if args.init:
            check(args.manifest is None and args.output is None, 'Use --init apenas com o plano')
            print(json.dumps(template(plan, plan_hash), ensure_ascii=False, indent=2))
            return 0
        check(args.manifest and args.output, 'Informe o manifesto e um diretório novo de saída')
        try:
            from PIL import Image, ImageChops, ImageDraw
        except ImportError:
            raise ValueError('Pillow indisponível. Use um Python com Pillow ou siga a revisão manual documentada.')
        report = run(plan, plan_hash, args.manifest, args.output)
        print(f"{report['complete_count']}/{len(plan)} pares completos. Consulte report.json.")
        return 0 if report['complete_count'] == len(plan) else 1
    except ERRORS as exc:
        print(reason(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
