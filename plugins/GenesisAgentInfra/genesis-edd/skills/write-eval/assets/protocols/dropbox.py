"""Dropbox API v2 for one application folder, with versions and incremental listings."""
import base64
import copy
import hashlib
import json
import posixpath
import re
import uuid
from datetime import datetime,timezone


class Conflict(ValueError):
    def __init__(self,*tags):
        super().__init__(*tags)
        self.tags=tags


def check(value):
    if not value:
        raise ValueError("Invalid argument")


def stamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def identifier():
    return "id:"+uuid.uuid4().hex


def normalize(path):
    check(isinstance(path,str) and path.isprintable() and len(path)<=1024 and path.startswith("/") and not path.endswith("/"))
    check(all(token and token not in (".","..") and len(token)<=255 and not re.search(r"[\x00-\x1f\\]",token)
              for token in path[1:].split("/")))
    return path.lower()


def meta(row):
    return {k:v for k,v in row.items() if k!="content_base64"}


def content_hash(data):
    blocks=(hashlib.sha256(data[i:i+4194304]).digest() for i in range(0,len(data),4194304))
    return hashlib.sha256(b"".join(blocks)).hexdigest()


def lookup(state,path,strict=True,tag="path"):
    check(isinstance(path,str))
    if path.startswith("id:"):
        row=next((r for r in state["files"] if r["id"]==path),None)
    else:
        key=normalize(path)
        row=next((r for r in state["files"] if r["path_lower"]==key),None)
    if strict and not row:
        raise Conflict(tag,"not_found")
    return row


def record(state,row):
    state["changes"].append(meta(row))


def paths(path):
    return {"path_lower":normalize(path),"path_display":path,"name":path.rsplit("/",1)[1]}


def folder(state,path):
    row=lookup(state,path,False)
    if row:
        if row[".tag"]!="folder":
            raise Conflict("path","conflict","file")
        return row
    parent=posixpath.dirname(path)
    if parent!="/":
        path=folder(state,parent)["path_display"]+"/"+posixpath.basename(path)
    row={".tag":"folder","id":identifier(),**paths(path)}
    state["files"].append(row)
    record(state,row)
    return row


def free_path(state,path,is_folder=False):
    if not lookup(state,path,False):
        return path
    stem,ext=(path,"") if is_folder else posixpath.splitext(path)
    n=1
    while lookup(state,stem+" ("+str(n)+")"+ext,False):
        n+=1
    return stem+" ("+str(n)+")"+ext


def upload(state,arg,content):
    data=base64.b64decode(content,validate=True)
    check(len(data)<=65536)
    digest=content_hash(data)
    if arg.get("content_hash",digest)!=digest:
        raise Conflict("content_hash_mismatch")
    path=arg["path"]
    row=lookup(state,path,False)
    mode=arg.get("mode","add")
    rev=mode.get("update") if isinstance(mode,dict) else None
    mode=mode[".tag"] if isinstance(mode,dict) else mode
    check(mode in ("add","overwrite","update") and (mode!="update" or isinstance(rev,str)))
    if not row:
        normalize(path)
    if row:
        if row[".tag"]=="file" and row["content_hash"]==digest and not arg.get("strict_conflict"):
            return meta(row)
        if row[".tag"]=="folder" or mode=="add" or (mode=="update" and row["rev"]!=rev):
            if not arg.get("autorename"):
                raise Conflict("path","conflict",row[".tag"])
            path=free_path(state,path)
            row=None
    if row is None:
        parent=posixpath.dirname(path)
        if parent!="/":
            path=folder(state,parent)["path_display"]+"/"+posixpath.basename(path)
        row={".tag":"file","id":identifier(),**paths(path)}
        state["files"].append(row)
    else:
        state["versions"].append(copy.deepcopy(row))
    changed=arg.get("client_modified") or stamp()
    datetime.fromisoformat(changed.replace("Z","+00:00"))
    row.update(client_modified=changed,server_modified=stamp(),rev=uuid.uuid4().hex,
               size=len(data),content_hash=digest,is_downloadable=True,content_base64=content)
    record(state,row)
    return meta(row)


def seed(state):
    state.update(files=[],changes=[],versions=[],cursors=[])
    for raw in state["folders"]:
        check(isinstance(raw.get("path"),str) and raw["path"].startswith("/"))
        parent=folder(state,raw["path"])
        check(isinstance(raw.get("files",[]),list))
        for entry in raw.get("files",[]):
            check(isinstance(entry,dict) and isinstance(entry.get("name"),str))
            name=entry["name"]
            check("/" not in name)
            encoded=entry.get("content_base64")
            if encoded is None:
                content=entry.get("content",entry.get("data",""))
                check(isinstance(content,str))
                encoded=base64.b64encode(content.encode()).decode()
            upload(state,{"path":parent["path_display"]+"/"+name,"strict_conflict":True},encoded)
    state["folders"]=[]


