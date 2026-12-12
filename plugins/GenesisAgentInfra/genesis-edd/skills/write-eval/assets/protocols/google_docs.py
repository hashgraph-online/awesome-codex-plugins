"""Google Docs text documents with UTF-16 coordinates and atomic batch changes."""
import copy
import hashlib
import json
import re


def size(text):
    return len(text.encode("utf-16-le"))//2


def index(text, position):
    if type(position) is not int or position<1 or position>size(text)+1:
        raise ValueError("Index out of bounds")
    # Decoding strictly rejects a cut through a surrogate pair.
    return len(text.encode("utf-16-le")[:2*(position-1)].decode("utf-16-le"))


def fail(code, message):
    reason = {400:"INVALID_ARGUMENT",403:"PERMISSION_DENIED",404:"NOT_FOUND",413:"RESOURCE_EXHAUSTED"}[code]
    return code, {"error":{"code":code,"status":reason,"message":message}}, {}


def unpack(doc):
    text,styles,paras = [],[],[]
    for section in doc.get("body",{}).get("content",[]):
        if "sectionBreak" in section:
            continue
        paragraph=section["paragraph"]
        for entry in paragraph["elements"]:
            run=entry["textRun"]
            text.append(run["content"])
            styles.extend([run.get("textStyle",{})]*len(run["content"]))
            paras.extend([paragraph.get("paragraphStyle",{})]*len(run["content"]))
    raw="".join(text) if text else doc.get("text","")
    if not styles:
        styles,paras=[{}]*len(raw),[{}]*len(raw)
    if not raw.endswith("\n"):
        raw+="\n"
        styles.append({})
        paras.append({})
    return raw,styles,paras


def pack(text,styles,paras):
    content=[{"endIndex":1,"sectionBreak":{"sectionStyle":{"sectionType":"CONTINUOUS"}}}]
    offset=begin=1
    runs=[]
    start=0
    for i,ch in enumerate(text):
        if ch!="\n" and styles[i]==styles[i+1]:
            continue
        part=text[start:i+1]
        end=offset+size(part)
        runs.append({"startIndex":offset,"endIndex":end,"textRun":{"content":part,"textStyle":styles[i]}})
        if ch=="\n":
            content.append({"startIndex":begin,"endIndex":end,"paragraph":{"elements":runs,"paragraphStyle":paras[i]}})
            begin,runs=end,[]
        offset,start=end,i+1
    return {"content":content}


