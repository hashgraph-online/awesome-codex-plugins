#!/usr/bin/env python3
"""Bounded advisory venture evidence consistency check: no filesystem or network access."""
import datetime
import json
import re
import sys

MAX_BYTES=262144
MAX_INT=10**15
CHECKS=("customer_problem","business_model","pricing_evidence","procurement","staffing","engineering","security","quality","operations","risk_contingency","launch_recovery")
SCENARIOS=("base","downside","upside")
MILESTONES=("30","60","90")
SCENARIO_FIELDS={"source_ids","units","revenue_minor","variable_cost_minor","contribution_minor","cash_in_minor","cash_out_minor","net_cash_flow_minor","opening_cash_minor","closing_cash_minor","runway_months_floor"}
CATEGORIES=("engineering","product","operations","acquisition","contingency")
SOURCES={"synthetic","hypothesis","observed_sanitized","quoted_public"}
class Invalid(ValueError):pass

def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise Invalid
        result[key]=value
    return result

def reject(_):raise Invalid

def mapping(value,allowed):
    if type(value) is not dict or set(value)-set(allowed):raise Invalid
    return value

class Review:
    def __init__(self):
        self.unknown=False;self.hold=False;self.sources=set()
    def shape(self,obj,required):
        if obj is None:self.unknown=True;return {}
        data=mapping(obj,required)
        if set(data)!=set(required):self.unknown=True
        return data
    def text(self,value,limit=300):
        if value is None:self.unknown=True;return False
        if not isinstance(value,str) or len(value)>limit:raise Invalid
        if not value.strip():self.unknown=True;return False
        return True
    def date(self,value):
        if not self.text(value,10):return None
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",value):raise Invalid
        return datetime.date.fromisoformat(value)
    def num(self,value,signed=False,nullable=False):
        if value is None:
            if not nullable:self.unknown=True
            return None
        if type(value) is not int or not (-MAX_INT if signed else 0)<=value<=MAX_INT:raise Invalid
        return value
    def refs(self,value):
        if value is None:self.unknown=True;return
        if type(value) is not list or len(value)>20 or any(not isinstance(v,str) for v in value):raise Invalid
        if not value:self.unknown=True
        if len(value)!=len(set(value)) or not set(value)<=self.sources:raise Invalid
    def eq(self,value,expected):
        if value is not None and expected is not None and value!=expected:self.hold=True
    def scenario(self,data):
        data=self.shape(data,SCENARIO_FIELDS)
        self.refs(data.get("source_ids"))
        values={k:self.num(data.get(k),signed=k in {"contribution_minor","closing_cash_minor","net_cash_flow_minor"},nullable=k=="runway_months_floor") for k in SCENARIO_FIELDS-{"source_ids"}}
        def diff(a,b):return values[a]-values[b] if values[a] is not None and values[b] is not None else None
        self.eq(values["contribution_minor"],diff("revenue_minor","variable_cost_minor"))
        net=diff("cash_in_minor","cash_out_minor");self.eq(values["net_cash_flow_minor"],net)
        opening=values["opening_cash_minor"];closing=values["closing_cash_minor"]
        computed_closing=opening+net if opening is not None and net is not None else None
        self.eq(closing,computed_closing)
        if computed_closing is not None and (computed_closing<0 or net<0 and computed_closing<(-net)):self.hold=True
        runway=values["runway_months_floor"]
        if closing is not None and (closing<0 or net is not None and net<0 and closing<(-net)):self.hold=True
        if net is None or closing is None:self.unknown=True
        elif net<0:
            if runway is None:self.unknown=True
            else:self.eq(runway,max(0,closing)//(-net))
        elif runway is not None:self.hold=True # No finite burn-runway from nonnegative net.
    def evaluate(self,doc):
        doc=self.shape(doc,{"schema_version","scope","currency","minor_units_per_major","period_start","as_of","assumptions","scenarios","budget","staffing","checks","milestones"})
        if type(doc.get("schema_version")) is not int or doc.get("schema_version")!=1:raise Invalid
        if doc.get("scope")!="developer_project":raise Invalid
        currency=doc.get("currency")
        if self.text(currency,3) and not re.fullmatch("[A-Z]{3}",currency):raise Invalid
        units=self.num(doc.get("minor_units_per_major"))
        if units is not None and units not in (1,10,100,1000):raise Invalid
        date=self.date(doc.get("as_of"));period=self.date(doc.get("period_start"))
        if period is not None and period.day!=1:raise Invalid
        assumptions=doc.get("assumptions")
        if assumptions is None:self.unknown=True;assumptions=[]
        if type(assumptions) is not list or len(assumptions)>40:raise Invalid
        if not assumptions:self.unknown=True
        for item in assumptions:
            a=self.shape(item,{"id","source","source_ref","as_of","statement"})
            name=a.get("id")
            if not self.text(name,50):continue
            if not re.fullmatch("[a-z][a-z0-9_-]{0,49}",name) or name in self.sources:raise Invalid
            self.sources.add(name)
            source=a.get("source")
            if source is None:self.unknown=True
            elif source not in SOURCES:raise Invalid
            when=self.date(a.get("as_of"))
            if when is not None and date is not None and when>date:raise Invalid
            self.text(a.get("source_ref"));self.text(a.get("statement"))
        scenarios=self.shape(doc.get("scenarios"),SCENARIOS)
        for name in SCENARIOS:
            self.scenario(scenarios.get(name))
        budget=self.shape(doc.get("budget"),{"source_ids","limit_minor","categories_minor","allocated_minor"})
        self.refs(budget.get("source_ids"));limit=self.num(budget.get("limit_minor"));allocated=self.num(budget.get("allocated_minor"))
        cats=self.shape(budget.get("categories_minor"),CATEGORIES)
        vals=[self.num(cats.get(name)) for name in CATEGORIES]
        if all(v is not None for v in vals):
            total=sum(vals);self.eq(allocated,total)
            if limit is not None and total>limit:self.hold=True
        if limit is not None and allocated is not None and allocated>limit:self.hold=True
        staff=self.shape(doc.get("staffing"),{"source_ids","required_fte_tenths","available_fte_tenths","gap_fte_tenths"})
        self.refs(staff.get("source_ids"))
        req=self.num(staff.get("required_fte_tenths"));avail=self.num(staff.get("available_fte_tenths"));gap=self.num(staff.get("gap_fte_tenths"))
        if req is not None and avail is not None:
            derived_gap=max(0,req-avail);self.eq(gap,derived_gap)
            if derived_gap>0:self.hold=True
        if gap is not None and gap>0:self.hold=True
        checks=self.shape(doc.get("checks"),CHECKS)
        for name in CHECKS:
            row=self.shape(checks.get(name),{"status","source_ids","evidence"})
            status=row.get("status")
            if status=="hold":self.hold=True
            elif status in (None,"unknown"):self.unknown=True
            elif status!="pass":raise Invalid
            self.refs(row.get("source_ids"));self.text(row.get("evidence"))
        milestones=self.shape(doc.get("milestones"),MILESTONES)
        for day in MILESTONES:
            row=self.shape(milestones.get(day),{"source_ids","owner_role","objective","metric","target","stop_condition"})
            self.refs(row.get("source_ids"))
            for k in ("owner_role","objective","metric","target","stop_condition"):self.text(row.get(k))
        return "HOLD" if self.hold else "UNKNOWN" if self.unknown else "PASS"

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise Invalid
        doc=json.loads(raw,object_pairs_hook=unique,parse_constant=reject,parse_float=reject)
        status=Review().evaluate(doc)
    except (Invalid,ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):
        status="UNKNOWN"
    print({"PASS":"PASS: supplied venture evidence internally consistent; not verification or approval.",
           "HOLD":"HOLD: contradictory, over-budget, unfunded or unresolved venture evidence; not approval.",
           "UNKNOWN":"UNKNOWN: missing or invalid venture evidence; no viability or launch decision."}[status])
    return {"PASS":0,"HOLD":10,"UNKNOWN":2}[status]
if __name__=="__main__":raise SystemExit(main())
