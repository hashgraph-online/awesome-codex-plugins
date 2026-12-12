"""Loops v1 audience and delivery contract. No external requests or mail."""
import copy
import hashlib
import json
import re
import time
import uuid
from datetime import datetime

CORE = {"email":"string", "firstName":"string", "lastName":"string", "source":"string",
        "subscribed":"boolean", "userGroup":"string", "userId":"string"}
RESERVED = set(CORE) | {"id","mailingLists","doubleOptInStatus","eventName","eventProperties"}


class Invalid(ValueError):
    def __init__(self, message="Invalid request.", code=400):
        super().__init__(message)
        self.code = code


def require(condition, message="Invalid request.", code=400):
    if not condition:
        raise Invalid(message, code)


def identity():
    return "c" + uuid.uuid4().hex[:24]


def email(value):
    require(isinstance(value, str) and len(value) <= 254 and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value),
            "Invalid email address.")
    return value.lower()


def property_spec(state, body):
    key = body.get("name", body.get("key"))
    kind = body["type"]
    require(re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,99}", key) and key not in RESERVED)
    require(kind in ("string","number","boolean","date"))
    require(not any(x["key"] == key for x in state["contact_properties"]), "Property already exists.")
    row = dict(key=key, label=body.get("label", key), type=kind)
    state["contact_properties"].append(row)
    return row


def check_value(kind, value):
    if value is None:
        return
    if kind == "date":
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    elif kind == "number":
        require(type(value) in (int,float))
    else:
        require(type(value) is {"string":str, "boolean":bool}[kind])


def find(state, fields, exclusive=False):
    address = email(fields["email"]) if "email" in fields else None
    uid = fields.get("userId")
    require("userId" not in fields or isinstance(uid,str) and uid.strip())
    require((uid or address) and not (exclusive and uid and address))
    rows = [r for r in state["contacts"] if (uid and r["userId"] == uid) or (address and r["email"] == address)]
    require(len(rows) < 2, "Email and user ID belong to different contacts.", 409)
    return rows


def save(state, fields, creating=False, seed_id=None):
    matches = find(state, fields)
    require(not creating or not matches, "Contact already exists.", 409)
    if matches:
        row = matches[0]
    else:
        require("email" in fields, "Contact not found.")
        row = dict(id=seed_id or identity(), firstName=None, lastName=None, source="API", subscribed=True,
                   userId=None, userGroup=None, mailingLists={}, doubleOptInStatus=None)
        require(not any(c["id"] == row["id"] for c in state["contacts"]))
        state["contacts"].append(row)
    types = {**CORE, **{p["key"]:p["type"] for p in state["contact_properties"]}}
    for key, value in fields.items():
        if key == "mailingLists":
            allowed = {r["id"] for r in state["mailing_lists"]}
            require(isinstance(value, dict) and value.keys() <= allowed, "Invalid mailing list.")
            for list_id, joined in value.items():
                require(isinstance(joined,bool))
                if joined:
                    row[key][list_id] = True
                else:
                    row[key].pop(list_id, None)
        else:
            require(key in types, "Unknown contact property.")
            check_value(types[key], value)
            require(key != "subscribed" or value is not None)
            row[key] = email(value) if key == "email" else value
    return row


def seed(state):
    properties, contacts = state["contact_properties"], state["contacts"]
    state.update(contacts=[], contact_properties=[], retries=[])
    for kind in ("mailing_lists","transactional_emails"):
        seen = set()
        for row in state[kind]:
            key = row["id"]
            require(isinstance(key, str) and key and key not in seen and row["name"])
            seen.add(key)
            if kind == "mailing_lists":
                row.setdefault("description", None)
                require(isinstance(row.setdefault("isPublic", True), bool))
            else:
                require(isinstance(row.setdefault("published", False), bool))
                fields = row.setdefault("dataVariables", [])
                require(isinstance(fields, list) and all(isinstance(k, str) and k for k in fields))
    for spec in properties:
        property_spec(state, spec)
    for record in contacts:
        fields = dict(record)
        save(state, fields, True, fields.pop("id", None))


