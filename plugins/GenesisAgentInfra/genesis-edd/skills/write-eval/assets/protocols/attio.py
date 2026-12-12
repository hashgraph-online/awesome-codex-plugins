"""Attio REST v2 subset for companies, people, deals and their activities."""
import copy
import json
import re
import uuid
from datetime import datetime, timezone

KINDS=("companies","people","deals")
UNIQUE={"domains":"domain","email_addresses":"email_address"}
RELATIONS={"company":"companies","associated_company":"companies","associated_people":"people","team":"people"}
WORKSPACE="00000000-0000-4000-8000-000000000001"


class Error(Exception):
    def __init__(self,status,code,message):
        super().__init__(message)
        self.status=status
        self.code=code


def expect(ok):
    if not ok:
        raise ValueError("Invalid value")


def uid(value):
    return str(uuid.uuid5(uuid.UUID(WORKSPACE),value))


def new_id(state,kind):
    ids={r["id"][kind+"_id"] for r in state[kind+"s"]}
    code=str(uuid.uuid4())
    while code in ids:
        code=str(uuid.uuid4())
    return code


def stamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")


def object_name(key):
    for name in KINDS:
        if key in (name,uid(name)):
            return name
    raise Error(404,"not_found","Object not found")


def rid(row):
    return row["id"]["record_id"]


def record(state,kind,identity):
    result=next((r for r in state["records"] if rid(r)==identity and r["id"]["object_id"]==uid(kind)),None)
    if not result:
        raise Error(404,"not_found","Referenced record not found")
    return result


def sequence(value):
    return value if isinstance(value,list) else [] if value is None else [value]


def primary(value):
    for key in ("domain","email_address","value","full_name","target_record_id","currency_value","option","status"):
        if key in value:
            return value[key]["title"] if key in ("status","option") else value[key]
    return None


def compare(values,condition):
    if not isinstance(condition,dict):
        condition={"$eq":condition}
    for op,arg in condition.items():
        if not op.startswith("$"):
            if not compare([v[op] for v in values if isinstance(v,dict) and op in v],arg):
                return False
            continue
        choices=[primary(v) if isinstance(v,dict) else v for v in values]
        if op=="$not_empty":
            expect(type(arg) is bool)
            ok=bool(choices)==arg
        elif op=="$eq":
            ok=any(x==arg for x in choices)
        elif op=="$in":
            expect(isinstance(arg,list))
            ok=any(x in arg for x in choices)
        elif op in ("$contains","$starts_with","$ends_with"):
            expect(isinstance(arg,str))
            fn={"$contains":str.__contains__,"$starts_with":str.startswith,"$ends_with":str.endswith}[op]
            ok=any(isinstance(x,str) and fn(x.casefold(),arg.casefold()) for x in choices)
        elif op in ("$lt","$gt","$lte","$gte"):
            def test(x):
                return {"$lt":x<arg,"$gt":x>arg,"$lte":x<=arg,"$gte":x>=arg}[op]
            ok=any(test(x) for x in choices)
        else:
            raise ValueError("Unsupported operator")
        if not ok:
            return False
    return True


def matches(row,where,depth=0):
    expect(depth<=8 and isinstance(where,dict))
    for key,condition in where.items():
        if key in ("$and","$or"):
            expect(isinstance(condition,list) and condition)
            outcomes=[matches(row,clause,depth+1) for clause in condition]
            if not (all if key=="$and" else any)(outcomes):
                return False
        elif key=="$not":
            if matches(row,condition,depth+1):
                return False
        elif key.startswith("$"):
            raise ValueError()
        elif not compare([rid(row)] if key=="record_id" else row["values"].get(key,[]),condition):
            return False
    return True


def lookup(state,kind,attribute,values):
    wanted={primary(v) for v in values}
    found=[r for r in state["records"] if r["id"]["object_id"]==uid(kind) and
           any(primary(x) in wanted for x in r["values"].get(attribute,[]))]
    if len(found)>1:
        raise Error(409,"multiple_matches","More than one matching record")
    return found[0] if found else None


