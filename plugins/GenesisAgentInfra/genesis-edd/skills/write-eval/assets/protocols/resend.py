"""Offline Resend HTTP semantics. No SMTP, DNS, external URLs or real recipients."""
import copy
import hashlib
import json
import re
import time
import uuid
from datetime import datetime, timezone
from email.utils import parseaddr
from urllib.parse import unquote

KINDS = {"contacts":"contact", "segments":"segment", "topics":"topic", "domains":"domain",
         "templates":"template", "contact_properties":"contact_property", "emails":"email",
         "suppressions":"suppression", "received_emails":"email", "events":"event",
         "broadcasts":"broadcast", "webhooks":"webhook", "automations":"automation"}
PREFS = ("opt_in","opt_out")


class Invalid(ValueError):
    def __init__(self,message="Invalid request",code=422,name="validation_error"):
        super().__init__(message)
        self.code,self.name=code,name


def check(valid,*args):
    if not valid:
        raise Invalid(*args)


def stamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")


def uid():
    return str(uuid.uuid4())


def email(value):
    check(isinstance(value,str) and len(value)<=320 and value.isprintable(),"Invalid email")
    addr=parseaddr(value)[1].lower()
    check(re.fullmatch(r"[^@\s,<>]+@[a-z0-9.-]+\.[a-z]+",addr),"Invalid email")
    return addr


def addresses(items):
    items=[items] if isinstance(items,str) else items
    check(isinstance(items,list) and len(items)<=50)
    return [email(x) for x in items]


def lookup(rows,key,*fields):
    for row in rows:
        if key and (row["id"]==key or any(row.get(k)==key for k in fields)):
            return row
    raise Invalid("Resource not found",404,"not_found")


def page(rows,q):
    n=int(q.get("limit",100))
    check(1<=n<=100 and not ("before" in q and "after" in q))
    items=list(reversed(rows))
    if "before" in q or "after" in q:
        key=q.get("before",q.get("after"))
        offset=items.index(lookup(items,key))
        if "before" in q:
            return dict(object="list",data=items[max(0,offset-n):offset],has_more=offset>n)
        items=items[offset+1:]
    return dict(object="list",data=items[:n],has_more=len(items)>n)


def props(state,row):
    values=row.setdefault("properties",{})
    check(isinstance(values,dict))
    for key,v in values.items():
        entry=lookup(state["contact_properties"],key,"key")
        check(v is None or type(v) in {"string":(str,),"number":(int,float)}[entry["type"]],"Invalid property value")


def topics(state,row,changes):
    check(isinstance(changes,list))
    values={p["id"]:p["subscription"] for p in row.get("topics",[])}
    for item in changes:
        key=lookup(state["topics"],item["id"])["id"]
        check(item["subscription"] in PREFS)
        values[key]=item["subscription"]
    row["topics"]=[dict(id=k,subscription=v) for k,v in values.items()]


def contact(state,row):
    row["email"]=email(row["email"])
    check(not any(c["email"]==row["email"] and c["id"]!=row["id"] for c in state["contacts"]),
          "Contact already exists",409,"validation_error")
    check(type(row.setdefault("unsubscribed",False)) is bool)
    for field in ("first_name","last_name"):
        check(row.setdefault(field,None) is None or isinstance(row[field],str))
    props(state,row)
    ids=[]
    for item in row.get("segments",[]):
        key=lookup(state["segments"],item if isinstance(item,str) else item["id"])["id"]
        if key not in ids:
            ids.append(key)
    row["segments"]=ids
    topics(state,row,row.pop("topics",[]))


