#!/usr/bin/env python3
"""Publish validated drafts and version, recoverably delete or restore exactly one echo.
No model calls, source research, automatic activation or permanent deletion.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import uuid
from validate_library import validate, schema_version, history_path

def safe_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,100}',value):
        raise ValueError('Use an exact safe echo ID')
    return value

def hashes(root):
    result={}
    for p in sorted(Path(root).rglob('*')):
        if p.is_symlink():raise ValueError('Draft/library symlinks are not supported')
        if p.is_file():result[p.relative_to(root).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return result

def checked(root):
    root=Path(root)
    if root.is_symlink():raise ValueError('Persona root must be a real directory')
    hashes(root)
    errors=validate(root)
    if errors:raise ValueError('Invalid echo: '+'; '.join(errors))
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    safe_id(manifest['id'])
    if type(manifest['version']) is not int or manifest['version']<1:raise ValueError('Version must be a positive integer')
    return manifest

@contextmanager
def lock(library):
    library.mkdir(parents=True,exist_ok=True)
    path=library/'.mutation.lock'
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        os.write(fd,b'Persona mutation in progress. Do not remove while running.\n');os.close(fd)
        yield
    finally:
        path.unlink(missing_ok=True)

def publish(library,draft,action,allow_scope_change=False,expected_hashes=None):
    library=Path(library).resolve();draft=Path(draft).resolve()
    if action not in ('create','update'):raise ValueError('Choose create or update')
    if draft==library or library in draft.parents or draft in library.parents:
        raise ValueError('Prepare drafts outside the live library')
    candidate=checked(draft);persona_id=candidate['id'];target=library/persona_id
    with lock(library):
        old=None
        if expected_hashes is not None and (not target.exists() or hashes(target)!=expected_hashes):
            raise ValueError('Saved echo changed since draft began; rebase and review explicitly')
        if action=='create':
            if target.exists():raise FileExistsError('Persona already exists; use explicit update')
            if candidate['version']!=1:raise ValueError('A new echo starts at version 1')
        else:
            old=checked(target)
            if candidate['version']!=old['version']+1:raise ValueError('Update must increment exactly one version')
            if candidate['type']!=old['type'] or candidate['name']!=old['name']:
                raise ValueError('Identity/type changes belong in a distinct echo, not an evidence update')
            before_scope=(old.get('source_policy'),set(old.get('allowed_sources',[])))
            after_scope=(candidate.get('source_policy'),set(candidate.get('allowed_sources',[])))
            if before_scope!=after_scope and not allow_scope_change:
                raise ValueError('Source scope changed; requires explicit user authorization before allow-scope-change')
            if schema_version(candidate)<schema_version(old):
                raise ValueError('Schema downgrade is not supported; retain the current schema')
            previous=history_path(target,old).read_text(encoding='utf-8');updated=history_path(draft,candidate).read_text(encoding='utf-8')
            if not updated.startswith(previous) or len(updated)<=len(previous):
                raise ValueError('Update must retain and extend the change history')
        work=library/'.transactions'/uuid.uuid4().hex
        stage=work/'candidate'/persona_id;stage.parent.mkdir(parents=True)
        preserve_work=False
        try:
            shutil.copytree(draft,stage);checked(stage)
            snapshot=None
            if old:
                snapshot=library/'.versions'/persona_id/str(old['version'])
                if snapshot.exists():
                    if hashes(snapshot)!=hashes(target):raise ValueError('Existing immutable snapshot differs from current version')
                else:
                    snapshot_stage=work/'snapshot'/persona_id;snapshot_stage.parent.mkdir()
                    shutil.copytree(target,snapshot_stage);checked(snapshot_stage)
                    if hashes(snapshot_stage)!=hashes(target):raise ValueError('Snapshot verification failed')
                    snapshot.parent.mkdir(parents=True,exist_ok=True)
                    os.rename(snapshot_stage,snapshot)
                backup=work/'previous'/persona_id;backup.parent.mkdir()
                (work/'recovery.json').write_text(json.dumps({'target':str(target),'backup':str(backup),'snapshot':str(snapshot)},indent=2)+'\n',encoding='utf-8')
                os.rename(target,backup)
                try:
                    os.rename(stage,target)
                except BaseException:
                    try:os.rename(backup,target)
                    except BaseException:
                        preserve_work=True
                        raise RuntimeError(f'Could not restore live folder; recoverable copies retained at {backup} and {snapshot}')
                    raise
            else:
                os.rename(stage,target)
            return {'action':action,'id':persona_id,'version':candidate['version'],'path':str(target),'previous_snapshot':str(snapshot) if snapshot else None,'activation_changed':False}
        finally:
            if not preserve_work:shutil.rmtree(work,ignore_errors=True)

def active_elsewhere(state_dir,persona_id,current_session=None):
    """Chat sessions (other than this one) whose saved state has this echo active."""
    found=[]
    for p in sorted(Path(state_dir).glob('*.json')) if state_dir and Path(state_dir).is_dir() else []:
        try:state=json.loads(p.read_text(encoding='utf-8'))
        except (OSError,ValueError):continue
        if (state.get('active') or {}).get('id')==persona_id and p.stem!=current_session:found.append(p.stem)
    return found

def delete(library,persona_id,state_dir=None,session=None,confirm_active=False):
    library=Path(library).resolve();persona_id=safe_id(persona_id);target=library/persona_id
    others=active_elsewhere(state_dir,persona_id,session)
    if others and not confirm_active:
        return {'action':'confirm_needed','id':persona_id,'active_in_other_chats':len(others),
                'next_step':'Ask once: "[Name] is active in another chat. Delete it anyway?" Rerun with --confirm-active only after yes.'}
    with lock(library):
        manifest=checked(target)
        trash=library/'.trash'/f'{persona_id}-{uuid.uuid4().hex}'
        trash.parent.mkdir(parents=True,exist_ok=True)
        os.rename(target,trash)
        return {'action':'delete','id':persona_id,'version':manifest['version'],'recoverable_path':str(trash),'snapshots_preserved':True,'session_files_changed':False}

def restore(library,persona_id):
    """Move the most recently deleted copy of an echo back into the library."""
    library=Path(library).resolve();persona_id=safe_id(persona_id);target=library/persona_id
    with lock(library):
        if target.exists():raise ValueError('An echo with this ID already exists; nothing restored')
        copies=sorted((p for p in (library/'.trash').glob(f'{persona_id}-*') if p.is_dir()),key=lambda p:p.stat().st_mtime) if (library/'.trash').is_dir() else []
        if not copies:raise ValueError('No deleted copy of this echo was found')
        latest=copies[-1]
        os.rename(latest,target)
        try:manifest=checked(target)
        except Exception:
            os.rename(target,latest)  # leave the deleted copy untouched if it no longer validates
            raise
        return {'action':'restore','id':persona_id,'version':manifest['version'],'path':str(target),'activation_changed':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library',required=True,type=Path)
    parser.add_argument('action',choices=['create','update','delete','restore'])
    parser.add_argument('--draft',type=Path)
    parser.add_argument('--id')
    parser.add_argument('--state-dir',type=Path,help='chat-state/, so delete can warn when another chat is using the echo')
    parser.add_argument('--session',help='This chat\'s session ID (excluded from the other-chat check)')
    parser.add_argument('--confirm-active',action='store_true',help='Delete even though another chat has it active (after the user said yes)')
    parser.add_argument('--allow-scope-change',action='store_true',help='Only after actual explicit source-scope authorization, not as a permission substitute')
    args=parser.parse_args()
    if args.action in ('delete','restore'):
        if not args.id:parser.error(f'--id required for {args.action}')
        result=delete(args.library,args.id,args.state_dir,args.session,args.confirm_active) if args.action=='delete' else restore(args.library,args.id)
    else:
        if not args.draft:parser.error('--draft required for create/update')
        result=publish(args.library,args.draft,args.action,args.allow_scope_change)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
