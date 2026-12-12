"""Delegated Graph directory and Outlook mail in an isolated synthetic tenant."""
import copy
import json
import re
import uuid
from datetime import datetime, timezone
from urllib.parse import urlencode

FOLDERS = {"inbox":"Inbox", "drafts":"Drafts", "sentitems":"Sent Items",
           "deleteditems":"Deleted Items", "archive":"Archive", "junkemail":"Junk Email"}
RECIPIENTS = ("toRecipients","ccRecipients","bccRecipients","replyTo")
EDITABLE = {"subject","body","importance","isRead","categories",*RECIPIENTS}


class GraphError(ValueError):
    def __init__(self, code="BadRequest", status=400):
        super().__init__(code)
        self.status = status


def check(ok, code="BadRequest", status=400):
    if not ok:
        raise GraphError(code, status)


def new_id():
    return uuid.uuid4().hex


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")


def item(rows, key, fields=("id",)):
    for row in rows:
        if any(str(row.get(k,"")).casefold() == key.casefold() for k in fields):
            return row
    raise GraphError("ErrorItemNotFound",404)


def select(row, q):
    if "$select" not in q:
        return row
    return {k:row[k] for k in q["$select"].split(",") if k in row}


def query(rows, request, q):
    check(not set(q) - {"$filter","$orderby","$skip","$top","$select","$count","$search","includeHiddenFolders"},
          "Request_UnsupportedQuery")
    if "$filter" in q:
        for expr in re.split(r"\s+and\s+",q["$filter"],flags=re.I):
            eq = re.fullmatch(r"([\w/]+)\s+(eq|ne)\s+(true|false|'(?:[^']|'')*')",expr)
            prefix = re.fullmatch(r"(startswith|contains)\((\w+),\s*'([^']*)'\)",expr,re.I)
            check(eq or prefix,"Request_UnsupportedQuery")
            if eq:
                key, op, value = eq.groups()
                value = value[1:-1].replace("''","'") if value.startswith("'") else value=="true"
            else:
                op,key,value=prefix.groups()
            check(key in ("isRead","isDraft","subject","displayName","mail","userPrincipalName",
                          "importance","id","parentFolderId","from/emailAddress/address","conversationId"),
                  "Request_UnsupportedQuery")
            def test(row):
                result = row
                for part in key.split("/"):
                    result = result.get(part) if isinstance(result,dict) else None
                if isinstance(result,str) and isinstance(value,str):
                    result,expected = result.casefold(),value.casefold()
                else:
                    expected = value
                if eq:
                    return (result == expected) == (op=="eq")
                return isinstance(result,str) and (result.startswith(expected) if op.lower()=="startswith" else expected in result)
            rows = [r for r in rows if test(r)]
    if "$search" in q:
        needle = q["$search"].strip('"').casefold()
        rows = [r for r in rows if any(needle in str(r.get(k,"")).casefold() for k in ("subject","bodyPreview","displayName","mail"))]
    if "$orderby" in q:
        parts = q["$orderby"].split()
        check(1 <= len(parts) <= 2 and parts[0] in ("displayName","receivedDateTime","sentDateTime","subject","createdDateTime")
              and (len(parts)==1 or parts[1] in ("desc","asc")), "Request_UnsupportedQuery")
        rows = sorted(rows, key=lambda r:r.get(parts[0]) or "", reverse=parts[-1]=="desc")
    limit, start = int(q.get("$top","10")), int(q.get("$skip","0"))
    check(1 <= limit <= 1000 and start >= 0)
    data = {"value":[select(r,q) for r in rows[start:start+limit]]}
    if q.get("$count")=="true":
        data["@odata.count"] = len(rows)
    if start+limit < len(rows):
        data["@odata.nextLink"] = request["path"]+"?"+urlencode({**q,"$skip":start+limit})
    return data


def address(raw):
    obj = raw.get("emailAddress", raw)
    check(re.fullmatch(r"[^@\s]+@[^@\s]+", obj["address"]), "ErrorInvalidRecipients")
    return {"emailAddress":{"address":obj["address"],"name":obj.get("name","")}}


def owner(state):
    return item(state["users"],state["identity"][0]["id"])


def me_address(state):
    actor = owner(state)
    return address({"address":actor["mail"],"name":actor["displayName"]})


def folder(state, key):
    return item(state["folders"],key)


def recalculate(state):
    for row in state["folders"]:
        rows = [m for m in state["messages"] if m["parentFolderId"]==row["id"]]
        row.update(totalItemCount=len(rows),unreadItemCount=sum(not m["isRead"] for m in rows),
                   childFolderCount=sum(f["parentFolderId"]==row["id"] for f in state["folders"]))


