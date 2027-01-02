"""Local REA and Revyl checks, followed by one native paired build recipe."""
import json,os,re,subprocess,select,time
from pathlib import Path
from apple import BIN,cli
from evidence import check,plan_rows
from pixels import source

ROOT=Path(__file__).resolve().parent
VERSION='2.2.1'
SERVERS={'rea':('binary_session','inspect_artifact','project_apple_application_graph')}

def probe(name):
    try:
        version=cli(name,'--version',timeout=10).decode().strip()
        cmd=[str(BIN/'node'),str(BIN/name),'mcp'] if (BIN/name).is_file() else [name,'mcp']
        env={k:v for k,v in os.environ.items() if k in ('HOME','LANG','TMPDIR','USER','PATH')}
        env['REA_MCP_TOOL_FAMILIES']='artifact,application,session'
        p=subprocess.Popen(cmd,stdin=-1,stdout=-1,stderr=subprocess.DEVNULL,env=env)
        try:
            def talk(method,params,i):
                msg=dict(jsonrpc='2.0',method=method,params=params)
                if i: msg['id']=i
                p.stdin.write((json.dumps(msg)+'\n').encode())
                p.stdin.flush()
                if not i: return
                stop=time.monotonic()+15
                while time.monotonic()<stop:
                    if not select.select([p.stdout],[],[],max(0,stop-time.monotonic()))[0]: break
                    packet=json.loads(p.stdout.readline(16*1024*1024))
                    if packet.get('id')==i: return packet['result']
                raise TimeoutError(method)
            init=talk('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='ReOS',version=VERSION)),1)
            talk('notifications/initialized',{},None)
            names={t['name'] for t in talk('tools/list',{},2)['tools']}
            missing=sorted(set(SERVERS[name])-names)
            result=talk('tools/call',dict(name=SERVERS[name][0],arguments={}),3)
            return {'version':version,'server':init['serverInfo']['name'],'tools':len(names),
                    'missing':missing,'ok':not missing and bool(result.get('content')) and not result.get('isError',False)}
        finally:
            p.stdin.close()
            try:p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            p.stdout.close()
    except Exception as exc:
        return {'ok':False,'reason':type(exc).__name__}

def _read_tool(*args):
    """Read only local Apple tooling. Never boot a device or query an account."""
    try:
        return subprocess.check_output(args,timeout=8,stderr=subprocess.DEVNULL,
                                       text=True,errors='replace').strip()
    except (OSError,subprocess.SubprocessError):
        return ''

def local_ios():
    xcode=_read_tool('/usr/bin/xcodebuild','-version')
    simctl=bool(_read_tool('/usr/bin/xcrun','--find','simctl'))
    def sdk(name):
        v=_read_tool('/usr/bin/xcrun','--sdk',name,'--show-sdk-version')
        return v if re.fullmatch(r'\d+(?:\.\d+)*',v) else None
    result=dict(xcode=xcode.splitlines()[0] if xcode.startswith('Xcode ') else None,
                simctl=simctl,sdk_simulator=sdk('iphonesimulator'),sdk_device=sdk('iphoneos'),
                runtimes=None,available_iphones=None,simulator_ready=False)
    if simctl:
        try:
            data=json.loads(_read_tool('/usr/bin/xcrun','simctl','list','-j'))
            runtimes={r['identifier'] for r in data['runtimes']
                      if r.get('isAvailable') is True and '.iOS-' in r['identifier']}
            phones=sum(1 for rt,devices in data['devices'].items() if rt in runtimes
                       for d in devices if d.get('isAvailable') is True and
                       ('.iPhone-' in d.get('deviceTypeIdentifier','') or
                        (not d.get('deviceTypeIdentifier') and d.get('name','').startswith('iPhone'))))
            result.update(runtimes=sorted(runtimes),available_iphones=phones,
                          simulator_ready=bool(result['xcode'] and result['sdk_simulator'] and phones))
        except (ValueError,KeyError,TypeError,AttributeError):
            result['inventory_error']='Não foi possível confirmar os runtimes e aparelhos locais.'
    return result

def revyl_local():
    """Inspect only the selected launcher and its declared runtime. Do not start it."""
    base=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')
    plugins=base/'plugins/cache/openai-curated-remote/revyl-workspace'
    candidates=[]
    for path in plugins.glob('*/scripts/launch-revyl'):
        version=path.parent.parent.name
        if re.fullmatch(r'[0-9]+(?:\.[0-9]+){2}',version) and path.is_file() and os.access(path,os.X_OK):
            candidates.append((tuple(map(int,version.split('.'))),path))
    runtime=None
    if candidates:
        launcher=max(candidates)[1]
        try:
            value=json.loads((launcher.parent.parent/'runtime-manifest.json').read_bytes()).get('runtime_version')
            if isinstance(value,str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+){2}',value):
                runtime=value
        except (OSError,ValueError,AttributeError):
            pass
    return dict(launcher_found=bool(candidates),declared_runtime=runtime,session='unverified',
                device='unverified',build='unverified')


def doctor():
    rea=probe('rea')
    revyl=revyl_local()
    return {'reos':VERSION,'mac_xcode_required':False,'servers':{'rea':rea},
            'channels':{'revyl':revyl},'mcp_ready':rea['ok'],
            'ready':rea['ok'] and revyl['launcher_found'],'ready_scope':'rea_and_revyl_launcher_only',
            'execution':'unverified',
            'scope':'Confere o MCP do REA e a presença do launcher Revyl. Autenticação, cota, build e execução exigem verificação separada.'}


def prepare(project,scheme,app_name,flows,destination):
    """Create a fresh, local Revyl paired build recipe. Never upload or launch."""
    proj=Path(project)
    check(not proj.is_absolute() and '..' not in proj.parts and proj.suffix in ('.xcodeproj','.xcworkspace'),
          'Projeto relativo à raiz do repositório')
    check(all(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_. /-]{0,180}',v) for v in [project,scheme,app_name])
          and '/' not in app_name and not app_name.endswith('.app'),'Nomes inválidos. Escreva o produto sem .app')
    plan,_=source(Path(flows).expanduser())
    check(isinstance(plan,dict) and type(plan.get('flows'))==list and len(plan['flows'])==1,
          'Use um fluxo por plano para a verificação Revyl')
    flow=plan['flows'][0]
    check(isinstance(flow,dict) and isinstance(flow.get('bundle_id'),str)
          and re.fullmatch(r'[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*',flow['bundle_id']),
          'Informe o bundle_id do app no fluxo')
    items=plan_rows(plan)
    check(len({k.casefold() for k in items})==len(items),'IDs de requisito colidem no sistema de arquivos')
    for i,step in enumerate(flow['steps']):
        check(('press' not in step if i==0 else 'press' in step and len(step['press'])<=400),
              'O primeiro estado observa o app aberto. Cada estado seguinte exige um press.')
    flow['app']='build/Derived/Build/Products/Debug-iphonesimulator/'+app_name+'.app'
    options=dict(project=project,scheme=scheme,product=app_name,tests=False,device_ipa=True)
    recipe=(ROOT/'cloud/revyl-build.sh').read_bytes()
    output=Path(destination).expanduser()
    dest=output.resolve()
    check(not output.is_symlink() and not dest.exists(),'A pasta de saída já existe. Nenhum arquivo substituído.')
    dest.mkdir(parents=True,mode=0o700)
    sub=dest/'reos'
    sub.mkdir(mode=0o700)
    (sub/'revyl-build.sh').write_bytes(recipe)
    (sub/'flows.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (sub/'options.json').write_text(json.dumps(options)+'\n',encoding='utf8')
    return {'directory':str(dest),'provider':'revyl','profile':'paired','states':len(items),
            'device_ipa':True,'planned_ipa':'build/ios/'+app_name+'.ipa',
            'output_path':'build/ios/'+app_name+'.app.zip','command':'bash reos/revyl-build.sh paired',
            'signing':'ad hoc, sem provisionamento de aparelho',
            'next':'Integre a pasta reos ao projeto e confira o perfil paired no Revyl. A preparação é local.'}
