"""Calendar v3 operations. The caller owns the lock, snapshots and evidence."""
import copy
import hashlib
import json
import re
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def error(status, reason, message):
    return status, {"error": {"code": status, "message": message, "errors": [
        {"domain": "calendar", "reason": reason, "message": message}]}}, {}


def instant(value, zone=None):
    if not isinstance(value, str) or "T" not in value:
        raise ValueError()
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        if not zone:
            raise ValueError()
        dt = dt.replace(tzinfo=ZoneInfo(zone))
    return dt.astimezone(timezone.utc)


def bounds(row, zone):
    start, end = row["start"], row["end"]
    if not isinstance(start, dict) or not isinstance(end, dict):
        raise ValueError()
    if "date" in start and "date" in end and "dateTime" not in start and "dateTime" not in end:
        tz = ZoneInfo(zone)
        span = [datetime.combine(date.fromisoformat(x["date"]), datetime.min.time(), tz).astimezone(timezone.utc)
                for x in (start, end)]
    elif "date" not in start and "date" not in end:
        span = [instant(x["dateTime"], x.get("timeZone")) for x in (start, end)]
    else:
        raise ValueError()
    if span[0] >= span[1]:
        raise ValueError()
    return span


def stamp(dt):
    return dt.isoformat().replace("+00:00", "Z")


def revision(row):
    data = json.dumps(row, sort_keys=True, separators=(",", ":")).encode()
    return '"' + hashlib.sha256(data).hexdigest()[:20] + '"'


def free_busy(body, get_calendar, events):
    lower, upper = instant(body["timeMin"]), instant(body["timeMax"])
    if lower >= upper or not isinstance(body["items"], list) or not 1 <= len(body["items"]) <= 50:
        raise ValueError()
    answer = {"kind": "calendar#freeBusy", "timeMin": stamp(lower), "timeMax": stamp(upper), "calendars": {}}
    for item in body["items"]:
        identity = item["id"]
        if not isinstance(identity, str):
            raise ValueError()
        calendar = get_calendar(identity)
        if calendar is None:
            answer["calendars"][identity] = {"busy": [], "errors": [{"domain": "global", "reason": "notFound"}]}
            continue
        intervals = []
        for event in events:
            if event.get("calendarId") != calendar["id"] or event.get("status") == "cancelled" or event.get("transparency") == "transparent":
                continue
            start, end = bounds(event, calendar.get("timeZone", "UTC"))
            if start < upper and end > lower:
                intervals.append((max(start, lower), min(end, upper)))
        merged = []
        for start, end in sorted(intervals):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        answer["calendars"][identity] = {"busy": [{"start": stamp(a), "end": stamp(b)} for a,b in merged]}
    return 200, answer, {}


def conference(item):
    data=item.get("conferenceData")
    if not data:
        item.pop("hangoutLink",None)
        return
    if "createRequest" in data:
        request=data["createRequest"]
        rid=request["requestId"]
        if not isinstance(rid,str) or not rid or request["conferenceSolutionKey"]["type"]!="hangoutsMeet":
            raise ValueError()
        letters="".join(chr(97+n%26) for n in hashlib.sha256(rid.encode()).digest()[:10])
        code=letters[:3]+"-"+letters[3:7]+"-"+letters[7:]
        data["conferenceId"]=code
        request["status"]={"statusCode":"success"}
    code=data["conferenceId"]
    if not re.fullmatch(r"[a-z]+-[a-z]+-[a-z]+",code) or len(code)>128:
        raise ValueError()
    item["hangoutLink"]="https://meet.google.com/"+code
    data["entryPoints"]=[{"entryPointType":"video","uri":item["hangoutLink"]}]
    data["conferenceSolution"]={"key":{"type":"hangoutsMeet"},"name":"Google Meet"}


def seed(state):
    for event in state["events"]:
        if event.get("conferenceData"):
            conference(event)


