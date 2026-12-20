#!/usr/bin/env python3
"""Export an echo's working principles as an agent-ready brief.

Reads philosophy.md (Working principles, Questions they ask, What they reject),
optionally the "How they speak" section of psychology.md, and sources.jsonl, and
writes one self-contained Markdown file: imperative principles, a review
checklist, things to avoid, a conflict rule and sources. Standard library only.
"""
import argparse
import json
import re
from pathlib import Path

CHECK = re.compile(r'How (?:he|she|they|it) checks? it:\s*', re.I)
WHEN = re.compile(r'When it applies:\s*', re.I)


def section(text, heading):
    """Body of a '## heading' section, without the heading, or ''."""
    match = re.search(r'^##\s+' + re.escape(heading) + r'\s*$(.*?)(?=^##\s|\Z)', text, re.M | re.S)
    body = match.group(1).strip() if match else ''
    return '' if body.startswith('<') else body  # unfilled template placeholder


def strip_evidence(line):
    """Drop 'Evidence: ...' citations and claim-ID parentheticals; agents get sources at the end."""
    line = re.sub(r'\s*Evidence:.*$', '', line)
    line = re.sub(r'\s*\((?:c\d+[^)]*|claims?[^)]*)\)', '', line)
    return line.rstrip()


def principles_and_checks(body):
    rules, checks = [], []
    for raw in body.splitlines():
        line = strip_evidence(raw)
        if not line.strip():
            continue
        if line.lstrip().startswith('- '):
            m = CHECK.search(line)
            if m:
                check = line[m.end():].strip().rstrip('.')
                check = re.split(r'(?<=[?.])\s', check, maxsplit=1)[0].rstrip('.')
                if check:
                    checks.append(check[0].upper() + check[1:])
            line = CHECK.sub('Check: ', WHEN.sub('When: ', line))
        rules.append(line)
    return '\n'.join(rules), checks


def bullets(body):
    return '\n'.join(strip_evidence(l) for l in body.splitlines() if strip_evidence(l).strip())


def build(echo_dir, with_voice=False):
    echo_dir = Path(echo_dir)
    manifest = json.loads((echo_dir / 'manifest.json').read_text(encoding='utf-8'))
    philosophy = (echo_dir / 'philosophy.md').read_text(encoding='utf-8') if (echo_dir / 'philosophy.md').exists() else ''
    principles = section(philosophy, 'Working principles')
    if not principles:
        raise ValueError('This echo has no "Working principles" section yet; update it before exporting a brief.')
    name = manifest['name']
    fictional = manifest.get('type') in ('custom', 'fusion')
    origin = (f'{name}, an invented character defined by its creator' if fictional
              else f"{name}'s public interviews, writing and documented decisions")
    rules, checks = principles_and_checks(principles)
    parts = [f'# Working like {name}', '',
             f'Apply these principles to your task. They are drawn from {origin}.', '',
             '## Principles', '', rules]
    if checks:
        parts += ['', '## Review checklist', ''] + [f'- [ ] {c}' for c in checks]
    questions = section(philosophy, 'Questions they ask')
    if questions:
        parts += ['', '## Questions to ask of the work', '', bullets(questions)]
    reject = section(philosophy, 'What they reject')
    if reject:
        parts += ['', '## Avoid', '', bullets(reject)]
    parts += ['', '## When principles conflict with the task', '',
              'Correctness, security and the task\'s explicit requirements win. Follow them, and say which principle you set aside and why.']
    if with_voice:
        psychology = (echo_dir / 'psychology.md').read_text(encoding='utf-8') if (echo_dir / 'psychology.md').exists() else ''
        voice = section(psychology, 'How they speak')
        if voice:
            parts += ['', '## Tone, when writing in their voice', '', bullets(voice)]
    sources = []
    if (echo_dir / 'sources.jsonl').exists():
        for line in (echo_dir / 'sources.jsonl').read_text(encoding='utf-8').splitlines():
            try:
                s = json.loads(line)
            except ValueError:
                continue
            ref = s.get('url') or s.get('locator')
            if ref:
                sources.append(f"- {s.get('title', ref)}: {ref}")
    if sources:
        parts += ['', '## Sources', ''] + sources
    text = '\n'.join(parts).rstrip() + '\n'
    # Links into the echo folder break once the brief is pasted elsewhere; keep their text only.
    return re.sub(r'\[([^\]]+)\]\((?!https?:)[^)]*\)', r'\1', text)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('echo', help='Path to the echo folder, e.g. echoes/<slug>')
    p.add_argument('--out', help='Output file (default: echo-briefs/<slug>.md next to the echoes folder)')
    p.add_argument('--with-voice', action='store_true', help='Include a tone section, for writing tasks in their voice')
    a = p.parse_args()
    echo_dir = Path(a.echo).resolve()
    out = Path(a.out) if a.out else echo_dir.parent.parent / 'echo-briefs' / f'{echo_dir.name}.md'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(echo_dir, a.with_voice), encoding='utf-8')
    print(json.dumps({'brief': str(out)}))


if __name__ == '__main__':
    main()
