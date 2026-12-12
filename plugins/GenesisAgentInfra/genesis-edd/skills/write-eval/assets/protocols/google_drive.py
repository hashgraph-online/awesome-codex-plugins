"""Drive v3. One synthetic My Drive owner, folder graph and explicit grants."""
import copy
import hashlib
import json
import re
from datetime import datetime, timezone

FOLDER = "application/vnd.google-apps.folder"
FILE_FIELDS = "kind,id,name,mimeType"
OWNER = {"kind":"drive#user", "displayName":"Test Owner", "me":True,
         "emailAddress":"owner@example.test", "permissionId":"principal-owner"}


class Missing(ValueError):
    pass


def instant(value):
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)", value):
        raise ValueError()
    return datetime.fromisoformat(value.replace("Z","+00:00")).astimezone(timezone.utc)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z")


def require(test):
    if not test:
        raise ValueError()


def metadata(identity, name, mime, parents=None):
    require(isinstance(identity,str) and re.fullmatch(r"[\w-]{1,200}",identity) and identity!="root")
    require(isinstance(name,str) and isinstance(mime,str) and "/" in mime)
    stamp=now()
    return dict(kind="drive#file",id=identity,name=name,mimeType=mime,parents=["root"] if parents is None else parents,
                createdTime=stamp,modifiedTime=stamp,version="1",starred=False,trashed=False,ownedByMe=True)


def validate_tree(files):
    index={r["id"]:r for r in files}
    require(len(index)==len(files))
    done={"root"}
    for item in files:
        chain=set()
        while item["id"] not in done:
            require(item["id"] not in chain)
            chain.add(item["id"])
            parents=item["parents"]
            require(isinstance(parents,list) and len(parents)<=1)
            if not parents or parents==["root"]:
                break
            item=index[parents[0]]
            require(item["mimeType"]==FOLDER)
        done.update(chain)


def seed(state):
    people=state["principals"]
    require(len(people)<=1)
    user=people[0] if people else {}
    owner=dict(OWNER)
    for src,dest in (("display_name","displayName"),("email_address","emailAddress"),("permission_id","permissionId")):
        owner[dest]=user.get(src,user.get(dest,owner[dest]))
        require(isinstance(owner[dest],str) and owner[dest])
    state["principals"]=[owner]
    files=state["files"]
    for i,folder in enumerate(state["folders"],1):
        fid=folder.get("id","folder-%08d"%i)
        files.append(metadata(fid,folder["name"],FOLDER))
        for row in folder.get("files",[]):
            files.append({**row,"parents":[fid]})
    state["folders"]=[]
    require(len(files)<=2000 and len(state["permissions"])<=2000)
    for n,row in enumerate(files,1):
        item=metadata(row.get("id","file-%08d"%n),row["name"],
                      row.get("mimeType",row.get("mime_type","text/plain")),row.get("parents"))
        for key in ("description","content","createdTime","modifiedTime","viewedByMeTime","starred","trashed","properties","appProperties"):
            if key in row:
                item[key]=row[key]
        view=row.get("viewed_by_user",{}).get(user.get("user_id","principal-owner"))
        if view:
            item["viewedByMeTime"]=view
        for key in ("createdTime","modifiedTime","viewedByMeTime"):
            if key in item:
                instant(item[key])
        require(isinstance(item.get("content",""),str) and all(type(item[k]) is bool for k in ("starred","trashed")))
        files[n-1]=item
    validate_tree(files)
    ids={item["id"] for item in files}
    seen=set()
    for row in state["permissions"]:
        pair=(row["fileId"],row["id"])
        require(row["fileId"] in ids and pair not in seen and row["id"]!=owner["permissionId"])
        grant(row)
        seen.add(pair)


def mask(expr):
    """Parse bounded field selections, including files(id,owners(emailAddress))."""
    parts=re.findall(r"\w+|[*,()/]",expr)
    require(len(parts)<300 and "".join(parts)==expr.replace(" ","") and parts)
    def parse(depth=0):
        require(depth<=8)
        tree={}
        while True:
            k=parts.pop(0)
            require(k=="*" or k.isidentifier())
            node=tree
            while parts and parts[0]=="/":
                parts.pop(0)
                node=node.setdefault(k,{})
                k=parts.pop(0)
                require(k=="*" or k.isidentifier())
            if parts and parts[0]=="(":
                parts.pop(0)
                node[k]=parse(depth+1)
                require(parts.pop(0)==")")
            else:
                node[k]={}
            if not parts or parts[0]!=",":
                return tree
            parts.pop(0)
    fields=parse()
    require(not parts)
    return fields


def project(row,fields):
    if not fields or "*" in fields:
        return row
    if isinstance(row,list):
        return [project(r,fields) for r in row]
    return {k:project(row[k],v) for k,v in fields.items() if k in row}


