import test from 'node:test';
import assert from 'node:assert/strict';
import {comparePluginVersions,createPluginUpdateChecker,PLUGIN_VERSION_URL} from '../lib/plugin-update.mjs';
import {WorkbenchApi} from '../lib/workbench-api.mjs';
test('console compares patch versions and legacy two-part versions',()=>{
 assert.equal(comparePluginVersions('1.2','1.2.0'),0);assert.equal(comparePluginVersions('1.2.10','1.2.2'),1);
 assert.throws(()=>comparePluginVersions('broken','1.2.2'));
});
test('concurrent console checks share one request, then expire without polling',async()=>{
 let calls=0,time=0;const fetchImpl=async(url,options)=>{calls++;assert.equal(url,PLUGIN_VERSION_URL);assert(options.signal);return {ok:true,json:async()=>({tag_name:'v1.2.2'})};};
 const check=createPluginUpdateChecker({installedVersion:'1.2',fetchImpl,now:()=>time});
 const results=await Promise.all([check(),check(),check()]);assert.equal(calls,1);assert(results.every(item=>item.status==='update_available'));
 await check();assert.equal(calls,1);time=300001;await check();assert.equal(calls,2);
});
test('offline and malformed update metadata stay visible and never mean up-to-date',async()=>{
 for(const fetchImpl of [async()=>{throw new Error('offline');},async()=>({ok:false,status:404}),async()=>({ok:true,json:async()=>({version:'invalid'})})]){
  const api=new WorkbenchApi({configPath:'unused',defaultConfigPath:'unused',fetchImpl});
  const result=await api.request({path:'/api/plugin-update',method:'GET'});assert.equal(result.status,400);assert(result.body.error);assert.equal(result.body.status,undefined);
 }
});
test('console version endpoint does not read Run or Provider configuration',async()=>{
 const api=new WorkbenchApi({configPath:'does-not-exist',defaultConfigPath:'does-not-exist',fetchImpl:async()=>({ok:true,json:async()=>({tag_name:'v99.0.0'})})});
 const result=await api.request({path:'/api/plugin-update',method:'GET'});assert.equal(result.status,200);assert.equal(result.body.status,'update_available');
});

import {createUpdateJob,installRelease} from '../lib/plugin-install.mjs';
import {setImmediate as tick} from 'node:timers/promises';

test('only a stable release tag can offer an update',async()=>{
  assert.match(PLUGIN_VERSION_URL,/\/releases\/latest$/);
  for(const release of [{version:'9.0.0'},{tag_name:'v9.0.0',draft:true},
    {tag_name:'v9.0.0',prerelease:true},{tag_name:'v9.0.0/../main'}]){
    const check=createPluginUpdateChecker({installedVersion:'1.2.7',fetchImpl:async()=>({ok:true,json:async()=>release})});
    await assert.rejects(check(),/Invalid GitHub release tag/);
  }
});

test('workbench refuses arbitrary download targets and stale release selections',async()=>{
  const api=new WorkbenchApi({configPath:'unused',defaultConfigPath:'unused'});
  for(const body of [{version:'1.2.9',url:'https://example.invalid'}, {version:'../main'},{}]){
    assert.equal((await api.request({path:'/api/plugin-update/install',method:'POST',body})).status,400);
  }
  assert.deepEqual((await api.request({path:'/api/plugin-update/install',method:'GET'})).body,{phase:'idle'});
  const fetchImpl=async()=>({ok:true,json:async()=>({tag_name:'v1.2.9'})});
  await assert.rejects(installRelease({version:'1.2.8',installedVersion:'1.2.7',fetchImpl}),/Release changed/);
  await assert.rejects(installRelease({version:'1.2.9',installedVersion:'1.3.0',fetchImpl}),/Release changed/);
});

test('one update runs per server, reports failures and accepts an explicit retry',async()=>{
  let count=0,fail;
  const job=createUpdateJob(async({progress})=>{
    count++;
    progress('downloading');
    if(count===1)await new Promise((_,reject)=>{fail=reject;});
  });
  const body={version:'9.0.0'};
  await Promise.all([job.start(body),job.start(body)]);
  assert.equal(count,1);
  assert.equal(job.status().phase,'downloading');
  fail(Error('offline'));
  await tick();
  assert.equal(job.status().error,'offline');
  await job.start(body);
  await tick();
  assert.equal(job.status().phase,'installed');
  assert.equal(count,2);
});

import {mkdir,mkdtemp,readFile,writeFile,rm,access} from 'node:fs/promises';
import {join} from 'node:path';
import {tmpdir} from './physical-tempdir.mjs';

test('installation retains the running version and rolls back a rejected activation',async t=>{
  const home=await mkdtemp(join(tmpdir(),'update-test-'));
  t.after(()=>rm(home,{recursive:true,force:true}));
  const name='codex-agents-workflow',root=join(home,'plugins','cache',name,name);
  const version='1.2.9',installedVersion='1.2.8';
  await mkdir(join(root,installedVersion),{recursive:true});
  const old=join(root,installedVersion,'existing');
  await writeFile(old,'intact');
  const fetchImpl=async()=>({ok:true,json:async()=>({tag_name:'v'+version})});
  const downloadRelease=async directory=>{
    for(const file of ['.codex-plugin/plugin.json','control-plane/package.json']){
      const path=join(directory,'plugins',name,file);
      await mkdir(join(path,'..'),{recursive:true});
      await writeFile(path,JSON.stringify({version}));
    }
  };
  const stageInstall=async({cacheRoot})=>mkdir(join(cacheRoot,version),{recursive:true});
  const phases=[];
  const options={home,version,installedVersion,downloadRelease,fetchImpl,stageInstall,progress:p=>phases.push(p)};
  await assert.rejects(installRelease({...options,registry:async()=>installedVersion}),/did not select/);
  await assert.rejects(access(join(root,version)),{code:'ENOENT'});
  assert.equal(await readFile(old,'utf8'),'intact');
  phases.length=0;
  const registry=async()=>access(join(root,version)).then(()=>version,()=>installedVersion);
  await installRelease({...options,registry});
  assert.deepEqual(phases,['downloading','verifying','installing','activating']);
  assert.equal(await registry(),version);
  assert.equal(await readFile(old,'utf8'),'intact');
});
