"""A text-oriented Slides v1 surface. In-memory edits commit only after a whole batch succeeds."""
import copy
import hashlib
import json
import re

LAYOUTS = {
    "BLANK": (), "TITLE": ("CENTERED_TITLE", "SUBTITLE"), "TITLE_AND_BODY": ("TITLE", "BODY"),
    "TITLE_ONLY": ("TITLE",), "SECTION_HEADER": ("TITLE", "BODY"),
    "TITLE_AND_TWO_COLUMNS": ("TITLE", "BODY", "BODY"), "ONE_COLUMN_TEXT": ("TITLE", "BODY"),
    "MAIN_POINT": ("TITLE",), "BIG_NUMBER": ("TITLE", "BODY"),
}


def units(text):
    return len(text.encode("utf-16-le")) // 2


def offset(text, pos):
    if type(pos) is not int or not 0 <= pos <= units(text):
        raise ValueError()
    return len(text.encode("utf-16-le")[:pos*2].decode("utf-16-le"))


def content(element):
    pieces = element["shape"]["text"]["textElements"]
    value = "".join(p["textRun"]["content"] for p in pieces if "textRun" in p)
    return value[:-1] if value.endswith("\n") else value


def set_text(element, value):
    if not isinstance(value, str) or len(value) > 50000 or value.count("\n") > 300:
        raise ValueError()
    parts, start = [], 0
    for line in value.split("\n"):
        end = start + units(line) + 1
        parts.extend([dict(startIndex=start, endIndex=end, paragraphMarker={"style":{}}),
                      dict(startIndex=start, endIndex=end, textRun={"content":line+"\n","style":{}})])
        start = end
    element["shape"]["text"] = {"textElements":parts}


def elements(slides):
    return {element["objectId"]:element for page in slides for element in page.get("pageElements",[])}


def update(doc, batch):
    if not isinstance(batch,list) or not 1 <= len(batch) <= 100:
        raise ValueError()
    replies, slides = [], doc["slides"]
    used = set(elements(slides)) | {page["objectId"] for page in slides}

    def allocate(proposed):
        if proposed is None:
            serial = len(used)+1
            while "object_%05d" % serial in used:
                serial += 1
            proposed = "object_%05d" % serial
        if not isinstance(proposed,str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_:-]{4,49}",proposed) or proposed in used:
            raise ValueError()
        used.add(proposed)
        return proposed

    for item in batch:
        if not isinstance(item,dict) or len(item) != 1:
            raise ValueError()
        op, args = next(iter(item.items()))
        pages = {page["objectId"]:page for page in slides}
        objects = elements(slides)
        oid, reply = args.get("objectId"), {}
        if op == "createSlide":
            pos = args.get("insertionIndex",len(slides))
            if type(pos) is not int or not 0 <= pos <= len(slides):
                raise ValueError()
            oid = allocate(oid)
            ref = args.get("slideLayoutReference",{})
            if set(ref)-{"predefinedLayout"}:
                raise ValueError()
            layout = ref.get("predefinedLayout","BLANK")
            page = dict(objectId=oid,pageType="SLIDE",slideProperties={"layoutObjectId":layout},pageElements=[])
            mappings = {}
            for spec in args.get("placeholderIdMappings",[]):
                mark = spec["layoutPlaceholder"]
                key = (mark["type"],mark.get("index",0))
                if key in mappings:
                    raise ValueError()
                mappings[key]=spec["objectId"]
            counts = {}
            for kind in LAYOUTS[layout]:
                idx=counts.get(kind,0)
                counts[kind]=idx+1
                identity=allocate(mappings.pop((kind,idx),None))
                shape=dict(shapeType="TEXT_BOX",placeholder=dict(type=kind,index=idx))
                part=dict(objectId=identity,shape=shape)
                set_text(part,"")
                page["pageElements"].append(part)
            if mappings:
                raise ValueError()
            slides.insert(pos,page)
            reply={op:{"objectId":oid}}
        elif op == "createShape":
            props=args["elementProperties"]
            page=pages[props["pageObjectId"]]
            if args["shapeType"] not in ("TEXT_BOX","RECTANGLE","ROUND_RECTANGLE","ELLIPSE","TRIANGLE","DIAMOND"):
                raise ValueError()
            oid=allocate(oid)
            element=dict(objectId=oid,shape={"shapeType":args["shapeType"]})
            for k in ("size","transform"):
                if k in props:
                    element[k]=copy.deepcopy(props[k])
            set_text(element,"")
            page["pageElements"].append(element)
            reply={op:{"objectId":oid}}
        elif op in ("insertText","deleteText"):
            if "cellLocation" in args:
                raise ValueError()
            element=objects[oid]
            text=content(element)
            if op=="insertText":
                at=offset(text,args.get("insertionIndex",0))
                text=text[:at]+args["text"]+text[at:]
            else:
                span=args["textRange"]
                if span["type"]=="ALL":
                    text=""
                elif span["type"] in ("FIXED_RANGE","FROM_START_INDEX"):
                    a=offset(text,span["startIndex"])
                    b=offset(text,span["endIndex"]) if span["type"]=="FIXED_RANGE" else len(text)
                    if a>=b:
                        raise ValueError()
                    text=text[:a]+text[b:]
                else:
                    raise ValueError()
            set_text(element,text)
        elif op == "replaceAllText":
            match=args["containsText"]
            if not isinstance(match["text"],str) or not match["text"] or match.get("searchByRegex"):
                raise ValueError()
            pattern=re.compile(re.escape(match["text"]),0 if match.get("matchCase") else re.I)
            subset=args.get("pageObjectIds") or list(pages)
            total=0
            for page_id in subset:
                for element in pages[page_id]["pageElements"]:
                    if "shape" not in element:
                        continue
                    before=content(element)
                    count=sum(1 for _ in pattern.finditer(before))
                    if count*len(args["replaceText"])>50000:
                        raise ValueError()
                    if count:
                        set_text(element,pattern.sub(lambda _:args["replaceText"],before))
                        total+=count
            reply={op:{"occurrencesChanged":total}}
        elif op == "deleteObject":
            if oid in pages:
                slides.remove(pages[oid])
            elif oid in objects:
                for page in slides:
                    page["pageElements"]=[obj for obj in page["pageElements"] if obj["objectId"]!=oid]
            else:
                raise ValueError()
        elif op == "updateSlidesPosition":
            ids,pos=args["slideObjectIds"],args["insertionIndex"]
            if (not isinstance(ids,list) or not ids or type(pos) is not int or not 0<=pos<=len(slides)
                    or ids!=[page_id for page_id in pages if page_id in ids]):
                raise ValueError()
            chosen=[pages[i] for i in ids]
            dest=sum(page["objectId"] not in ids for page in slides[:pos])
            slides[:]=[page for page in slides if page["objectId"] not in ids]
            slides[dest:dest]=chosen
        else:
            raise ValueError()
        if len(json.dumps(doc))>420000:
            raise ValueError()
        replies.append(reply)
    doc["revisionId"]=hashlib.sha256(json.dumps(doc,sort_keys=True).encode()).hexdigest()[:24]
    return replies


