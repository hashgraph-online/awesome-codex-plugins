#!/usr/bin/env python3
"""Bounded developer UI copy evidence checklist. No file reads, model calls or publishing."""
import datetime
import json
import re
import sys
import unicodedata

MAX_BYTES=262144
STATES=("action","loading","empty","error","success","uncertain","confirmation","consent_pricing")
REQUIRED_ACTION=("action","error","uncertain","confirmation","consent_pricing")
REQUIRED_RECOVERY=("error","uncertain")
OPTIONAL=("confirmation","consent_pricing","loading","empty","uncertain")
CHECKS=("voice_terms","state_truth","plain_language","accessibility","claim_evidence","consent_clarity","no_dark_patterns","feature_behavior")
FIELDS={"status","evidence","copy","action","consequence","recovery"}
LOCALES=("en","fa","ar","zh-CN","hi")
class Invalid(ValueError):pass
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise Invalid
        out[k]=v
    return out
def reject(_):raise Invalid
class Review:
    def __init__(self):self.unknown=False;self.hold=False
    def shape(self,obj,keys):
        if obj is None:self.unknown=True;return {}
        if type(obj) is not dict or set(obj)-set(keys):raise Invalid
        if set(obj)!=set(keys):self.unknown=True
        return obj
    def text(self,value,required=True):
        if value is None:
            if required:self.unknown=True
            return
        if not isinstance(value,str) or len(value)>1500:raise Invalid
        if required and not any(not ch.isspace() and unicodedata.category(ch)[0] not in ('C','M') for ch in value):self.unknown=True
    def status(self,value):
        if value=="hold":self.hold=True
        elif value in (None,"unknown"):self.unknown=True
        elif value not in ("pass","not_applicable"):raise Invalid
    def flag(self,value):
        if value is None:self.unknown=True
        elif type(value) is not bool:raise Invalid
        elif not value:self.hold=True
    def evaluate(self,doc):
        doc=self.shape(doc,{"schema_version","scope","source","as_of","flow","target_locales","states","checks","locales","feature"})
        if type(doc.get("schema_version")) is not int or doc["schema_version"]!=1 or doc.get("scope")!="developer_project":raise Invalid
        if doc.get("source") not in ("synthetic","sanitized"):raise Invalid
        date=doc.get("as_of")
        if not isinstance(date,str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}",date):raise Invalid
        datetime.date.fromisoformat(date)
        self.text(doc.get("flow"))
        targets=doc.get("target_locales")
        if type(targets) is not list or not targets or len(targets)>5 or any(v not in LOCALES for v in targets) or len(set(targets))!=len(targets):raise Invalid
        states=self.shape(doc.get("states"),STATES)
        for name in STATES:
            row=self.shape(states.get(name),FIELDS);status=row.get("status")
            self.status(status);self.text(row.get("evidence"))
            if status=="not_applicable":
                if name not in OPTIONAL or any(row.get(k) is not None for k in ("copy","action","consequence","recovery")):self.unknown=True
                continue
            self.text(row.get("copy"),required=status=="pass")
            self.text(row.get("action"),required=status=="pass" and name in REQUIRED_ACTION)
            self.text(row.get("consequence"),required=status=="pass" and name in REQUIRED_ACTION)
            self.text(row.get("recovery"),required=status=="pass" and name in REQUIRED_RECOVERY)
        checks=self.shape(doc.get("checks"),CHECKS)
        for name in CHECKS:
            row=self.shape(checks.get(name),{"status","evidence"});status=row.get("status")
            self.status(status);self.text(row.get("evidence"))
            if status=="not_applicable":self.unknown=True
        locales=self.shape(doc.get("locales"),targets)
        for lang in targets:
            row=self.shape(locales.get(lang),{"status","evidence","placeholder_parity","direction_checked"})
            self.status(row.get("status"));self.text(row.get("evidence"))
            if row.get("status")=="not_applicable":self.unknown=True
            self.flag(row.get("placeholder_parity"));self.flag(row.get("direction_checked"))
        feature=self.shape(doc.get("feature"),{"problem","outcome","acceptance","metric","baseline","stop_condition","evidence"})
        for key in ("problem","outcome","acceptance","metric","baseline","stop_condition","evidence"):self.text(feature.get(key))
        return "HOLD" if self.hold else "UNKNOWN" if self.unknown else "PASS"

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise Invalid
        status=Review().evaluate(json.loads(raw,object_pairs_hook=unique,parse_constant=reject,parse_float=reject))
    except (Invalid,ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):
        status="UNKNOWN"
    print({"PASS":"PASS: supplied product copy evidence complete; not verification or approval.","HOLD":"HOLD: a supplied quality or localization blocker remains; not approval.","UNKNOWN":"UNKNOWN: missing or invalid product copy evidence; no quality claim."}[status])
    return {"PASS":0,"HOLD":10,"UNKNOWN":2}[status]
if __name__=="__main__":raise SystemExit(main())
