import {useEffect,useState} from 'react';
import {request,useLocale,type Json} from './shared';
declare const __CODEX_WORKFLOW_VERSION__:string;
const repository='https://github.com/TohmaN233/codex-agents-workflow';
export function PluginUpdate(){
  const t=useLocale(),[update,setUpdate]=useState<Json|null>(null),[error,setError]=useState('');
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
    <span>v{update?.installed_version ?? __CODEX_WORKFLOW_VERSION__}</span>
    {stale&&<span role="status">{t(`页面版本 v${__CODEX_WORKFLOW_VERSION__}，请重新打开`,`Page v${__CODEX_WORKFLOW_VERSION__} — reopen this view`)}</span>}
    {update&&(!stale||update.status==='update_available')&&<span role="status">{update.status==='update_available'?<a className="plugin-update-available" href={repository+'#installation'} target="_blank" rel="noopener noreferrer">{t(`有更新 v${update.latest_version}`,`Update available: v${update.latest_version}`)}</a>:<span className="muted">{update.status==='ahead'?t('本地版本较新','Local version is newer'):t('已是最新','Up to date')}</span>}</span>}
    {error&&<span role="status" title={error}>{t('无法检查更新','Update check unavailable')}</span>}
    <a className="plugin-star" href={repository} target="_blank" rel="noopener noreferrer" aria-label={t('在 GitHub 为项目点 Star','Star the project on GitHub')}>☆ Star</a>
  </div>;
}