def prepare(state,kind,row):
    row.setdefault("id",uid())
    row.setdefault("created_at",stamp())
    check(isinstance(row["id"],str) and row["id"])
    row["object"]=KINDS[kind]
    if kind=="contacts":
        contact(state,row)
    elif kind=="contact_properties":
        check(re.fullmatch("[a-zA-Z][a-zA-Z0-9_]{0,49}",row["key"]) and row["type"] in ("string","number"))
    elif kind=="suppressions":
        row["email"]=email(row["email"])
        row.setdefault("origin","manual")
    elif kind=="topics":
        check(row.setdefault("default_subscription","opt_in") in PREFS and row["name"])
        row.setdefault("description","")
    elif kind=="templates":
        check(row["name"] and (row.get("html") or row.get("text")))
        check(row.setdefault("status","draft") in ("published","draft"))
        seen=set()
        for v in row.setdefault("variables",[]):
            check(re.fullmatch("[A-Za-z][A-Za-z0-9_]*",v["key"]) and v["key"] not in seen and v["type"] in ("number","string"))
            seen.add(v["key"])
    elif kind=="domains":
        check(re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]+",row["name"]))
        row["name"]=row["name"].lower()
        row.setdefault("region","us-east-1")
        row.setdefault("status","not_started")
        row.setdefault("capabilities",dict(sending="enabled",receiving="disabled"))
        row.setdefault("records",[])
    elif kind in ("events","segments","automations"):
        check(isinstance(row["name"],str) and row["name"].strip())
    elif kind=="webhooks":
        check(isinstance(row["events"],list) and row["endpoint"].startswith("https://"))
        row.pop("signing_secret",None)
        row.setdefault("status","enabled")
    elif kind=="broadcasts":
        check(row.setdefault("status","draft") in ("draft","scheduled","sent"))
        lookup(state["segments"],row["segment_id"])
        if row.get("topic_id"):
            lookup(state["topics"],row["topic_id"])
    elif kind in ("emails","received_emails"):
        row.setdefault("last_event","delivered" if kind=="emails" else "received")
        row["to"]=addresses(row["to"])


def unique(rows,field):
    values=[row[field] for row in rows if row.get(field)]
    check(len(values)==len(set(values)),"Duplicate "+field,409,"validation_error")


def seed(state):
    check(not state["notifications"] and not state["event_log"])
    state.update(retries=[],notifications=[],published=[],event_log=[])
    for kind in ("segments","topics","contact_properties","domains","templates","suppressions","contacts",
                 "emails","received_emails","webhooks","events","automations","broadcasts"):
        rows=state[kind]
        for row in rows:
            row.setdefault("id",uid())
        for row in rows:
            prepare(state,kind,row)
            if kind=="templates" and row["status"]=="published":
                state["published"].append(copy.deepcopy(row))
        unique(rows,"id")
        if kind in ("segments","domains","events","templates","contact_properties","suppressions"):
            unique(rows,{"templates":"alias","contact_properties":"key","suppressions":"email"}.get(kind,"name"))
    check(len(state["settings"])<=1)
    if state["settings"]:
        settings=state["settings"][0]
        check(settings.keys()<={"daily_email_quota","monthly_email_quota","contact_quota","auto_verify_domains"})
        for k,v in settings.items():
            check(type(v) is bool if k=="auto_verify_domains" else type(v) is int and v>=0)
    check(len(state["webhooks"])<=32)
    for flow in state["automations"]:
        steps={s["key"]:s for s in flow["steps"]}
        check(len(steps)==len(flow["steps"]) and len(flow["connections"])<=100)
        for edge in flow["connections"]:
            trigger,target=steps[edge["from"]],steps[edge["to"]]
            check(trigger["type"]=="trigger" and target["type"] in ("add_to_segment","remove_from_segment"))
            lookup(state["events"],trigger["config"]["event_name"],"name")
            lookup(state["segments"],target["config"]["segment_id"])


def substitute(source, pattern, values):
    # Bound expansion before substitution. A small fixture can repeat a
    # placeholder enough times to amplify a long SDK request.
    total=len(source)
    for match in re.finditer(pattern,source):
        total+=len(values[match[1]])-len(match[0])
        check(total<=65536,"Rendered content limit reached",413)
    return re.sub(pattern,lambda m:values[m[1]],source)


def render(state,body):
    spec=body.pop("template")
    check(isinstance(spec,dict) and not ({"html","text"} & body.keys()))
    template=lookup(state["published"],spec["id"],"alias")
    supplied=spec.get("variables",{})
    values={}
    for item in template["variables"]:
        key=item["key"]
        value=supplied.get(key,item.get("fallback_value"))
        check(type(value) in {"string":(str,),"number":(int,float)}[item["type"]],"Invalid template variable "+key)
        values[key]=str(value)
    check(set(supplied)<=values.keys())
    for field in ("from","subject","html","text","reply_to"):
        if field in template and field not in body:
            value=template[field]
            if isinstance(value,str):
                value=substitute(value,r"\{\{\{?\s*(\w+)\s*\}\}\}?",values)
            body[field]=value
    body["template_id"]=template["id"]


def signal(state,event,message):
    for hook in state["webhooks"]:
        if hook["status"]=="enabled" and event in hook["events"]:
            state["notifications"].append(dict(id=uid(),type=event,webhook_id=hook["id"],email_id=message["id"],
                                               created_at=stamp(),delivered=False))


def schedule(value):
    t=datetime.fromisoformat(value.replace("Z","+00:00"))
    check(t.tzinfo and t.timestamp()>time.time(),"Expected a future timestamp")
    return value


