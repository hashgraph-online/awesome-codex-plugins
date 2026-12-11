#!/usr/bin/env python3
"""Explicit multi-turn draft workflow. No NLU, research, automatic save or activation.
All commands receive the caller's actual user intent; an attestation is not proof
of truth. Requirements and draft records are private chat data, not source evidence.
"""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid
import library as lib

KINDS={'public','private','custom','fusion'}
BASIS={'public':'evidence','private':'evidence','custom':'fictional_authorship','fusion':'selected_traits'}

def nonempty(value,label):
    if not isinstance(value,str) or not value.strip():raise ValueError(label+' must record the actual request or review')
    return value.strip()

def paths(library,draft_root,session):
    library=Path(library).resolve();raw=Path(draft_root)
    if raw.is_symlink():raise ValueError('Draft root cannot be a symlink')
    root=raw.resolve();lib.safe_id(session)
    if root==library or library in root.parents or root in library.parents:
        raise ValueError('Private draft root must be outside the live library')
    folder=root/session
    if folder.is_symlink():raise ValueError('Session draft folder cannot be a symlink')
    return library,folder

def save(folder,record):
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,name=tempfile.mkstemp(dir=folder)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(record,f,indent=2);f.write('\n')
        os.replace(name,folder/'draft.json')
    finally:
        if os.path.exists(name):os.unlink(name)

@contextmanager
def locked(folder):
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    lock=folder/'.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    try:yield
    finally:lock.unlink(missing_ok=True)

def read(folder,library):
    p=folder/'draft.json'
    if not p.is_file():raise ValueError('No open draft. Use an explicit Create or Update request first; ordinary conversation never changes the saved echo.')
    record=json.loads(p.read_text(encoding='utf-8'))
    if record.get('session_id')!=folder.name or record.get('library')!=str(library):
        raise ValueError('Draft session/library identity mismatch; do not reuse another chat or library draft')
    return record

def ongoing(record):
    if record['status'] not in ('drafting','reviewed'):raise ValueError('Draft is '+record['status']+'; start an explicit new workflow if needed')

def inspect(library,draft_root,session):
    library,folder=paths(library,draft_root,session)
    return read(folder,library)

def begin(library,draft_root,session,action,persona_id,request,kind=None,name=None):
    library,folder=paths(library,draft_root,session);lib.safe_id(persona_id)
    nonempty(request,'Initial user request')
    if action not in ('create','update'):raise ValueError('Choose create or update')
    with locked(folder):
        if (folder/'draft.json').exists():
            previous=read(folder,library)
            if previous['status'] in ('drafting','reviewed','finalizing'):raise ValueError('A draft is already open; append, finalize or cancel it first')
            archive=folder/'archive';archive.mkdir(exist_ok=True)
            (archive/(previous['draft_id']+'.json')).write_text(json.dumps(previous,indent=2)+'\n',encoding='utf-8')
        target=library/persona_id
        if action=='update':
            manifest=lib.checked(target);kind=manifest['type'];name=manifest['name'];version=manifest['version'];base=lib.hashes(target)
        else:
            if target.exists():raise FileExistsError('Persona exists; enter an explicit Update workflow')
            if kind not in KINDS:raise ValueError('Resolve public/private/custom/fusion identity first')
            nonempty(name,'Resolved name');version=None;base=None
        record={'draft_id':uuid.uuid4().hex,'session_id':session,'library':str(library),'status':'drafting','action':action,'persona_id':persona_id,'name':name,'type':kind,'base_version':version,'base_hashes':base,'revision':1,'requirements':[{'text':request.strip(),'origin':'user_request'}],'interpretation':'','review':None,'activation_changed':False}
        save(folder,record);return record

def append(library,draft_root,session,request,interpretation=None):
    library,folder=paths(library,draft_root,session);nonempty(request,'User addition')
    with locked(folder):
        record=read(folder,library);ongoing(record)
        record['requirements'].append({'text':request.strip(),'origin':'user_request'})
        record['revision']+=1;record['status']='drafting';record['review']=None
        if interpretation is not None:record['interpretation']=nonempty(interpretation,'Evolving interpretation')
        save(folder,record);return record

