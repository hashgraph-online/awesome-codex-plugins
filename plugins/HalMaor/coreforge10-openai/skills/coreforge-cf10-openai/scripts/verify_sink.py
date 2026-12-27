#!/usr/bin/env python3
"""Read-only streaming JSONL receipt/shape verifier; no external dependencies."""
import argparse,hashlib,json,sys

def verify(path,expected_rows,expected_sha,required,unique_key,list_fields):
    h=hashlib.sha256();count=0;seen=set();errors=[];error_count=0
    def record_error(message):
        nonlocal error_count
        error_count+=1
        if len(errors)<10:errors.append(message)
    with open(path,'rb') as f:
        for line in f:
            h.update(line)
            if not line.strip():continue
            count+=1
            try:row=json.loads(line)
            except ValueError:
                record_error('invalid_json_line:'+str(count));continue
            if not isinstance(row,dict):
                record_error('non_object_line:'+str(count));continue
            if any(k not in row for k in required):record_error('missing_required_key:'+str(count))
            if any(not isinstance(row.get(k),list) or any(not isinstance(v,str) for v in row[k]) for k in list_fields):
                record_error('invalid_list_field:'+str(count))
            if unique_key:
                value=row.get(unique_key)
                if not isinstance(value,str) or not value:record_error('invalid_unique_key:'+str(count))
                elif value in seen:record_error('duplicate_unique_key:'+str(count))
                else:seen.add(value)
    digest=h.hexdigest()
    if count!=expected_rows:record_error('row_count_mismatch')
    if digest!=expected_sha:record_error('sha256_mismatch')
    return {'ok':error_count==0,'row_count':count,'sha256':digest,'required_fields_checked':required,'unique_key_checked':unique_key,'errors_count':error_count,'errors_preview':errors[:10]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path',required=True);p.add_argument('--rows',required=True,type=int)
    p.add_argument('--sha256',required=True);p.add_argument('--required',nargs='*',default=[])
    p.add_argument('--unique-key');p.add_argument('--list-fields',nargs='*',default=[])
    a=p.parse_args()
    try:r=verify(a.path,a.rows,a.sha256,a.required,a.unique_key,a.list_fields)
    except OSError as e:r={'ok':False,'error':str(e)}
    print(json.dumps(r,separators=(',',':')));return 0 if r['ok'] else 1
if __name__=='__main__':raise SystemExit(main())
