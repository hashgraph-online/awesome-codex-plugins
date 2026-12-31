import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {homedir} from 'node:os';
import {join,resolve} from 'node:path';
import {mkdtemp,readFile,rename,rm,mkdir,lstat} from 'node:fs/promises';
import {installLocal} from '../../scripts/install-local.mjs';
import {noSymlinks} from './workflow-paths.mjs';
import {comparePluginVersions,createPluginUpdateChecker,PLUGIN_REPOSITORY} from './plugin-update.mjs';

const exec=promisify(execFile);
const name='codex-agents-workflow';
const cache=home=>join(home,'plugins','cache',name,name);
const cli=process.env.CODEX_CLI_PATH||'codex';
const options={windowsHide:true,timeout:60000,maxBuffer:2*1024*1024};
const metadata=async path=>JSON.parse(await readFile(path,'utf8'));

async function registeredVersion(home){
  const {stdout}=await exec(cli,['plugin','list','--marketplace',name,'--json'],
    {...options,env:{...process.env,CODEX_HOME:home}});
  const entries=JSON.parse(stdout).installed.filter(p=>p.pluginId===name+'@'+name&&p.enabled&&p.installed);
  if(entries.length!==1)throw Error('Expected one enabled Codex Agents Workflow installation');
  return entries[0].version;
}

async function download(directory,version){
  // The UI supplies no repository, command, local path or revision.
  const env={...process.env,GIT_TERMINAL_PROMPT:'0'};
  for(const key of ['GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY'])delete env[key];
  const git=args=>exec('git',args,{...options,cwd:directory,env});
  await git(['init','--quiet']);
  await git(['fetch','--quiet','--depth=1','--no-tags',PLUGIN_REPOSITORY+'.git','refs/tags/v'+version]);
  await git(['checkout','FETCH_HEAD','--','.agents/plugins/marketplace.json','plugins/'+name]);
}

// Install in a disposable CLI home. Neither the user's marketplace checkout
// nor the running server's files participate in installation or retirement.
export async function installRelease({version,installedVersion,progress,
  home=resolve(process.env.CODEX_HOME||join(homedir(),'.codex')),
  fetchImpl=globalThis.fetch,downloadRelease=download,registry=registeredVersion,stageInstall=installLocal}){
  const release=await createPluginUpdateChecker({installedVersion,fetchImpl})();
  if(release.status!=='update_available'||version!==release.latest_version)
    throw Error('Release changed. Check for updates again.');
  const root=cache(home);
  await noSymlinks(root);
  const current=await registry(home);
  if(current===version)return;
  if(current!==installedVersion||comparePluginVersions(version,current)<=0)
    throw Error('The active plugin changed. Reopen the workbench.');
  const staging=await mkdtemp(join(home,'.caw-update-'));
  try{
    progress('downloading');
    await downloadRelease(staging,version);
    const source=join(staging,'plugins',name);
    progress('verifying');
    for(const file of ['.codex-plugin/plugin.json','control-plane/package.json']){
      const path=join(source,file);
      await noSymlinks(path);
      if((await metadata(path)).version!==version)throw Error('Release version mismatch');
    }
    const isolated=join(staging,'home');
    await mkdir(isolated);
    progress('installing');
    await stageInstall({sourceRoot:source,currentVersion:version,codexHome:isolated,cacheRoot:cache(isolated),
      runCli:(_,args,opts)=>exec(cli,args,{...options,env:opts.env,windowsHide:true})});
    const candidate=join(cache(isolated),version);
    await noSymlinks(candidate);
    const target=join(root,version);
    progress('activating');
    if(await registry(home)!==current)throw Error('Another installation changed the active plugin');
    if(await lstat(target).catch(error=>{if(error.code!=='ENOENT')throw error;return null;}))
      throw Error('The target plugin directory already exists. Reopen the workbench.');
    // Publish only fully verified bytes, on the same volume. Leave the
    // previous directory intact for active Runs and existing MCP connections.
    await rename(candidate,target);
    try{
      if(await registry(home)!==version)throw Error('Codex did not select the new version');
    }catch(error){
      await rename(target,candidate);
      if(await registry(home)!==current)throw Error('Could not confirm rollback in Codex');
      throw error;
    }
  }finally{
    await rm(staging,{recursive:true,force:true,maxRetries:3}).catch(error=>console.error('CAW staging cleanup:',error.code));
  }
}

export function createUpdateJob(install=installRelease){
  let state={phase:'idle'};
  let running=false;
  return {
    status:()=>state,
    async start(body){
      if(!body||Object.keys(body).length!==1||typeof body.version!=='string'||!/^\d+\.\d+\.\d+$/.test(body.version))
        throw Error('Expected only a release version');
      if(running||state.phase==='installed')return state;
      const {version:installedVersion}=await metadata(new URL('../package.json',import.meta.url));
      if(running)return state;
      const version=body.version;
      running=true;
      const progress=phase=>{state={phase,version};};
      progress('checking');
      void install({version,installedVersion,progress}).then(()=>progress('installed'),error=>{
        state={phase:'failed',version,error:error.message.split('\n')[0].slice(0,240)};
      }).finally(()=>{running=false;});
      return state;
    },
  };
}
export const updateJob=createUpdateJob();