def check_grounding(record,manifest,candidate,grounding):
    if not isinstance(grounding,dict):raise ValueError('An explicit grounding review is required')
    if grounding.get('basis')!=BASIS[record['type']]:raise ValueError('Wrong grounding basis for this echo type')
    nonempty(grounding.get('summary'),'Grounding summary')
    if grounding.get('unresolved_requests')!=[]:raise ValueError('Resolve unsupported/conflicting draft requests before finalization; unsupported real-person beliefs belong in a separate fictional fork')
    claims=[json.loads(line) for line in (candidate/'claims.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    if record['type'] in ('public','private'):
        reviews=grounding.get('claims')
        if not isinstance(reviews,dict) or set(reviews)!={c['id'] for c in claims}:
            raise ValueError('Real-person review must cover each evidence claim explicitly')
        permitted={'evidence_supported','attributed_unverified','bounded_inference'}
        if any(v not in permitted for v in reviews.values()):raise ValueError('Desired/authored traits cannot be saved as real-person beliefs')
        for c in claims:
            if c.get('category') in ('fictional','user_authored','desired_trait'):
                raise ValueError('Fictional desired traits require a separate fictional echo')
    # Fictional composition/source claims still pass the ordinary structural validator.
    return grounding

def review(library,draft_root,session,candidate,summary,grounding,source_scope_authorization=None):
    library,folder=paths(library,draft_root,session);candidate=Path(candidate).resolve()
    if candidate==library or library in candidate.parents or candidate==folder or folder in candidate.parents:
        raise ValueError('Prepare the candidate outside live library and session draft folder')
    manifest=lib.checked(candidate);nonempty(summary,'Ready-draft summary')
    with locked(folder):
        record=read(folder,library);ongoing(record)
        if (manifest['id'],manifest['name'],manifest['type'])!=(record['persona_id'],record['name'],record['type']):raise ValueError('Candidate identity differs from the exact draft target')
        expected=1 if record['action']=='create' else record['base_version']+1
        if manifest['version']!=expected:raise ValueError('Candidate version differs from draft base')
        check_grounding(record,manifest,candidate,grounding)
        authorization=nonempty(source_scope_authorization,'Scope authorization') if source_scope_authorization is not None else None
        stage=folder/'candidates'/uuid.uuid4().hex/record['persona_id'];stage.parent.mkdir(parents=True)
        shutil.copytree(candidate,stage);lib.checked(stage)
        record.update(status='reviewed',interpretation=summary.strip(),review={'revision':record['revision'],'candidate':str(stage),'hashes':lib.hashes(stage),'grounding':grounding,'source_scope_authorization':authorization})
        save(folder,record);return record

def finalize(library,draft_root,session,completion_request,after='none'):
    library,folder=paths(library,draft_root,session);nonempty(completion_request,'Explicit user completion intent')
    if after not in ('none','talk','adopt'):raise ValueError('Choose none/talk/adopt as the separately requested next action')
    with locked(folder):
        record=read(folder,library)
        if record['status']=='committed':raise ValueError('Already committed; do not repeat publication')
        if record['status']!='reviewed':raise ValueError('A reviewed ready draft and explicit completion intent are required; additional messages or elapsed time never finalize it')
        rev=record['review']
        if rev['revision']!=record['revision']:raise ValueError('Requirements changed; review again')
        candidate=Path(rev['candidate'])
        if not candidate.is_relative_to(folder/'candidates'):raise ValueError('Invalid staged candidate path')
        if lib.hashes(candidate)!=rev['hashes']:raise ValueError('Reviewed candidate changed; review again')
        target=library/record['persona_id']
        if record['action']=='update' and lib.hashes(target)!=record['base_hashes']:raise ValueError('Saved echo changed since draft began; rebase/review explicitly before committing')
        if record['action']=='create' and target.exists():raise FileExistsError('Target appeared while drafting; no overwrite')
        if record['action']=='create' and after=='adopt':raise ValueError('A new creation can request talk, not adoption of a previous active version')
        if record['action']=='update' and after=='talk':after='adopt'
        record['completion_request']=completion_request.strip();record['requested_after']=after
        record['status']='finalizing';save(folder,record)
        try:
            result=lib.publish(library,candidate,record['action'],allow_scope_change=bool(rev['source_scope_authorization']),expected_hashes=record['base_hashes'])
        except BaseException as error:
            record['status']='reviewed';record['last_failure']=str(error);save(folder,record);raise
        record.update(status='committed',result=result)
        try:save(folder,record)
        except BaseException as error:
            raise RuntimeError('Publication succeeded but draft receipt could not be saved. Inspect the live target before retrying; no activation occurred.') from error
        return {'result':result,'requested_after':after,'activation_changed':False,'next_step':'Only after successful commit, fulfill the explicitly requested talk/adopt action through normal state validation.' if after!='none' else 'Saved; no activation or adoption requested.'}

def cancel(library,draft_root,session,request):
    library,folder=paths(library,draft_root,session);nonempty(request,'Cancellation request')
    with locked(folder):
        record=read(folder,library);ongoing(record);record.update(status='cancelled',cancellation_request=request.strip());save(folder,record);return {'status':'cancelled','live_library_changed':False,'activation_changed':False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--library',required=True,type=Path);p.add_argument('--draft-root',required=True,type=Path);p.add_argument('--session',required=True)
    sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('begin');b.add_argument('--action',required=True,choices=['create','update']);b.add_argument('--id',required=True);b.add_argument('--type',choices=sorted(KINDS));b.add_argument('--name');b.add_argument('--request',required=True)
    a=sub.add_parser('append');a.add_argument('--request',required=True);a.add_argument('--interpretation')
    sub.add_parser('inspect')
    r=sub.add_parser('review');r.add_argument('--candidate',required=True,type=Path);r.add_argument('--summary',required=True);r.add_argument('--grounding-review',required=True,type=Path);r.add_argument('--source-scope-authorization')
    f=sub.add_parser('finalize');f.add_argument('--completion-request',required=True);f.add_argument('--after',choices=['none','talk','adopt'],default='none')
    c=sub.add_parser('cancel');c.add_argument('--request',required=True)
    x=p.parse_args();base=(x.library,x.draft_root,x.session)
    if x.command=='begin':result=begin(*base,x.action,x.id,x.request,x.type,x.name)
    elif x.command=='append':result=append(*base,x.request,x.interpretation)
    elif x.command=='inspect':result=inspect(*base)
    elif x.command=='review':result=review(*base,x.candidate,x.summary,json.loads(x.grounding_review.read_text(encoding='utf-8')),x.source_scope_authorization)
    elif x.command=='finalize':result=finalize(*base,x.completion_request,x.after)
    else:result=cancel(*base,x.request)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