def modify(doc, changes):
    text,styles,paras=unpack(doc)
    # Keep ranges in Python offsets while editing. Convert at the boundary.
    names={}
    for group in doc.get("namedRanges",{}).values():
        for item in group.get("namedRanges",[]):
            span=item["ranges"][0]
            names[item["namedRangeId"]]=[item["name"],index(text,span["startIndex"]),index(text,span["endIndex"])]
    def span(spec, newline=False):
        if spec.get("segmentId") or spec.get("tabId") not in (None,"","t.0"):
            raise ValueError("Unknown segment or tab")
        a,b=index(text,spec["startIndex"]),index(text,spec["endIndex"])
        if a>=b or b>len(text)-(0 if newline else 1):
            raise ValueError("Invalid range")
        return a,b
    def splice(a,b,part):
        nonlocal text
        if not isinstance(part,str) or len(text)-(b-a)+len(part)>60000:
            raise ValueError("Invalid text or document exceeds 60000 characters")
        if len(part)>0 and len(text)>0:
            style=styles[max(0,a-1)]
            para=paras[min(a,len(paras)-1)]
        else:
            style=para={}
        styles[a:b]=[style]*len(part)
        paras[a:b]=[para]*len(part)
        text=text[:a]+part+text[b:]
        if text.count("\n")>1000:
            raise ValueError("Document exceeds 1000 paragraphs")
        delta=len(part)-(b-a)
        for rid,(name,left,right) in list(names.items()):
            if right<=a:
                continue
            if left>=b:
                left+=delta
                right+=delta
            else:
                left=min(left,a)
                right=max(a+len(part),right+delta)
            if left>=right:
                del names[rid]
            else:
                names[rid]=[name,left,right]
    def mask(old,changes,fields):
        if not isinstance(changes,dict) or not isinstance(fields,str):
            raise ValueError("Invalid style")
        if fields=="*":
            return copy.deepcopy(changes)
        new=dict(old)
        for field in fields.split(","):
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*",field):
                raise ValueError("Unsupported field mask")
            if field in changes:
                new[field]=copy.deepcopy(changes[field])
            else:
                new.pop(field,None)
        return new
    if not isinstance(changes,list) or not 1<=len(changes)<=100:
        raise ValueError("Expected 1 to 100 requests")
    replies=[]
    for change in changes:
        if not isinstance(change,dict) or len(change)!=1:
            raise ValueError("One operation is required per request")
        op,arg=next(iter(change.items()))
        if not isinstance(arg,dict):
            raise ValueError("Expected an operation object")
        reply={}
        if op=="insertText":
            if ("location" in arg)==("endOfSegmentLocation" in arg):
                raise ValueError("Specify one insertion point")
            where=arg.get("location",arg.get("endOfSegmentLocation"))
            if where.get("segmentId") or where.get("tabId") not in (None,"","t.0"):
                raise ValueError("Unknown segment or tab")
            at=index(text,where["index"]) if "location" in arg else len(text)-1
            if at>=len(text):
                raise ValueError("Cannot insert after final newline")
            splice(at,at,arg["text"])
        elif op=="deleteContentRange":
            a,b=span(arg["range"])
            splice(a,b,"")
        elif op=="replaceAllText":
            spec=arg["containsText"]
            if not isinstance(spec["text"],str) or not spec["text"] or spec.get("searchByRegex"):
                raise ValueError("Expected nonempty literal text")
            pattern=re.compile(re.escape(spec["text"]),0 if spec.get("matchCase") else re.IGNORECASE)
            found=list(pattern.finditer(text[:-1]))
            if len(found)>1000:
                raise ValueError("Too many replacements")
            for hit in reversed(found):
                splice(hit.start(),hit.end(),arg["replaceText"])
            reply={"replaceAllText":{"occurrencesChanged":len(found)}}
        elif op in ("updateTextStyle","updateParagraphStyle"):
            a,b=span(arg["range"],True)
            if op=="updateParagraphStyle":
                a=text.rfind("\n",0,a)+1
                b=text.find("\n",b-1)+1
                target,key=paras,"paragraphStyle"
            else:
                target,key=styles,"textStyle"
            # Avoid multiplying large attacker-controlled styles per character.
            if len(json.dumps(arg[key]))>2048:
                raise ValueError("Style too large")
            mapped={}
            for i in range(a,b):
                prior=id(target[i])
                if prior not in mapped:
                    mapped[prior]=mask(target[i],arg[key],arg["fields"])
                target[i]=mapped[prior]
        elif op=="createNamedRange":
            a,b=span(arg["range"])
            if not 1<=size(arg["name"])<=256:
                raise ValueError("Invalid range name")
            serial=1
            while "nr"+str(serial) in names:
                serial+=1
            rid="nr"+str(serial)
            names[rid]=[arg["name"],a,b]
            reply={"createNamedRange":{"namedRangeId":rid}}
        elif op in ("deleteNamedRange","replaceNamedRangeContent"):
            chosen=[rid for rid,(name,_,_) in names.items() if
                    (rid==arg["namedRangeId"] if "namedRangeId" in arg else name==arg.get("name",arg.get("namedRangeName")))]
            if not chosen:
                raise ValueError("Named range not found")
            for rid in sorted(chosen,key=lambda k:names[k][1],reverse=True):
                if op=="deleteNamedRange":
                    del names[rid]
                else:
                    _,a,b=names[rid]
                    splice(a,b,arg["text"])
        else:
            raise ValueError("Unsupported Docs operation")
        replies.append(reply)
    groups={}
    for rid,(name,a,b) in names.items():
        ranges=[{"startIndex":1+size(text[:a]),"endIndex":1+size(text[:b])}]
        group=groups.setdefault(name,{"name":name,"namedRanges":[]})
        group["namedRanges"].append(dict(name=name,namedRangeId=rid,ranges=ranges))
    doc.pop("text",None)
    doc.update(body=pack(text,styles,paras),namedRanges=groups)
    return replies


def respond(service, route, request):
    rows=service.state["documents"]
    body=request["body"] if request["body"] is not None else {}
    if not isinstance(body,dict):
        return fail(400,"Invalid request body")
    if route["action"]=="create":
        if not isinstance(body.get("title",""),str):
            return fail(400,"Invalid title")
        serial=service.counters.get("documents",0)+1
        while any(r.get("documentId")=="doc-%08d"%serial for r in rows):
            serial+=1
        identifier="doc-%08d"%serial
        doc={"documentId":identifier,"title":body.get("title",""),"revisionId":"1","body":pack("\n",[{}],[{}])}
        rows.append(doc)
        service.counters["documents"]=serial
        return 200,doc,{}
    identifier=request["path_params"]["documentId"]
    if route["action"]=="update":
        if not identifier.endswith(":batchUpdate"):
            return fail(404,"Unknown documents method")
        identifier=identifier[:-len(":batchUpdate")]
    current=next((r for r in rows if r.get("documentId")==identifier),None)
    if current is None:
        return fail(404,"Document not found")
    doc=copy.deepcopy(current)
    doc.setdefault("revisionId","1")
    try:
        if route["action"]=="get":
            if "body" not in doc:
                doc["body"]=pack(*unpack(doc))
                doc.pop("text",None)
            if request["query"].get("includeTabsContent")==["true"]:
                doc["tabs"]=[dict(tabId="t.0",title="Tab 1",index=0,documentTab={
                    "body":doc.pop("body"),"namedRanges":doc.pop("namedRanges",{})})]
            return 200,doc,{}
        control=body.get("writeControl",{})
        if (not isinstance(control,dict) or len(control)>1 or set(control)-{"requiredRevisionId","targetRevisionId"}
                or any(v!=doc["revisionId"] for v in control.values())):
            return fail(400,"Revision mismatch")
        replies=modify(doc,body["requests"])
        revision=hashlib.sha256(json.dumps(doc,sort_keys=True).encode()).hexdigest()[:24]
        doc["revisionId"]=revision
        if len(json.dumps(doc))>440000:
            return fail(413,"Document too large")
    except (KeyError,AttributeError,TypeError,ValueError,IndexError,OverflowError):
        return fail(400,"Invalid batch or document range")
    rows[rows.index(current)]=doc
    return 200,dict(documentId=identifier,replies=replies,writeControl={"requiredRevisionId":revision}),{}
