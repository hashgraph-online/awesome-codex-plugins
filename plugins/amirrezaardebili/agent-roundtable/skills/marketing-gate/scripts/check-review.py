import json,sys
REQUIRED=('audience','objective','competitive_evidence','baseline','metric_definition','guardrail','experiment','privacy')
def check(d):
    if not isinstance(d,dict) or not isinstance(d.get('checks'),dict): return 2
    items=d['checks']; result=0
    for key in REQUIRED:
        row=items.get(key)
        if not isinstance(row,dict) or not isinstance(row.get('evidence'),str) or not row['evidence'].strip(): result=max(result,2); continue
        if row.get('status')=='hold': result=10
        elif row.get('status')!='pass': result=max(result,2)
    return result
if __name__=='__main__':
    try:
        raw=sys.stdin.buffer.read(262145)
        if len(raw)>262144: raise ValueError()
        code=check(json.loads(raw))
    except (ValueError,TypeError,UnicodeError,RecursionError): code=2
    print({0:'CHECKLIST COMPLETE (not independent verification or authorization)',2:'INCOMPLETE',10:'HOLD'}[code])
    sys.exit(code)
