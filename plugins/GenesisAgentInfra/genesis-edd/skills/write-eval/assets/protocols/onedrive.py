"""OneDrive Graph driveItems. The store is run-local and never opens a share URL."""
import base64
import copy
import hashlib
import json
import re
import uuid
from urllib.parse import unquote, urlencode


class Failure(ValueError):
    def __init__(self,code,status):
        super().__init__(code)
        self.status=status


def check(ok, code="invalidRequest", status=400):
    if not ok:
        raise Failure(code,status)


def uid():
    return uuid.uuid4().hex


def who(state):
    return state["identity"][0]["id"]


def parent(row):
    return row.get("parentReference",{}).get("id")


def get(state,key):
    row=next((r for r in state["files"] if r["id"]==key),None)
    check(row,"itemNotFound",404)
    return row


def access(state,row,role="read"):
    viewer=who(state)
    while row:
        if row["owner_id"]==viewer:
            return True
        for grant in state["permissions"]:
            if grant["item_id"]==row["id"] and grant["principal"]==viewer and (role=="read" or role in grant["roles"]):
                return True
        # The root namespace is visible to its owner. Shared items placed
        # there keep their original owner's protection.
        key=parent(row)
        row=get(state,key) if key and key!="root" else None
    return False


def require(state,row,role="read"):
    check(access(state,row,role),"accessDenied",403)


def filename(name):
    check(isinstance(name,str) and name.strip()==name and 0<len(name)<=255 and not name.endswith(".")
          and not re.search(r'[\x00-\x1f"*:<>?/\\|]',name))
    return name


def child(state,folder,name):
    check("folder" in folder,"notAFolder",400)
    return next((r for r in state["files"] if parent(r)==folder["id"] and r["name"].casefold()==name.casefold()),None)


def touch(row):
    row["eTag"]='"'+row["id"]+','+uid()+'"'


def content(row,data):
    check("folder" not in row)
    raw=base64.b64decode(data,validate=True)
    check(len(raw)<=65536,"maxFileSizeExceeded",413)
    row.update(content_base64=data,size=len(raw),file={"mimeType":"application/octet-stream",
               "hashes":{"sha1Hash":hashlib.sha1(raw).hexdigest().upper()}})
    touch(row)


def make(state,folder,name,is_folder,key=None,owner=None,data=""):
    filename(name)
    check(not child(state,folder,name),"nameAlreadyExists",409)
    key=key or uid()
    check(re.fullmatch("[A-Za-z0-9!_.-]{1,160}",key) and key not in (".","..")
          and not any(r["id"]==key for r in state["files"]))
    row=dict(id=key,name=name,size=0,owner_id=owner or who(state),parentReference={"id":folder["id"],"driveId":"drive"})
    if is_folder:
        row["folder"]={}
        touch(row)
    else:
        content(row,data)
    state["files"].append(row)
    return row


def grant(state,row,principal,roles):
    check(isinstance(principal,str) and principal and roles in (["read"],["write"]))
    check(principal!=row["owner_id"])
    existing=next((p for p in state["permissions"] if p["item_id"]==row["id"] and p["principal"]==principal),None)
    if existing is None:
        existing=dict(id=uid(),item_id=row["id"],principal=principal,
                      grantedToV2={"user":{"email" if "@" in principal else "id":principal}})
        state["permissions"].append(existing)
    existing["roles"]=roles
    return existing


def seed(state):
    raw=state["files"]
    check(len(state["identity"])<=1 and len(raw)<=500)
    if not state["identity"]:
        state["identity"]=[{"id":"user-1"}]
    check(isinstance(who(state),str) and who(state))
    root=dict(id="root",name="root",folder={},root={},size=0,owner_id=who(state))
    touch(root)
    state.update(files=[root],permissions=[])
    pending=list(raw)
    while pending:
        unresolved=[]
        known={f["id"]:f for f in state["files"]}
        for data in pending:
            folder=known.get(data.get("parent_id") or "root")
            if not folder:
                unresolved.append(data)
                continue
            is_folder=data.get("folder",False)
            check(type(is_folder) is bool and not (is_folder and data.get("content_base64")))
            row=make(state,folder,data["name"],is_folder,data.get("id"),
                     data.get("owner_id") or folder["owner_id"],data.get("content_base64",""))
            for entry in data.get("permissions",[]):
                grant(state,row,entry.get("user_id") or entry.get("email"),entry["roles"])
        check(len(unresolved)<len(pending))
        pending=unresolved


def metadata(state,row,q):
    result={k:v for k,v in row.items() if k not in ("content_base64","owner_id","worksheets","sessions")}
    if "folder" in row:
        count=sum(parent(r)==row["id"] and access(state,r) for r in state["files"])
        result["folder"]={"childCount":count}
    if "$select" in q:
        result={k:result[k] for k in q["$select"].split(",") if k in result}
    return result


def permission(row):
    return {k:v for k,v in row.items() if k not in ("item_id","principal")}


def rename(state,row,target,name):
    check(row["id"]!="root" and "folder" in target)
    require(state,target,"write")
    ancestor=target
    while ancestor:
        check(ancestor!=row,"invalidRequest")
        ancestor=get(state,parent(ancestor)) if parent(ancestor) else None
    duplicate=child(state,target,filename(name))
    check(not duplicate or duplicate is row,"nameAlreadyExists",409)
    row.update(name=name,parentReference={"id":target["id"],"driveId":"drive"})
    touch(row)


