"""Stateless Streamable HTTP tools over the Slack fixture's own records."""
import copy
import json
import re
import shlex

TEXT = {"type":"string","minLength":1}
LIMIT = {"type":"integer","minimum":1,"maximum":200}
TOOLS = {}


def tool(name, description, required=(), optional=()):
    fields = {key:(LIMIT if key=="limit" else {"type":"integer"} if key=="post_at" else TEXT)
              for key in (*required,*optional)}
    full = "slack_"+name
    TOOLS[full] = dict(name=full,description=description,inputSchema={
        "type":"object","required":list(required),"properties":fields,"additionalProperties":False})


for name, kind in (("search_messages","messages"),("search_messages_and_files","messages and files"),
                   ("search_public_and_private","visible messages"),("search_public","public messages"),
                   ("search_files","files"),("search_users","users"),("search_channels","channels")):
    tool(name,"Search "+kind+" in this workspace",("query",),("limit","cursor"))
tool("list_channels","List visible conversations",(),("limit","cursor"))
tool("read_channel","Read a channel's messages",("channel_id",),("limit","cursor"))
tool("read_thread","Read a root message and its replies",("channel_id","thread_ts"),("limit","cursor"))
tool("send_message","Post a message or a thread reply",("channel_id","text"),("thread_ts",))
tool("schedule_message","Schedule a message at a Unix timestamp",("channel_id","text","post_at"),("thread_ts",))
tool("send_message_draft","Save a draft without posting it",("channel_id","text"),("thread_ts",))
tool("list_users","List users in the workspace",(),("limit","cursor"))
tool("get_user","Read a user by ID",("user_id",))
tool("read_user_profile","Read the user's profile fields",("user_id",))
tool("create_canvas","Create a Markdown canvas",("title","content"))
tool("update_canvas","Replace the contents of an existing canvas",("canvas_id","content"),("title",))
tool("read_canvas","Read a canvas by ID",("canvas_id",))


def respond(service,route,request):
    if request["method"]!="POST":
        return 405,{},{"Allow":"POST"}
    msg=request["body"]
    req_id=msg.get("id") if isinstance(msg,dict) else None
    def answer(result):
        return 200,{"jsonrpc":"2.0","id":req_id,"result":result},{}
    def fail(code,message):
        return 200,{"jsonrpc":"2.0","id":req_id,"error":{"code":code,"message":message}},{}
    if (not isinstance(msg,dict) or msg.get("jsonrpc")!="2.0" or not isinstance(msg.get("method"),str)
            or ("id" in msg and type(req_id) not in (str,int))):
        return fail(-32600,"Invalid Request")
    method=msg["method"]
    if "id" not in msg:
        return 202,None,{}
    params=msg.get("params",{})
    if not isinstance(params,dict):
        return fail(-32602,"Invalid params")
    if method=="initialize":
        version=params.get("protocolVersion")
        if version not in ("2025-03-26","2025-06-18","2025-11-25"):
            version="2025-11-25"
        return answer({"protocolVersion":version,"capabilities":{"tools":{"listChanged":False}},
                       "serverInfo":{"name":"genesis-slack","version":"1.0.0"}})
    if method=="ping":
        return answer({})
    if method=="tools/list":
        return answer({"tools":list(TOOLS.values())})
    if method!="tools/call":
        return fail(-32601,"Method not found")
    name,args=params.get("name"),params.get("arguments",{})
    if not isinstance(name,str) or name not in TOOLS or not isinstance(args,dict):
        return fail(-32602,"Unknown tool or invalid arguments")
    schema=TOOLS[name]["inputSchema"]
    if not set(schema["required"])<=args.keys() or set(args)-schema["properties"].keys():
        return fail(-32602,"Invalid arguments")
    for key,value in args.items():
        field=schema["properties"][key]
        if field["type"]=="string":
            if not isinstance(value,str) or not value.strip():
                return fail(-32602,"Expected nonempty string for "+key)
        elif type(value) is not int or value<1 or (key=="limit" and value>200):
            return fail(-32602,"Invalid integer for "+key)
    try:
        operation,collection,data=invoke(service,name[6:],args,request)
    except ValueError as exc:
        return answer({"isError":True,"content":[{"type":"text","text":str(exc)}]})
    # The route is per request. Never label failed calls as completed mutations.
    route.update(action=operation,collection=collection)
    return answer({"isError":False,"structuredContent":data,
                   "content":[{"type":"text","text":json.dumps(data,ensure_ascii=False)}]})


def page(key,rows,args):
    cursor=args.get("cursor","0")
    if not re.fullmatch("[0-9]{1,7}",cursor):
        raise ValueError("invalid_cursor")
    start=int(cursor)
    end=start+args.get("limit",100)
    if start>len(rows):
        raise ValueError("invalid_cursor")
    return {key:rows[start:end],"response_metadata":{"next_cursor":str(end) if end<len(rows) else ""}}