def respond(service, route, request):
    try:
        return operate(service, route, request)
    except (ValueError, KeyError, TypeError, OverflowError, ZoneInfoNotFoundError):
        return error(400, "badRequest", "Invalid Calendar request or time range")


def operate(service, route, request):
    state, p = service.state, request["path_params"]
    op, action, collection = route["operation"], route["action"], route["collection"]
    body = request["body"] if request["body"] is not None else {}
    query = {k:v[0] for k,v in request["query"].items()}
    if not isinstance(body, dict):
        raise ValueError()
    missing = error(404, "notFound", "Not Found")
    duplicate = error(409, "duplicate", "The requested identifier already exists")
    def get_calendar(key):
        return next((c for c in state["calendars"] if c.get("id") == key or (key == "primary" and c.get("primary"))), None)
    if op == "freeBusy":
        return free_busy(body, get_calendar, state["events"])
    calendar = get_calendar(p["calendarId"]) if "calendarId" in p else None
    if "calendarId" in p and calendar is None:
        return missing
    cid = calendar["id"] if calendar else None
    zone = calendar.get("timeZone", "UTC") if calendar else "UTC"
    rows = state[collection]
    scoped = rows if collection == "calendars" else [r for r in rows if r.get("calendarId") == cid]
    old = calendar if collection == "calendars" else next((r for r in scoped if r.get("id") == p.get("id")), None)
    if "id" in p and old is None:
        return missing
    if action in ("create", "update", "delete") and calendar:
        access = calendar.get("accessRole", "owner")
        if access not in ("owner", "writer") or (collection != "events" and access != "owner"):
            return error(403, "forbidden", "Insufficient calendar access")
    if op == "clearCalendar":
        if not calendar.get("primary"):
            return error(400, "invalid", "Only a primary calendar can be cleared")
        rows[:] = [r for r in rows if r.get("calendarId") != cid]
        return 204, None, {}
    if action == "list":
        kind = {"events":"events","calendars":"calendarList","acl":"acl"}[collection]
        result = {"kind":"calendar#"+kind}
        if collection == "events":
            if "syncToken" in query or "updatedMin" in query:
                return error(400, "unsupported", "Incremental synchronization is unavailable")
            lower = instant(query["timeMin"]) if "timeMin" in query else None
            upper = instant(query["timeMax"]) if "timeMax" in query else None
            if lower and upper and lower >= upper:
                raise ValueError()
            match = query.get("q", "").casefold()
            def visible(event):
                if event.get("status") == "cancelled" and query.get("showDeleted") != "true":
                    return False
                if "iCalUID" in query and event.get("iCalUID") != query["iCalUID"]:
                    return False
                if match and not any(match in str(event.get(key, "")).casefold()
                                     for key in ("summary", "description", "location", "attendees", "organizer")):
                    return False
                a, b = bounds(event, zone)
                return (lower is None or b > lower) and (upper is None or a < upper)
            scoped = [ev for ev in scoped if visible(ev)]
            if query.get("orderBy") == "startTime":
                if query.get("singleEvents") != "true":
                    raise ValueError()
                scoped.sort(key=lambda e: bounds(e, zone)[0])
            elif query.get("orderBy") == "updated":
                scoped.sort(key=lambda e: e.get("updated",""))
            elif "orderBy" in query:
                raise ValueError()
            result.update(summary=calendar["summary"], timeZone=zone, accessRole=calendar.get("accessRole","owner"))
        elif collection == "calendars":
            scoped = [dict(c, kind="calendar#calendarListEntry") for c in rows]
        limit = min(2500, int(query.get("maxResults", "250")))
        signature = revision([cid, collection, {k:v for k,v in query.items() if k != "pageToken"}, scoped]).strip('"')
        offset = 0
        if "pageToken" in query:
            token, index = query["pageToken"].split(".")
            offset = int(index)
            if signature != token or not 0 <= offset < len(scoped):
                raise ValueError()
        if limit <= 0:
            raise ValueError()
        result["items"] = scoped[offset:offset+limit]
        if offset+limit < len(scoped):
            result["nextPageToken"] = signature + "." + str(offset+limit)
        return 200, result, {}
    if action == "get":
        return 200, dict(old, kind="calendar#calendarListEntry") if op == "calendarEntry" else old, {}
    if action == "delete":
        if collection == "calendars":
            if calendar.get("primary"):
                return error(400, "invalid", "Cannot delete a primary calendar")
            for key in ("events", "acl"):
                state[key] = [r for r in state[key] if r.get("calendarId") != cid]
        rows.remove(old)
        return 204, None, {}
    if op == "moveEvent":
        dest = get_calendar(query["destination"])
        if dest is None:
            return missing
        if dest.get("accessRole","owner") not in ("owner","writer"):
            return error(403, "forbidden", "Write access required")
        if any(r.get("id") == old["id"] and r.get("calendarId") == dest["id"] for r in rows):
            return duplicate
        cid = dest["id"]
    current = old if action == "update" else None
    item = copy.deepcopy(current) if current and not op.startswith("replace") else {}
    item.update(copy.deepcopy(body))
    serial = service.counters.get(collection, 0) + 1
    used = {r.get("id") for r in scoped}
    while "edd%08d" % serial in used:
        serial += 1
    identity = current["id"] if current else ("edd%08d" % serial)
    if current and body.get("id", identity) != identity:
        raise ValueError()
    if collection == "calendars":
        if not isinstance(item.get("summary"), str) or not item["summary"].strip():
            raise ValueError()
        ZoneInfo(item.setdefault("timeZone", zone))
        item.update(kind="calendar#calendar", primary=bool(current and current.get("primary")),
                    accessRole=(current or {}).get("accessRole","owner"))
    elif collection == "events":
        if "recurrence" in item or "recurringEventId" in item:
            return error(400, "unsupported", "Recurring events are unavailable")
        if not current and "id" in body:
            identity = body["id"]
            if not isinstance(identity, str) or not re.fullmatch("[a-v0-9]{5,1024}", identity):
                raise ValueError()
        if op == "importEvent" and not body.get("iCalUID"):
            raise ValueError()
        bounds(item, zone)
        if "conferenceData" in body:
            if query.get("conferenceDataVersion","0")=="1":
                conference(item)
            elif query.get("conferenceDataVersion","0")=="0":
                item.pop("conferenceData",None)
                item.pop("hangoutLink",None)
                if current and current.get("conferenceData"):
                    item["conferenceData"]=copy.deepcopy(current["conferenceData"])
                    conference(item)
            else:
                raise ValueError()
        if item.get("status","confirmed") not in ("tentative","confirmed","cancelled") or item.get("transparency","opaque") not in ("opaque","transparent"):
            raise ValueError()
        now = stamp(datetime.now(timezone.utc))
        item.update(kind="calendar#event",calendarId=cid,created=(current or {}).get("created", now),updated=now)
        item.setdefault("status","confirmed")
        item.setdefault("iCalUID", (current or {}).get("iCalUID",identity+"@genesis.invalid"))
    else:
        scope = (current or {}).get("scope", item.get("scope"))
        if not isinstance(scope, dict) or scope.get("type") not in ("default","user","group","domain"):
            raise ValueError()
        if scope["type"] != "default" and not scope.get("value"):
            raise ValueError()
        if item.get("role") not in ("none","freeBusyReader","reader","writer","owner"):
            raise ValueError()
        identity = scope["type"]+":"+scope.get("value","")
        item.update(kind="calendar#aclRule", scope=scope, calendarId=cid)
    if not current and identity in used:
        return duplicate
    item.update(id=identity)
    item.pop("etag", None)
    item["etag"] = revision(item)
    if current:
        rows[rows.index(current)] = item
    else:
        service.counters[collection] = serial
        rows.append(item)
    return 200, item, {"etag":item["etag"]}


respond.seed=seed
