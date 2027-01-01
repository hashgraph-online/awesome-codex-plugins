#!/usr/bin/env python3
"""Walk one reviewed ReOS flow in an authorized, already-open Revyl iOS test session.

Only hierarchy, screenshot and one tap per action are allowed. No creation, installation,
relaunch, retry of a tap, or shutdown. The caller owns the session lifecycle.
"""
import argparse, hashlib, json, math, os, re, struct, subprocess, sys, tempfile, time
from pathlib import Path

ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,70}')
SESSION = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}')

class Stop(Exception):
    pass

def require(ok, reason):
    if not ok:
        raise Stop(reason)

def unique(pairs):
    out = {}
    for k,v in pairs:
        require(k not in out, 'Chave JSON duplicada.')
        out[k] = v
    return out

def parse(raw):
    return json.loads(raw,object_pairs_hook=unique)

def text(v):
    return isinstance(v,str) and 0 < len(v) <= 400 and bool(v.strip())

def sha(b):
    return hashlib.sha256(b).hexdigest()

def load(a):
    require(a.plan.stat().st_size<=4*1024**2,'Plano acima de 4 MiB.')
    raw = a.plan.read_bytes()
    flows = parse(raw)['flows']
    matches = [f for f in flows if f['flow_id']==a.flow_id]
    require(len(flows)==len(matches)==1,'Selecione um único fluxo existente.')
    flow = matches[0]
    require(isinstance(flow.get('bundle_id'),str) and re.fullmatch(r'[A-Za-z0-9.-]+',flow['bundle_id']), 'Informe bundle_id válido no fluxo.')
    steps = flow['steps']
    require(0 < len(steps) <= 240, 'Fluxo vazio ou longo demais.')
    keys = set()
    for i,step in enumerate(steps):
        k = step['requirement_id']
        require(ID.fullmatch(k) and k.casefold() not in keys, 'ID inválido ou repetido.')
        keys.add(k.casefold())
        require(text(step['expect']) and ID.fullmatch(step['screen_id']) and ID.fullmatch(step['state_id']),
                'Passo sem expectativa ou sem tela e estado válidos.')
        require(('press' not in step if i==0 else text(step.get('press'))),
                'A primeira etapa observa a tela atual. As demais exigem press.')
    points = parse(a.points.read_bytes()) if a.points else {}
    allowed = {s['requirement_id'] for s in steps[1:]}
    require(isinstance(points,dict) and set(points)<=allowed,'Mapa de pontos fora do fluxo.')
    for spec in points.values():
        required = {'x','y','width','height','require','mode'}
        require(isinstance(spec,dict) and spec.get('mode') in ('missing','inside') and
                required <= set(spec) <= required|{'anchor'} and text(spec['require']),
                'Ponto exige modo, texto e geometria.')
        require(all(type(spec[n]) is int for n in ('x','y','width','height')) and
                0 < spec['x'] < spec['width'] and 0 < spec['y'] < spec['height'],
                'Coordenadas devem ser inteiras e internas à tela em pontos.')
        if spec['mode']=='missing' or 'anchor' in spec:
            require(text(spec.get('anchor')),'Âncora única obrigatória para alvo ausente.')
    return steps,points,sha(raw)

def title(node):
    return node.get('AXLabel') or node.get('title') or ''

def rect(node):
    f = node.get('frame') or {}
    values = [f.get(k) for k in ('x','y','width','height')]
    if all(type(n) in (int,float) and math.isfinite(n) for n in values) and min(values[2:])>0:
        return values
    return None

def center(node):
    x,y,w,h = rect(node)
    return [round(x+w/2),round(y+h/2)]

class Screen:
    def __init__(self,raw,name):
        roots = parse(raw)
        require(isinstance(roots,list) and len(roots)==1 and roots[0].get('role')=='AXApplication'
                and roots[0].get('type')=='Application' and roots[0].get('AXLabel')==name,'O app visível diverge da sessão de teste esperada.')
        geometry = rect(roots[0])
        require(geometry and geometry[:2]==[0,0], 'Janela sem geometria confiável.')
        self.width,self.height = geometry[2:]
        stack = list(roots[0].get('children',[]))
        self.nodes = []
        while stack:
            n = stack.pop()
            self.nodes.append(n)
            stack.extend(n.get('children',[]))
            require(len(self.nodes)<=50000,'Árvore grande demais.')
        self.visible = [n for n in self.nodes if rect(n) and self.on_screen(center(n))]

    def on_screen(self,pos):
        return 0 < pos[0] < self.width and 0 < pos[1] < self.height

    def expected(self,expect):
        return any(expect in title(n) for n in self.visible)

    @staticmethod
    def match(node,selector):
        if selector.startswith('id='):
            return node.get('AXUniqueId')==selector[3:]
        return title(node)==selector or (selector=='Back' and node.get('AXUniqueId')=='BackButton')

    def single(self,selector):
        matches = [n for n in self.visible if self.match(n,selector)]
        require(len(matches)==1 and matches[0].get('enabled') is True,
                'Alvo ausente, desativado ou ambíguo. Nenhum toque enviado.')
        return matches[0]

    def target(self,selector,spec):
        if not spec:
            return center(self.single(selector))
        require((self.width,self.height)==(spec['width'],spec['height']) and
                any(title(n)==spec['require'] for n in self.visible),
                'Dimensões ou texto de pré-condição divergentes.')
        if 'anchor' in spec:
            self.single(spec['anchor'])
        pos = [spec['x'],spec['y']]
        if spec['mode']=='missing':
            require(not any(self.match(n,selector) for n in self.nodes),
                    'O alvo apareceu na árvore. Reavalie a exceção.')
        else:
            x,y,w,h = rect(self.single(selector))
            require(x < pos[0] < x+w and y < pos[1] < y+h, 'Ponto fora do controle.')
        return pos