def new_folder(state, name, parent="msgfolderroot", hidden=False, key=None):
    check(isinstance(name,str) and name.strip() and type(hidden) is bool)
    check(not any((f["parentFolderId"]==parent and f["displayName"].casefold()==name.casefold())
                  or (key and f["id"].casefold()==key.casefold()) for f in state["folders"]),
          "ErrorFolderExists",409)
    if parent!="msgfolderroot":
        folder(state,parent)
    row=dict(id=key or new_id(),displayName=name,parentFolderId=parent,isHidden=hidden)
    state["folders"].append(row)
    return row


def update(row, values):
    check(not set(values)-EDITABLE,"ErrorInvalidProperty")
    if not row["isDraft"]:
        check(not set(values)-{"isRead","categories"},"ErrorInvalidPropertySet")
    for k, value in values.items():
        if k in RECIPIENTS:
            check(isinstance(value,list))
            value=[address(v) for v in value]
        elif k=="body":
            check(isinstance(value["content"],str) and value["contentType"].lower() in ("text","html"))
            row["bodyPreview"] = re.sub("<[^>]*>","",value["content"])[:255] if value["contentType"].lower()=="html" else value["content"][:255]
        elif k=="subject":
            check(isinstance(value,str))
        elif k=="categories":
            check(isinstance(value,list) and all(isinstance(v,str) for v in value))
        elif k=="importance":
            check(value in ("low","normal","high"))
        elif k=="isRead":
            check(type(value) is bool)
        row[k]=value
    row.update(lastModifiedDateTime=now(),changeKey=new_id())


def draft(state, data, parent="drafts"):
    sender=me_address(state)
    row={"id":new_id(),"conversationId":new_id(),"parentFolderId":folder(state,parent)["id"],
         "isDraft":True,"isRead":True,"subject":"","body":{"contentType":"text","content":""},
         "bodyPreview":"","importance":"normal","categories":[],"from":sender,"sender":sender,
         "hasAttachments":False,"createdDateTime":now(),**{k:[] for k in RECIPIENTS}}
    update(row,data)
    state["messages"].append(row)
    return row


def relocate(row, target):
    row.update(id=new_id(),parentFolderId=target["id"],lastModifiedDateTime=now(),changeKey=new_id())


def submit(state, row, save=True):
    check(row["isDraft"],"ErrorInvalidOperation")
    check(any(row[k] for k in RECIPIENTS[:3]),"ErrorInvalidRecipients")
    check(type(save) is bool)
    row.update(isDraft=False,isRead=True,sentDateTime=now())
    relocate(row,folder(state,"sentitems"))
    state["submissions"].append(copy.deepcopy(row))
    if not save:
        state["messages"].remove(row)


def seed(state):
    identities, custom, messages = state["users"], state["folders"], state["messages"]
    state.update(users=[],folders=[],messages=[],submissions=[])
    for raw in identities or [{"object_id":"user-1","email":"user@example.test","display_name":"Example"}]:
        key = raw.get("object_id",raw.get("id"))
        mail = raw.get("email") or raw.get("mail") or raw.get("preferred_username")
        upn = raw.get("preferred_username") or raw.get("userPrincipalName") or mail
        check(key and not any(x["id"]==key or x["userPrincipalName"].casefold()==upn.casefold() for x in state["users"]))
        address({"address":mail})
        state["users"].append(dict(id=key,mail=mail,displayName=raw.get("display_name",raw.get("displayName",mail)),
                                   userPrincipalName=upn))
    check(len(state["identity"])<=1 and len(state["mailboxes"])<=1)
    if not state["identity"]:
        state["identity"]=[{"id":state["users"][0]["id"]}]
    current=owner(state)
    if state["mailboxes"]:
        mailbox=state["mailboxes"].pop()
        check(mailbox["user_id"]==current["id"] and mailbox["email_address"].casefold()==current["mail"].casefold())
        custom=custom+mailbox.get("folders",[])
        messages=messages+mailbox.get("messages",[])
    for group in state["groups"]:
        group["id"]=group.get("id",group.get("object_id"))
        group["displayName"]=group.get("displayName",group.get("display_name"))
        check(group["id"] and group["displayName"])
        for uid in group.get("members",[]):
            item(state["users"],uid)
    for key,label in FOLDERS.items():
        new_folder(state,label,key=key)
    for raw in custom:
        new_folder(state,raw["display_name"],raw.get("parent_alias") or "msgfolderroot",raw.get("is_hidden",False),raw["alias"])
    aliases=set()
    for raw in messages:
        key=raw.get("alias",new_id())
        check(key and key not in aliases)
        aliases.add(key)
        is_draft=raw.get("is_draft",False)
        data={"subject":raw.get("subject",""),"body":{"contentType":raw.get("body_content_type","text"),"content":raw.get("body","")},
              "importance":raw.get("importance","normal"),"categories":raw.get("categories",[]),"isRead":raw.get("is_read",False)}
        for source,field in zip(("to_recipients","cc_recipients","bcc_recipients","reply_to"),RECIPIENTS):
            data[field]=raw.get(source,[])
        row=draft(state,data,raw.get("folder_alias","drafts" if is_draft else "inbox"))
        row.update(id=key,isDraft=is_draft,receivedDateTime=raw.get("received_date_time") or now())
        if raw.get("from_address"):
            row["from"]=address(raw["from_address"])
            row["sender"]=address(raw.get("sender") or raw["from_address"])
    recalculate(state)


