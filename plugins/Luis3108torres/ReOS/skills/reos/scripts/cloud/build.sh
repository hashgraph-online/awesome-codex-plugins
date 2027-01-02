#!/bin/bash
# Executed only on the Codemagic worker.
set -euo pipefail
test -n "$CM_BUILD_ID"
python3 - <<'PY'
from pathlib import Path
import json,subprocess as sp
opts=json.loads(Path('reos/options.json').read_bytes())
project=opts['project']
args=['xcodebuild','-workspace' if project.endswith('.xcworkspace') else '-project',
      project,'-scheme',opts['scheme'],'-configuration','Debug',
      '-derivedDataPath','build/Derived','CODE_SIGNING_ALLOWED=NO']
sp.run(args+['-destination','generic/platform=iOS Simulator','build'],check=True)
app=Path('build/Derived/Build/Products/Debug-iphonesimulator')/(opts['product']+'.app')
if not app.is_dir(): raise ValueError('Verifique o produto e o caminho da build do simulador')
if opts['tests']:
    devices=json.loads(sp.check_output(['xcrun','simctl','list','devices','available','-j']))['devices']
    candidates=[(rt,d) for rt,ds in devices.items() if '.iOS-' in rt for d in ds if d['name'].startswith('iPhone')]
    device=max(candidates,key=lambda v:(v[1]['name']=='iPhone 17',v[0]))[1]['udid']
    try:
        sp.run(args+['-destination','platform=iOS Simulator,id='+device,
                '-parallel-testing-enabled','NO','-resultBundlePath','build/ReOS.xcresult','test'],check=True)
    finally:
        if Path('build/ReOS.xcresult').is_dir():
            sp.run(['ditto','-c','-k','--keepParent','build/ReOS.xcresult','build/ReOS.xcresult.zip'],check=True)
PY
