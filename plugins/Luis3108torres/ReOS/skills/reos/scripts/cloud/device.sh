#!/bin/bash
# Codemagic only. Test package for a single self-contained app, no provisioning.
set -euo pipefail
test -n "${CM_BUILD_ID:-}"
python3 - <<'PY'
import hashlib, json, os, plistlib, re, shutil, subprocess as sp, tempfile, zipfile
from pathlib import Path

def require(ok, message):
    if not ok:
        raise SystemExit(message)

def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for buf in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(buf)
    return digest.hexdigest()

opts = json.loads(Path('reos/options.json').read_bytes())
require(opts.get('device_ipa') is True, 'Etapa device_ipa desabilitada')
project, product = opts['project'], opts['product']
require(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_. -]{0,180}', product), 'Produto inválido')
flows = json.loads(Path('reos/flows.json').read_bytes())['flows']
out = Path('build/ios').resolve()
out.mkdir(parents=True, exist_ok=True)
require(not list(out.glob('*.ipa*')), 'Retire artefatos anteriores da pasta build/ios')
derived = 'build/ReOSDevice'
args = ['xcodebuild', '-workspace' if project.endswith('.xcworkspace') else '-project', project,
        '-scheme', opts['scheme'], '-configuration', 'Release', '-sdk', 'iphoneos',
        '-destination', 'generic/platform=iOS', '-derivedDataPath', derived, 'ARCHS=arm64',
        'ONLY_ACTIVE_ARCH=NO', 'CODE_SIGNING_ALLOWED=NO', 'CODE_SIGNING_REQUIRED=NO', 'build']
sp.run(args, check=True)
src = Path(derived) / 'Build/Products/Release-iphoneos' / (product + '.app')
info = plistlib.loads((src / 'Info.plist').read_bytes())
require(info.get('CFBundleSupportedPlatforms') == ['iPhoneOS'], 'A plataforma precisa ser iPhoneOS')
require({f['bundle_id'] for f in flows} == {info['CFBundleIdentifier']}, 'Bundle diferente do plano')
sim = plistlib.loads((Path(flows[0]['app']) / 'Info.plist').read_bytes())
require(all(info[k] == sim[k] for k in ('CFBundleIdentifier', 'CFBundleVersion', 'CFBundleShortVersionString')),
        'A versão de aparelho diverge da versão testada no simulador')
exe = info['CFBundleExecutable']
require(exe and Path(exe).name == exe and (src / exe).is_file(), 'Executável inválido')
require(not any(p.is_symlink() or p.suffix in {'.appex', '.app', '.framework', '.xpc', '.dylib'}
                or p.name == 'embedded.mobileprovision' for p in src.rglob('*')),
        'O pacote requer fluxo próprio de assinatura e provisionamento')
arch = sp.check_output(['xcrun', 'lipo', '-archs', str(src / exe)], text=True)
require(arch.split() == ['arm64'], 'Arquitetura incompatível')
build = sp.check_output(['xcrun', 'vtool', '-show-build', str(src / exe)], text=True)
platforms = re.findall(r'^\s*platform\s+(\S+)', build, re.M | re.I)
require(len(platforms) == 1 and platforms[0].upper() in {'IOS', '2'}, 'Mach-O não é de aparelho iOS')

with tempfile.TemporaryDirectory(dir=out) as tmp:
    stage = Path(tmp)
    app = stage / 'Payload' / src.name
    shutil.copytree(src, app)
    sp.run(['codesign', '--force', '--sign', '-', '--timestamp=none', str(app)], check=True)
    sp.run(['codesign', '--verify', '--strict', str(app)], check=True)
    ipa = stage / (product + '.ipa')
    sp.run(['/usr/bin/zip', '-qyrX', ipa.name, 'Payload'], cwd=stage, check=True)
    with zipfile.ZipFile(ipa) as z:
        require(z.testzip() is None and 'Payload/' + src.name + '/' + exe in z.namelist(),
                'Falha ao conferir o IPA')
    checksum = sha256(ipa) + '  ' + ipa.name
    sidecar = stage / (ipa.name + '.sha256')
    sidecar.write_text(checksum + '\n', encoding='utf8')
    sidecar.rename(out / sidecar.name)
    ipa.rename(out / ipa.name)
    print('REOS_DEVICE_IPA', os.environ['CM_BUILD_ID'], 'Release iPhoneOS arm64 ad hoc sem perfil')
    print('SHA256', checksum)
PY