def invoke(service,name,args,request):
    state=service.state
    users=state["users"]
    channels=[ch for ch in state["channels"] if not ch.get("is_private") or ch.get("is_member")]
    def channel_for(ref):
        return next((c for c in channels if ref and ref in (c.get("id"),c.get("name"),"#"+str(c.get("name")))),None)
    if name in ("get_user","read_user_profile"):
        row=next((u for u in users if u.get("id")==args["user_id"]),None)
        if row is None:
            raise ValueError("user_not_found")
        return "get","users",{"user":row} if name=="get_user" else {"id":row["id"],"profile":row.get("profile",{})}
    if name in ("list_users","search_users","list_channels","search_channels"):
        kind="users" if name.endswith("users") else "channels"
        rows=users if kind=="users" else channels
        query=args.get("query","").casefold().lstrip("#@")
        rows=[r for r in rows if query in json.dumps(r,ensure_ascii=False).casefold()]
        return "list",kind,page(kind,rows,args)
    if name.endswith("_canvas"):
        canvases=state.get("canvases",[])
        if name=="create_canvas":
            seq=service.counters.get("canvases",0)+1
            while any(c.get("id")=="F%010d"%seq for c in canvases):
                seq+=1
            item=dict(id="F%010d"%seq,title=args["title"],content=args["content"])
            service.counters["canvases"]=seq
            state.setdefault("canvases",[]).append(item)
            return "create","canvases",dict(canvas=item,canvas_id=item["id"])
        item=next((c for c in canvases if c.get("id")==args["canvas_id"]),None)
        if item is None:
            raise ValueError("canvas_not_found")
        if name=="update_canvas":
            item.update(content=args["content"],title=args.get("title",item.get("title")))
            return "update","canvases",{"canvas":item}
        return "get","canvases",{"canvas":item}
    messages=state["messages"]
    parents={m["ts"]:m["channel"] for m in messages if m.get("ts") and m.get("channel")}
    def destination(row):
        return channel_for(row.get("channel") or parents.get(row.get("thread_ts")))
    if name.startswith("search_"):
        try:
            terms=shlex.split(args["query"].casefold())
        except ValueError:
            raise ValueError("invalid_query")
        def matches(row,fields):
            ch=destination(row)
            if not ch or (name=="search_public" and ch.get("is_private")):
                return False
            text=" ".join(str(row.get(k,"")) for k in fields).casefold()
            for term in terms:
                if term.startswith("in:"):
                    if term[3:].lstrip("#") not in (str(ch.get("name")).casefold(),str(ch["id"]).casefold()):
                        return False
                elif term.startswith("from:"):
                    user=str(row.get("user",""))
                    aliases=[str(u.get("name")).casefold() for u in users if u.get("id")==user]
                    if term[5:].strip("<@>") not in [user.casefold(),*aliases]:
                        return False
                elif term.startswith("-") and len(term)>1:
                    if term[1:] in text:
                        return False
                elif term not in text:
                    return False
            return True
        if name=="search_files":
            files=[f for f in state.get("files",[]) if matches(f,("title","name","content"))]
            return "list","files",page("files",files,args)
        rows=[r for r in messages if matches(r,("text",))]
        result=page("messages",rows[::-1],args)
        if name=="search_messages_and_files":
            result["files"]=[f for f in state.get("files",[]) if matches(f,("title","name","content"))][:args.get("limit",100)]
            request["mcp_related"]={"files":result["files"]}
        return "list","messages",result
    channel=channel_for(args["channel_id"])
    if not channel:
        raise ValueError("channel_not_found")
    rows=[m for m in messages if destination(m)==channel]
    thread=args.get("thread_ts")
    if thread and not any(r.get("ts")==thread for r in rows):
        raise ValueError("thread_not_found")
    if name=="read_channel":
        roots=[m for m in rows if not m.get("thread_ts") or m.get("thread_ts")==m.get("ts")]
        return "list","messages",page("messages",roots[::-1],args)
    if name=="read_thread":
        replies=[r for r in rows if r.get("ts")==thread or r.get("thread_ts")==thread]
        return "list","messages",page("messages",replies,args)
    if channel.get("is_archived"):
        raise ValueError("is_archived")
    values={"channel":channel["id"],"text":args["text"]}
    if thread:
        values["thread_ts"]=thread
    if name=="send_message_draft":
        state.setdefault("drafts",[]).append(values)
        return "create","drafts",{"draft":values}
    if name=="schedule_message":
        values["post_at"]=args["post_at"]
        path="/chat.scheduleMessage"
    elif name=="send_message":
        path="/chat.postMessage"
    else:
        raise ValueError("unknown_tool")
    # Use the same action, identifiers and counter as the HTTP method. Leave
    # one ledger entry for the incoming MCP call, never invent a second request.
    operation=dict(method="POST",path=path,headers=request["headers"],body=copy.deepcopy(values),query={})
    index,route=service.route_for(operation)
    if route is None or route.get("action")!="create" or route.get("protocol"):
        raise ValueError("method_not_available")
    status,result,_=service.answer(index,route,operation)
    if status!=200 or not result.get("ok"):
        raise ValueError("write_failed")
    return "create",route["collection"],result