def predicate(expr):
    """Compile supported Drive query terms. Never evaluate caller-provided code."""
    tokens=[]
    lexer=re.compile(r"\s*('(?:\\.|[^'\\])*'|[a-zA-Z]+|!=|>=|<=|[=()<>])")
    expr=expr.strip()
    pos=0
    while pos<len(expr):
        m=lexer.match(expr,pos)
        require(m and len(tokens)<160)
        tokens.append(m.group(1))
        pos=m.end()
    def take(s):
        if tokens and tokens[0]==s:
            tokens.pop(0)
            return True
        return False
    def quoted(token):
        require(token.startswith("'"))
        return re.sub(r"\\(.)",r"\1",token[1:-1])
    def atom(depth):
        require(depth<14)
        if take("not"):
            match=atom(depth+1)
            return lambda r:not match(r)
        if take("("):
            match=union(depth+1)
            require(take(")"))
            return match
        key,op,val=tokens.pop(0),tokens.pop(0),tokens.pop(0)
        if op=="in" and val=="parents":
            parent=quoted(key)
            return lambda r:parent in r["parents"]
        if key in ("starred","trashed"):
            require(val in ("true","false") and op in ("=","!="))
            return lambda r:(r[key]==(val=="true"))==(op=="=")
        value=quoted(val)
        if key in ("modifiedTime","createdTime","viewedByMeTime"):
            bound=instant(value)
            require(op in ("=","!=",">","<",">=","<="))
            def compare(r):
                if key not in r:
                    return False
                t=instant(r[key])
                return {"=":t==bound,"!=":t!=bound,">":t>bound,"<":t<bound,">=":t>=bound,"<=":t<=bound}[op]
            return compare
        require(key in ("name","mimeType","fullText") and op in ("=","!=","contains"))
        if key=="fullText":
            require(op=="contains")
            return lambda r:any(value.casefold() in r.get(k,"").casefold() for k in ("content","description","name"))
        if op=="contains":
            return lambda r:r[key].casefold().startswith(value.casefold()) if key=="name" else value in r[key]
        return lambda r:(r[key]==value)==(op=="=")
    def intersection(depth):
        tests=[atom(depth)]
        while take("and"):
            tests.append(atom(depth))
        return lambda r:all(t(r) for t in tests)
    def union(depth):
        tests=[intersection(depth)]
        while take("or"):
            tests.append(intersection(depth))
        return lambda r:any(t(r) for t in tests)
    result=union(0)
    require(not tokens)
    return result


def page(rows,query,key):
    limit=int(query.get("pageSize","100"))
    require(1<=limit<=1000)
    ref={k:v for k,v in query.items() if k not in ("pageToken","fields","pageSize")}
    prefix=hashlib.sha256(json.dumps([key,ref],sort_keys=True).encode()).hexdigest()[:16]+"-"
    offset=0
    if "pageToken" in query:
        token=query["pageToken"]
        require(token.startswith(prefix) and token[len(prefix):].isdigit())
        offset=int(token[len(prefix):])
    out={key:rows[offset:offset+limit],"kind":"drive#"+key[:-1]+"List"}
    if offset+limit<len(rows):
        out["nextPageToken"]=prefix+str(offset+limit)
    return out


def grant(row):
    require(row["role"] in ("writer","commenter","reader"))
    require(row["type"] in ("user","group","domain","anyone"))
    if row["type"] in ("user","group"):
        require(re.fullmatch(r"[^@\s]+@[^@\s]+",row["emailAddress"]))
    if row["type"]=="domain":
        require(isinstance(row["domain"],str) and row["domain"])


def grants(state,identity):
    user=state["principals"][0]
    rows=[dict(kind="drive#permission",id=user["permissionId"],type="user",role="owner",emailAddress=user["emailAddress"])]
    rows.extend({k:v for k,v in entry.items() if k!="fileId"} for entry in state["permissions"] if entry["fileId"]==identity)
    return rows


def public_file(state,item,details):
    data={k:v for k,v in item.items() if k!="content"}
    data["owners"]=state["principals"]
    if details:
        data["permissions"]=grants(state,item["id"])
        data["shared"]=len(data["permissions"])>1
    return data