def templates(state, q):
    size = int(q.get("perPage", 20))
    require(10 <= size <= 50)
    rows = [t for t in state["transactional_emails"] if t["published"] and
            ("transactionalGroupId" not in q or t.get("transactionalGroupId") == q["transactionalGroupId"])]
    start = 0
    if "cursor" in q:
        start = [r["id"] for r in rows].index(q["cursor"]) + 1
    page = rows[start:start+size]
    cursor = page[-1]["id"] if start+size < len(rows) else None
    return dict(pagination=dict(totalResults=len(rows), returnedResults=len(page), perPage=size,
                                totalPages=(len(rows)+size-1)//size, nextCursor=cursor,
                                nextPage=start//size+2 if cursor else None),
                data=[{k:t[k] for k in ("id","name","subject","dataVariables","transactionalGroupId") if k in t}
                      for t in page])


def deduplicate(state, headers):
    if "idempotency-key" not in headers:
        return
    key = headers["idempotency-key"]
    require(0 < len(key) <= 100 and key.isascii() and key.isprintable())
    digest = hashlib.sha256(key.encode()).hexdigest()
    now = int(time.time())
    state["retries"] = [item for item in state["retries"] if item["expires"] > now]
    require(all(item["digest"] != digest for item in state["retries"]),
            "Request with this idempotency key has already been processed.", 409)
    state["retries"].append(dict(digest=digest, expires=now+86400))


def execute(state, req):
    path = req["path"].removeprefix("/api/v1/")
    q = {k:v[0] for k,v in req["query"].items()}
    if req["method"] == "GET":
        if path == "api-key":
            return dict(success=True, teamName=(state["team"] or [{"name":"Example"}])[0]["name"])
        if path == "lists":
            return state["mailing_lists"]
        if path == "contacts/find":
            return find(state, q, True)
        if path == "contacts/properties":
            props = state["contact_properties"]
            if q.get("type") == "custom":
                return props
            return [dict(key=k,label=k,type=v) for k,v in CORE.items()] + props
        if path == "transactional-emails":
            return templates(state,q)
        raise Invalid()
    require(isinstance(req["body"],dict))
    body = dict(req["body"])
    if path == "contacts/properties":
        property_spec(state, body)
        return {"success":True}
    if path == "contacts/delete":
        rows = find(state, body, True)
        require(rows, "Contact not found.")
        state["contacts"].remove(rows[0])
        return dict(success=True, message="Contact deleted.")
    if path in ("contacts/create","contacts/update"):
        contact = save(state, body, path.endswith("create"))
        return dict(success=True, id=contact["id"])
    deduplicate(state, req["headers"])
    if path == "events/send":
        event = body.pop("eventName")
        props = body.pop("eventProperties", {})
        require(isinstance(event,str) and event.strip() and isinstance(props,dict))
        contact = save(state, body)
        state["events"].append(dict(id=identity(), contactId=contact["id"], email=contact["email"],
                                    eventName=event, eventProperties=props))
    elif path == "transactional":
        require(body.keys() <= {"email","transactionalId","dataVariables","addToAudience"})
        recipient = email(body["email"])
        template = next((t for t in state["transactional_emails"] if t["id"] == body["transactionalId"]), None)
        require(template, "Transactional email not found.", 404)
        require(template["published"], "Transactional email is not published.")
        data = body.get("dataVariables", {})
        require(isinstance(data,dict) and all(type(v) in (str,int,float) for v in data.values()))
        missing = sorted(set(template["dataVariables"]) - data.keys())
        require(not missing, "Missing required data variable(s): " + ", ".join(missing))
        require(isinstance(body.get("addToAudience",False),bool))
        if body.get("addToAudience"):
            save(state, {"email":recipient})
        state["outbox"].append(dict(id=identity(), email=recipient, transactionalId=template["id"],
                                    subject=template.get("subject"), dataVariables=data))
    else:
        raise Invalid()
    return {"success":True}


def respond(service, route, request):
    writing = request["method"] != "GET"
    state = copy.deepcopy(service.state) if writing else service.state
    try:
        result = execute(state, request)
        if writing:
            require(len(json.dumps(state, allow_nan=False)) <= 500000)
            service.state = state
        return 200, result, {}
    except Invalid as exc:
        return exc.code, dict(success=False, message=str(exc)), {}
    except (KeyError, ValueError, TypeError, AttributeError, IndexError, OverflowError, RecursionError):
        return 400, dict(success=False, message="Invalid request."), {}


respond.seed = seed