def listing(state,op,body):
    if op=="list_folder":
        path=body["path"]
        if path:
            row=lookup(state,path)
            if row[".tag"]!="folder":
                raise Conflict("path","not_folder")
            path=row["path_lower"]
        limit=body.get("limit",500)
        check(type(limit) is int and 1<=limit<=2000)
        recursive=body.get("recursive",False)
        initial=state["files"]
        current={r["path_lower"]:meta(r) for r in initial}
        if body.get("include_deleted"):
            for entry in state["changes"]:
                if entry[".tag"]=="deleted" and entry["path_lower"] not in current:
                    current[entry["path_lower"]]=entry
        changes=list(current.values())
    else:
        saved=next((c for c in state["cursors"] if c["cursor"]==body["cursor"]),None)
        if not saved:
            raise Conflict("reset")
        path,recursive,limit=saved["path"],saved["recursive"],saved["limit"]
        changes=saved["remaining"]+state["changes"][saved["position"]:]
    check(type(recursive) is bool)
    prefix=path+"/"
    eligible=[r for r in changes if r["path_lower"].startswith(prefix)
              and (recursive or "/" not in r["path_lower"][len(prefix):])]
    remaining=eligible[limit:]
    cursor=uuid.uuid4().hex
    state["cursors"].append(dict(cursor=cursor,path=path,recursive=recursive,limit=limit,remaining=remaining,
                                 position=len(state["changes"])))
    state["cursors"]=state["cursors"][-32:]
    return dict(entries=eligible[:limit],has_more=bool(remaining),cursor=cursor)


def revision(state,path,rev=None):
    if path.startswith("rev:"):
        rev=path[4:]
        row=next((r for r in state["files"]+state["versions"] if r.get("rev")==rev),None)
    else:
        row=lookup(state,path)
        if rev:
            row=next((r for r in state["files"]+state["versions"] if r["id"]==row["id"] and r.get("rev")==rev),None)
    if not row:
        raise Conflict("path","not_found")
    if row[".tag"]!="file":
        raise Conflict("path","not_file")
    return row


def relocate(state,op,arg):
    deleting=op=="delete_v2"
    root=lookup(state,arg["path" if deleting else "from_path"],tag="path_lookup" if deleting else "from_lookup")
    source=root["path_lower"]
    tree=[r for r in state["files"] if r is root or r["path_lower"].startswith(source+"/")]
    if deleting:
        if arg.get("parent_rev") and root.get("rev")!=arg["parent_rev"]:
            raise Conflict("path_write","conflict","file")
        state["files"]=[r for r in state["files"] if r not in tree]
        for r in tree:
            if r[".tag"]=="file":
                state["versions"].append(r)
            record(state,{".tag":"deleted",**paths(r["path_display"])})
        return {"metadata":meta(root)}
    dest=arg["to_path"]
    if normalize(dest).startswith(source+"/"):
        raise Conflict("cant_move_folder_into_itself")
    other=lookup(state,dest,False)
    if other and not (op=="move_v2" and other is root):
        if not arg.get("autorename"):
            raise Conflict("to","conflict",other[".tag"])
        dest=free_path(state,dest,root[".tag"]=="folder")
    p=posixpath.dirname(dest)
    if p!="/":
        dest=folder(state,p)["path_display"]+"/"+posixpath.basename(dest)
    length=len(root["path_display"])
    for row in tree:
        target=dest+row["path_display"][length:]
        if op=="move_v2":
            record(state,{".tag":"deleted",**paths(row["path_display"])})
            new=row
        else:
            new=dict(row,id=identifier())
            if "rev" in new:
                new.update(rev=uuid.uuid4().hex,server_modified=stamp())
            state["files"].append(new)
        new.update(paths(target))
        record(state,new)
    return {"metadata":meta(lookup(state,dest))}