def execute(state, req):
    method, p = req["method"], req["path_params"]
    path = req["path"].removeprefix("/v1.0/")
    q = {k:v[0] for k,v in req["query"].items()}
    data = req["body"] if req["body"] is not None else {}
    check(isinstance(data,dict))
    if path=="users":
        return 200,query(state["users"],req,q)
    if path=="groups":
        return 200,query([{k:r[k] for k in ("id","displayName")} for r in state["groups"]],req,q)
    if "groupId" in p:
        group=item(state["groups"],p["groupId"])
        return 200,query([item(state["users"],uid) for uid in group.get("members",[])],req,q)
    actor=owner(state)
    if "userId" in p:
        actor=item(state["users"],p["userId"],("id","userPrincipalName"))
        path="/".join(path.split("/")[2:])
    else:
        path=path.partition("/")[2]
    if not path:
        return 200,select(actor,q)
    check(actor==owner(state),"ErrorAccessDenied",403)
    if path=="sendMail":
        check(data.keys() <= {"message","saveToSentItems"})
        submit(state,draft(state,data["message"]),data.get("saveToSentItems",True))
        return 202,None
    parent=folder(state,p["folderId"]) if "folderId" in p else None
    if path=="mailFolders" or path.endswith("/childFolders"):
        key = parent["id"] if parent else "msgfolderroot"
        if method=="POST":
            return 201,new_folder(state,data["displayName"],key,data.get("isHidden",False))
        rows=[r for r in state["folders"] if r["parentFolderId"]==key
              and (not r["isHidden"] or q.get("includeHiddenFolders")=="true")]
        return 200,query(rows,req,q)
    if parent and len(path.split("/"))==2:
        return 200,select(parent,q)
    if "messageId" not in p:
        if method=="POST":
            return 201,draft(state,data,parent["id"] if parent else "drafts")
        rows=[r for r in state["messages"] if not parent or r["parentFolderId"]==parent["id"]]
        return 200,query(rows,req,q)
    row=item(state["messages"],p["messageId"])
    check(not parent or row["parentFolderId"]==parent["id"],"ErrorItemNotFound",404)
    if method=="GET":
        return 200,select(row,q)
    if method=="PATCH":
        update(row,data)
        return 200,row
    if method=="DELETE":
        if row["parentFolderId"]=="deleteditems":
            state["messages"].remove(row)
        else:
            relocate(row,folder(state,"deleteditems"))
        return 204,None
    if path.endswith("/move"):
        relocate(row,folder(state,data["destinationId"]))
        return 201,row
    if path.endswith("/send"):
        check(not data)
        submit(state,row)
        return 202,None
    if path.endswith("/reply") or path.endswith("/createReply"):
        check(not row["isDraft"], "ErrorInvalidOperation")
        check(data.keys() <= {"message","comment"})
        values = dict(data.get("message",{}))
        check(not ("body" in values and "comment" in data))
        values.setdefault("body",{"contentType":"text","content":data.get("comment","")})
        values.setdefault("subject","RE: "+row["subject"])
        values.setdefault("toRecipients", row["replyTo"] or [row["from"]])
        answer=draft(state,values)
        answer["conversationId"]=row["conversationId"]
        if path.endswith("/createReply"):
            return 201,answer
        submit(state,answer)
        return 202,None
    raise GraphError("Request_ResourceNotFound",404)


def respond(service, route, request):
    writing = request["method"]!="GET"
    state = copy.deepcopy(service.state) if writing else service.state
    try:
        code,data = execute(state,request)
        if writing:
            recalculate(state)
            check(len(json.dumps(state,allow_nan=False))<=500000,"ErrorQuotaExceeded",413)
            service.state=state
        return code,data,{}
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError) as exc:
        err=exc if isinstance(exc,GraphError) else GraphError()
        return err.status,{"error":{"code":str(err),"message":str(err)}},{}


respond.seed=seed
