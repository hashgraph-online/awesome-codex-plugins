"""Read-only IPA and app analysis. No executable from a target is run."""
import hashlib, json, os, plistlib, re, stat, subprocess, tempfile, zipfile
from pathlib import Path, PurePosixPath
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor

BIN=Path.home()/'Library/Application Support/ReOS/bin'
MIB=1024*1024

def digest(b):
    return hashlib.sha256(b).hexdigest()

def file_hash(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(MIB),b''): h.update(b)
    return h.hexdigest()

def cli(prog,*args,timeout=85):
    env={k:v for k,v in os.environ.items() if k in ('HOME','PATH','LANG','TMPDIR','USER','LC_ALL')}
    env['PATH']=str(BIN)+':/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'
    cmd=[str(BIN/'node'),str(BIN/prog)] if (BIN/prog).exists() else [prog]
    p=subprocess.run(cmd+list(map(str,args)),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                     timeout=timeout,env=env,stdin=subprocess.DEVNULL)
    if p.returncode:
        raise ValueError(prog+' '+str(args[0])+': operação indisponível ('+str(p.returncode)+')')
    return p.stdout

def rea(op,*args):
    doc=json.loads(cli('rea',op,*args,'--json','--no-retain'))
    if not doc.get('evidence_id') or 'normalized_result' not in doc:
        raise ValueError(op+': retorno incompleto')
    return doc

def check_member(n):
    if not n or n.startswith('/') or '\\' in n or '..' in n.split('/') or '\0' in n or '//' in n or '.' in n.split('/'):
        raise ValueError('Caminho inseguro no pacote')

def archive(z,max_count=60000,max_bytes=1600*MIB):
    names=set()
    total=0
    for i in z.infolist():
        check_member(i.filename)
        total+=i.file_size
        if len(names)>=max_count or total>max_bytes or i.flag_bits&1:
            raise ValueError('Limite do arquivo ou entrada protegida')
        if i.filename in names or stat.S_ISLNK(i.external_attr>>16):
            raise ValueError('Link ou nome repetido no pacote')
        names.add(i.filename)
    return sorted(names)

