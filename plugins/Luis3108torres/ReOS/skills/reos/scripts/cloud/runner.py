"""Run on an isolated Codemagic or GitHub Actions macOS worker. Uses a disposable iPhone Simulator."""
import json, os, re, sys, time, hashlib, subprocess, plistlib, zipfile, tempfile
from pathlib import Path

def run(*cmd, timeout=230):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=timeout, text=True, errors='replace')
    if p.returncode:
        print('Erro em',cmd[0],cmd[1],p.returncode,flush=True)
        raise RuntimeError('comando falhou: ' + cmd[0])
    return p.stdout.strip()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def slug(s):
    if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,70}',s): raise ValueError('ID inválido')
    return s

def observe(ad,bundle,expected,img):
    """Retry a read, never an action. Do not reuse files left by a failed call."""
    def snapshot():
        tree=ad('snapshot','--force-full','--timeout','120000')
        if 'App: '+bundle not in tree.splitlines():
            raise ValueError('A árvore não confirma o app deste passo')
        return tree
    def matches(tree):
        return any(expected in l and re.match(r'^\s*@e[0-9]+',l) for l in tree.splitlines())
    for attempt in range(2):
        try:
            tree=snapshot()
            if not matches(tree):
                ad('wait','text',expected,'45000')
                tree=snapshot()
            if not matches(tree): raise ValueError('Texto não confirmado na árvore')
            with tempfile.TemporaryDirectory(dir=img.parent) as work:
                capture=(Path(work)/'screen.png').resolve()
                ad('screenshot',str(capture))
                if not capture.is_file() or capture.stat().st_size>40*1024*1024:
                    raise RuntimeError('Captura ausente ou acima do limite')
                with capture.open('rb') as f:
                    if f.read(8)!=b'\x89PNG\r\n\x1a\n': raise RuntimeError('Captura inválida')
                capture.replace(img)
            return tree,attempt+1
        except (RuntimeError,subprocess.TimeoutExpired):
            if attempt: raise
            print('Repetindo apenas a leitura de',img.stem,flush=True)

def worker(env,commit):
    """Do not relabel jobs. A GitHub attempt has its own evidence identity."""
    cm=env.get('CM_BUILD_ID')
    gh=env.get('GITHUB_ACTIONS')=='true'
    if cm and gh: raise ValueError('Origem ambígua. Separe os provedores de CI.')
    if cm:
        if cm.startswith('github:'): raise ValueError('Identificador Codemagic reservado')
        return 'codemagic-simulator',cm
    if gh:
        rid,attempt,job=(env.get(k,'') for k in ('GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT','GITHUB_JOB'))
        if env.get('GITHUB_SHA')!=commit:
            raise ValueError('O checkout diverge do SHA do GitHub Actions.')
        if not (re.fullmatch('[1-9][0-9]*',rid) and re.fullmatch('[1-9][0-9]*',attempt)
                and re.fullmatch('[A-Za-z_][A-Za-z_0-9-]*',job)):
            raise ValueError('Identidade de execução do GitHub Actions incompleta.')
        return 'github-actions-simulator',f'github:{rid}:{attempt}:{job}'
    raise ValueError('Execute em um worker macOS do Codemagic ou GitHub Actions.')

