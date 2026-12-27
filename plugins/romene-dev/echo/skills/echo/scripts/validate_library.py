#!/usr/bin/env python3
"""Validate supported profile schemas and provenance links, not source truth."""
import datetime, json, re, sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


def schema_version(manifest):
    return manifest.get('schema_version', 1)


def validate_knowledge(manifest):
    """Optional on legacy profiles; presence must be a complete, honest scope record."""
    if 'knowledge' not in manifest:return []
    value=manifest['knowledge'];errors=[]
    if not isinstance(value,dict):return ['Manifest knowledge must be an object']
    if value.get('default_mode') not in ('their_world','modernized'):
        errors.append('Invalid knowledge.default_mode')
    if 'as_of' not in value:
        errors.append('Knowledge requires as_of (ISO date or null when unknown)')
    elif value['as_of'] is not None:
        try:
            if not isinstance(value['as_of'],str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',value['as_of']):raise ValueError()
            datetime.date.fromisoformat(value['as_of'])
        except (ValueError,TypeError):errors.append('Invalid knowledge.as_of ISO date')
    if not isinstance(value.get('cutoff_basis'),str) or not value['cutoff_basis'].strip():
        errors.append('Knowledge requires cutoff_basis')
    if 'subject_status' in value and value['subject_status'] not in ('living','historical','fictional','unknown'):
        errors.append('Invalid knowledge.subject_status')
    if 'event_cutoff_notes' in value and not isinstance(value['event_cutoff_notes'],str):
        errors.append('knowledge.event_cutoff_notes must be text')
    return errors


def history_path(root, manifest):
    return root / ('.internal/changes.md' if schema_version(manifest) == 2 else 'history/changes.md')


def local_target(root, parent, raw):
    raw=unquote(raw.split('#',1)[0])
    if not raw:return None
    target=(parent/raw).resolve()
    if not target.is_relative_to(root.resolve()):raise ValueError('Local link escapes echo: '+raw)
    return target


def validate(root, expected_id=None):
    root=Path(root);errors=[]
    try:
        m=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    except (OSError,ValueError) as e:return ['Cannot read manifest: '+str(e)]
    errors.extend(validate_knowledge(m))
    schema=schema_version(m)
    if type(schema) is not int or schema not in (1,2):
        return [f'Unsupported schema_version {schema!r}; update the skill or deliberately migrate with a compatible tool.']
    required=['manifest.json','sources.jsonl','claims.jsonl']
    if schema==1:required+=['overview.md','timeline.md','topics/index.md','periods/index.md','history/changes.md']
    else:required+=['philosophy.md','psychology.md','emotions.md','experiences.md','.internal/changes.md']
    for item in required:
        if not (root/item).is_file():errors.append('Missing '+item)
    if schema==2:
        for item in ('evidences',):
            if not (root/item).is_dir():errors.append('Missing directory '+item)
        for item in ('history','periods','topics','timeline.md','evidence','overview.md','experiences','work','composition.md'):
            if (root/item).exists():errors.append('Legacy human-facing path in schema 2: '+item)
        primary={'philosophy.md','psychology.md','emotions.md','experiences.md'}
        for item in root.glob('*.md'):
            if item.name not in primary:errors.append('Unexpected primary Markdown file in schema 2: '+item.name)
        for item in root.iterdir():
            if item.is_dir() and not item.name.startswith('.') and item.name!='evidences':
                errors.append('Unexpected human-facing directory in schema 2: '+item.name)
    if errors:return errors
    try:
        for key in ('id','name','type','version','source_policy','coverage'):
            if key not in m:errors.append('Manifest missing '+key)
        composition='.internal/composition.md' if schema==2 else 'composition.md'
        if m.get('type') in ('custom','fusion') and not (root/composition).is_file():
            errors.append('Missing '+composition+' for custom/fusion')
        if m.get('id')!=(expected_id or root.name):errors.append('Manifest ID differs from folder')
        if type(m.get('version')) is not int or m['version']<1:errors.append('Invalid version')
        sources=[json.loads(x) for x in (root/'sources.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
        claims=[json.loads(x) for x in (root/'claims.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
        ids={s['id'] for s in sources}
        if len(ids)!=len(sources):errors.append('Duplicate source IDs')
        if len({c['id'] for c in claims})!=len(claims):errors.append('Duplicate claim IDs')
        for s in sources:
            for k in ('id','title','date','retrieved_at','independence_chain'):
                if k not in s:errors.append(f"Source {s.get('id')} missing {k}")
            if not any(isinstance(s.get(k),str) and s[k].strip() for k in ('url','locator')):
                errors.append(f"Source {s.get('id')} requires url or locator")
            if schema==1:
                if not (root/'evidence'/(s['id']+'.md')).is_file():errors.append('Missing evidence '+s['id'])
            else:
                for k in ('evidence_path','author','target_attribution','account_type','context'):
                    if k not in s:errors.append(f"Source {s.get('id')} missing {k}")
                if s.get('account_type') not in ('self_statement','third_party','observed_record','unknown'):
                    errors.append('Invalid source account_type '+s['id'])
                path=s.get('evidence_path','')
                if not isinstance(path,str) or len(Path(path).parts)<3 or Path(path).parts[0]!='evidences' or Path(path).suffix!='.md':
                    errors.append('Invalid evidence_path '+s['id'])
                else:
                    try:
                        target=local_target(root,root,path)
                        if target is None or not target.is_file():errors.append('Missing evidence '+s['id'])
                    except ValueError as e:errors.append(str(e))
                for k in ('target_attribution','context'):
                    if not isinstance(s.get(k),str) or not s[k].strip():errors.append(f'Source {s["id"]} requires nonempty {k}')
        for c in claims:
            for k in ('id','text','subject','topic','source_ids','locator','date','retrieved_at','category','confidence_rationale','conflicts','period'):
                if k not in c:errors.append(f"Claim {c.get('id')} missing {k}")
            if not c.get('source_ids'):errors.append('Unbacked claim '+c['id'])
            for source_id in c.get('source_ids',[]):
                if source_id not in ids:errors.append(f"Unknown source {source_id} in {c['id']}")
        if m.get('source_policy')=='supplied-only':
            if not m.get('allowed_sources'):errors.append('Supplied-only requires allowed_sources')
            for s in sources:
                if not any(s.get(k) in m.get('allowed_sources',[]) for k in ('id','url','locator') if s.get(k)):
                    errors.append('Source outside allowlist '+s['id'])
        if schema==2:
            for p in root.rglob('*.md'):
                if '.internal' in p.relative_to(root).parts and p!=root/'.internal/composition.md':continue
                for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
                    if urlsplit(link).scheme or link.startswith('#'):continue
                    try:
                        target=local_target(root,p.parent,link)
                        if target is not None and not target.exists():errors.append(f'Broken local link in {p.relative_to(root)}: {link}')
                    except ValueError as e:errors.append(str(e))
    except (OSError,ValueError,KeyError,TypeError) as e:errors.append(str(e))
    return errors

if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] in ('-h','--help'):
        print('usage: validate_library.py <library-folder-or-echo-folder>');sys.exit(0 if len(sys.argv)==2 else 2)
    base=Path(sys.argv[1])
    if not base.is_dir():print(json.dumps({str(base):['Folder not found']},indent=2));sys.exit(1)
    roots=[base] if (base/'manifest.json').exists() else sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith('.'))
    results={str(p):validate(p) for p in roots}
    print(json.dumps(results,indent=2))
    sys.exit(1 if not roots or any(results.values()) else 0)
