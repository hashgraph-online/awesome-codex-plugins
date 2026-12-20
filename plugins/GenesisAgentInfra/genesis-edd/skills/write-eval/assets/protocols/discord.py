"""Discord v10. Store snowflake identifiers as strings, including on parent references."""
import copy
import re
from datetime import datetime, timezone


def failure(status, code, message):
    return status, {"code": code, "message": message}, {}


def snowflake(service):
    # One sequence for all creates. Deleting the last row never reuses an ID.
    if "snowflake" not in service.counters:
        ids = [int(str(row.get("id"))) for rows in service.state.values() for row in rows
               if re.fullmatch(r"[0-9]{1,20}", str(row.get("id")))]
        service.counters["snowflake"] = max([1200000000000000000] + ids)
    service.counters["snowflake"] += 1
    return str(service.counters["snowflake"])


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def respond(service, route, request):
    state, p = service.state, request["path_params"]
    body, op = request["body"], route["operation"]
    query = {k:v[0] for k,v in request["query"].items()}
    invalid = failure(400, 50035, "Invalid Form Body")
    if route["method"] in ("POST", "PATCH") and not isinstance(body, dict):
        return invalid
    def find(rows, identity):
        return next((r for r in rows if str(r.get("id")) == identity), None)
    def ok(data):
        return 200, data, {}
    def keep(row, allowed):
        return {k:copy.deepcopy(v) for k,v in row.items() if k in allowed}
    empty = 204, None, {}
    bot = next((u for u in state["users"] if u.get("bot")), None)
    if not bot or "id" not in bot:
        return failure(401, 0, "401: Unauthorized")
    if op == "me":
        return ok(bot)
    if op == "getUser":
        user = find(state["users"], p["id"])
        return ok(user) if user else failure(404, 10013, "Unknown User")
    if op == "guilds":
        return ok(state["guilds"])
    channels, messages = state["channels"], state["messages"]
    if "guild_id" in p:
        gid = p["guild_id"]
        guild = find(state["guilds"], gid)
        if not guild:
            return failure(404, 10004, "Unknown Guild")
        if op == "getGuild":
            return ok(guild)
        scoped = [r for r in state[route["collection"]] if r.get("guild_id") == gid]
        if op == "channels":
            return ok([c for c in scoped if c.get("type") not in (10,11,12)])
        if op == "members":
            return ok(scoped)
        if op == "member":
            row = next((r for r in scoped if isinstance(r.get("user"), dict) and r["user"].get("id") == p["id"]), None)
            return ok(row) if row else failure(404, 10007, "Unknown Member")
        if op == "roles":
            return ok(scoped)
        if op in ("editRole", "createRole", "deleteRole"):
            role = find(scoped,p.get("id"))
            if op != "createRole" and not role:
                return failure(404, 10011, "Unknown Role")
            if op == "deleteRole":
                if role["id"] == gid:
                    return failure(403, 50013, "Missing Permissions")
                state["roles"].remove(role)
                for member in state["members"]:
                    if member.get("guild_id") == gid and isinstance(member.get("roles"),list):
                        member["roles"] = [key for key in member["roles"] if key != role["id"]]
                return empty
            if "name" in body and (not isinstance(body["name"], str) or not 1 <= len(body["name"]) <= 100):
                return invalid
            if op == "createRole":
                role = {"id":snowflake(service), "guild_id":gid, "name":"new role", "permissions":"0", "color":0}
                state["roles"].append(role)
            role.update(keep(body, ("name","color","permissions","hoist","mentionable")))
            return ok(role)
        if op == "createChannel":
            if not isinstance(body.get("name"), str) or not 1 <= len(body["name"]) <= 100 or body.get("type",0) not in (0,2,4,5,13,15,16):
                return invalid
            if body.get("parent_id") and not any(c["id"] == body["parent_id"] and c["type"] == 4 for c in scoped):
                return invalid
            channel = keep(body, ("name","topic","parent_id","nsfw","position"))
            channel.update(id=snowflake(service),guild_id=gid,type=body.get("type",0),last_message_id=None)
            channels.append(channel)
            return 201, channel, {}
        return failure(501, 0, "Unsupported guild operation")
    cid = p["channel_id"]
    channel = find(channels, cid)
    if not channel:
        return failure(404, 10003, "Unknown Channel")
    if op == "channel":
        return ok(channel)
    if op == "editChannel":
        if "name" in body and (not isinstance(body["name"], str) or not 1 <= len(body["name"]) <= 100):
            return invalid
        channel.update(keep(body, ("name","topic","nsfw","position")))
        return ok(channel)
    if op == "deleteChannel":
        removed = {cid} | {c["id"] for c in channels if c.get("parent_id") == cid and c.get("type") in (10,11,12)}
        channels[:] = [c for c in channels if c["id"] not in removed]
        for child in channels:
            if child.get("parent_id") == cid:
                child["parent_id"] = None
        messages[:] = [m for m in messages if m.get("channel_id") not in removed]
        return ok(channel)
    scoped = [m for m in messages if m.get("channel_id") == cid]
    if op == "pins":
        return ok([m for m in scoped if m.get("pinned")])
    if op == "messages":
        cursor = [key for key in ("before","after","around") if key in query]
        try:
            limit = int(query.get("limit",50))
            if not 1 <= limit <= 100 or len(cursor) > 1:
                return invalid
            rows = sorted(scoped,key=lambda m:int(m["id"]),reverse=True)
            if cursor:
                key = cursor[0]
                pivot = int(query[key])
                if key == "before":
                    rows = [m for m in rows if int(m["id"]) < pivot]
                elif key == "after":
                    rows = [m for m in rows if int(m["id"]) > pivot][-limit:]
                else:
                    start = max(0, sum(int(m["id"]) > pivot for m in rows) - limit//2)
                    rows = rows[start:]
            return ok(rows[:limit])
        except (KeyError,TypeError,ValueError):
            return invalid
    message = find(scoped,p.get("id"))
    if "id" in p and message is None:
        return failure(404, 10008, "Unknown Message")
    if op in ("thread","startThread"):
        if not isinstance(body.get("name"),str) or not 1 <= len(body["name"]) <= 100:
            return invalid
        if message and find(channels,message["id"]):
            return failure(400, 160004, "A thread has already been created for this message")
        if channel.get("type") not in (0,5):
            return failure(400, 50024, "Cannot execute action on this channel type")
        thread = {"id":message["id"] if message else snowflake(service),"guild_id":channel.get("guild_id"),
                  "name":body["name"],"parent_id":cid,"type":11 if message else 12,"owner_id":bot["id"],
                  "thread_metadata":{"archived":False,"locked":False,"auto_archive_duration":1440}}
        channels.append(thread)
        return 201,thread,{}
    if op in ("send","edit"):
        if op == "edit" and message.get("author",{}).get("id") != bot["id"]:
            return failure(403, 50005, "Cannot edit a message authored by another user")
        if channel.get("type") in (4,15,16):
            return failure(400, 50024, "Cannot execute action on this channel type")
        values = keep(body, ("content","embeds","tts","message_reference","nonce") if op == "send" else ("content","embeds"))
        text = values.get("content",(message or {}).get("content",""))
        embeds = values.get("embeds",(message or {}).get("embeds",[]))
        if (not isinstance(text,str) or len(text)>2000 or not isinstance(embeds,list)
                or len(embeds)>10 or not all(isinstance(e,dict) and e for e in embeds)):
            return invalid
        if not text.strip() and not embeds:
            return failure(400, 50006, "Cannot send an empty message")
        ref = values.get("message_reference")
        if ref is not None and (not isinstance(ref,dict) or ref.get("channel_id",cid) != cid or not find(scoped,ref.get("message_id"))):
            return invalid
        if op == "send":
            message = {"id":snowflake(service),"channel_id":cid,"author":dict(bot),"timestamp":stamp(),"edited_timestamp":None,
                       "type":19 if ref else 0,"content":"","pinned":False,"embeds":[],"attachments":[],"reactions":[],"mentions":[],"tts":False}
            messages.append(message)
            channel["last_message_id"] = message["id"]
        else:
            message["edited_timestamp"] = stamp()
        message.update(values)
        return ok(message)
    if op == "getMessage":
        return ok(message)
    if op == "delete":
        messages.remove(message)
        if channel.get("last_message_id") == message["id"]:
            channel["last_message_id"] = next((r["id"] for r in reversed(scoped) if r != message),None)
        return empty
    if op in ("pin","unpin"):
        message["pinned"] = op == "pin"
        return empty
    if op == "clearReactions":
        message["reactions"] = []
        return empty
    if op in ("react","unreact"):
        name, _, custom = p["emoji"].partition(":")
        if not name or (custom and not custom.isdigit()):
            return failure(400,10014,"Unknown Emoji")
        reactions = message.setdefault("reactions", [])
        emoji = {"name":name,"id":custom or None}
        reaction = next((r for r in reactions if r.get("emoji") == emoji),None)
        if op == "react":
            if not reaction:
                reactions.append({"emoji":emoji,"count":1,"me":True})
            elif not reaction.get("me"):
                reaction.update(me=True,count=reaction["count"]+1)
        elif reaction and reaction.get("me"):
            reaction.update(me=False,count=reaction["count"]-1)
            if reaction["count"] <= 0:
                reactions.remove(reaction)
        return empty
    return failure(501,0,"Unsupported channel operation")
