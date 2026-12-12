"""Offline customer fixture for disconnected local Docker evaluations."""
import copy
import hashlib
import json
import re
import time


def failure(code, kind, message):
    return code, {"error":{"type":kind,"message":message}}, {}


def respond(service, route, request):
    rows = service.state["customers"]
    action = route["action"]
    key = request["path_params"].get("id")
    found = next((item for item in rows if item.get("id")==key),None) if key else None
    invalid = failure(400,"invalid_request_error","Unsupported customer parameters")
    missing = failure(404,"invalid_request_error","No such customer")
    if action=="list":
        query = {k:v[0] for k,v in request["query"].items()}
        if set(query)-{"email","limit","starting_after","ending_before"}:
            return invalid
        try:
            limit = int(query.get("limit","10"))
        except ValueError:
            return invalid
        if not 1<=limit<=100 or ("starting_after" in query and "ending_before" in query):
            return invalid
        data = [r for r in reversed(rows) if not r.get("deleted") and
                ("email" not in query or r.get("email")==query["email"])]
        ids = [r.get("id") for r in data]
        for cursor in ("starting_after","ending_before"):
            if cursor not in query:
                continue
            if query[cursor] not in ids:
                return invalid
            pos = ids.index(query[cursor])
            data = data[pos+1:] if cursor=="starting_after" else data[:pos]
        return 200, {"object":"list","data":data[:limit],"has_more":len(data)>limit,"url":"/v1/customers"}, {}
    if action=="get":
        if found:
            return 200, found, {}
        if service.counters.get("deleted:"+key):
            return 200, {"object":"customer","id":key,"deleted":True}, {}
        return missing
    if action=="delete":
        if not found:
            return missing
        rows.remove(found)
        service.counters["deleted:"+key] = True
        return 200, {"object":"customer","id":key,"deleted":True}, {}
    fields = request["body"] if request["body"] is not None else {}
    if not isinstance(fields,dict) or set(fields)-{"name","description","email"}:
        return invalid
    if any(not isinstance(v,str) or len(v)>500 for v in fields.values()):
        return invalid
    if "email" in fields and not re.fullmatch(r"[a-zA-Z0-9.+_-]+@(?:example\.(?:com|org|net)|[a-zA-Z0-9-]+\.invalid)",fields["email"]):
        return invalid
    idem = request["headers"].get("idempotency-key")
    digest = hashlib.sha256(json.dumps([request["path"], fields],sort_keys=True).encode()).hexdigest()
    if idem:
        cache = "request:"+hashlib.sha256(idem.encode()).hexdigest()
        if cache in service.counters:
            previous, data = service.counters[cache]
            if previous!=digest:
                return failure(400,"idempotency_error","Key already used with different parameters")
            return 200, copy.deepcopy(data), {}
    if action=="create":
        serial = service.counters.get("customers",0)+1
        while any(row.get("id")=="cus_edd%08d" % serial for row in rows):
            serial += 1
        service.counters["customers"] = serial
        found = {"object":"customer","id":"cus_edd%08d" % serial,"created":int(time.time()),"livemode":False,
                 "name":None,"email":None,"description":None,"metadata":{}}
        rows.append(found)
    if not found:
        return missing
    found.update(fields)
    if idem:
        service.counters[cache] = [digest,copy.deepcopy(found)]
    return 200, found, {}
