import {useEffect,useState} from 'react';
import {request,useLocale,type Json} from './shared';
declare const __CODEX_WORKFLOW_VERSION__:string;
const repository='https://github.com/TohmaN233/codex-agents-workflow';
export function PluginUpdate(){
  const t=useLocale(),[update,setUpdate]=useState<Json|null>(null),[error,setError]=useState('');
  const [job,setJob]=useState<Json>({phase:'idle'});
  const busy=!['idle','installed','failed'].includes(job.phase);
  const phases:Record<string,string>={
    checking:t('检查正式版…','Checking release…'),
    downloading:t('正在下载…','Downloading…'),
    verifying:t('正在校验…','Verifying…'),
    installing:t('正在安装…','Installing…'),
    activating:t('确认安装版本…','Checking installation…'),
  };
  async function install(){
    setJob({phase:'checking'});
    try{
      setJob(await request('/api/plugin-update/install',{version:update?.latest_version}));
    }catch(cause){setJob({phase:'failed',error:String(cause)});}
  }
  useEffect(()=>{
    if(job.phase!=='idle'&&!busy)return;
    let active=true,timer:number;
    async function poll(){
      try{
        const value=await request('/api/plugin-update/install');
        if(!active)return;
        setJob(value);
        if(phases[value.phase])timer=window.setTimeout(poll,800);
      }catch(cause){
        if(active&&busy)setJob({phase:'failed',error:String(cause)});
      }
    }
    if(job.phase==='idle')void poll();
    else timer=window.setTimeout(poll,800);
    return ()=>{active=false;window.clearTimeout(timer);};
  },[job.phase,busy]);
  useEffect(()=>{
    let mounted=true, pending=false;
    async function check(){
      if(pending)return;
      pending=true;
      try{
        const value=await request('/api/plugin-update');
        if(mounted){setUpdate(value);setError('');}
      }catch(cause){
        if(mounted){setUpdate(null);setError(String(cause));}
      }finally{pending=false;}
    }
    void check();
    const onVisible=()=>{if(!document.hidden)void check();};
    document.addEventListener('visibilitychange',onVisible);
    const timer=window.setInterval(onVisible,5*60*1000);
    return ()=>{mounted=false;window.clearInterval(timer);document.removeEventListener('visibilitychange',onVisible);};
  },[]);
  const stale=update?.installed_version && update.installed_version!==__CODEX_WORKFLOW_VERSION__;
  return <div className="plugin-update">
    {job.phase==='installed'?<span role="status">{t(`已安装 v${job.version}，重新连接插件后生效`,`Installed v${job.version}. Reconnect the plugin to activate.`)}</span>:<>
      <span>v{update?.installed_version ?? __CODEX_WORKFLOW_VERSION__}</span>
      {stale&&<span role="status">{t(`页面版本 v${__CODEX_WORKFLOW_VERSION__}，请重新打开`,`Page v${__CODEX_WORKFLOW_VERSION__} — reopen this view`)}</span>}
      {busy?<span role="status">{phases[job.phase]}</span>:update?.status==='update_available'?
        <button type="button" className="plugin-update-available" onClick={install}>{t(`更新至 v${update.latest_version}`,`Update to v${update.latest_version}`)}</button>:
        update&&!stale&&<span role="status" className="muted">{update.status==='ahead'?t('本地版本较新','Local version is newer'):t('已是最新','Up to date')}</span>}
      {job.phase==='failed'&&<span role="alert">{t('更新失败','Update failed')} · {job.error}</span>}
      {error&&<span role="status" title={error}>{t('无法检查更新','Update check unavailable')}</span>}
    </>}
    <a className="plugin-star" href={repository} target="_blank" rel="noopener noreferrer" aria-label={t('在 GitHub 为项目点 Star','Star the project on GitHub')}>☆ Star</a>
  </div>;
}
