import json, sys
REQUIRED = {'design': ['model', 'constraints', 'ownership', 'workload'], 'query': ['plan', 'baseline', 'regression', 'index_tradeoff'], 'migration': ['compatibility', 'lock_budget', 'recovery', 'rehearsal'], 'reliability': ['rpo_rto', 'restore', 'capacity', 'monitoring'], 'security': ['tenant_isolation', 'least_privilege', 'parameter_binding', 'privacy']}
def evaluate(doc):
    if not isinstance(doc,dict) or any(not isinstance(doc.get(x),str) or not doc[x].strip() for x in ('engine','version','scope')):
        return 2,'INCOMPLETE: engine, version, scope required'
    kinds, checks = doc.get('kinds'), doc.get('checks')
    if not isinstance(kinds,list) or not kinds or any(not isinstance(x,str) or x not in REQUIRED for x in kinds) or not isinstance(checks,dict):
        return 2,'INCOMPLETE: invalid kinds or checks'
    expected = sorted({c for kind in kinds for c in REQUIRED[kind]})
    hold=[]; missing=[]
    for c in expected:
        entry=checks.get(c)
        if not isinstance(entry,dict) or not isinstance(entry.get('evidence'),str) or not entry['evidence'].strip() or entry.get('status') not in ('pass','hold','unknown'):
            missing.append(c)
        elif entry['status']=='hold':hold.append(c)
        elif entry['status']=='unknown':missing.append(c)
    if hold: return 10,'HOLD: '+', '.join(hold)+('; incomplete: '+', '.join(missing) if missing else '')
    if missing: return 2,'INCOMPLETE: '+', '.join(missing)
    return 0,'CHECKLIST COMPLETE: not verification or release approval'
def main():
    try:
        raw=sys.stdin.buffer.read(262145)
        if len(raw)>262144: raise ValueError()
        doc=json.loads(raw)
        code,message=evaluate(doc)
    except (ValueError,TypeError,UnicodeError,RecursionError):
        code,message=2,'INCOMPLETE: invalid or oversized input'
    print(message)
    return code
if __name__=='__main__': sys.exit(main())
