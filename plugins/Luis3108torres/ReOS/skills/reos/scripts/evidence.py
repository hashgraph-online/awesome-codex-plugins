"""Proof-aware reporting. No CSV checkbox grants verified coverage."""
from pathlib import Path
import csv, json, zipfile, sys, math, re, io, struct, zlib
from apple import archive, digest, file_hash, MIB
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'replica-diff'))
import imgdiff

ID=re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,70}')
def check(ok,why):
    if not ok: raise ValueError(why)

def png(b):
    check(b[:8]==imgdiff.SIG and b[12:16]==b'IHDR' and b[-8:-4]==b'IEND','PNG ausente ou truncado')
    w,h=struct.unpack('>II',b[16:24])
    check(1<=w<=8192 and 1<=h<=8192 and w*h<=6500000,'Dimensões fora do limite')
    pos=8
    blocks=[]
    while pos+12<=len(b):
        length=int.from_bytes(b[pos:pos+4],'big')
        kind=b[pos+4:pos+8]
        end=pos+8+length
        check(end+4<=len(b) and zlib.crc32(b[pos+4:end])==int.from_bytes(b[end:end+4],'big'),'CRC de imagem inválido')
        if kind==b'IDAT': blocks.append(b[pos+8:end])
        pos=end+4
    check(pos==len(b) and blocks,'Imagem incompleta')
    dec=zlib.decompressobj()
    pixels=dec.decompress(b''.join(blocks),h*(1+w*8)+1)
    check(dec.eof and len(pixels)>=h and len(pixels)<=h*(1+w*8),'Fluxo PNG inválido')
    return [w,h]

def layout(reference,candidate):
    dims=[]
    for f in [reference,candidate]:
        p=Path(f)
        check(p.suffix.lower()=='.png' and p.stat().st_size<=40*MIB,'Forneça um PNG')
        dims.append(png(p.read_bytes()))
    check(dims[0]==dims[1],'Resolução divergente. Faça capturas no mesmo perfil.')
    a,b=imgdiff.read_png(reference),imgdiff.read_png(candidate)
    r,_=imgdiff.compare(a,b)
    p,_=imgdiff.compare(a,b,mode='pixel',tolerance=0)
    return {'size':dims[0],'layout_score':r['score'],'pixel_score_sampled':p['score'],
            'sample':p['compared_at'],'regions':r['regions'][:12],
            'identical_rgba_file':file_hash(Path(reference))==file_hash(Path(candidate)),
            'functional_verdict':None}

def plan_rows(plan):
    ids={}
    flows=set()
    for f in plan['flows']:
        fid=f['flow_id']
        check(ID.fullmatch(fid) and fid not in flows and f['steps'],'Fluxo vazio ou duplicado')
        flows.add(fid)
        check(re.fullmatch(r'[a-zA-Z0-9.-]+',f['bundle_id']),'Bundle ID inválido')
        for s in f['steps']:
            key=s['requirement_id']
            check(all(ID.fullmatch(s[k]) for k in ('requirement_id','state_id','screen_id')) and key not in ids,'ID inválido ou repetido')
            if 'press' in s:
                check(isinstance(s['press'],str) and s['press'].strip() and not s['press'].startswith('-'),'Seletor inválido')
            check(isinstance(s['expect'],str) and s['expect'].strip() and len(s['expect'])<=400,'Expectativa obrigatória')
            ids[key]=dict(s,flow_id=fid,bundle_id=f['bundle_id'])
    check(0<len(ids)<=240,'Plano vazio ou excede 240 estados')
    return ids