def resolve(state,path,method):
    root=get(state,"root")
    if path in ("root","root/children"):
        return root,path.partition("/")[2],False
    parts=path.split("/")
    if parts[0]=="items":
        key=unquote(parts[1])
        if not key.endswith(":"):
            return get(state,key),"/".join(parts[2:]),False
        row=get(state,key[:-1])
        path="/".join(parts[2:])
    else:
        check(path.startswith("root:/"))
        row=root
        path=path[6:]
    address,_,suffix=path.partition(":/")
    names=[filename(unquote(s)) for s in address.split("/")]
    check(len(names)<=40)
    for n,name in enumerate(names):
        require(state,row)
        found=child(state,row,name)
        if not found and n==len(names)-1 and method=="PUT" and suffix=="content":
            require(state,row,"write")
            return make(state,row,name,False),suffix,True
        check(found,"itemNotFound",404)
        row=found
    return row,suffix,False


def execute(state,req):
    path=req["path"].removeprefix("/v1.0/me/drive").strip("/")
    method=req["method"]
    body=req["body"] if req["body"] is not None else {}
    q={k:v[0] for k,v in req["query"].items()}
    check(isinstance(body,dict))
    if not path:
        return 200,dict(id="drive",name="OneDrive",driveType="business",owner={"user":{"id":who(state)}})
    row,op,created=resolve(state,path,method)
    require(state,row,"read" if method=="GET" else "write")
    if op=="children":
        check("folder" in row)
        if method=="GET":
            rows=[r for r in state["files"] if parent(r)==row["id"] and access(state,r)]
            order=q.get("$orderby","name").split()
            check(order in (["name"],["name","asc"],["name","desc"]))
            rows.sort(key=lambda r:r["name"].casefold(),reverse=order[-1]=="desc")
            limit,offset=int(q.get("$top",200)),int(q.get("$skiptoken",0))
            check(1<=limit<=1000 and offset>=0)
            data={"value":[metadata(state,r,q) for r in rows[offset:offset+limit]]}
            if len(rows)>offset+limit:
                data["@odata.nextLink"]=req["path"]+"?"+urlencode({**q,"$skiptoken":offset+limit})
            return 200,data
        check(method=="POST" and body["folder"]=={})
        name=filename(body["name"])
        conflict=body.get("@microsoft.graph.conflictBehavior","fail")
        check(conflict in ("fail","rename"))
        if conflict=="rename":
            i=1
            while child(state,row,name):
                name=body["name"]+" "+str(i)
                i+=1
        return 201,metadata(state,make(state,row,name,True),{})
    if op=="content":
        check("file" in row)
        if method=="GET":
            return 200,{"content_base64":row["content_base64"]}
        check(method=="PUT")
        content(row,body["content_base64"])
        return 201 if created else 200,metadata(state,row,{})
    if op=="invite":
        check(row["owner_id"]==who(state),"accessDenied",403)
        check(method=="POST" and isinstance(body["recipients"],list) and 1<=len(body["recipients"])<=50)
        grants=[grant(state,row,u.get("objectId") or u.get("email"),body["roles"]) for u in body["recipients"]]
        return 200,{"value":[permission(p) for p in grants]}
    if op=="permissions" or op.startswith("permissions/"):
        grants=[g for g in state["permissions"] if g["item_id"]==row["id"] and
                (row["owner_id"]==who(state) or g["principal"]==who(state))]
        if op=="permissions":
            check(method=="GET")
            return 200,{"value":[permission(p) for p in grants]}
        selected=next((g for g in grants if g["id"]==op.split("/",1)[1]),None)
        check(selected,"itemNotFound",404)
        if method=="GET":
            return 200,permission(selected)
        check(row["owner_id"]==who(state),"accessDenied",403)
        if method=="DELETE":
            state["permissions"].remove(selected)
            return 204,None
        check(method=="PATCH")
        return 200,permission(grant(state,row,selected["principal"],body["roles"]))
    check(not op,"itemNotFound",404)
    if method=="GET":
        return 200,metadata(state,row,q)
    check(row["id"]!="root")
    if method=="DELETE":
        remove={row["id"]}
        while True:
            also={r["id"] for r in state["files"] if parent(r) in remove}-remove
            if not also:
                break
            remove.update(also)
        for r in state["files"]:
            if r["id"] in remove:
                require(state,r,"write")
        state["files"]=[r for r in state["files"] if r["id"] not in remove]
        state["permissions"]=[g for g in state["permissions"] if g["item_id"] not in remove]
        return 204,None
    check(method=="PATCH" and body and body.keys()<={"name","parentReference"})
    ref=body.get("parentReference",{})
    check(ref.get("driveId","drive")=="drive")
    rename(state,row,get(state,ref.get("id",parent(row))),body.get("name",row["name"]))
    return 200,metadata(state,row,{})


def respond(service,route,request):
    writing=request["method"]!="GET"
    state=copy.deepcopy(service.state) if writing else service.state
    try:
        code,data=execute(state,request)
        if writing:
            check(len(json.dumps(state,allow_nan=False))<=500000,"quotaLimitReached",507)
            service.state=state
        binary=isinstance(data,dict) and "content_base64" in data
        return code,data,{"content-type":"application/octet-stream"} if binary else {}
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError) as exc:
        err=exc if isinstance(exc,Failure) else Failure("invalidRequest",400)
        return err.status,{"error":{"code":str(err),"message":str(err)}},{}


respond.seed=seed
respond.make=make
respond.content=content
respond.access=access