def call(a,operation,*params):
    cmd=[str(a.launcher),'device',operation,*params,'--session-id',a.session_id,
         '--intent','Auditar o fluxo autorizado com dados sintéticos']
    try:
        r=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL,timeout=55)
    except subprocess.TimeoutExpired:
        raise Stop('Tempo esgotado. Não repetir a ação. Confira a sessão.') from None
    require(r.returncode==0, 'CLI falhou em '+operation+'. Confira a sessão antes de continuar.')

def read(a,operation):
    # A failed command may have left a partial output. Never consume or reuse it.
    with tempfile.TemporaryDirectory(dir=a.out) as tmp:
        path=Path(tmp)/('tree.json' if operation=='hierarchy' else 'frame.png')
        call(a,operation,'--out',str(path))
        require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=(8 if operation=='hierarchy' else 40)*1024**2,
                'Saída de leitura ausente ou inválida.')
        return path.read_bytes()

def walk(a):
    steps,points,plan_hash = load(a)
    a.out.mkdir(mode=0o700,exist_ok=False)
    for folder in ('trees','frames'):
        (a.out/folder).mkdir(mode=0o700)
    with (a.out/'events.jsonl').open('x',encoding='utf-8') as log:
        for i,step in enumerate(steps):
            k=step['requirement_id']
            pos=None
            print(k,'observando' if not i else 'verificando alvo',flush=True)
            if i:
                before=Screen(read(a,'hierarchy'),a.app_name)
                require(before.expected(steps[i-1]['expect']), 'O estado anterior mudou. Toque cancelado.')
                pos=before.target(step['press'],points.get(k))
                call(a,'tap','--x',str(pos[0]),'--y',str(pos[1]))
                time.sleep(a.settle)
            raw=read(a,'hierarchy')
            screen=Screen(raw,a.app_name)
            image=read(a,'screenshot')
            require(image.startswith(b'\x89PNG\r\n\x1a\n') and image[12:16]==b'IHDR' and image[-8:-4]==b'IEND',
                    'PNG inválido.')
            w,h=struct.unpack('>II',image[16:24])
            require(w>0 and h>0 and abs(w/screen.width-h/screen.height)<0.01,
                    'A imagem e a janela têm proporções diferentes.')
            verified=screen.expected(step['expect'])
            (a.out/'trees'/(k+'.json')).write_bytes(raw)
            (a.out/'frames'/(k+'.png')).write_bytes(image)
            entry=dict(session_id=a.session_id,build=a.build_version_id,time=time.time(),
                       plan_sha256=plan_hash,id=k,action=step.get('press','open'),xy=pos,
                       expect=step['expect'],matched=verified,tree_sha256=sha(raw),frame_sha256=sha(image))
            log.write(json.dumps(entry)+'\n')
            log.flush()
            print(k,'OK' if verified else 'FALHA',flush=True)
            if not verified:
                return 1
    return 0

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('launcher','plan','out'):
        p.add_argument('--'+key,type=Path,required=True)
    for key in ('session-id','build-version-id','app-name','flow-id'):
        p.add_argument('--'+key,required=True)
    p.add_argument('--points',type=Path,help='JSON com exceções condicionadas por requisito')
    p.add_argument('--settle',type=float,default=0.75,help='Segundos após cada toque')
    p.add_argument('--execute',action='store_true',help='Confirma sessão autorizada e build própria')
    a=p.parse_args()
    os.umask(0o077)
    try:
        require(a.execute,'Revise plano, app e sessão. Use --execute para autorizar esta execução.')
        require(a.launcher.is_absolute() and a.launcher.is_file() and os.access(a.launcher,os.X_OK),
                'Informe o caminho absoluto do launcher autenticado.')
        require(SESSION.fullmatch(a.session_id) and SESSION.fullmatch(a.build_version_id) and
                ID.fullmatch(a.flow_id) and text(a.app_name) and 0<=a.settle<=30, 'Argumentos inválidos.')
        return walk(a)
    except Stop as exc:
        print('Parada:',exc,file=sys.stderr)
    except FileExistsError:
        print('Escolha uma pasta de saída inédita.',file=sys.stderr)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError,OverflowError,struct.error) as exc:
        print('Parada:',type(exc).__name__,'Confira entradas, arquivos e sessão.',file=sys.stderr)
    return 2

if __name__=='__main__':
    sys.exit(main())