def verify(evidence,commit,plan,build_id,sha256=''):
    p=Path(evidence)
    check(re.fullmatch('[0-9a-f]{40}',commit) and build_id,'Informe o commit completo e a execução')
    expected=plan_rows(json.loads(Path(plan).read_bytes()))
    observed=file_hash(p)
    if sha256: check(observed==sha256.lower(),'Hash do ZIP diferente do registrado')
    with zipfile.ZipFile(p) as z:
        names=set(archive(z,600,500*MIB))
        def read(n,limit=4*MIB):
            check(n in names and z.getinfo(n).file_size<=limit,'Evidência ausente ou grande demais: '+n)
            return z.read(n)
        run=json.loads(read('run.json'))
        github_id=re.fullmatch('github:[1-9][0-9]*:[1-9][0-9]*:[A-Za-z_][A-Za-z_0-9-]*',build_id)
        check(not build_id.startswith('github:') or github_id,'ID do GitHub Actions inválido')
        origin='github-actions-simulator' if github_id else 'codemagic-simulator'
        check(run['schema']==2 and run['origin']==origin,'Origem incompatível')
        check(run['commit']==commit and run['build_id']==build_id,'Execução ou commit diferente do solicitado')
        check(file_hash(Path(plan))==run['plan_sha256']==digest(read('flows.json')),'Plano divergente')
        check(run['device'].startswith('iPhone') and '.iOS-' in run['runtime'] and run['agent_device'],'Ambiente incompleto')
        found={}
        binaries={}
        for item in run['results']:
            key=item['requirement_id']
            check(key in expected and key not in found,'Resultado estranho ao plano ou duplicado')
            spec=expected[key]
            check(all(item.get(k)==spec[k] for k in ['flow_id','screen_id','state_id','expect','bundle_id']),'Vínculo de requisito inválido')
            binary=item['executable_sha256']
            check(re.fullmatch('[0-9a-f]{64}',binary) and binaries.setdefault(item['bundle_id'],binary)==binary,'Binário divergente')
            found[key]=item
            if item.get('status')!='passed': continue
            ax=read(key+'.txt')
            img=read(key+'.png',40*MIB)
            check(digest(ax)==item['ax_sha256'] and digest(img)==item['png_sha256'],'Arquivo alterado')
            tree=ax.decode('utf8').splitlines()
            check('App: '+spec['bundle_id'] in tree,'Árvore de outro app')
            check(any(spec['expect'] in line and re.match(r'^\s*@e[0-9]+',line) for line in tree),'Resultado esperado ausente da árvore')
            item['size']=png(img)
        check(list(found)==[k for k in expected if k in found],'Ordem de execução incompatível')
        rows=[]
        for key,s in expected.items():
            r=found.get(key,{})
            ok=r.get('status')=='passed'
            rows.append(dict(requirement_id=key,flow_id=s['flow_id'],screen_id=s['screen_id'],
                state_id=s['state_id'],bundle_id=s['bundle_id'],feature=s.get('feature',s['expect']),
                action=s.get('press','open'),status='verified' if ok else ('failed' if r else 'missing'),
                png_sha256=r.get('png_sha256') if ok else None,ax_sha256=r.get('ax_sha256') if ok else None,
                size=r.get('size'),test_id=key,run_id=build_id))
        n=sum(r['status']=='verified' for r in rows)
        passed=run.get('complete') is True and not run.get('failed_flows') and n==len(rows)
        return {'schema':2,'kind':'simulator','origin':origin,'run_id':build_id,'commit':commit,'device':run['device'],
                'runtime':run['runtime'],'agent_device':run['agent_device'],'simulator_binaries':binaries,
                'zip_sha256':observed,'external_hash_checked':bool(sha256),'passed':passed,
                'verified':n,'planned':len(rows),'missing_or_failed':len(rows)-n,
                'scope':'Estados do plano no simulador. Sem certificação do aparelho físico ou do design.',
                'matrix':rows}

def matrix(csv_file):
    with open(csv_file,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        rows=[]
        used=set()
        for i,v in enumerate(reader,1):
            key=v.get('requirement_id') or 'R%03d'%i
            check(ID.fullmatch(key) and key not in used,'ID inválido ou repetido')
            used.add(key)
            feature=v.get('feature') or v.get('expect') or v.get('state_id')
            check(feature,'Falta feature, expect ou state_id')
            rows.append(dict(requirement_id=key,flow_id=v.get('flow_id') or '',screen_id=v.get('screen_id') or '',
                state_id=v.get('state_id') or '',feature=feature,area=v.get('area') or v.get('flow_id') or '',
                priority=v.get('priority') or 'must',original=v.get('original') or 'yes',clone=v.get('clone') or 'no',
                notes=v.get('notes') or '',test_id=v.get('test_id',''),run_id=v.get('run_id',''),
                reference_evidence=v.get('reference_evidence',''),implementation=v.get('implementation',''),
                declared=v.get('status') or v.get('clone') or '',status='unverified'))
    check(rows,'Matriz vazia')
    return {'schema':2,'kind':'plan','verified':0,'planned':len(rows),'matrix':rows}

def timing(reference,candidate):
    """CSV of measured event timestamps for the same gesture, in seconds."""
    def read(path):
        with open(path,encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        check(2<=len(rows)<=20000,'Quantidade de amostras inválida')
        pts=[float(r['pts_s']) for r in rows]
        check(all(math.isfinite(v) for v in pts) and all(x<y for x,y in zip(pts,pts[1:])),'Timestamps não crescentes')
        return {'duration_ms':round((pts[-1]-pts[0])*1000,2),
                'max_gap_ms':round(max(y-x for x,y in zip(pts,pts[1:]))*1000,2),'samples':len(pts)}
    a,b=read(reference),read(candidate)
    return {'reference':a,'candidate':b,'delta_ms':round(b['duration_ms']-a['duration_ms'],2),
            'scope':'Janela selecionada por timestamps. Valide os limites do gesto e o movimento nos quadros.'}
