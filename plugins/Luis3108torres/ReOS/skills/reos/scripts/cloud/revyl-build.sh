#!/usr/bin/env bash
# Run from the native project's root. No credentials, uploads or Git CLI here.
# paired = build on an isolated macOS worker. verify = local readback.
set -euo pipefail
python3 -B - "$@" <<'PY'
import hashlib, json, plistlib, re, shutil, stat, struct, subprocess as sp, sys, tempfile, zipfile
from pathlib import Path

def check(ok, why):
    if not ok:
        raise SystemExit(why)

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()

args = sys.argv[1:]
check(args == ['paired'] or (len(args) == 5 and args[0] == 'verify'),
      'Uso: bash reos/revyl-build.sh paired | verify ZIP SHA_ZIP SHA_IPA SAIDA.ipa')
options = json.loads(Path('reos/options.json').read_bytes())
plan = Path('reos/flows.json')
flows = json.loads(plan.read_bytes())['flows']
product, scheme, project = (options[k] for k in ('product','scheme','project'))
check(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_. -]{0,180}',product) and not product.endswith('.app'),
      'Produto inválido em options.json')
bundles = {f['bundle_id'] for f in flows}
check(len(bundles) == 1 and all(re.fullmatch(r'[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*',s) for s in bundles),
      'Todos os fluxos devem pertencer a um único bundle')
bundle = next(iter(bundles))
appname = product + '.app'
ipa_member = 'device/' + product + '.ipa'

def identity(data,device):
    d = plistlib.loads(data)
    expected = 'iPhoneOS' if device else 'iPhoneSimulator'
    check(d.get('CFBundleSupportedPlatforms') == [expected] and d.get('CFBundleIdentifier') == bundle
          and d.get('CFBundlePackageType') == 'APPL', 'Plataforma, produto ou bundle divergente')
    exe = d['CFBundleExecutable']
    check(exe and Path(exe).name == exe and exe not in ('.','..'), 'Executável inválido')
    values = tuple(d[k] for k in ('CFBundleIdentifier','CFBundleShortVersionString','CFBundleVersion'))
    check(all(isinstance(x,str) and x.strip() for x in values), 'Versão incompleta')
    return exe,values

def macho(f,device):
    head = f.read(32)
    check(len(head)==32, 'Cabeçalho Mach-O ausente')
    magic,cpu,_,kind,ncmds,size,_,_ = struct.unpack('<8I',head)
    check((magic,cpu,kind)==(0xfeedfacf,0x0100000c,2) and ncmds<=4096 and size<=16*1024*1024,
          'Esperado executável Mach-O arm64 de arquitetura única')
    data = f.read(size)
    check(len(data)==size, 'Comandos Mach-O truncados')
    pos,platforms = 0,[]
    for _ in range(ncmds):
        check(pos+8<=size,'Posição de comando inválida')
        cmd,n = struct.unpack_from('<II',data,pos)
        check(n>=8 and pos+n<=size, 'Tamanho de comando inválido')
        if cmd==0x32:
            check(n>=24,'LC_BUILD_VERSION truncado')
            platforms.append(struct.unpack_from('<I',data,pos+8)[0])
        pos+=n
    check(pos==size and platforms==[2 if device else 7], 'Plataforma Mach-O divergente')

def inspect(z,device):
    prefix = ('Payload/' if device else '') + appname + '/'
    entries = z.infolist()
    check(len(entries)<=60000 and sum(i.file_size for i in entries)<=2*1024**3, 'ZIP acima do limite')
    names = set()
    for i in entries:
        n = i.filename
        allowed = n.startswith(prefix) or (device and n=='Payload/') or (not device and n==ipa_member)
        check(allowed and n not in names and '\\' not in n and '..' not in n.split('/') and
              not stat.S_ISLNK(i.external_attr>>16) and not i.flag_bits&1,'Entrada inesperada no ZIP')
        names.add(n)
    check(z.getinfo(prefix+'Info.plist').file_size<=4*1024**2, 'Info.plist excedeu o limite')
    exe,values = identity(z.read(prefix+'Info.plist'),device)
    with z.open(prefix+exe) as f:
        macho(f,device)
    check(z.testzip() is None, 'CRC inválido')
    return values