def main():
    commit=run('git','rev-parse','HEAD')
    origin,build_id=worker(os.environ,commit)
    print('ReOS origem',origin,'build_id',build_id,'commit',commit,flush=True)
    path=Path(sys.argv[1])
    plan=json.loads(path.read_text())
    out=Path('build/reos-evidence')
    out.mkdir(parents=True, exist_ok=False)
    rows=[]
    data={'schema':2, 'origin':origin,'build_id':build_id,
          'commit':commit, 'plan_sha256':sha(path),
          'agent_device':run('agent-device','--version'), 'results':rows}
    (out/'flows.json').write_bytes(path.read_bytes())
    try:
        sims=json.loads(run('xcrun','simctl','list','devices','available','-j'))['devices']
        phones=[(rt,d) for rt,ds in sims.items() if '.iOS-' in rt for d in ds if d['name'].startswith('iPhone')]
        rt,dev=max(phones,key=lambda p:(p[1]['name']=='iPhone 17', 'Duo' not in p[1]['name'], tuple(int(x) for x in re.findall(r'\d+',p[0])[:2]),p[1]['name'].endswith('Pro')))
        uid=dev['udid']
        data.update(device=dev['name'],runtime=rt)
        print('ReOS',data['agent_device'],rt,dev['name'],data['commit'],flush=True)
        print('Preparando runner de testes',flush=True)
        print(run('agent-device','prepare','ios-runner','--build-only','--platform','ios','--timeout','180000',timeout=220)[-300:],flush=True)
        if dev['state']!='Booted': run('xcrun','simctl','boot',uid)
        run('xcrun','simctl','bootstatus',uid,'-b',timeout=220)
        used=set()
        for flow in plan['flows']:
            fid=slug(flow['flow_id'])
            app=Path(flow['app'])
            info=plistlib.loads((app/'Info.plist').read_bytes())
            bundle=info['CFBundleIdentifier']
            if bundle!=flow['bundle_id'] or 'iPhoneSimulator' not in info['CFBundleSupportedPlatforms']:
                raise ValueError('destino ou identificador incompatível')
            binary=sha(app/info['CFBundleExecutable'])
            run('xcrun','simctl','install',uid,str(app))
            def ad(*a):
                print('Agent Device',a[0],flush=True)
                return run('agent-device','--session','reos-'+fid,*a)
            try:
                print('Abrindo',bundle,flush=True)
                # Cold simulator and XCTest startup can outlive a normal text wait.
                # Retry only the initial connection, never replay a user action.
                for attempt in range(2):
                    try:
                        ad('open',bundle,'--platform','ios','--udid',uid,'--timeout','180000')
                        first=ad('snapshot','--force-full','--timeout','120000')
                        if 'App: '+bundle not in first.splitlines():
                            raise RuntimeError('initial snapshot unavailable')
                        break
                    except (RuntimeError,subprocess.TimeoutExpired):
                        if attempt: raise
                        print('Reabrindo apenas a sessão inicial',fid,flush=True)
                        try: ad('close')
                        except Exception: pass
                for step in flow['steps']:
                    key=slug(step['requirement_id'])
                    if key in used: raise ValueError('ID repetido')
                    used.add(key)
                    row={k:step[k] for k in ['requirement_id','screen_id','state_id','expect']}
                    row.update(flow_id=fid, bundle_id=bundle, version=info['CFBundleShortVersionString'],
                               build=info['CFBundleVersion'], executable_sha256=binary, status='failed')
                    rows.append(row)
                    press=step.get('press')
                    print('Verificando',key,flush=True)
                    if press:
                        if press.startswith('-'): raise ValueError('seletor inválido')
                        ad('press',press,'--settle')
                    expected=step['expect']
                    if not expected or expected.startswith('-'): raise ValueError('expect inválido')
                    img=out/(key+'.png')
                    ax=out/(key+'.txt')
                    tree,attempts=observe(ad,bundle,expected,img)
                    ax.write_text(tree)
                    row.update(status='passed',read_attempts=attempts,png_sha256=sha(img),ax_sha256=sha(ax),captured_at=time.time())
                    print('PASS',fid,key,flush=True)
            except Exception as exc:
                print('FAIL',fid,type(exc).__name__,str(exc)[:150] if type(exc) in (RuntimeError,ValueError) else '',flush=True)
                data.setdefault('failed_flows',[]).append(fid)
            finally:
                try: ad('close')
                except Exception: print('Sessão já indisponível',fid,flush=True)
        if data.get('failed_flows') or not rows: raise ValueError('fluxos incompletos')
        planned=[s['requirement_id'] for f in plan['flows'] for s in f['steps']]
        if [r['requirement_id'] for r in rows]!=planned or not all(r['status']=='passed' for r in rows):
            raise ValueError('faltam estados')
        data['complete']=True
    finally:
        (out/'run.json').write_text(json.dumps(data,indent=2))
        with zipfile.ZipFile('build/reos-evidence.zip','x',zipfile.ZIP_DEFLATED) as z:
            for file in sorted(out.iterdir()): z.write(file,file.name)
        print('ReOS SHA256',sha(Path('build/reos-evidence.zip')),flush=True)

if __name__=='__main__': main()