def execute(state,op,arg):
    if op in ("list_folder","list_folder/continue"):
        return listing(state,op,arg)
    if op=="create_folder_v2":
        path=arg["path"]
        row=lookup(state,path,False)
        if row and not arg.get("autorename"):
            raise Conflict("path","conflict",row[".tag"])
        return {"metadata":folder(state,free_path(state,path,True))}
    if op=="get_metadata":
        path=arg["path"]
        if path.startswith("rev:"):
            return meta(revision(state,path))
        row=lookup(state,path,False)
        if not row and arg.get("include_deleted"):
            row=next((r for r in reversed(state["changes"]) if r["path_lower"]==path.lower()),None)
        if not row:
            raise Conflict("path","not_found")
        return meta(row)
    if op in ("move_v2","copy_v2","delete_v2"):
        return relocate(state,op,arg)
    if op=="list_revisions":
        path=arg["path"]
        limit=arg.get("limit",10)
        check(type(limit) is int and 1<=limit<=100)
        current=lookup(state,path,False)
        mode=arg.get("mode","path")
        mode=mode[".tag"] if isinstance(mode,dict) else mode
        check(mode in ("path","id"))
        if mode=="id":
            rows=[r for r in state["versions"] if r["id"]==(current or {}).get("id",path)]
        else:
            key=current["path_lower"] if current else normalize(path)
            rows=[r for r in state["versions"] if r["path_lower"]==key]
        if current and current[".tag"]=="file":
            rows.append(current)
        if not rows:
            raise Conflict("path","not_found")
        if "before_rev" in arg:
            index=next((i for i,row in enumerate(rows) if row["rev"]==arg["before_rev"]),None)
            if index is None:
                raise Conflict("path","not_found")
            rows=rows[:index]
        return dict(is_deleted=not current,has_more=len(rows)>limit,entries=[meta(r) for r in rows[::-1][:limit]])
    if op=="restore":
        path=arg["path"]
        prior=next((r for r in state["versions"] if r["rev"]==arg["rev"] and r["path_lower"]==normalize(path)),None)
        if not prior:
            raise Conflict("invalid_revision")
        return upload(state,dict(path=path,mode="overwrite",strict_conflict=True),prior["content_base64"])
    if op=="search_v2":
        q=arg["query"].lower().strip()
        opts=arg.get("options",{})
        check(q and opts.keys()<={"path","max_results","filename_only","file_extensions","file_status"})
        status=opts.get("file_status","active")
        check((status.get(".tag") if isinstance(status,dict) else status)=="active")
        size=opts.get("max_results",100)
        check(type(size) is int and 1<=size<=1000)
        prefix=opts.get("path","").lower()+"/"
        ext=opts.get("file_extensions")
        matches=[]
        for row in state["files"]:
            if not row["path_lower"].startswith(prefix):
                continue
            if ext and row["name"].split(".")[-1].lower() not in ext:
                continue
            if q in row["name"].lower():
                matches.append({"metadata":{".tag":"metadata","metadata":meta(row)},"match_type":{".tag":"filename"}})
        if len(matches)>size:
            cursor=uuid.uuid4().hex
            state["searches"]=(state.get("searches",[])+[dict(cursor=cursor,remaining=matches[size:],size=size)])[-8:]
            return dict(matches=matches[:size],has_more=True,cursor=cursor)
        return dict(matches=matches,has_more=False)
    if op=="search/continue_v2":
        saved=next((c for c in state.get("searches",[]) if c["cursor"]==arg["cursor"]),None)
        if not saved:
            raise Conflict("invalid_cursor")
        items=saved["remaining"]
        size=saved["size"]
        result=dict(matches=items[:size],has_more=len(items)>size)
        if result["has_more"]:
            result["cursor"]=uuid.uuid4().hex
            state["searches"]=(state["searches"]+[dict(cursor=result["cursor"],remaining=items[size:],size=size)])[-8:]
        return result
    raise ValueError()


def respond(service,route,request):
    op=request["path"].split("/2/files/",1)[-1]
    state=copy.deepcopy(service.state)
    headers={}
    try:
        body=request["body"]
        if op in ("upload","download"):
            raw=request["headers"].get("dropbox-api-arg","")
            check(raw.isascii() and raw.isprintable() and len(raw)<4096)
            arg=json.loads(raw)
            check(isinstance(arg,dict))
            allowed={"path","mode","autorename","client_modified","mute","strict_conflict","content_hash"} if op=="upload" else {"path","rev"}
            check(arg.keys()<=allowed)
            check(all(type(arg[k]) is bool for k in ("autorename","mute","strict_conflict") if k in arg))
            check(isinstance(arg.get("path"),str) and all(isinstance(v,str) for k,v in arg.items() if k in ("rev","client_modified","content_hash")))
            mode=arg.get("mode","add")
            check(isinstance(mode,str) or (isinstance(mode,dict) and mode.keys()<={".tag","update"}
                                          and all(isinstance(v,str) for v in mode.values())))
            for token in [*arg.values(),*(mode.values() if isinstance(mode,dict) else ())]:
                if isinstance(token,str):
                    check(token.isprintable())
                    token.encode("utf8")
            request["provider_args"]=arg
            if op=="upload":
                value=upload(state,arg,body["content_base64"])
            else:
                row=revision(state,arg["path"],arg.get("rev"))
                description=json.dumps(meta(row),ensure_ascii=True,separators=(",",":"))
                check(len(description)<4096)
                value={"content_base64":row["content_base64"]}
                headers={"content-type":"application/octet-stream","dropbox-api-result":description}
        else:
            check(isinstance(body,dict))
            value=execute(state,op,body)
        if len(json.dumps(state,allow_nan=False))>500000:
            raise Conflict("path","insufficient_space")
        service.state=state
        return 200,value,headers
    except Conflict as exc:
        tags=exc.tags
        detail={".tag":tags[-1]}
        for i in range(len(tags)-2,-1,-1):
            if op=="upload" and i==0 and tags[i]=="path":
                detail={".tag":"path","reason":detail,"upload_session_id":uuid.uuid4().hex}
                continue
            detail={".tag":tags[i],tags[i]:detail}
        return 409,{"error_summary":"/".join(tags)+"/","error":detail},{}
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,RecursionError,OverflowError):
        return 400,"Invalid Dropbox argument",{"content-type":"text/plain"}


respond.seed=seed
