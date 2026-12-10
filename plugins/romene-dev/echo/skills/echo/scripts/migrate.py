#!/usr/bin/env python3
"""Prepare a schema-2 draft for review; never publish, research or activate it.
Then validate and explicitly publish with library.py update. Old pinned versions
remain readable; install the compatible skill before adopting a migrated profile.
"""
import argparse
import datetime
import json
from pathlib import Path
import re
import shutil
from library import checked, hashes
from validate_library import validate, schema_version, history_path


def prepare(source, draft, domain='general'):
    source=Path(source);draft=Path(draft)
    if source.is_symlink() or draft.is_symlink():raise ValueError('Symlink roots are not supported')
    source=source.resolve();draft=draft.resolve()
    m=checked(source)
    if schema_version(m)!=1:raise ValueError('Only legacy schema 1 needs this migration; current schema 2 is already supported')
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,100}',domain):raise ValueError('Use a safe domain slug')
    if draft.name!=m['id']:raise ValueError('Draft folder must use the exact echo ID')
    if draft.exists():raise FileExistsError('Draft already exists; preserve it and choose a new staging parent')
    if source.parent==draft or source.parent in draft.parents or draft in source.parents:
        raise ValueError('Prepare migration outside the live library')
    before=hashes(source)
    draft.mkdir(parents=True)
    try:
        legacy=draft/'.internal/legacy';legacy.parent.mkdir()
        shutil.copytree(source,legacy)
        sources=[json.loads(line) for line in (source/'sources.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
        for s in sources:
            destination=Path('evidences')/domain/(s['id']+'.md')
            # IDs originally used as evidence filenames must remain safe paths.
            if Path(s['id']).name!=s['id'] or s['id'] in ('.','..'):raise ValueError('Unsafe source ID')
            (draft/destination).parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source/'evidence'/(s['id']+'.md'),draft/destination)
            s['evidence_path']=destination.as_posix()
            s.setdefault('author',None)
            s.setdefault('target_attribution','Attribution requires source review; legacy claims retain their original categories.')
            s.setdefault('account_type','unknown')
            s.setdefault('context','Legacy source context and original claim locators retained; review attribution before strengthening claims.')
        (draft/'evidences'/domain).mkdir(parents=True,exist_ok=True)
        (draft/'sources.jsonl').write_text(''.join(json.dumps(s,ensure_ascii=False)+'\n' for s in sources),encoding='utf-8')
        shutil.copy2(source/'claims.jsonl',draft/'claims.jsonl')
        m.update(schema_version=2,version=m['version']+1)
        (draft/'manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        navigation='\n'.join(f'- [{s["id"]}: {s["title"]}]({s["evidence_path"]})' for s in sources)
        (draft/'philosophy.md').write_text('# Philosophy\n\nAI simulation, not the person. Migrated evidence awaits concise review into documented values and reasoning; no new beliefs inferred by migration. Existing claims retain IDs, dates, context and uncertainty in claims.jsonl.\n\n'+navigation+'\n',encoding='utf-8')
        (draft/'psychology.md').write_text('# Psychology\n\nNo clinical or hidden-state assessment. Review only sourced behavioral/decision patterns, keeping statements distinct from observed conduct. Migration adds no psychological inference.\n',encoding='utf-8')
        (draft/'emotions.md').write_text('# Emotions\n\nUnknown unless established by attributed evidence. Distinguish self-description, third-party report and cautious contextual inference; no inner-state inference from portraits. Migration adds no emotional claims.\n',encoding='utf-8')
        (draft/'experiences.md').write_text('# Experiences\n\nCompact source navigation for review, not a complete life account. Detailed events, work and communication belong under evidences, with dates and account attribution.\n\n'+navigation+'\n',encoding='utf-8')
        if (source/'composition.md').exists():shutil.copy2(source/'composition.md',draft/'.internal/composition.md')
        audit=history_path(source,json.loads((source/'manifest.json').read_text(encoding='utf-8'))).read_text(encoding='utf-8')
        (draft/'.internal/changes.md').write_text(audit+'\nSchema 2 draft prepared '+datetime.datetime.now(datetime.timezone.utc).date().isoformat()+': original profile preserved under .internal/legacy; original machine claims unchanged; attribution defaults unknown pending review. Explicit publication/adoption still required.\n',encoding='utf-8')
        (draft/'.internal/migration.json').write_text(json.dumps({'from_schema':1,'to_schema':2,'from_version':m['version']-1,'to_version':m['version'],'original_hashes':before,'source_records_preserved':'legacy/sources.jsonl','claims_unchanged':True},indent=2)+'\n',encoding='utf-8')
        errors=validate(draft)
        if errors:raise ValueError('Migration draft requires repair before publication: '+'; '.join(errors))
        if hashes(source)!=before:raise RuntimeError('Source changed during draft preparation')
        return {'draft':str(draft),'schema_version':2,'version':m['version'],'published':False,'activation_changed':False,'review_required':True}
    except BaseException:
        # Only this newly created staging folder is removed. Live data is never touched.
        shutil.rmtree(draft)
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True,type=Path)
    parser.add_argument('--draft',required=True,type=Path)
    parser.add_argument('--domain',default='general')
    args=parser.parse_args()
    print(json.dumps(prepare(args.source,args.draft,args.domain),indent=2))

if __name__=='__main__':main()
