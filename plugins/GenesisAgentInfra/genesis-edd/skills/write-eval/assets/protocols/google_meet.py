"""Meet REST v2 for seeded conferences and speaker-attributed transcripts."""
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone


def check(test):
    if not test:
        raise ValueError("Invalid meeting fixture or parameter")


def instant(value):
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    check("T" in value and dt.tzinfo)
    return dt.astimezone(timezone.utc)


def stamp(value):
    return value.isoformat().replace("+00:00","Z")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:20]


def key(value):
    check(isinstance(value,str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}",value))
    return value


def space(code):
    check(isinstance(code,str) and len(code)<=128 and re.fullmatch(r"[a-z]+-[a-z]+-[a-z]+",code))
    return dict(name="spaces/"+digest(code),meetingCode=code,meetingUri="https://meet.google.com/"+code)


def clock(state):
    return instant(state["clock"][0]["now"]) if state["clock"] else datetime.now(timezone.utc)


def seed(state):
    check(len(state["clock"])<=1 and len(state["conferences"])<=250)
    clock(state)
    if state["clock"]:
        check(isinstance(state["clock"][0].get("viewer",""),str))
    for user in state["directory"]:
        check(isinstance(user["email"],str) and isinstance(user["displayName"],str))
        key(user["id"])
    spaces={}
    for row in state["spaces"]:
        entry=space(row["meetingCode"])
        spaces[entry["name"]]=entry
    ids=set()
    for n,row in enumerate(state["conferences"]):
        code=row.get("meeting_code")
        if code is None:
            check(isinstance(row["event_id"],str))
            continue
        entry=space(code)
        spaces[entry["name"]]=entry
        cid=key(row.setdefault("id","conference-"+str(n+1)))
        check(cid not in ids)
        ids.add(cid)
        start,end=instant(row["start_time"]),instant(row["end_time"])
        check(start<end)
        emails=[row["organizer_email"],*row.get("participant_emails",[])]
        for group in ("transcripts","recordings"):
            seen=set()
            for i,artifact in enumerate(row.get(group,[]),1):
                aid=key(artifact.setdefault("id",group+"-"+str(i)))
                check(aid not in seen)
                seen.add(aid)
                check(instant(artifact.get("available_time",row["end_time"]))>=end)
                keys=set()
                for j,part in enumerate(artifact.get("entries",[]),1):
                    eid=key(part.setdefault("id","line-"+str(j)))
                    check(group=="transcripts" and eid not in keys)
                    keys.add(eid)
                    emails.append(part["speaker_email"])
                    check(isinstance(part["text"],str) and isinstance(part.get("language_code","en-US"),str))
                    check(start<=instant(part.get("start_time",row["start_time"]))<=
                          instant(part.get("end_time",row["end_time"]))<=end)
        check(all(re.fullmatch(r"[^@\s]+@[^@\s]+",e) for e in emails))
        row["participant_emails"]=list(dict.fromkeys(e.lower() for e in emails))
    state["spaces"]=list(spaces.values())


def link(state,events,users):
    """Link only sessions actually seeded, independent of scheduled invitations."""
    for event in events:
        cid=(event.get("conferenceData") or {}).get("conferenceId")
        if cid:
            entry=space(cid)
            if entry not in state["spaces"]:
                state["spaces"].append(entry)
    for row in state["conferences"]:
        if "event_id" not in row:
            continue
        matches=[e for e in events if e["id"]==row["event_id"] and
                 ("calendar_id" not in row or e["calendarId"]==row["calendar_id"])]
        check(len(matches)==1)
        event=matches[0]
        code=event["conferenceData"]["conferenceId"]
        check(row.setdefault("meeting_code",code)==code)
        row.setdefault("organizer_email",event.get("organizer",{}).get("email","organizer@example.test"))
        for end in ("start","end"):
            if end+"_time" not in row:
                row[end+"_time"]=event[end]["dateTime"]
    if users:
        state["directory"]=[{"email":u["primaryEmail"].lower(),"id":u["id"],
                             "displayName":u["name"]["fullName"]} for u in users]
    seed(state)


def build(state):
    now=clock(state)
    users={u["email"].lower():u for u in state["directory"]}
    spaces={r["meetingCode"]:dict(r) for r in state["spaces"]}
    index={r["name"]:r for r in spaces.values()}
    groups={}
    waiting=set()
    def put(parent,group,identity,**data):
        path=parent+("/" if parent else "")+group
        item=dict(name=path+"/"+identity,**data)
        groups.setdefault(path,[]).append(item)
        index[item["name"]]=item
        return item
    for fixture in state["conferences"]:
        if "meeting_code" not in fixture:
            continue
        start,end=instant(fixture["start_time"]),instant(fixture["end_time"])
        if now<start or now>=end+timedelta(days=30):
            continue
        if state["clock"] and "viewer" in state["clock"][0]:
            if state["clock"][0]["viewer"].lower() not in fixture["participant_emails"]:
                continue
        room=spaces[fixture["meeting_code"]]
        rec=put("","conferenceRecords",fixture["id"],space=room["name"],startTime=stamp(start))
        base=rec["name"]
        if now>=end:
            rec.update(endTime=stamp(end),expireTime=stamp(end+timedelta(days=30)))
        else:
            room["activeConference"]={"conferenceRecord":base}
        speakers={}
        for email in fixture["participant_emails"]:
            user=users.get(email,{"id":digest(email),"displayName":email.partition("@")[0]})
            person=put(base,"participants",digest(base+":"+email),earliestStartTime=stamp(start),
                       signedinUser={"user":"users/"+user["id"],"displayName":user["displayName"]})
            speakers[email]=person["name"]
            session=put(person["name"],"participantSessions","one",startTime=stamp(start))
            if now>=end:
                person["latestEndTime"]=session["endTime"]=stamp(end)
        for kind in ("transcripts","recordings"):
            for doc in fixture.get(kind,[]):
                ready=instant(doc.get("available_time",fixture["end_time"]))
                status="STARTED" if now<end else "ENDED" if now<ready else "FILE_GENERATED"
                artifact=put(base,kind,doc["id"],state=status,startTime=stamp(start))
                if now>=end:
                    artifact["endTime"]=stamp(end)
                if now<ready:
                    waiting.add(artifact["name"])
                    continue
                if kind=="recordings":
                    if "drive_file_id" in doc:
                        artifact["driveDestination"]={"file":doc["drive_file_id"]}
                    continue
                if "document_id" in doc:
                    artifact["docsDestination"]={"document":doc["document_id"]}
                for part in doc.get("entries",[]):
                    put(artifact["name"],"entries",part["id"],participant=speakers[part["speaker_email"].lower()],
                        text=part["text"],languageCode=part.get("language_code","en-US"),
                        startTime=part.get("start_time",stamp(start)),endTime=part.get("end_time",stamp(end)))
    return groups,index,spaces,waiting


def conditions(rows,expr,spaces):
    for clause in re.split(r"\s+AND\s+",expr,flags=re.I):
        m=re.fullmatch(r'\s*(space\.meeting_code|space\.name|start_time|end_time|earliest_start_time|latest_end_time)\s*(=|>=|<=|<|>)\s*("[^"]*"|null)\s*',clause)
        check(m)
        field,op,raw=m.groups()
        value=json.loads(raw)
        if field in ("space.meeting_code","space.name"):
            check(op=="=" and value)
            name=spaces.get(value,{}).get("name") if field=="space.meeting_code" else value
            rows=[r for r in rows if r.get("space")==name and name]
        else:
            attr={"start_time":"startTime","end_time":"endTime","earliest_start_time":"earliestStartTime",
                  "latest_end_time":"latestEndTime"}[field]
            if value is None:
                check(op=="=")
                rows=[r for r in rows if attr not in r]
            else:
                bound=instant(value)
                def match(row):
                    if attr not in row:
                        return False
                    when=instant(row[attr])
                    return {"=":when==bound,"<":when<bound,">":when>bound,"<=":when<=bound,">=":when>=bound}[op]
                rows=list(filter(match,rows))
    return rows


def respond(service,route,request):
    def error(code,msg):
        return code,{"error":{"code":code,"message":msg,
            "status":{400:"INVALID_ARGUMENT",404:"NOT_FOUND",412:"FAILED_PRECONDITION"}[code]}},{}
    try:
        groups,index,spaces,waiting=build(service.state)
        p=request["path_params"]
        path=route["path"].format(**{k:key(v) for k,v in p.items()})[4:]
        group=route["collection"]
        q={k:v[0] for k,v in request["query"].items()}
        if group=="spaces":
            room=spaces.get(p["spaceId"]) or index.get(path)
            return (200,room,{}) if room else error(404,"Space not found")
        if route["action"]=="get":
            return (200,index[path],{}) if path in index else error(404,"Resource not found")
        parent=path.rpartition("/")[0]
        if parent and parent not in index:
            return error(404,"Parent not found")
        if parent in waiting:
            return error(412,"Transcript is not ready")
        rows=list(groups.get(path,[]))
        if "filter" in q:
            check(group in ("conferenceRecords","participants","participantSessions"))
            rows=conditions(rows,q["filter"],spaces)
        reverse=group in ("conferenceRecords","participants","participantSessions")
        rows.sort(key=lambda r:instant(r["earliestStartTime"] if "earliestStartTime" in r else r["startTime"]),reverse=reverse)
        sizes={"conferenceRecords":(25,100),"participants":(100,250),"participantSessions":(100,250)}
        default,maximum=sizes.get(group,(10,100))
        limit=min(int(q.get("pageSize",default)),maximum)
        check(limit>0)
        prefix=digest(path+"?"+q.get("filter",""))+"-"
        token=q.get("pageToken",prefix+"0")
        check(token.startswith(prefix) and token[len(prefix):].isdigit())
        offset=int(token[len(prefix):])
        data={group:rows[offset:offset+limit]}
        if offset+limit<len(rows):
            data["nextPageToken"]=prefix+str(offset+limit)
        request["projected_rows"]=data[group]
        return 200,data,{}
    except (TypeError,KeyError,ValueError,IndexError,AttributeError,OverflowError):
        return error(400,"Invalid meeting query")


respond.seed=seed
respond.link=link
respond.space=space