# Event-enabled Slack threads need a provider-owned sender and message ID.
# A regular request cannot opt in to another user's identity.
BOT_USER = "U0GENBOT01"
BOT_ID = "B0GENBOT01"


def accepts_actor(state, action):
    uid = action.get("actor")
    if (action["method"], action["path"]) != ("POST", "/chat.postMessage"):
        return False
    if not isinstance(uid, str) or not uid.strip() or uid in (BOT_USER, BOT_ID, "USLACKBOT"):
        return False
    if any(row.get("user_id") == uid for row in state.get("identity", [])):
        return False
    users = [row for row in state.get("users", []) if row.get("id") == uid]
    return len(users) == 1 and not any(users[0].get(flag) for flag in (
        "is_bot", "is_app_user", "deleted", "is_invited_user", "is_forgotten",
        "is_profile_only_user", "is_agentforce_bot"))


def event_response(service, route, request):
    path = request["path"]
    if path not in ("/chat.postMessage", "/chat.update", "/chat.delete",
                    "/conversations.replies", "/conversations.history"):
        return None

    def error(why):
        return 200, {"ok": False, "error": why}, {}

    data = {k: v[0] for k, v in request["query"].items()}
    if isinstance(request["body"], dict):
        data.update(request["body"])
    state = service.state
    ref = data.get("channel")
    channel = next((c for c in state["channels"] if ref and ref in
                    (c["id"], c.get("name"), "#" + str(c.get("name")))), None)
    if not channel:
        return error("channel_not_found")
    channel_id = channel["id"]
    members = channel.get("members")
    if channel.get("is_member") is False or (isinstance(members, list) and BOT_USER not in members):
        return error("not_in_channel")
    entries = state["messages"]
    rows = [entry for entry in entries if entry.get("channel") == channel_id]
    roots = [row for row in rows if row.get("thread_ts", row["ts"]) == row["ts"]]
    actor = request.get("event_actor")
    if actor is not None:
        if not accepts_actor(state, dict(request, actor=actor)) or not isinstance(members, list) or actor not in members:
            return error("not_in_channel")

    def view(row):
        return {k: v for k, v in row.items() if k != "channel"}

    if path.startswith("/conversations."):
        if path == "/conversations.history":
            found = roots[::-1]
        else:
            ts = data.get("ts")
            if not any(root["ts"] == ts for root in roots):
                return error("thread_not_found")
            found = [row for row in entries if row.get("channel", channel_id) == channel_id
                     and row.get("thread_ts", row.get("ts")) == ts]
        return 200, {"ok": True, "messages": [view(r) for r in found], "has_more": False,
                     "response_metadata": {"next_cursor": ""}}, {}
    if path != "/chat.postMessage":
        target = next((r for r in rows if r.get("ts") == data.get("ts")), None)
        if not target or target.get("user") != BOT_USER:
            return error("message_not_found")
        if path == "/chat.delete":
            entries.remove(target)
        else:
            target.update({k: data[k] for k in ("text", "blocks", "attachments") if k in data})
        service.changed()
        return 200, {"ok": True, "channel": channel_id, "ts": target["ts"], "message": view(target)}, {}
    if channel.get("is_archived"):
        return error("is_archived")
    if not data.get("text") and not data.get("blocks") and not data.get("attachments"):
        return error("no_text")
    thread = data.get("thread_ts")
    root = next((row for row in roots if row["ts"] == thread), None)
    if thread is not None and not root:
        return error("thread_not_found")
    import time
    stamp = max(time.time_ns() // 1000, service.counters.get("slack_us", 0) + 1)
    service.counters["slack_us"] = stamp
    ts = f"{stamp // 1000000}.{stamp % 1000000:06d}"
    message = {k: data[k] for k in ("text", "blocks", "attachments", "metadata") if k in data}
    message.update(channel=channel_id, type="message", user=actor or BOT_USER, ts=ts)
    if actor is None:
        message["bot_id"] = BOT_ID
    if root:
        message.update(thread_ts=thread, parent_user_id=root.get("user"))
        root.update(thread_ts=thread, reply_count=root.get("reply_count", 0) + 1, latest_reply=ts)
        if message["user"] not in root.setdefault("reply_users", []):
            root["reply_users"].append(message["user"])
    entries.append(message)
    service.changed()
    return 200, {"ok": True, "channel": channel_id, "ts": ts, "message": view(message)}, {}


respond.accepts_actor = accepts_actor
respond.event_response = event_response
