"""Admin SDK Directory API for a single, isolated test tenant."""
import copy
import hashlib
import json
import re


class Failure(Exception):
    def __init__(self,code,message):
        super().__init__(message)
        self.code=code


def check(ok):
    if not ok:
        raise ValueError("Invalid Directory data")


def address(value):
    check(isinstance(value,str) and re.fullmatch(r"[^@\s]+@[^@\s]+",value))
    return value.lower()


def identity(email):
    return str(int(hashlib.sha256(email.encode()).hexdigest()[:16],16))


def index(state):
    result={}
    for kind,field in (("users","primaryEmail"),("groups","email")):
        for row in state[kind]:
            check(isinstance(row["id"],str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}",row["id"]))
            row[field]=address(row[field])
            for key in [row["id"],row[field]]+[address(alias) for alias in row.get("aliases",[])]:
                if key in result:
                    raise Failure(409,"Duplicate directory identity")
                result[key]=row
    return result


def find(lookup,key,kind=None):
    row=lookup.get(key.lower() if "@" in key else key)
    if not row or (kind and row["kind"]!="admin#directory#"+kind):
        raise Failure(404,"Directory resource not found")
    return row


def normalize_user(row):
    names=row["name"]
    check(isinstance(names,dict) and all(isinstance(names[k],str) and names[k] for k in ("givenName","familyName")))
    names["fullName"]=names["givenName"]+" "+names["familyName"]
    check(type(row.get("suspended",False)) is bool and type(row.get("isAdmin",False)) is bool)
    check(not any(k in row for k in ("password","hashFunction","recoveryPhone","recoveryEmail")))


def add(state,lookup,group,data):
    check(set(data)<={"email","id","role","type","delivery_settings","groupId","kind","status"})
    who=find(lookup,data["email"] if "email" in data else data["id"])
    if "id" in data:
        check(who["id"]==data["id"])
    if any(m["groupId"]==group["id"] and m["id"]==who["id"] for m in state["members"]):
        raise Failure(409,"Member already exists")
    if who["id"]==group["id"] or ("primaryEmail" not in who and group["id"] in descendants(state,who["id"])):
        raise ValueError("Circular group membership")
    role=data.get("role","MEMBER")
    check(role in ("OWNER","MANAGER","MEMBER"))
    member=dict(kind="admin#directory#member",groupId=group["id"],id=who["id"],
                type="USER" if "primaryEmail" in who else "GROUP",role=role,
                email=who.get("primaryEmail",who.get("email")),status="SUSPENDED" if who.get("suspended") else "ACTIVE")
    state["members"].append(member)
    return member


def descendants(state,gid):
    graph={}
    for row in state["members"]:
        graph.setdefault(row["groupId"],[]).append(row["id"])
    queue=[gid]
    seen=set()
    for here in queue:
        for child in graph.get(here,[]):
            if child not in seen:
                seen.add(child)
                queue.append(child)
    return seen


def recount(state):
    counts={}
    for row in state["members"]:
        counts[row["groupId"]]=counts.get(row["groupId"],0)+1
    for group in state["groups"]:
        group["directMembersCount"]=str(counts.get(group["id"],0))


def seed(state):
    check(len(state["customer"])<=1 and len(state["users"])+len(state["groups"])<=1500)
    customer=dict(kind="admin#directory#customer",id="C00000001",customerDomain="example.test")
    if state["customer"]:
        customer.update(state["customer"][0])
    state["customer"]=[customer]
    check(isinstance(customer["id"],str) and re.fullmatch(r"[\w-]+",customer["id"]))
    if not state["domains"]:
        state["domains"].append(dict(kind="admin#directory#domain",domainName=customer["customerDomain"],isPrimary=True,verified=True))
    domains={r["domainName"].lower() for r in state["domains"]}
    for r in state["users"]:
        normalize_user(r)
        check(address(r["primaryEmail"]).split("@")[1] in domains)
        r.update(kind="admin#directory#user",customerId=customer["id"])
        r.setdefault("id",identity(r["primaryEmail"].lower()))
        r.setdefault("suspended",False)
        r.setdefault("isAdmin",False)
        r.setdefault("orgUnitPath","/")
    pending=state["members"]
    state["members"]=[]
    for group in state["groups"]:
        check(address(group["email"]).split("@")[1] in domains)
        group.setdefault("id",identity(group["email"].lower()))
        group["kind"]="admin#directory#group"
        for member in group.pop("members",[]):
            pending.append({**member,"groupId":group["id"]})
    check(len(pending)<=2000)
    try:
        lookup=index(state)
        for member in pending:
            add(state,lookup,find(lookup,member["groupId"],"group"),member)
    except Failure as exc:
        raise ValueError("Invalid Directory seed") from exc
    recount(state)


def external(row):
    return {k:v for k,v in row.items() if k!="groupId"}


def page(rows,query,group,path):
    maximum=500 if group=="users" else 200
    limit=int(query.get("maxResults",100))
    check(0<limit<=maximum)
    scope=json.dumps([path,{k:v for k,v in query.items() if k!="pageToken"}],sort_keys=True)
    prefix=hashlib.sha256(scope.encode()).hexdigest()[:16]+"-"
    token=query.get("pageToken",prefix+"0")
    check(token.startswith(prefix) and token[len(prefix):].isdigit())
    start=int(token[len(prefix):])
    answer={"kind":"admin#directory#"+group,group:[external(r) for r in rows[start:start+limit]]}
    if start+limit<len(rows):
        answer["nextPageToken"]=prefix+str(start+limit)
    return answer


def execute(state,route,request):
    op,group=route["action"],route["collection"]
    p=request["path_params"]
    body=request["body"] if request["body"] is not None else {}
    check(isinstance(body,dict))
    q={k:v[0] for k,v in request["query"].items()}
    customer=state["customer"][0]
    if p.get("customer",q.get("customer","my_customer")) not in ("my_customer",customer["id"]):
        raise Failure(404,"Customer not found")
    if group=="customer":
        return customer
    if group in ("domains","organizationUnits"):
        if not p.get("domain"):
            return {"kind":"admin#directory#"+group,group:state[group]}
        for row in state[group]:
            if row["domainName"]==p["domain"]:
                return row
        raise Failure(404,"Domain not found")
    lookup=index(state)
    domains={r["domainName"].lower() for r in state["domains"]}
    if group=="members":
        parent=find(lookup,p["groupKey"],"group")
        rows=[m for m in state[group] if m["groupId"]==parent["id"]]
        if op=="create":
            return external(add(state,lookup,parent,body))
        if op=="list":
            if "roles" in q:
                roles=q["roles"].split(",")
                check(set(roles)<={"OWNER","MANAGER","MEMBER"})
                rows=[r for r in rows if r["role"] in roles]
            check(q.get("includeDerivedMembership","false")=="false")
            return page(sorted(rows,key=lambda r:r["email"]),q,group,request["path"])
        who=find(lookup,p["memberKey"])
        if route.get("has_member"):
            return {"isMember":who["id"] in descendants(state,parent["id"])}
        entry=next((m for m in rows if m["id"]==who["id"]),None)
        if not entry:
            raise Failure(404,"Member not found")
        if op=="delete":
            state[group].remove(entry)
            return None
        if op=="update":
            check(set(body)=={"role"} and body["role"] in ("MEMBER","MANAGER","OWNER"))
            entry["role"]=body["role"]
        return external(entry)
    field="primaryEmail" if group=="users" else "email"
    rows=state[group]
    if op=="list":
        check(len({"domain","customer","userKey"} & q.keys())==1)
        if "domain" in q:
            rows=[r for r in rows if r[field].endswith("@"+q["domain"].lower())]
        if "userKey" in q:
            check(group=="groups")
            who=find(lookup,q["userKey"])
            matches={m["groupId"] for m in state["members"] if m["id"]==who["id"]}
            rows=[r for r in rows if r["id"] in matches]
        if q.get("query"):
            m=re.fullmatch(r"(email|givenName|familyName|name|isSuspended|isAdmin)(=|:)(.*)",q["query"])
            check(m)
            attr,operator,value=m.groups()
            value=value.strip("'").casefold()
            def matches(r):
                candidate=r[field] if attr=="email" else r.get("suspended") if attr=="isSuspended" else r.get(attr)
                if attr in ("givenName","familyName"):
                    candidate=r["name"].get(attr)
                text=str(candidate).casefold()
                return text.startswith(value[:-1]) if value.endswith("*") else text==value if operator=="=" else value in text
            rows=list(filter(matches,rows))
        sort=q.get("orderBy","email").lower()
        check(sort=="email" or (group=="users" and sort in ("givenname","familyname")))
        key=field if sort=="email" else "givenName" if sort=="givenname" else "familyName"
        check(q.get("sortOrder","ASCENDING").upper() in ("ASCENDING","DESCENDING"))
        rows=sorted(rows,key=lambda row:(row[key] if key==field else row["name"][key]).casefold(),
                    reverse=q.get("sortOrder","").upper()=="DESCENDING")
        return page(rows,q,group,request["path"])
    if op=="create":
        check(isinstance(body.get("name",""),str) and isinstance(body.get("description",""),str))
        check(group=="groups" and set(body)<={"email","name","description"})
        email=address(body["email"])
        check(email.split("@")[1] in domains)
        if email in lookup:
            raise Failure(409,"Group already exists")
        entry=dict(body,id=identity(email),kind="admin#directory#group",email=email)
        rows.append(entry)
        index(state)
        return entry
    entry=find(lookup,p[group[:-1]+"Key"],group[:-1])
    if op=="delete":
        if entry.get("isAdmin"):
            raise Failure(403,"Cannot delete the test administrator")
        rows.remove(entry)
        state["members"]=[m for m in state["members"] if entry["id"] not in (m["groupId"],m["id"])]
        return None
    if op=="update":
        allowed={"primaryEmail","name","suspended","orgUnitPath"} if group=="users" else {"name","description","email"}
        check(body and set(body)<=allowed)
        if group=="users" and "name" in body:
            body={**body,"name":{**entry["name"],**body["name"]}}
        if entry.get("isAdmin") and body.get("suspended"):
            raise Failure(403,"Cannot suspend the test administrator")
        if group=="groups":
            check(all(isinstance(v,str) for v in body.values()))
        entry.update(body)
        check(address(entry[field]).split("@")[1] in domains)
        if group=="users":
            normalize_user(entry)
        index(state)
        for m in state["members"]:
            if m["id"]==entry["id"]:
                m.update(email=entry[field],status="SUSPENDED" if entry.get("suspended") else "ACTIVE")
    return entry


def respond(service,route,request):
    writing=route["action"] in ("create","delete","update")
    state=copy.deepcopy(service.state) if writing else service.state
    try:
        result=execute(state,route,request)
        if writing:
            recount(state)
            check(len(state["members"])<=2000 and len(json.dumps(state))<500000)
            service.state=state
        return (204,None,{}) if result is None else (200,result,{})
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,Failure) as exc:
        status=exc.code if isinstance(exc,Failure) else 400
        message=str(exc) if isinstance(exc,Failure) else "Invalid Directory request"
        return status,{"error":{"code":status,"message":message}},{}
    finally:
        if isinstance(request["body"],dict):
            for key in ("password","hashFunction","recoveryPhone","recoveryEmail"):
                if key in request["body"]:
                    request["body"][key]="[redacted]"


respond.seed=seed
