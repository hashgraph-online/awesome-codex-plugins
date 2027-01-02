"""Offline regressions. Uses only in-memory samples and a temporary folder."""
import sys
sys.dont_write_bytecode=True
import json, tempfile, unittest, zipfile, subprocess, os, plistlib, struct
from unittest.mock import patch
from pathlib import Path
from reos import invoke,TOOLS,schema
from apple import digest,inspect
from evidence import verify,matrix,layout,timing,imgdiff
from runtime import ROOT,prepare,doctor,local_ios
from cloud.runner import observe

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.csv=self.root/'matrix.csv'
        self.plan=self.root/'flows.json'
        self.meta={'flow_id':'F01','bundle_id':'dev.reos.placar'}
        self.step={'requirement_id':'R01','screen_id':'S01','state_id':'start','expect':'Pontos: 0'}
        self.plan.write_text(json.dumps({'flows':[dict(self.meta,steps=[self.step])]}))
        self.tree=b'App: dev.reos.placar\n@e1 [text] "Pontos: 0"\n'
        self.png=self.root/'R01.png'
        imgdiff.write_png(self.png,32,32,[[((255 if x%5 else 0),20,30) for x in range(32)] for y in range(32)])
        self.image=self.png.read_bytes()
        self.row=dict(self.meta,**self.step,executable_sha256='a'*64,ax_sha256=digest(self.tree),
                      png_sha256=digest(self.image),status='passed')
        self.run=dict(schema=2,origin='codemagic-simulator',build_id='fixture',commit='b'*40,
                 plan_sha256=digest(self.plan.read_bytes()),device='iPhone 17',runtime='Sim.iOS-27-2',
                 results=[self.row],agent_device='0.22.4',complete=True)

    def pack(self,extra=False):
        path=self.root/'reos.zip'
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('run.json',json.dumps(self.run))
            z.writestr('flows.json',self.plan.read_bytes())
            z.writestr('R01.txt',self.tree)
            z.writestr('R01.png',self.image)
            if extra:z.writestr('../outside','bad')
        return path

    def read(self,extra=False):
        return verify(self.pack(extra),'b'*40,self.plan,'fixture')

    def test_complete(self):self.assertTrue(self.read()['passed'])
    def test_tampered_png(self):
        self.image+=b'changed'
        with self.assertRaises(ValueError):self.read()
    def test_wrong_app(self):
        self.tree=self.tree.replace(b'placar',b'other')
        self.row['ax_sha256']=digest(self.tree)
        with self.assertRaises(ValueError):self.read()
    def test_wrong_commit(self):
        self.run['commit']='c'*40
        with self.assertRaises(ValueError):self.read()
    def test_wrong_external_digest(self):
        with self.assertRaises(ValueError):verify(self.pack(),'b'*40,self.plan,'fixture','0'*64)
    def test_bad_plan(self):
        self.row['state_id']='wrong'
        with self.assertRaises(ValueError):self.read()
    def test_missing(self):
        self.run['results']=[]
        self.assertFalse(self.read()['passed'])
    def test_duplicate(self):
        self.run['results'].append(self.row)
        with self.assertRaises(ValueError):self.read()
    def test_bad_zip(self):
        with self.assertRaises(ValueError):self.read(True)
    def test_bad_ipa(self):
        path=self.pack(True).rename(self.root/'bad.ipa')
        with self.assertRaises(ValueError):inspect(path)
    def test_legacy(self):
        for text in ['feature,priority,clone\nTest,must,yes\n','requirement_id,flow_id,screen_id,state_id,status\nR1,F1,S1,default,verificado\n']:
            self.csv.write_text(text)
            self.assertEqual(matrix(self.csv)['verified'],0)
            proc=subprocess.run([sys.executable,'-B',str(ROOT.parents[1]/'replica-diff/parity.py'),str(self.csv),'--json'],capture_output=True,check=True)
            self.assertEqual(json.loads(proc.stdout)['verified'],0)
    def test_prepare(self):
        out=self.root/'prepared'
        args=('App.xcodeproj','App','Mini Demo',self.plan,out)
        original=self.plan.read_bytes()
        result=prepare(*args)
        self.assertEqual([p.name for p in out.iterdir()],['reos'])
        self.assertEqual({p.name for p in (out/'reos').iterdir()},
                         {'flows.json','options.json','revyl-build.sh'})
        self.assertEqual((out/'reos/revyl-build.sh').read_bytes(),(ROOT/'cloud/revyl-build.sh').read_bytes())
        self.assertEqual(json.loads((out/'reos/options.json').read_bytes()),dict(
            project='App.xcodeproj',scheme='App',product='Mini Demo',tests=False,device_ipa=True))
        flow=json.loads((out/'reos/flows.json').read_bytes())['flows'][0]
        self.assertEqual(flow['app'],'build/Derived/Build/Products/Debug-iphonesimulator/Mini Demo.app')
        self.assertEqual(self.plan.read_bytes(),original)
        self.assertEqual(result['profile'],'paired')
        self.assertEqual(result['command'],'bash reos/revyl-build.sh paired')
        self.assertEqual(result['output_path'],'build/ios/Mini Demo.app.zip')
        self.assertEqual(result['planned_ipa'],'build/ios/Mini Demo.ipa')
        with self.assertRaises(ValueError):prepare(*args)

    def test_prepare_rejects_invalid_flow(self):
        out=self.root/'prepared'
        first=dict(self.meta,steps=[self.step])
        second=dict(self.step,requirement_id='R02',press='Somar')
        bad=[[first,dict(first,flow_id='F02')],[dict(first,bundle_id='')],
             [dict(first,steps=[second])],[dict(first,steps=[self.step,dict(self.step,requirement_id='R02')])],
             [dict(first,steps=[self.step,dict(second,requirement_id='r01')])]]
        for rows in bad:
            with self.subTest(flows=rows):
                self.plan.write_text(json.dumps({'flows':rows}))
                with self.assertRaises(ValueError):prepare('App.xcodeproj','App','App',self.plan,out)
                self.assertFalse(out.exists())

    def test_prepare_cli_has_no_other_routes(self):
        out=self.root/'cli'
        cmd=[sys.executable,'-B',str(ROOT/'reos.py'),'prepare','Mini.xcworkspace','Mini','Mini',
             str(self.plan),str(out)]
        for option in ('--device-ipa','--no-device-ipa','--tests','--csv'):
            proc=subprocess.run(cmd+[option],capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertFalse(out.exists())
        proc=subprocess.run(cmd,capture_output=True,check=True)
        self.assertEqual(json.loads(proc.stdout)['provider'],'revyl')
        self.assertEqual(len(list((out/'reos').iterdir())),3)

    def test_prepare_mcp_single_recipe(self):
        args=dict(project='Mini.xcworkspace',scheme='Mini',app_name='Mini',flows=str(self.plan),
                  destination=str(self.root/'mcp'))
        messages=[dict(id=1,method='initialize'),dict(id=2,method='tools/list')]
        for n,values in enumerate([dict(args,device_ipa=False),args],3):
            messages.append(dict(id=n,method='tools/call',params=dict(name='reos_prepare',arguments=values)))
        data=''.join(json.dumps(dict(m,jsonrpc='2.0'))+'\n' for m in messages)
        out=subprocess.run([sys.executable,'-B',str(ROOT/'reos.py'),'mcp'],input=data,
                           text=True,capture_output=True,check=True)
        replies=[json.loads(line)['result'] for line in out.stdout.splitlines()]
        self.assertEqual(replies[0]['serverInfo']['version'],'2.2.1')
        tools={t['name']:t for t in replies[1]['tools']}
        self.assertIn('reos_verify_revyl',tools)
        self.assertFalse({'reos_verify','reos_correlate'}&set(tools))
        self.assertNotRegex(json.dumps(tools).lower(),'codemagic|github|agent-device')
        spec=tools['reos_prepare']['inputSchema']
        self.assertEqual(set(spec['required']),set(args))
        self.assertEqual(set(spec['properties']),set(args))
        self.assertFalse(spec['additionalProperties'])
        self.assertTrue(replies[2]['isError'])
        self.assertFalse(replies[3]['isError'])
        self.assertEqual(replies[3]['structuredContent']['profile'],'paired')
        self.assertEqual(len(list((self.root/'mcp/reos').iterdir())),3)

    def test_doctor_separates_mcp_and_execution(self):
        loc=self.root/'plugins/cache/openai-curated-remote/revyl-workspace/1.2.3'
        (loc/'scripts').mkdir(parents=True)
        launcher=loc/'scripts/launch-revyl'
        launcher.write_text('#!/bin/sh\nexit 1\n')
        launcher.chmod(0o700)
        (loc/'runtime-manifest.json').write_text(json.dumps(dict(runtime_version='1.0.1',extra='DO_NOT_PRINT')))
        with patch.dict(os.environ,CODEX_HOME=str(self.root)),patch('runtime.probe',return_value={'ok':True}) as probe:
            with patch('runtime.subprocess.Popen',side_effect=AssertionError('Unexpected subprocess')):
                report=doctor()
        probe.assert_called_once_with('rea')
        self.assertTrue(report['ready'] and report['mcp_ready'])
        self.assertEqual(report['ready_scope'],'rea_and_revyl_launcher_only')
        self.assertEqual(set(report['servers']),{'rea'})
        self.assertEqual(set(report['channels']),{'revyl'})
        self.assertEqual(report['channels']['revyl']['declared_runtime'],'1.0.1')
        self.assertEqual(report['channels']['revyl']['session'],'unverified')
        self.assertEqual(report['execution'],'unverified')
        self.assertNotIn('DO_NOT_PRINT',json.dumps(report))

    def test_doctor_missing_launcher(self):
        with patch.dict(os.environ,CODEX_HOME=str(self.root)),patch('runtime.probe',return_value={'ok':True}):
            report=doctor()
        self.assertFalse(report['ready'])
        self.assertTrue(report['mcp_ready'])
        self.assertFalse(report['channels']['revyl']['launcher_found'])

    def test_doctor_missing_rea(self):
        with patch('runtime.revyl_local',return_value={'launcher_found':True}),patch('runtime.probe',return_value={'ok':False}):
            report=doctor()
        self.assertFalse(report['ready'])
        self.assertFalse(report['mcp_ready'])
    def test_doctor_available_iphone(self):
        good='Sim.iOS-27-1'
        bad='Sim.iOS-26-3'
        phone=dict(name='iPhone Synthetic',isAvailable=True,udid='DO_NOT_PRINT')
        data=dict(runtimes=[dict(identifier=good,isAvailable=True),dict(identifier=bad,isAvailable=False)],
                  devices={good:[dict(phone,isAvailable=False),dict(phone,name='iPad')],bad:[phone]})
        def read(*args):
            if args[-1]=='-version':return 'Xcode 27.1'
            if args[-1]=='simctl':return '/simctl'
            if args[-1]=='-j':return json.dumps(data)
            return '27.1'
        with patch('runtime._read_tool',side_effect=read):
            self.assertFalse(local_ios()['simulator_ready'])
            data['devices'][good].append(phone)
            report=local_ios()
            self.assertTrue(report['simulator_ready'])
            self.assertEqual(report['available_iphones'],1)
            self.assertEqual(report['runtimes'],[good])
            self.assertNotIn('DO_NOT_PRINT',json.dumps(report))
    def test_doctor_invalid_inventory(self):
        with patch('runtime._read_tool',return_value='broken'):
            report=local_ios()
            self.assertFalse(report['simulator_ready'])
            self.assertIn('inventory_error',report)
    def test_device_ipa_contract(self):
        opts=dict(project='Mini.xcworkspace',scheme='Mini',app_name='Mini Demo',
                  flows=str(self.plan),destination=str(self.root/'out'))
        self.assertEqual(set(schema('prepare')['inputSchema']['properties']),set(opts))
        for retired in ('device_ipa','tests','provider','workflow'):
            with self.assertRaises(TypeError):invoke('prepare',dict(opts,**{retired:True}))
        result=invoke('prepare',opts)
        self.assertTrue(result['device_ipa'])
        subprocess.run(['bash','-n',str(self.root/'out/reos/revyl-build.sh')],check=True)

    def test_paired_packaging_with_stub_toolchain(self):
        """Exercise both platform gates and ZIPs. The compiler and signature are synthetic."""
        out=self.root/'prepared'
        prepare('App.xcodeproj','App','Mini Demo',self.plan,out)
        (out/'App.xcodeproj').mkdir()
        meta=dict(CFBundleIdentifier=self.meta['bundle_id'],CFBundleVersion='1',CFBundlePackageType='APPL',
                  CFBundleShortVersionString='1.0',CFBundleExecutable='Mini Demo')
        def image(platform):
            head=struct.pack('<8I',0xfeedfacf,0x0100000c,0,2,1,24,0,0)
            return head+struct.pack('<6I',0x32,24,platform,26<<16,27<<16,0)
        binaries=[]
        for arch,build in [('iPhoneOS','device/Build/Products/Release-iphoneos'),
                           ('iPhoneSimulator','Derived/Build/Products/Debug-iphonesimulator')]:
            app=out/'build'/build/'Mini Demo.app'
            app.mkdir(parents=True)
            (app/'Info.plist').write_bytes(plistlib.dumps(dict(meta,CFBundleSupportedPlatforms=[arch])))
            binaries.append(app/'Mini Demo')
        tools=out/'bin'
        tools.mkdir()
        for name in ('xcodebuild','codesign','xcrun'):
            stub=tools/name
            stub.write_text('#!/bin/sh\nexit 0\n')
            stub.chmod(0o700)
        def execute(*args):
            env=dict(os.environ,PATH=str(tools)+os.pathsep+os.environ['PATH'])
            return subprocess.run(['bash','reos/revyl-build.sh',*args],cwd=out,env=env,text=True,capture_output=True)
        ipa=out/'build/ios/Mini Demo.ipa'
        archive=out/'build/ios/Mini Demo.app.zip'
        for platforms in ((7,7),(2,2)):
            for path,platform in zip(binaries,platforms):path.write_bytes(image(platform))
            self.assertNotEqual(execute('paired').returncode,0)
            self.assertFalse(archive.exists())
            self.assertFalse(ipa.exists())
        binaries[1].write_bytes(image(7))
        result=execute('paired')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn('not a git repository',result.stderr)
        inner,outer=digest(ipa.read_bytes()),digest(archive.read_bytes())
        self.assertIn('REOS_IPA_SHA256 '+inner,result.stdout)
        self.assertIn('REOS_ZIP_SHA256 '+outer,result.stdout)
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(z.read('Mini Demo.app/Mini Demo'),image(7))
            self.assertEqual(z.read('device/Mini Demo.ipa'),ipa.read_bytes())
        target=out/'extracted.ipa'
        self.assertNotEqual(execute('verify',str(archive),'0'*64,inner,str(target)).returncode,0)
        self.assertNotEqual(execute('verify',str(archive),outer,'0'*64,str(target)).returncode,0)
        self.assertFalse(target.exists())
        proc=execute('verify',str(archive),outer,inner,str(target))
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(target.read_bytes(),ipa.read_bytes())
        self.assertNotEqual(execute('paired').returncode,0)
    def test_measurement(self):
        self.assertEqual(layout(self.png,self.png)['layout_score'],100)
        self.csv.write_text('pts_s\n0.0\n0.2\n0.5\n')
        self.assertEqual(timing(self.csv,self.csv)['reference']['duration_ms'],500)
    def test_scope(self):
        with self.assertRaises(ValueError):invoke('inspect',dict(package='relative.ipa'))
    def test_screenshot_timeout_rechecks_without_press(self):
        calls=[]
        def ad(cmd,*a):
            calls.append(cmd)
            if cmd=='snapshot': return self.tree.decode()
            self.assertEqual(cmd,'screenshot')
            if calls.count(cmd)==1:
                Path(a[0]).write_bytes(b'late')
                raise RuntimeError('read timed out')
            self.assertFalse(Path(a[0]).exists())
            Path(a[0]).write_bytes(self.image)
        out=self.root/'ok.png'
        tree,n=observe(ad,self.meta['bundle_id'],self.step['expect'],out)
        self.assertEqual((n,tree,out.read_bytes()),(2,self.tree.decode(),self.image))
        self.assertEqual(calls,['snapshot','screenshot','snapshot','screenshot'])
    def test_late_file_never_counts(self):
        def ad(cmd,*a):
            if cmd=='snapshot':return self.tree.decode()
            Path(a[0]).write_bytes(self.image)
            raise RuntimeError('timeout')
        out=self.root/'late.png'
        with self.assertRaises(RuntimeError):observe(ad,self.meta['bundle_id'],self.step['expect'],out)
        self.assertFalse(out.exists())
    def test_delayed_ui(self):
        calls=[]
        def ad(cmd,*a):
            calls.append(cmd)
            if cmd=='snapshot':
                return self.tree.decode() if 'wait' in calls else 'App: dev.reos.placar'
            if cmd=='screenshot': Path(a[0]).write_bytes(self.image)
        _,n=observe(ad,self.meta['bundle_id'],self.step['expect'],self.root/'delayed.png')
        self.assertEqual(n,1)
        self.assertEqual(calls,['snapshot','wait','snapshot','screenshot'])
    def test_read_retry_rejects_changed_app(self):
        calls=[]
        def ad(cmd,*a):
            calls.append(cmd)
            if len(calls)==1:raise subprocess.TimeoutExpired(cmd,1)
            return self.tree.decode().replace('placar','other')
        with self.assertRaises(ValueError):
            observe(ad,self.meta['bundle_id'],self.step['expect'],self.root/'other.png')
        self.assertEqual(calls,['snapshot','snapshot'])

if __name__=='__main__':unittest.main()