def make(identity,title):
    if not isinstance(title,str) or not isinstance(identity,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}",identity):
        raise ValueError()
    return dict(presentationId=identity,title=title,revisionId="1",slides=[],locale="en-US",
                pageSize={"width":{"magnitude":720,"unit":"PT"},"height":{"magnitude":405,"unit":"PT"}})


def seed(state):
    ids=set()
    for n,row in enumerate(state["presentations"],1):
        identity=row.get("presentationId","deck-%08d"%n)
        doc=make(identity,row.get("title",""))
        if identity in ids:
            raise ValueError("Duplicate presentation ID")
        ids.add(identity)
        if "requests" in row and "slides" in row:
            raise ValueError("Supply initial slides or requests")
        if "slides" in row:
            doc.update(copy.deepcopy(row))
            keys=[v["objectId"] for slide in doc["slides"] for v in [slide,*slide.get("pageElements",[])]]
            if len(keys)!=len(set(keys)):
                raise ValueError("Duplicate object ID")
        if row.get("requests"):
            update(doc,row["requests"])
        state["presentations"][n-1]=doc


def respond(service, route, request):
    def error(code,reason):
        return code,{"error":{"code":code,"message":reason,"status":{400:"INVALID_ARGUMENT",404:"NOT_FOUND",409:"ALREADY_EXISTS"}[code]}},{}
    try:
        body=request["body"] if request["body"] is not None else {}
        params=request["path_params"]
        rows=service.state["presentations"]
        if route["action"]=="create":
            seq=service.counters.get("presentations",0)+1
            while any(doc["presentationId"]=="deck-%08d"%seq for doc in rows):
                seq+=1
            doc=make(body.get("presentationId","deck-%08d"%seq),body.get("title",""))
            if any(row["presentationId"]==doc["presentationId"] for row in rows):
                return error(409,"Duplicate presentation ID")
            rows.append(doc)
            service.counters["presentations"]=seq
            return 200,doc,{}
        identity=params["presentationId"]
        if route["action"]=="update":
            if not identity.endswith(":batchUpdate"):
                return error(404,"Unknown method")
            identity=identity[:-len(":batchUpdate")]
        old=next((r for r in rows if r["presentationId"]==identity),None)
        if old is None:
            return error(404,"Presentation not found")
        if "pageObjectId" in params:
            page=next((s for s in old["slides"] if s["objectId"]==params["pageObjectId"]),None)
            return (200,page,{}) if page else error(404,"Slide not found")
        if route["action"]=="get":
            return 200,old,{}
        if body.get("writeControl",{}).get("requiredRevisionId",old["revisionId"])!=old["revisionId"]:
            return error(400,"Revision mismatch")
        doc=copy.deepcopy(old)
        replies=update(doc,body["requests"])
        rows[rows.index(old)]=doc
        return 200,dict(presentationId=identity,replies=replies,writeControl={"requiredRevisionId":doc["revisionId"]}),{}
    except (ValueError,KeyError,IndexError,AttributeError,TypeError,OverflowError):
        return error(400,"Invalid presentation operation")


respond.seed=seed