def send(state,data,broadcast=None):
    check(isinstance(data,dict) and not data.keys()-{"from","to","cc","bcc","reply_to","subject","html","text","template",
                                                    "headers","tags","scheduled_at","topic_id"},"Unsupported email field")
    row=copy.deepcopy(data)
    if "template" in row:
        render(state,row)
    sender=email(row["from"])
    domain=sender.split("@")[1]
    if domain!="resend.dev":
        check(any(x["name"]==domain and x["status"]=="verified" and x["capabilities"].get("sending")=="enabled"
                  for x in state["domains"]),"Domain is not verified",403)
    for field in ("to","cc","bcc","reply_to"):
        row[field]=addresses(row.get(field,[]))
    if "topic_id" in row:
        lookup(state["topics"],row["topic_id"])
    check(row["to"] and sum(len(row[k]) for k in ("to","cc","bcc"))<=50)
    check(isinstance(row["subject"],str) and row["subject"].strip() and (row.get("text") or row.get("html")))
    check(all(isinstance(row.get(k,""),str) for k in ("text","html")))
    settings=(state["settings"] or [{}])[0]
    for key,n in (("daily_email_quota",10),("monthly_email_quota",7)):
        check(sum(x["created_at"][:n]==stamp()[:n] for x in state["emails"])<settings.get(key,100000),
              "Email quota exceeded",429,"rate_limit_exceeded")
    row.update(id=uid(),object="email",created_at=stamp(),broadcast_id=broadcast)
    row.setdefault("scheduled_at",None)
    status="delivered"
    if row["scheduled_at"] is not None:
        schedule(row["scheduled_at"])
        status="scheduled"
    else:
        suppressed={s["email"] for s in state["suppressions"]}
        for addr in row["to"]+row["cc"]+row["bcc"]:
            local,host=addr.split("@")
            if addr in suppressed:
                status="suppressed"
                break
            if host=="resend.dev" and local.split("+")[0] in ("bounced","complained","suppressed"):
                status=local.split("+")[0]
    if row.get("topic_id") and status=="delivered":
        for person in state["contacts"]:
            if person["email"] in row["to"] and (person["unsubscribed"] or
                    lookup(pref(state,person),row["topic_id"])["subscription"]=="opt_out"):
                status="suppressed"
                break
    row["last_event"]=status
    state["emails"].append(row)
    if status in ("delivered","bounced","complained"):
        signal(state,"email.sent",row)
    signal(state,"email."+status,row)
    check(len(json.dumps(state))<=500000,"Service data limit reached",413)
    return dict(id=row["id"])


def pref(state,person):
    override={p["id"]:p["subscription"] for p in person["topics"]}
    return [dict(id=t["id"],name=t["name"],description=t["description"],
                 subscription=override.get(t["id"],t["default_subscription"])) for t in state["topics"]]


def deliver_broadcast(state,row):
    check(row["status"]=="draft","Broadcast has already been submitted")
    ids=[]
    check(len(state["contacts"])<=1000,"Audience limit reached",413)
    for person in state["contacts"]:
        if person["unsubscribed"] or row["segment_id"] not in person["segments"]:
            continue
        if row.get("topic_id") and lookup(pref(state,person),row["topic_id"])["subscription"]!="opt_in":
            continue
        payload={k:row[k] for k in ("from","subject","html","text","reply_to") if k in row}
        for field in ("subject","html","text"):
            if field in payload:
                values={k.upper():person.get(k) or "" for k in ("first_name","last_name","email")}
                payload[field]=substitute(payload[field],r"[{]{3}(FIRST_NAME|LAST_NAME|EMAIL)[}]{3}",values)
        ids.append(send(state,dict(payload,to=person["email"]),row["id"])["id"])
    row.update(status="sent",sent_at=stamp(),email_ids=ids)
    return dict(id=row["id"])