def execute(state,counters,route,req):
    p=req["path_params"]
    q={k:values[0] for k,values in req["query"].items()}
    op,group=route["action"],route["collection"]
    data=req["body"] if req["body"] is not None else {}
    require(isinstance(data,dict))
    files=state["files"]
    identity=p.get("fileId")
    if group=="principals":
        return project({"kind":"drive#about","user":state["principals"][0]},mask(q["fields"]))
    if identity is not None:
        item=next((r for r in files if r["id"]==identity),None)
        if not item:
            raise Missing()
    def new_id(prefix,used):
        n=counters.get(prefix,0)+1
        while "%s-%08d"%(prefix,n) in used:
            n+=1
        counters[prefix]=n
        return "%s-%08d"%(prefix,n)
    if group=="permissions":
        rows=state["permissions"]
        require("transferOwnership" not in q or q["transferOwnership"]=="false")
        if op=="list":
            return project(page(grants(state,identity),q,"permissions"),mask(q.get("fields","nextPageToken,permissions(kind,id,type,role)")))
        pid=p.get("permissionId")
        found=next((r for r in rows if r["fileId"]==identity and r["id"]==pid),None)
        if op=="create":
            require(set(data)<={"emailAddress","domain","type","role","allowFileDiscovery"})
            grant(data)
            if data["type"] in ("user","group"):
                require(data["emailAddress"]!=state["principals"][0]["emailAddress"])
            found=next((r for r in rows if r["fileId"]==identity and all(r.get(k)==data.get(k) for k in ("type","emailAddress","domain"))),None)
            if not found:
                pid=new_id("grant",{r["id"] for r in rows}|{state["principals"][0]["permissionId"]})
                found=dict(kind="drive#permission",fileId=identity,id=pid)
                rows.append(found)
            found.update(data)
        elif op in ("delete","update"):
            require(pid!=state["principals"][0]["permissionId"])
            if not found:
                raise Missing()
            if op=="delete":
                rows.remove(found)
                return None
            require(set(data)=={"role"})
            found.update(data)
            grant(found)
        result=next((r for r in grants(state,identity) if r["id"]==pid),None)
        if not result:
            raise Missing()
        return project(result,mask(q.get("fields","kind,id,type,role")))
    if op=="list":
        require(q.get("spaces","drive")=="drive" and q.get("corpora","user")=="user" and not q.get("driveId"))
        rows=list(files)
        if q.get("q"):
            rows=list(filter(predicate(q["q"]),rows))
        if q.get("orderBy"):
            for order in reversed(q["orderBy"].split(",")):
                term=order.strip().split()
                require(len(term)==1 or len(term)==2 and term[1] in ("asc","desc"))
                key=term[0]
                require(key in ("name","createdTime","modifiedTime","viewedByMeTime","starred"))
                if key.endswith("Time"):
                    rows.sort(key=lambda r:instant(r.get(key,"0001-01-01T00:00:00Z")),reverse=term[1:]==["desc"])
                else:
                    rows.sort(key=lambda r:r[key],reverse=term[1:]==["desc"])
        out=page(rows,q,"files")
        fields=mask(q.get("fields","nextPageToken,files("+FILE_FIELDS+")"))
        nested=fields.get("files",{})
        detail="*" in fields or not nested or any(k in nested for k in ("*","permissions","shared"))
        out["files"]=[public_file(state,i,detail) for i in out["files"]]
        out["incompleteSearch"]=False
        return project(out,fields)
    if op=="delete":
        children={}
        for r in files:
            for parent in r["parents"]:
                children.setdefault(parent,[]).append(r["id"])
        queue=[identity]
        for key in queue:
            queue.extend(children.get(key,[]))
        removed=set(queue)
        state["files"]=[r for r in files if r["id"] not in removed]
        state["permissions"]=[r for r in state["permissions"] if r["fileId"] not in removed]
        return None
    if op=="get" and q.get("alt")=="media":
        require("content" in item)
        return item["content"]
    if op in ("create","update"):
        allowed={"name","description","starred","trashed","properties","appProperties","modifiedTime","viewedByMeTime"}
        if op=="create":
            allowed.update({"parents","mimeType"})
            identity=new_id("file",{r["id"] for r in files})
            item=metadata(identity,data.get("name","Untitled"),data.get("mimeType","application/octet-stream"),data.get("parents"))
            files.append(item)
        else:
            item["version"]=str(int(item["version"])+1)
            item["modifiedTime"]=now()
            if "removeParents" in q:
                item["parents"]=[k for k in item["parents"] if k not in q["removeParents"].split(",")]
            if "addParents" in q:
                item["parents"]=list(dict.fromkeys(item["parents"]+q["addParents"].split(",")))
        require(not set(data)-allowed)
        for k,v in data.items():
            if k in ("name","description"):
                require(isinstance(v,str))
            if k in ("starred","trashed"):
                require(type(v) is bool)
            if k in ("properties","appProperties"):
                require(isinstance(v,dict) and all(isinstance(x,str) or x is None for x in v.values()))
                v={a:b for a,b in {**item.get(k,{}),**v}.items() if b is not None}
            if k.endswith("Time"):
                instant(v)
            item[k]=v
        validate_tree(files)
    return project(public_file(state,item,True),mask(q.get("fields",FILE_FIELDS)))


def respond(service,route,request):
    writing=route["action"] in ("create","update","delete")
    state=copy.deepcopy(service.state) if writing else service.state
    counters=dict(service.counters)
    try:
        result=execute(state,counters,route,request)
        require(len(state["files"])<=2000 and len(state["permissions"])<=2000)
        if len(json.dumps(state))>500000 or len(json.dumps(result))>500000:
            raise ValueError()
    except (ValueError,TypeError,AttributeError,KeyError,IndexError,OverflowError) as exc:
        code=404 if isinstance(exc,Missing) else 400
        return code,{"error":{"code":code,"message":"File or permission not found" if code==404 else "Invalid Drive request"}},{}
    if writing:
        service.state,service.counters=state,counters
    if result is None:
        return 204,None,{}
    return 200,result,{"content-type":"text/plain"} if isinstance(result,str) else {}


respond.seed=seed
respond.metadata=metadata
respond.now=now