def reference(state,target,data,depth):
    if isinstance(data,str):
        return rid(record(state,target,data))
    expect(object_name(data.get("target_object",target))==target)
    if "target_record_id" in data:
        return rid(record(state,target,data["target_record_id"]))
    ref=data.get("target_record_reference",{})
    match=ref["match"]
    expect(len(match)==1 and depth<3)
    key=next(iter(match))
    expect(key in UNIQUE)
    values=convert(state,target,key,match[key],depth+1)
    expect(values)
    existing=lookup(state,target,key,values)
    if not existing and ref.get("if_unmatched")=="create":
        existing=save(state,target,{**ref.get("create",{}),**match},depth=depth+1)
    if not existing:
        raise Error(404,"not_found","Unresolved record reference")
    return rid(existing)


def convert(state,kind,key,raw,depth=0):
    items=[]
    for value in sequence(raw):
        data=value if isinstance(value,dict) else {}
        if key=="domains":
            expect(kind=="companies")
            domain=data.get("domain",value).strip().lower().rstrip(".")
            expect(re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.[a-z]{2,}",domain))
            result=dict(attribute_type="domain",domain=domain)
        elif key=="email_addresses":
            expect(kind=="people")
            email=data.get("email_address",value).strip().lower()
            expect(re.fullmatch(r"[^@\s]+@[^@\s]+",email))
            result=dict(attribute_type="email-address",email_address=email,original_email_address=data.get("email_address",value),
                        email_domain=email.split("@")[1],email_local_specifier=email.split("@")[0])
        elif key=="name" and kind=="people":
            if isinstance(value,str):
                first,_,last=value.strip().partition(" ")
            else:
                first,last=data.get("first_name",""),data.get("last_name","")
            full=data.get("full_name",(first+" "+last).strip())
            expect(isinstance(full,str) and full)
            result=dict(attribute_type="personal-name",first_name=first,last_name=last,full_name=full)
        elif key in RELATIONS:
            target=RELATIONS[key]
            result=dict(attribute_type="record-reference",target_object=target,
                        target_record_id=reference(state,target,value,depth))
        elif key=="value" and kind=="deals":
            amount=data.get("currency_value",value)
            code=data.get("currency_code","USD")
            expect(type(amount) in (int,float) and re.fullmatch("[A-Z]{3}",code))
            result=dict(attribute_type="currency",currency_value=amount,currency_code=code)
        elif key in ("primary_location","location"):
            expect(isinstance(value,dict) and set(data)<={"locality","region","country_code","postcode","line_1","line_2","line_3","line_4","latitude","longitude"})
            result=dict(data,attribute_type="location")
        elif key=="stage":
            status=data.get("status",value)
            if isinstance(status,dict):
                status=status["title"]
            expect(isinstance(status,str) and status)
            result=dict(attribute_type="status",status={"title":status,"id":{"status_id":uid("stage/"+status)}})
        else:
            scalar=data.get("value",value)
            expect(type(scalar) in (str,bool,float,int))
            result=dict(attribute_type="checkbox" if type(scalar) is bool else "text" if isinstance(scalar,str) else "number",
                        value=scalar)
        if primary(result) is None or not any(primary(x)==primary(result) for x in items):
            items.append(result)
    return items


def save(state,kind,values,existing=None,matching=None,add=False,depth=0,identity=None):
    expect(isinstance(values,dict) and values and depth<=3 and len(values)<=80)
    expect(all(isinstance(v,str) and re.fullmatch(r"[a-zA-Z0-9_-]+",v) for v in values))
    normalized={k:convert(state,kind,k,v,depth) for k,v in values.items()}
    if matching:
        expect(normalized.get(matching))
        existing=lookup(state,kind,matching,normalized[matching])
    if existing is None:
        identity=identity or new_id(state,"record")
        expect(isinstance(identity,str) and identity and not any(rid(r)==identity for r in state["records"]))
        existing=dict(id=dict(workspace_id=WORKSPACE,object_id=uid(kind),record_id=identity),
                      created_at=stamp(),values={})
        state["records"].append(existing)
    for key,items in normalized.items():
        current=existing["values"].get(key,[])
        if add and key in ("domains","email_addresses","associated_people","team","phone_numbers","categories"):
            items=current+[v for v in items if not any(primary(c)==primary(v) for c in current)]
        if key in UNIQUE:
            conflict=lookup(state,kind,key,items)
            if conflict and conflict is not existing:
                raise Error(409,"uniqueness_conflict","Unique attribute belongs to another record")
        existing["values"][key]=items
    return existing


def linked(state,data):
    if isinstance(data,str):
        kind,key=("people","email_addresses") if "@" in data else ("companies","domains")
        row=lookup(state,kind,key,convert(state,kind,key,data))
        if not row:
            raise Error(404,"not_found","Missing link")
        return {"target_object":kind,"target_record_id":rid(row)}
    kind=object_name(data["target_object"])
    return {"target_object":kind,"target_record_id":reference(state,kind,data,0)}


def activity(state,group,body,row=None):
    singular=group[:-1]
    if row is None:
        row=dict(id={"workspace_id":WORKSPACE,singular+"_id":new_id(state,singular)},created_at=stamp())
        state[group].append(row)
    if group=="notes":
        kind=object_name(body["parent_object"])
        parent=record(state,kind,body["parent_record_id"])
        row.update(parent_object=kind,parent_record_id=rid(parent),title=body.get("title",""))
    else:
        if "linked_records" in body:
            row["linked_records"]=[linked(state,x) for x in body["linked_records"]]
        for k in ("assignees","deadline_at","is_completed"):
            if k in body:
                row[k]=body[k]
        row.setdefault("is_completed",False)
        row.setdefault("linked_records",[])
        expect(type(row["is_completed"]) is bool and isinstance(row.get("assignees",[]),list))
    if "content" in body or "content_plaintext" in body:
        value=body.get("content",body.get("content_plaintext"))
        fmt=body.get("format","plaintext")
        expect(isinstance(value,str) and fmt in ("markdown","plaintext"))
        row["content_plaintext"]=re.sub(r"^#{1,6}\s+","",value,flags=re.M) if fmt=="markdown" else value
        row["content_markdown"]=value
    expect(row.get("content_plaintext"))
    return row


def seed(state):
    try:
        original={k:state[k] for k in (*KINDS,"records","notes","tasks")}
        state.update({key:[] for key in original})
        for kind in KINDS:
            for n,row in enumerate(original[kind],1):
                data=dict(row)
                identity=data.pop("id",uid(kind+"/seed/"+str(n)))
                if kind=="people":
                    if "first_name" in data or "last_name" in data:
                        data["name"]={k:data.pop(k,"") for k in ("first_name","last_name")}
                    if "email" in data:
                        data["email_addresses"]=[data.pop("email")]
                if "company_domain" in data:
                    domain=data.pop("company_domain")
                    data["company" if kind=="people" else "associated_company"]=linked(state,domain)
                if "people_emails" in data:
                    data["associated_people"]=[linked(state,email) for email in data.pop("people_emails")]
                if "currency" in data:
                    data["value"]={"currency_value":data["value"],"currency_code":data.pop("currency")}
                save(state,kind,data,identity=identity)
        for row in original["records"]:
            ident=row["id"]
            save(state,object_name(ident["object_id"]),row["values"],identity=ident["record_id"])
        for group in ("notes","tasks"):
            for row in original[group]:
                if "person_email" in row:
                    row=dict(row,parent_object="people",parent_record_id=linked(state,row["person_email"])["target_record_id"])
                activity(state,group,row)
    except Error as exc:
        raise ValueError("Invalid Attio reference") from exc


def page(rows,data):
    limit,offset=int(data.get("limit",500)),int(data.get("offset",0))
    expect(0<limit<=1000 and offset>=0)
    return rows[offset:offset+limit]


def execute(state,route,req):
    group,op=route["collection"],route["action"]
    p=req["path_params"]
    q={k:v[0] for k,v in req["query"].items()}
    body=req["body"] if req["body"] is not None else {}
    expect(isinstance(body,dict))
    if group=="objects":
        kinds=[object_name(p["object"])] if p else KINDS
        rows=[dict(id=dict(workspace_id=WORKSPACE,object_id=uid(name)),api_slug=name,
                   singular_noun={"companies":"Company","people":"Person","deals":"Deal"}[name],
                   plural_noun=name.title()) for name in kinds]
        return rows[0] if p else rows
    if group=="records":
        kind=object_name(p["object"])
        if op=="list":
            expect(not set(body)-{"filter","limit","offset","sorts"})
            rows=[r for r in state[group] if r["id"]["object_id"]==uid(kind) and matches(r,body.get("filter",{}))]
            for order in reversed(body.get("sorts",[])):
                key=order["attribute"]
                expect(order["direction"] in ("asc","desc"))
                def sort_key(r):
                    items=r["values"].get(key)
                    return (not items,primary(items[0]) if items else "")
                rows.sort(key=sort_key,reverse=order["direction"]=="desc")
            return page(rows,body)
        row=record(state,kind,p["recordId"]) if "recordId" in p else None
        if op=="get":
            return row
        if op=="delete":
            state[group].remove(row)
            for other in state[group]:
                for k,vs in other["values"].items():
                    other["values"][k]=[v for v in vs if v.get("target_record_id")!=rid(row)]
            state["notes"]=[n for n in state["notes"] if n["parent_record_id"]!=rid(row)]
            for task in state["tasks"]:
                task["linked_records"]=[r for r in task["linked_records"] if r["target_record_id"]!=rid(row)]
            return None
        upsert=req["method"]=="PUT" and row is None
        matching=q["matching_attribute"] if upsert else None
        if upsert:
            expect(matching and q.get("multiselect_values","replace") in ("add","replace"))
        return save(state,kind,body["data"]["values"],row,matching,
                    req["method"]=="PATCH" or (upsert and q.get("multiselect_values")=="add"))
    if op=="list":
        rows=state[group]
        if group=="notes":
            for k in ("parent_object","parent_record_id"):
                if k in q:
                    rows=[r for r in rows if r[k]==q[k]]
        else:
            if "is_completed" in q:
                expect(q["is_completed"] in ("true","false"))
                rows=[r for r in rows if r["is_completed"]==(q["is_completed"]=="true")]
            if "linked_record_id" in q:
                rows=[r for r in rows if any(m["target_record_id"]==q["linked_record_id"] for m in r["linked_records"])]
        return page(rows,q)
    if op=="create":
        return activity(state,group,body["data"])
    row=next((r for r in state[group] if r["id"][group[:-1]+"_id"]==p["activityId"]),None)
    if row is None:
        raise Error(404,"not_found","Activity not found")
    if op=="delete":
        state[group].remove(row)
        return None
    if op=="get":
        return row
    return activity(state,group,body["data"],row)


def respond(service,route,request):
    writing=route["action"] in ("create","update","delete")
    state=copy.deepcopy(service.state) if writing else service.state
    try:
        data=execute(state,route,request)
        if writing:
            expect(len(json.dumps(state,allow_nan=False))<=500000)
            service.state=state
        return 200,{} if data is None else {"data":data},{}
    except (Error,ValueError,TypeError,AttributeError,IndexError,KeyError,OverflowError,RecursionError) as exc:
        err=exc if isinstance(exc,Error) else Error(400,"invalid_request","Invalid or unsupported request")
        return err.status,dict(status_code=err.status,type="invalid_request_error",code=err.code,message=str(err)),{}


respond.seed=seed