def event(state,body):
    spec=lookup(state["events"],body["event"],"name")
    check(("contact_id" in body) != ("email" in body))
    key=body["contact_id"] if "contact_id" in body else email(body["email"])
    person=lookup(state["contacts"],key,"email")
    values=body.get("payload",{})
    check(isinstance(values,dict))
    for k,typ in spec.get("schema",{}).items():
        check(type(values[k]) in {"string":(str,),"number":(int,float),"boolean":(bool,)}[typ])
    state["event_log"].append(dict(id=uid(),event=spec["name"],contact_id=person["id"],payload=values,created_at=stamp()))
    for flow in state["automations"]:
        if flow.get("status")!="enabled":
            continue
        steps={step["key"]:step for step in flow["steps"]}
        for edge in flow["connections"]:
            trigger=steps[edge["from"]]
            if trigger["type"]!="trigger" or trigger["config"]["event_name"]!=spec["name"]:
                continue
            target=steps[edge["to"]]
            check(target["type"] in ("add_to_segment","remove_from_segment"),"Unsupported automation step")
            ref=lookup(state["segments"],target["config"]["segment_id"])["id"]
            if target["type"]=="add_to_segment" and ref not in person["segments"]:
                person["segments"].append(ref)
            if target["type"]=="remove_from_segment" and ref in person["segments"]:
                person["segments"].remove(ref)
    return dict(object="event",event=spec["name"])


def execute(state,req):
    method=req["method"]
    segments=[unquote(x) for x in req["path"].strip("/").split("/")]
    kind=segments.pop(0).replace("-","_")
    q={key:v[0] for key,v in req["query"].items()}
    data=req["body"]
    if kind=="emails" and segments[:1]==["receiving"]:
        kind="received_emails"
        segments.pop(0)
    rows=state[kind]
    if method=="POST":
        if kind=="emails" and not segments:
            return send(state,data)
        if kind=="emails" and segments==["batch"]:
            check(isinstance(data,list) and 1<=len(data)<=100)
            check(all("scheduled_at" not in row for row in data))
            return {"data":[send(state,d) for d in data]}
        if kind=="events" and segments==["send"]:
            return event(state,data)
    if not segments:
        if method=="GET":
            result=page(rows,q)
            if kind=="emails":
                result["data"]=[{k:v for k,v in row.items() if k not in ("text","html","headers")} for row in result["data"]]
            return result
        check(method=="POST" and isinstance(data,dict))
        row=dict(data,id=uid(),created_at=stamp())
        if kind=="domains":
            row["status"]="not_started"
        if kind=="webhooks":
            check(len(rows)<32)
        if kind=="templates":
            row["status"]="draft"
        if kind=="contacts":
            check(data.keys()<={"email","first_name","last_name","unsubscribed","properties","topics","segments"})
            limit=(state["settings"] or [{}])[0].get("contact_quota",100000)
            check(len(rows)<limit,"Contact quota reached",429,"rate_limit_exceeded")
        if kind=="broadcasts":
            check(not row.get("scheduled_at"),"Scheduled broadcasts are unavailable")
            row["status"]="draft"
        prepare(state,kind,row)
        rows.append(row)
        if kind in ("segments","events","domains","templates","contact_properties","suppressions"):
            unique(rows,{"templates":"alias","contact_properties":"key","suppressions":"email"}.get(kind,"name"))
        if kind=="broadcasts" and row.get("send"):
            deliver_broadcast(state,row)
        return {"object":KINDS[kind],"id":row["id"]}
    key=segments.pop(0)
    if kind in ("contacts","suppressions") and "@" in key:
        key=email(key)
    extra={"contacts":"email","suppressions":"email","events":"name","templates":"alias","contact_properties":"key"}
    row=lookup(rows,key,extra.get(kind,"id"))
    if not segments:
        if method=="GET":
            if kind=="contacts":
                values={k:dict(value=v,type=lookup(state["contact_properties"],k,"key")["type"])
                        for k,v in row["properties"].items()}
                return {**{k:v for k,v in row.items() if k not in ("segments","topics")},"properties":values}
            return row
        if method=="DELETE":
            rows.remove(row)
            if kind=="templates":
                state["published"]=[p for p in state["published"] if p["id"]!=row["id"]]
            if kind=="segments":
                for c in state["contacts"]:
                    c["segments"]=[x for x in c["segments"] if x!=row["id"]]
            if kind=="topics":
                for c in state["contacts"]:
                    c["topics"]=[p for p in c["topics"] if p["id"]!=row["id"]]
            if kind=="contact_properties":
                for c in state["contacts"]:
                    c["properties"].pop(row["key"],None)
            return dict(object=KINDS[kind],id=row["id"],deleted=True)
        check(method=="PATCH" and isinstance(data,dict))
        if kind=="emails":
            check(row["last_event"]=="scheduled" and data.keys()<={"id","scheduled_at"})
            row["scheduled_at"]=schedule(data["scheduled_at"])
            return dict(id=row["id"],object="email")
        if kind=="broadcasts":
            check(row["status"]=="draft" and not data.get("scheduled_at"))
        if kind=="contacts" and "properties" in data:
            data=dict(data,properties={**row["properties"],**data["properties"]})
        if kind=="contacts":
            check(data.keys()<={"id","email","first_name","last_name","unsubscribed","properties"})
        if kind=="domains":
            check(data.keys()<={"id","click_tracking","open_tracking","tls","capabilities","tracking_subdomain"})
        if kind=="contact_properties":
            check(data.keys()<={"id","fallback_value"})
        check("status" not in data or kind=="webhooks")
        check(data.get("id",row["id"])==row["id"] and "created_at" not in data)
        row.update(data,updated_at=stamp())
        if kind=="templates":
            row["has_unpublished_versions"]=True
        prepare(state,kind,row)
        if kind=="templates":
            unique(rows,"alias")
        return dict(object=KINDS[kind],id=row["id"])
    if kind=="contacts" and segments[0]=="segments":
        if method=="GET":
            return page([s for s in state["segments"] if s["id"] in row["segments"]],q)
        target=lookup(state["segments"],segments[1])["id"]
        if method=="POST" and target not in row["segments"]:
            row["segments"].append(target)
        if method=="DELETE":
            check(target in row["segments"],"Not a segment member",404,"not_found")
            row["segments"].remove(target)
        return dict(id=row["id"],object="contact",**({"deleted":True} if method=="DELETE" else {}))
    if kind=="contacts" and segments==["topics"]:
        if method=="GET":
            return page(pref(state,row),q)
        topics(state,row,data)
        return dict(id=row["id"],object="contact")
    if kind=="segments" and segments==["contacts"]:
        return page([c for c in state["contacts"] if row["id"] in c["segments"]],q)
    if kind=="domains" and segments==["verify"]:
        # Verification is simulated only when explicitly enabled in the fixture.
        if row["status"]!="verified":
            row["status"]="verified" if (state["settings"] or [{}])[0].get("auto_verify_domains") is True else "pending"
        return dict(id=row["id"],object="domain")
    if kind=="templates" and segments==["publish"]:
        row.update(status="published",published_at=stamp(),has_unpublished_versions=False,current_version_id=uid())
        state["published"]=[x for x in state["published"] if x["id"]!=row["id"]]+[copy.deepcopy(row)]
        return dict(id=row["id"],object="template")
    if kind=="emails" and segments==["cancel"]:
        check(row["last_event"]=="scheduled","Only scheduled emails can be cancelled")
        row.update(last_event="canceled",scheduled_at=None)
        return dict(object="email",id=row["id"])
    if kind=="broadcasts" and segments==["send"]:
        check(not (data or {}).get("scheduled_at"),"Scheduled broadcasts are unavailable")
        return deliver_broadcast(state,row)
    if kind=="webhooks" and segments==["events"]:
        return page([x for x in state["notifications"] if x["webhook_id"]==row["id"]],q)
    raise Invalid("Resource not found",404,"not_found")


