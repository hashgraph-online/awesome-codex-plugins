#!/usr/bin/env python3
"""ReOS 2.2.1 · MCP stdio or CLI. No shell interpolation or implicit upload."""
import json, inspect as signature, sys, os, csv, argparse
from pathlib import Path
sys.dont_write_bytecode=True
from apple import inspect,compare_versions
from revyl_check import verify_revyl
from runtime import VERSION,doctor,prepare
from evidence import layout,verify,matrix,timing,check

def correlate(package,evidence,commit,plan,build_id,sha256=''):
    meta=inspect(package,detail=False)
    q=verify(evidence,commit,plan,build_id,sha256)
    bid=meta['selected']
    subset=[r for r in q['matrix'] if r['bundle_id']==bid]
    check(subset,'Bundle ausente no plano')
    import zipfile
    with zipfile.ZipFile(evidence) as z:
        results=json.loads(z.read('run.json'))['results']
    identities={(r['version'],r['build']) for r in results if r['bundle_id']==bid}
    check(identities,'Nenhum estado desse app chegou a ser registrado na execução')
    check(identities=={(meta['app']['version'],meta['app']['build'])},'Versão ou build incompatível')
    return {'app':meta['app'],'executable_sha256':meta['executable_sha256'],'evidence':meta['evidence'],
            'commit':commit,'run_id':build_id,'matrix':subset,'verified':sum(r['status']=='verified' for r in subset),
            'same_executable':meta['executable_sha256']==q['simulator_binaries'].get(bid),
            'scope':'Associação por ID, versão e build. Binários de simulador e aparelho podem diferir. Nenhuma execução física confirmada.'}

TOOLS={
 'verify_revyl':(verify_revyl,'Revisa um fluxo Revyl local com IDs externos, PNGs, eventos e árvores. Sinaliza texto recortado sem aprovar aparência.'),
 'doctor':(doctor,'Confere o MCP local do REA e a presença do launcher Revyl. A sessão e o dispositivo exigem confirmação separada.'),
 'inspect':(inspect,'Analisa pacote IPA ou .app próprio ou autorizado, sem executar. query filtra nomes e extension seleciona o bundle ID de uma extensão.'),
 'compare_versions':(compare_versions,'Compara dois builds locais do mesmo app iOS, seus hashes e dependências.'),
 'prepare':(prepare,'Prepara o perfil paired do Revyl em uma pasta nova com options.json, flows.json e revyl-build.sh dentro de reos. Gera a receita para simulador e IPA arm64 ad hoc. Não inicia nem envia builds.'),
 'matrix':(matrix,'Converte os dois formatos de CSV antigos em plano comum sem aprovar funcionalidades declaradas.'),
 'timing':(timing,'Compara duas janelas de movimento delimitadas em CSV por pts_s.')}
BOOL=('detail',)

def schema(name):
    func,desc=TOOLS[name]
    params=signature.signature(func).parameters
    return {'name':'reos_'+name,'description':desc,'inputSchema':{'type':'object','additionalProperties':False,
        'properties':{k:{'type':'boolean' if k in BOOL else 'string'} for k in params},
        'required':[k for k,v in params.items() if v.default==v.empty]},
        'annotations':{'readOnlyHint':name!='prepare','destructiveHint':False,'openWorldHint':False}}

def invoke(name,args):
    func=TOOLS[name][0]
    signature.signature(func).bind(**args)
    for k,v in args.items():
        check(isinstance(v,bool if k in BOOL else str),'Tipo inválido: '+k)
        if k in ('directory','package','before','after','reference','candidate','evidence','plan','csv_file','flows','destination'):
            check(Path(v).expanduser().is_absolute(),'Use caminhos absolutos em '+k)
    return func(**args)

def safe_error(e):
    return str(e)[:320] if type(e)==ValueError else type(e).__name__+': confira o tipo de arquivo, os campos e os caminhos.'

def mcp():
    for line in sys.stdin:
        reply={'jsonrpc':'2.0','id':None}
        try:
            msg=json.loads(line)
            if not isinstance(msg,dict): raise ValueError('JSON-RPC inválido')
            if 'id' not in msg: continue
            reply['id']=msg['id']
            method=msg['method']
            params=msg.get('params',{})
            if method=='initialize':
                version=params.get('protocolVersion')
                reply['result']={'protocolVersion':version if version in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25') else '2025-06-18',
                    'capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'reos','version':VERSION}}
            elif method=='ping':reply['result']={}
            elif method=='tools/list':reply['result']={'tools':[schema(n) for n in TOOLS]}
            elif method=='tools/call':
                try:
                    full=params['name']
                    check(full.startswith('reos_') and full[5:] in TOOLS,'Ferramenta desconhecida')
                    data=invoke(full[5:],params.get('arguments',{}))
                    reply['result']={'content':[{'type':'text','text':json.dumps(data,ensure_ascii=False)}],
                                     'structuredContent':data,'isError':False}
                except Exception as e:
                    reply['result']={'content':[{'type':'text','text':safe_error(e)}],'isError':True}
            else: reply['error']={'code':-32601,'message':'Unknown method'}
        except Exception:reply['error']={'code':-32600,'message':'Invalid request'}
        print(json.dumps(reply,ensure_ascii=True),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='tool',required=True)
    sub.add_parser('mcp')
    for key,(fn,desc) in TOOLS.items():
        cmd=sub.add_parser(key,description=desc,help=desc)
        for k,v in signature.signature(fn).parameters.items():
            if v.default==v.empty: cmd.add_argument(k)
            elif k in BOOL:
                flags=['--'+k]
                if '_' in k: flags.append('--'+k.replace('_','-'))
                cmd.add_argument(*flags,dest=k,action=argparse.BooleanOptionalAction,default=v.default)
            else:cmd.add_argument('--'+k,default=v.default)
        if key in ('verify_revyl','matrix'):
            cmd.add_argument('--csv',action='store_true',help='Exportar matriz em CSV, quando disponível')
    args=vars(parser.parse_args())
    tool=args.pop('tool')
    if tool=='mcp': return mcp()
    export=args.pop('csv',False)
    try:
        result=invoke(tool,args)
        if export:
            rows=result['matrix']
            w=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]))
            w.writeheader()
            for row in rows:
                w.writerow({k:"'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v for k,v in row.items()})
        else:print(json.dumps(result,indent=2,ensure_ascii=False))
        if result.get('passed') is False or result.get('ready') is False: return 1
        if tool=='verify_revyl' and result['matched'] != result['planned']: return 1
    except Exception as e:
        print(safe_error(e),file=sys.stderr)
        return 2
if __name__=='__main__':sys.exit(main())
