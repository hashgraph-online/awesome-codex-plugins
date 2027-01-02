import test from 'node:test';
import assert from 'node:assert/strict';
import * as fs from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {tmpdir} from './physical-tempdir.mjs';
import {snapshotWorkspace,changedWorkspacePaths} from '../lib/execution/workspace-snapshot.mjs';

test('automatic Python caches cannot gate validation unless explicitly required',async t=>{
  const {root}=await fixture(t);
  const pytestCache=join(root,'allowed','.pytest_cache');
  const bytecodeCache=join(root,'__pycache__');
  await fs.mkdir(pytestCache);
  await fs.mkdir(bytecodeCache);
  await fs.writeFile(join(root,'.pytest_cache'), 'ordinary file');
  const error=Object.assign(new Error('private pytest cache'),{code:'EPERM'});
  const fileSystem={...fs,readdir:async(path,...args)=>{
    if(path===pytestCache)throw error;
    return fs.readdir(path,...args);
  }};
  const before=await snapshotWorkspace(root,{fileSystem});
  await fs.writeFile(join(bytecodeCache,'generated.pyc'),'bytecode');
  await fs.writeFile(join(root,'allowed/result.txt'),'updated result');
  const after=await snapshotWorkspace(root,{fileSystem});
  assert.deepEqual(changedWorkspacePaths(before,after),['allowed/result.txt']);
  assert(after.has('.pytest_cache'));
  await assert.rejects(snapshotWorkspace(root,{fileSystem,requiredPaths:['allowed/.pytest_cache/report.json']}),{code:'EPERM'});
  await assert.rejects(snapshotWorkspace(root,{fileSystem,hashPaths:['allowed/.pytest_cache/report.json']}),{code:'EPERM'});
});

test('scoped metadata observation excludes unrelated large contents while preserving change detection',async t=>{
 const f=await fixture(t),outside=join(f.root,'large-unrelated');await fs.writeFile(outside,'first');
 let modifiedNs=1n;
 const fileSystem={...fs,lstat:async(path,...args)=>{
   const info=await fs.lstat(path,...args);
   if(path===outside){
     info.size=typeof info.size==='bigint'?2147483649n:2147483649;
     // Two writes can share one Windows timestamp tick. Model a same-size edit explicitly.
     info.ctimeNs=1n;
     info.mtimeNs=modifiedNs;
   }
   return info;
  },
  readFile:async(path,...args)=>{assert.notEqual(path,outside);return fs.readFile(path,...args);}};
 const before=await snapshotWorkspace(f.root,{hashPaths:['allowed/result.txt'],fileSystem});
 assert(before.get('large-unrelated').startsWith('metadata:'));
 await fs.writeFile(outside,'second value');
 modifiedNs=2n;
 const after=await snapshotWorkspace(f.root,{hashPaths:['allowed/result.txt'],fileSystem});
 assert.deepEqual(changedWorkspacePaths(before,after),['large-unrelated']);
 assert.equal(before.get('allowed/result.txt'),after.get('allowed/result.txt'));
});

async function fixture(t,kind='directory') {
  const root=await fs.mkdtemp(join(tmpdir(),'scope-private-'));
  t.after(()=>fs.rm(root,{recursive:true,force:true}));
  await fs.mkdir(join(root,'allowed'));
  const target=join(root,'allowed','private');
  if(kind==='directory')await fs.mkdir(target);else await fs.writeFile(target,'private data');
  await fs.writeFile(join(root,'allowed','result.txt'),'result');
  const error=Object.assign(new Error('private ACL'),{code:'EPERM'});
  const method=kind==='directory'?'readdir':'readFile';
  const fileSystem={...fs,[method]:async(path,...args)=>{
    if(resolve(path)===resolve(target))throw error;
    return fs[method](path,...args);
  }};
  return {root,error,fileSystem};
}

for(const kind of ['directory','file']) {
  test(`authorized unreadable ${kind} has explicit boundary evidence, never a fabricated hash`,async t=>{
    const f=await fixture(t,kind),events=[];
    const before=await snapshotWorkspace(f.root);
    const after=await snapshotWorkspace(f.root,{fileSystem:f.fileSystem,access:'bounded_write',allowedPaths:['allowed'],onUnreadable:e=>events.push(e)});
    assert.equal(events.length,1);assert.equal(events[0].path,'allowed/private');
    assert.equal(events[0].coverage,'authorized_boundary_only');assert.equal(events[0].kind,kind);
    assert(!after.has('allowed/private'));assert(after.has('allowed/result.txt'));
    assert.deepEqual(changedWorkspacePaths(before,after),['allowed/private']);
    assert.equal(after.unreadablePaths.get('allowed/private').error_code,'EPERM');
  });
  test(`unreadable ${kind} is fatal for read-only, outside scope, or required artifacts`,async t=>{
    const f=await fixture(t,kind);
    for(const options of [
      {access:'read_only',allowedPaths:['allowed']},
      {access:'bounded_write',allowedPaths:['another']},
      {access:'bounded_write',allowedPaths:['allowed'],requiredPaths:[kind==='directory'?'allowed/private/result.json':'allowed/private']},
    ])await assert.rejects(snapshotWorkspace(f.root,{fileSystem:f.fileSystem,onUnreadable:()=>assert.fail('must not exempt required evidence'),...options}),error=>error===f.error);
  });
}
test('unreadable scope evidence must be persisted; no callback or failed persistence fails',async t=>{
  const f=await fixture(t);
  const options={fileSystem:f.fileSystem,access:'bounded_write',allowedPaths:['allowed']};
  await assert.rejects(snapshotWorkspace(f.root,options),error=>error===f.error);
  await assert.rejects(snapshotWorkspace(f.root,{...options,onUnreadable:()=>{throw new Error('audit unavailable');}}),/audit unavailable/);
});
test('unrelated IO errors remain fatal inside an authorized directory',async t=>{
  const f=await fixture(t);f.error.code='EIO';
  await assert.rejects(snapshotWorkspace(f.root,{fileSystem:f.fileSystem,access:'bounded_write',allowedPaths:['allowed'],onUnreadable:()=>assert.fail('not a permission observation')}),error=>error===f.error);
});
test('root directory failure cannot become an authorized opaque subtree',async t=>{
  const f=await fixture(t);
  await assert.rejects(snapshotWorkspace(f.root,{fileSystem:{...fs,readdir:async()=>{throw f.error;}},access:'bounded_write',allowedPaths:['.'],onUnreadable:()=>assert.fail('root must remain inspectable')}),error=>error===f.error);
});