def verify(archive,outer,inner,destination):
    check(all(re.fullmatch(r'[A-Fa-f0-9]{64}',v) for v in (outer,inner)), 'Forneça ambos os SHA-256 do log')
    check(destination.suffix=='.ipa' and not destination.exists(), 'Escolha uma saída .ipa nova')
    check(sha(archive)==outer.lower(), 'SHA-256 divergente no ZIP')
    with tempfile.TemporaryDirectory() as tmp:
        ipa = Path(tmp)/'device.ipa'
        with zipfile.ZipFile(archive) as z:
            sim = inspect(z,False)
            with z.open(ipa_member) as f,ipa.open('xb') as out:
                shutil.copyfileobj(f,out)
        check(sha(ipa)==inner.lower(), 'SHA-256 divergente no IPA')
        with zipfile.ZipFile(ipa) as z:
            check(inspect(z,True)==sim,'Versão ou build diferente entre os alvos')
        with ipa.open('rb') as src,destination.open('xb') as out:
            shutil.copyfileobj(src,out)
    print('REOS_REVYL_VERIFIED',*sim,'iPhoneOS e iPhoneSimulator arm64, dois SHA-256 e CRC conferidos')
    print('Sem confirmação de execução, instalação ou fidelidade visual.')

if args[0]=='verify':
    verify(Path(args[1]),args[2],args[3],Path(args[4]))
    sys.exit(0)

# A Revyl worker may receive only a source archive. No .git, HEAD or origin is required.
check(options.get('device_ipa',True) is True, 'Habilite device_ipa para incluir um IPA no perfil paired')
p = Path(project)
check(not p.is_absolute() and '..' not in p.parts and p.is_dir() and Path.cwd() in p.resolve().parents
      and p.suffix in ('.xcodeproj','.xcworkspace') and not project.startswith('-'), 'Projeto inválido')
check(scheme and not scheme.startswith('-') and '\n' not in scheme, 'Scheme inválido')
out = Path('build/ios')
out.mkdir(parents=True,exist_ok=True)
archive = out/(product+'.app.zip')
ipa = out/(product+'.ipa')
check(not archive.exists() and not ipa.exists(), 'Use um diretório de build limpo')
sp.run(['xcodebuild','-version'],check=True)
print('REOS_PLAN_SHA256',sha(plan),flush=True)
print('Apenas compilação e empacotamento. XCTest e interações exigem execução separada.',flush=True)

def compile_app(device):
    config,sdk,platform,derived = (('Release','iphoneos','iOS','build/device') if device else
                                  ('Debug','iphonesimulator','iOS Simulator','build/Derived'))
    sp.run(['xcodebuild','-workspace' if p.suffix=='.xcworkspace' else '-project',project,
            '-scheme',scheme,'-configuration',config,'-destination','generic/platform='+platform,
            '-derivedDataPath',derived,'CODE_SIGNING_ALLOWED=NO','CODE_SIGNING_REQUIRED=NO',
            'ARCHS=arm64','ONLY_ACTIVE_ARCH=NO','-quiet','build'],check=True)
    app = Path(derived)/'Build/Products'/(config+'-'+sdk)/appname
    check(app.is_dir() and not app.is_symlink(),'Produto ausente ou link inesperado')
    exe,values = identity((app/'Info.plist').read_bytes(),device)
    for member in app.rglob('*'):
        check(not member.is_symlink() and member.suffix not in {'.appex','.app','.framework','.xpc'}
              and member.name!='embedded.mobileprovision'
              and (member.suffix!='.dylib' or (not device and member.parent==app and
                   member.name in {'__preview.dylib',exe+'.debug.dylib'})),
              'Produto com dependências ou assinatura própria. Use o workflow específico do projeto.')
    with (app/exe).open('rb') as f:
        macho(f,device)
    sp.run(['xcrun','vtool','-show-build',str(app/exe)],check=True)
    print('REOS_PRODUCT',config,sdk,'arm64',*values,flush=True)
    return app,values

with tempfile.TemporaryDirectory(dir=out) as tmp:
    stage = Path(tmp).resolve()
    device,version = compile_app(True)
    payload = stage/'Payload'/appname
    shutil.copytree(device,payload)
    sp.run(['codesign','--force','--sign','-','--timestamp=none',str(payload)],check=True)
    sp.run(['codesign','--verify','--strict',str(payload)],check=True)
    package = stage/ipa_member
    package.parent.mkdir()
    sp.run(['/usr/bin/zip','-qyrX',ipa_member,'Payload'],cwd=stage,check=True)
    with zipfile.ZipFile(package) as z:
        check(inspect(z,True)==version,'IPA inconsistente')
    simulator,sim_version = compile_app(False)
    check(version==sim_version,'Release e Debug têm versão ou build diferentes')
    combined = stage/'simulator.zip'
    sp.run(['/usr/bin/ditto','-c','-k','--norsrc','--keepParent',str(simulator),str(combined)],check=True)
    sp.run(['/usr/bin/zip','-qX','-0',combined.name,ipa_member],cwd=stage,check=True)
    with zipfile.ZipFile(combined) as z:
        check(inspect(z,False)==version and z.getinfo(ipa_member).file_size==package.stat().st_size,
              'Pacote pareado inconsistente')
    package.rename(ipa)
    combined.rename(archive)
    print('REOS_IPA_SHA256',sha(ipa),ipa)
    print('REOS_ZIP_SHA256',sha(archive),archive)
PY
