"""Review one Revyl session and an independent, single-flow plan locally."""
from pathlib import Path
import json, math
from apple import digest
from evidence import plan_rows, png, check
from pixels import unique, limited

def box(obj):
    f=obj['frame']
    x,y,w,h=[f[k] for k in ('x','y','width','height')]
    check(all(type(v) in (int,float) and math.isfinite(v) for v in (x,y,w,h)) and w>=0 and h>=0,'Frame inválido')
    return x,y,x+w,y+h

def intersect(a,b):
    return max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])

def nodes(items,area,depth=0):
    check(depth<96 and type(items)==list,'Hierarquia inválida')
    for item in items:
        frame=box(item)
        visible=intersect(area,frame)
        yield item,frame,visible
        yield from nodes(item.get('children',[]),visible,depth+1)

def hits(tree,app_name,expect,size):
    check(type(tree)==list and len(tree)==1 and tree[0]['type']=='Application'
          and tree[0]['AXLabel']==app_name,'Aplicativo visível divergente ou ambíguo')
    screen=box(tree[0])
    w,h=screen[2:]
    check(screen[:2]==(0,0) and min(w,h)>0 and abs(size[0]/w-size[1]/h)<0.01,'Escala de tela inconsistente')
    listing=list(nodes(tree,screen))
    covers=[f for r,f,_ in listing if r.get('type') in ('TabBar','Keyboard') or r.get('AXLabel')=='Tab Bar']
    found=[]
    for r,f,v in listing:
        text=r.get('AXLabel') or r.get('title') or ''
        if not isinstance(text,str) or expect not in text or r['type']=='Application': continue
        reasons=[]
        if v[2]<=v[0] or v[3]<=v[1]:reasons.append('outside')
        elif v!=f:reasons.append('clipped')
        if r.get('subrole')!='AXTabButton' and 'TabButton' not in r.get('traits',[]):
            for cover in covers:
                x,y,u,t=intersect(v,cover)
                if x<u and y<t:reasons.append('overlap')
        found.append({'bounds_pt':list(f),'risk':sorted(set(reasons))})
    return found

def verify_revyl(directory,plan,session_id,build_id,app_name):
    """The caller supplies an independent session ID, version ID, app label and plan."""
    root=Path(directory).resolve(strict=True)
    check(root.is_dir() and app_name.strip() and session_id.strip() and build_id.strip(),'Faltam diretório ou IDs')
    def read(rel,limit):
        p=(root/rel).resolve(strict=True)
        check(root in p.parents,'Arquivo fora do caso')
        return limited(p,limit)
    raw=limited(Path(plan),4)
    doc=json.loads(raw,object_pairs_hook=unique)
    ids=plan_rows(doc)
    check(len(doc['flows'])==1,'Separe os planos por fluxo para Revyl')
    log=read('events.jsonl',8)
    records=[json.loads(line,object_pairs_hook=unique) for line in log.splitlines() if line.strip()]
    check([r['id'] for r in records]==list(ids),'Ordem, falta ou duplicação de ID. Separe repetições da tentativa final.')
    matrix=[]
    for r in records:
        key=r['id']
        st=ids[key]
        check(r['session_id']==session_id and r['build']==build_id and r['plan_sha256']==digest(raw),
              'Sessão, versão ou plano incorreto em '+key)
        check(r['expect']==st['expect'] and r['action']==st.get('press','open'),'Ação ou condição alterada em '+key)
        frame=read('frames/'+key+'.png',40)
        ax=read('trees/'+key+'.json',8)
        check(digest(frame)==r['frame_sha256'] and digest(ax)==r['tree_sha256'],'Arquivo modificado em '+key)
        size=png(frame)
        tree=json.loads(ax,object_pairs_hook=unique)
        evidence=hits(tree,app_name,st['expect'],size)
        xy=r.get('xy')
        if st.get('press'):
            w,h=box(tree[0])[2:]
            check(type(xy)==list and len(xy)==2 and all(type(n) in (int,float) and 0<=n<end for n,end in zip(xy,[w,h])),
                  'Toque ausente ou fora da tela em '+key)
        else:check(xy is None,'Toque inesperado em '+key)
        ok=bool(evidence) and r.get('matched') is True
        clean=ok and len(evidence)==1 and not evidence[0]['risk']
        matrix.append(dict(requirement_id=key,screen_id=st['screen_id'],state_id=st['state_id'],xy=xy,
                           evidence=evidence,tree_match=ok,geometry_candidate=clean,frame_sha256=digest(frame),tree_sha256=digest(ax)))
    return dict(origin='revyl',session_id=session_id,build_id=build_id,plan_sha256=digest(raw),events_sha256=digest(log),
                app_label=app_name,planned=len(ids),matched=sum(x['tree_match'] for x in matrix),
                geometry_candidates=sum(x['geometry_candidate'] for x in matrix),matrix=matrix,
                functional_verdict=None,strict_pixel_verdict=None,
                scope='Integridade local, rótulos e interseções estimadas. Confira no provedor a sessão, versão e pacote. Revise cada imagem e cada ação com dois subagentes.')