def inspect(package,query='',extension='',detail=True):
    p=Path(package).expanduser().resolve(strict=True)
    if not isinstance(query,str) or len(query)>120 or not isinstance(detail,bool):
        raise ValueError('Busca inválida')
    with ExitStack() as stack:
        tmp=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='reos-')))
        if p.suffix.lower()=='.ipa' and p.is_file():
            z=stack.enter_context(zipfile.ZipFile(p))
            names=archive(z)
            roots=[n[:-11] for n in names if re.fullmatch(r'Payload/[^/]+\.app/Info\.plist',n)]
            def get(n,limit):
                check_member(n)
                if z.getinfo(n).file_size>limit: raise ValueError('Componente muito grande')
                return z.read(n)
        elif p.suffix=='.app' and p.is_dir():
            roots=['']
            names=[]
            size=0
            for f in p.rglob('*'):
                if f.is_symlink(): raise ValueError('Link no bundle')
                if f.is_file():
                    size+=f.stat().st_size
                    if len(names)>60000 or size>1600*MIB: raise ValueError('Limite do bundle')
                    names.append(f.relative_to(p).as_posix())
            def get(n,limit):
                check_member(n)
                f=(p/n).resolve(strict=True)
                if p not in f.parents or f.stat().st_size>limit: raise ValueError('Componente fora dos limites')
                return f.read_bytes()
        else: raise ValueError('Selecione um IPA ou diretório .app iOS')
        if len(roots)!=1: raise ValueError('É necessário exatamente um app principal')
        prefix=roots[0]
        if prefix and not prefix.endswith('/'): prefix+='/'
        plist_names=[prefix+'Info.plist']+sorted(n for n in names if n.startswith(prefix) and n.endswith('.appex/Info.plist'))
        bundles=[]
        for path in plist_names:
            v=plistlib.loads(get(path,4*MIB))
            if not isinstance(v,dict) or not v.get('CFBundleIdentifier'): raise ValueError('Info.plist inválido')
            bundles.append({'path':path,'id':v['CFBundleIdentifier'],'version':v.get('CFBundleShortVersionString'),
              'build':v.get('CFBundleVersion'),'executable':v.get('CFBundleExecutable'),
              'minimum_os':v.get('MinimumOSVersion'),'platforms':v.get('CFBundleSupportedPlatforms',[]),
              'device_family':v.get('UIDeviceFamily',[]),'extension':v.get('NSExtension',{}).get('NSExtensionPointIdentifier'),
              'permissions':sorted(k for k in v if k.endswith('UsageDescription'))})
        target=next((b for b in bundles if b['id']==extension),None) if extension else bundles[0]
        if not target: raise ValueError('Extensão não encontrada')
        name=target['executable']
        if not name or PurePosixPath(name).name!=name: raise ValueError('Executável inválido')
        exe=tmp/'image'
        plist=tmp/'Info.plist'
        path=target['path']
        plist.write_bytes(get(path,4*MIB))
        exe.write_bytes(get(path[:-10]+name,300*MIB))
        sha=file_hash(exe)
        report={'schema':2,'kind':'static','file':p.name,'app':bundles[0],'extensions':bundles[1:],
                'selected':target['id'],'executable_sha256':sha,'file_count':sum(not n.endswith('/') for n in names),
                'embedded_frameworks':sorted(set(m.group(1) for n in names for m in [re.search(r'(?:^|/)([^/]+\.framework)/',n)] if m)),
                'asset_catalogs':sum(n.endswith('.car') for n in names),
                'localizations':sorted(set(m.group(1) for n in names for m in [re.search(r'(?:^|/)([^/]+)\.lproj/',n)] if m)),
                'evidence':{},'gaps':[], 'runtime_verified':False}
        if p.is_file(): report['package_sha256']=file_hash(p)
        if target.get('platforms') and not {'iPhoneOS','iPhoneSimulator'}.intersection(target['platforms']):
            raise ValueError('A plataforma informada no plist não é iOS')
        def stage(op,*args):
            try:
                d=rea(op,*args)
                return d,None
            except (ValueError,OSError,subprocess.TimeoutExpired) as exc:
                return None,op+' indisponível ('+type(exc).__name__+')'
        def consume(item):
            d,err=item
            if err:
                report['gaps'].append(err)
                return {}
            report['evidence'][d['operation']]=d['evidence_id']
            return d['normalized_result']
        with ThreadPoolExecutor(max_workers=3) as pool:
            inv=pool.submit(stage,'inspect-artifact',p,'--detail','complete')
            mach=pool.submit(stage,'inspect-macho',exe,'--detail','complete')
            pl=pool.submit(stage,'inspect-plist',plist)
            inventory,err=inv.result()
            invn=consume((inventory,err))
            if inventory:
                sh=invn['subject']['root_sha256']
                if report.get('package_sha256',sh)!=sh: raise ValueError('IPA divergente durante a leitura')
                report['package_sha256']=sh
                report['manifest_id']=invn['subject']['manifest_id']
                data=tmp/'input.json'
                data.write_text(json.dumps({'inventory_evidence':[inventory]}))
                graph=pool.submit(stage,'project-apple-application-graph',data)
            m=consume(mach.result())
            md=consume(pl.result())
            if md and md.get('source_sha256')!=file_hash(plist): raise ValueError('Plist divergente')
            if inventory:
                g=consume(graph.result())
                if g:
                    if g['root_sha256']!=sh: raise ValueError('Grafo divergente')
                    report['graph']={'roots':g['application_roots'],'bundles':[{'path':r['path'],'role':r['role']} for r in g['bundles'][:60]],
                                     'runtime_families':g['runtime_families'][:12]}
            if not m: return report
            enc=[x.get('status') for x in m.get('encryption',{}).get('items',[])]
            arch=m['selected_architecture']['name']
            dep=m['dependencies']
            report.update(architectures=[i['name'] for i in m['architectures']['items']],architecture=arch,
                          encryption=enc, sdk=m['build_metadata']['items'],uuid=m.get('uuid'),
                          dependencies=[i['path'] for i in dep['items'][:100]],dependency_count=dep['total'],
                          imports=m['imports']['total'],exports=m['exports']['total'])
            if not dep['exhaustive'] or dep['total']>100: report['gaps'].append('Dependências parciais')
            if not detail: return report
            if not enc or any(i not in ('not-encrypted','absent','no-command') for i in enc):
                report['gaps'].append('Proteção ou estado de criptografia indeterminado. Somente inventário.')
                return report
            flags=['--architecture',arch] if len(report['architectures'])>1 else []
            starts=pool.submit(stage,'inspect-macho-function-starts',exe,'--limit','0',*flags)
            dispatch=pool.submit(stage,'inspect-native-dispatch-metadata',exe,'--max-records','2000')
            f=consume(starts.result())
            if f:
                if sha!=f['artifact']['sha256']: raise ValueError('Imagem diferente')
                report['function_starts']=f['coverage']['total_starts']
                report['function_coverage']=f['coverage']['status']
            d=consume(dispatch.result())
            if d:
                if d['target_sha256']!=sha: raise ValueError('Metadados divergentes')
                a=d['result']
                types=[r.get('qualified_name') or r.get('name') for r in a['swift_decls']]
                classes=[r['name'] for r in a['objc_classes'] if not r.get('is_meta_class')]
                methods=[str(r.get('class_name',''))+'.'+str(r.get('selector','')) for r in a['objc_dispatch_implementations']]
                def hits(xs):return [s for s in xs if s and query.casefold() in s.casefold()][:30]
                report['metadata']={'swift_count':len(types),'objc_count':len(classes),'method_count':len(methods),
                  'query':query,'swift':hits(types),'objc':hits(classes),'methods':hits(methods),
                  'coverage':[{k:r.get(k) for k in ('facet','status','decoded')} for r in a['coverage']]}
                if any(r.get('status') not in ('complete','not_applicable','absent') for r in a['coverage']):
                    report['gaps'].append('Cobertura de metadados variável por seção. Os nomes são amostras.')
        return report

def compare_versions(before,after):
    a,b=[inspect(p,detail=False) for p in (before,after)]
    if a['selected']!=b['selected']: raise ValueError('Bundle IDs diferentes')
    def diff(k):
        if k not in a or k not in b: return None
        x,y=set(a[k]),set(b[k])
        return {'added':sorted(y-x),'removed':sorted(x-y)}
    return {'app':a['selected'],'builds':[x['app']['build'] for x in (a,b)],
            'changed_executable':a['executable_sha256']!=b['executable_sha256'],
            'extensions':[[q['id'] for q in x['extensions']] for x in (a,b)],
            'frameworks':diff('embedded_frameworks'),'dependencies':diff('dependencies'),
            'evidence':[x['evidence'] for x in (a,b)],'gaps':a['gaps']+b['gaps']}