def respond(service,route,request):
    write=request["method"]!="GET"
    state=copy.deepcopy(service.state) if write else service.state
    try:
        key=request["headers"].get("idempotency-key")
        # Local evidence must not retain the SDK credential or raw retry key.
        request["headers"]={}
        retry=None
        if request["method"]=="POST" and request["path"] in ("/emails","/emails/batch","/events/send") and key is not None:
            check(1<=len(key)<=256 and key.isascii() and key.isprintable(),"Invalid idempotency key",400,"invalid_idempotency_key")
            key_hash=hashlib.sha256(key.encode()).hexdigest()
            # Preserve presence and equality for the local judge without
            # retaining either the original key or the SDK credential.
            request['headers']['idempotency-key']='sha256:'+key_hash
            digest=hashlib.sha256(json.dumps([request["path"],request["body"]],sort_keys=True).encode()).hexdigest()
            for prior in state["retries"]:
                if prior["key"]==key_hash and prior["expires"]>time.time():
                    check(prior["digest"]==digest,"Payload differs from original request",409,"invalid_idempotent_request")
                    route["action"]=None
                    return 200,prior["response"],{}
            retry=dict(key=key_hash,digest=digest,expires=time.time()+86400)
        answer=execute(state,request)
        if write:
            if retry:
                state["retries"].append(dict(retry,response=copy.deepcopy(answer)))
            check(len(json.dumps(state,allow_nan=False).encode())<=500000,"Service data limit reached",413)
            service.state=state
        return 200,answer,{}
    except Invalid as exc:
        status,name,message=exc.code,exc.name,str(exc)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError):
        status,name,message=422,"validation_error","Invalid request"
    route["action"]=None
    return status,dict(name=name,message=message,statusCode=status),{}


respond.seed=seed
