#!/usr/bin/env python3
"""Generate a local, self-contained graphical editor for bundled role policy."""
import argparse
import base64
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys

CATALOG = Path(__file__).resolve().parents[1] / "references" / "roles.md"
LANGUAGES = ("en","fa","ar","zh-CN","hi")
MESSAGES = json.loads(Path(__file__).with_name("roster-locales.json").read_text(encoding="utf-8"))
ROLE_PATTERN = re.compile(r"^\| `(roundtable_[a-z0-9_]+)` \| (.*?) \|\s*$", re.MULTILINE)

CSS = """
:root{color-scheme:light dark;--bg:#f4f6fb;--paper:#fff;--text:#17293f;
--muted:#46576e;--edge:#ced7e5;--green:#145b47;--blue:#174e94;--amber:#914c0b}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 system-ui,-apple-system,sans-serif}
main{max-width:1180px;margin:auto;padding:2rem clamp(1rem,4vw,3rem)}
header{border-bottom:1px solid var(--edge);margin-bottom:1.75rem;padding-bottom:1.2rem}
h1,h2,h3{line-height:1.25;margin:.45rem 0 .7rem;overflow-wrap:anywhere}
h1{font-size:clamp(2rem,4vw,3.2rem);letter-spacing:-.05em}
h2{font-size:1.45rem}p{margin:.5rem 0}section{margin:1.5rem 0}
.eyebrow{font-size:.82rem;text-transform:uppercase;letter-spacing:.13em;font-weight:650;color:var(--blue)}
.muted{color:var(--muted);font-size:.93rem}
.panel,.notice,.stat{border:1px solid var(--edge);border-radius:14px;padding:1rem;background:var(--paper)}
.grid,.budgets{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));
gap:1rem;margin:1rem 0}.stat strong{display:block;font-size:1.9rem;letter-spacing:-.04em}
.field{display:flex;flex-direction:column;gap:.45rem}input[type=number],input[type=search],input[type=file],select,textarea{
width:100%;padding:.68rem;border:1px solid var(--edge);border-radius:8px;color:var(--text);background:var(--paper);font:inherit}
input[type=checkbox]{width:1.18rem;height:1.18rem;accent-color:var(--blue)}
button{font:inherit;font-weight:650;background:var(--paper);color:var(--blue);border:1px solid var(--edge);
border-radius:8px;padding:.65rem .85rem;cursor:pointer}
button.primary{background:var(--blue);color:var(--paper);border-color:var(--blue)}
button[disabled]{opacity:.5;cursor:not-allowed}
button:focus-visible,a:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid var(--blue);outline-offset:3px}
.controls{display:flex;gap:.5rem;flex-wrap:wrap;margin:.8rem 0}
.seats{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,17rem),1fr));gap:.55rem;
list-style:none;padding:0;margin:1rem 0}.seat{border:1px solid var(--edge);border-left:4px solid var(--muted);
border-radius:10px;background:var(--paper);padding:.55rem}
.seat:has(input:checked){border-left-color:var(--green)}.seat label{display:flex;align-items:flex-start;gap:.6rem;cursor:pointer}
.seat label>span{min-width:0}.seat input{flex-shrink:0;margin:.15rem 0}.seat-title{display:block;color:var(--text);font-weight:650}
.seat small{display:block;color:var(--muted);margin:.35rem 0;font-size:.81rem;overflow-wrap:anywhere}
.seat code{display:block;font-size:.75rem;color:var(--muted);overflow-wrap:anywhere}
html{scroll-padding-block-start:6.5rem}.skip{position:absolute;inset-inline-start:1rem;top:-10rem;z-index:4;background:var(--paper);padding:.7rem}
.skip:focus{top:1rem}.nav{display:flex;flex-wrap:wrap;gap:.5rem;padding:.7rem 0;margin-bottom:.65rem}
.nav a{color:var(--blue);font-weight:700;background:var(--paper);border:1px solid var(--edge);border-radius:8px;padding:.55rem 1rem;text-decoration:none}
.nav a:hover{text-decoration:underline}.stage-label{font-size:.8rem;color:var(--blue);font-weight:700;letter-spacing:.06em;text-transform:uppercase}
.workspace-intro{max-width:68ch}.section-heading{margin-top:2rem}section{scroll-margin-top:1rem}
#summary{position:sticky;top:.5rem;z-index:2;background:var(--paper);border:1px solid var(--edge);
border-radius:12px;box-shadow:0 2px 12px #0001;padding:.75rem;display:flex;justify-content:space-between;
align-items:center;gap:1rem;flex-wrap:wrap;overflow-wrap:anywhere}
.summary-text{flex:1 1 20rem;font-size:.88rem}
.summary-text p{margin:.15rem 0}.summary-text strong{font-size:1.05rem}
.summary-actions{display:flex;gap:.5rem;flex-wrap:wrap;align-items:center}.summary-actions a{color:var(--blue);font-weight:650}
.preset-row{display:flex;align-items:end;gap:.65rem;flex-wrap:wrap}.preset-row .field{flex:1 1 15rem}
details>summary{cursor:pointer;font-weight:700;overflow-wrap:anywhere;padding:.5rem 0;color:var(--blue)}
.code-block{background:var(--bg);border:1px solid var(--edge);border-radius:8px;padding:.8rem;
font: .9rem/1.45 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere;text-align:start;direction:ltr}
.notice strong{display:block;margin-bottom:.3rem}.notice p{margin:.25rem 0}
.handoff{border-inline-start:4px solid var(--blue)}.empty{color:var(--muted);padding:.75rem;text-align:center}
#prompt{min-height:6rem;text-align:start;unicode-bidi:plaintext}.seat{border-left:0;border-inline-start:4px solid var(--muted)}
.seat:has(input:checked){border-inline-start-color:var(--green)}
textarea{min-height:8rem;font-family:ui-monospace,monospace;font-size:.85rem}
.error{color:var(--amber);font-weight:650}.note{font-weight:650;color:var(--green)}
@media(max-width:640px),(max-height:500px){html{scroll-padding-block-start:1rem}#summary{position:static}.summary-actions{width:100%}
.summary-actions button{flex:1 1 12rem}main{padding:1rem}.nav a{flex:1;text-align:center}.preset-row button{width:100%}}
@media(prefers-color-scheme:dark){:root{--bg:#121c2a;--paper:#202d40;--text:#ebf1fa;
--muted:#c0ccdc;--edge:#46566c;--green:#8ce4c5;--blue:#a5c9ff;--amber:#ffd0a1}}
/* compact, coherent workspace; no remote assets */
main{max-width:1400px;padding:1.5rem clamp(1rem,3vw,2.5rem)}
header{padding-bottom:.65rem;margin-bottom:.9rem}
.top{display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap}
.language{display:flex;gap:.5rem;align-items:center;white-space:nowrap}.language select{width:auto}
h1{font-size:clamp(1.7rem,3vw,2.35rem);letter-spacing:normal;margin:.25rem 0}.workspace-intro{max-width:92ch}
.nav{padding:.3rem 0;margin:0}.notice{padding:.4rem .75rem}.notice summary{padding:.2rem 0}
section{margin:.9rem 0}.grid.stats{grid-template-columns:repeat(4,minmax(0,1fr));gap:.55rem;margin:.6rem 0}
.stat{padding:.55rem .75rem;line-height:1.25;font-size:.82rem;overflow-wrap:anywhere}
.stat strong{font-size:1.5rem;margin-bottom:.15rem}
.workspace{display:grid;grid-template-columns:minmax(0,1fr) minmax(280px,350px);gap:1rem;align-items:start}
.roster-main,.rail{min-width:0}.rail{display:grid;gap:.75rem}.rail .budgets{grid-template-columns:1fr;margin:.5rem 0}
.team{border:1px solid var(--edge);border-radius:12px;background:var(--paper);margin-top:.5rem;padding:.55rem .8rem}
.team>summary{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:.4rem;color:var(--text)}
.team>summary::before{content:"＋";font-weight:700;color:var(--blue)}.team[open]>summary::before{content:"−"}
.team-count{color:var(--muted);font-size:.8rem;font-weight:500}
.role-search{display:block;unicode-bidi:isolate}.role-search code{direction:ltr;overflow-wrap:anywhere}
.seats{grid-template-columns:repeat(auto-fill,minmax(min(100%,14rem),1fr));gap:.4rem;margin:.65rem 0}
.panel{margin-block-end:.65rem;padding:.85rem}.rail .panel{margin:0}
input[type=text]{width:100%;padding:.68rem;border:1px solid var(--edge);border-radius:8px;color:var(--text);background:var(--paper);font:inherit;min-width:0}
[dir=rtl] .eyebrow,[dir=rtl] .stage-label{letter-spacing:normal;text-transform:none}
#summary{top:.25rem;box-shadow:none}.summary-actions{flex-wrap:wrap}.summary-actions button{min-width:0;overflow-wrap:anywhere}
@media(max-width:1000px){.workspace{grid-template-columns:1fr}.rail{grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr))}#summary{position:static}html{scroll-padding-block-start:1rem}}
@media(max-width:520px){.grid.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.top{gap:.35rem}.language{width:100%}.nav a{padding:.35rem}.summary-actions{width:100%}.summary-text{flex:1 1 auto}.controls button{flex:1 1 auto}.team summary{font-size:.9rem}}
"""

# The pure policy builder can be tested independently with a JS runtime. The
# UI remains local to the loaded page and never transmits or persists choices.
JS = "const MESSAGES="+json.dumps(MESSAGES,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c").replace("\u2028",r"\u2028").replace("\u2029",r"\u2029")+";\n"+"const LANGUAGES="+json.dumps(LANGUAGES)+";\n"+r"""
"use strict";
let LANG="en";
function t(key,args={}) { return MESSAGES[key][LANGUAGES.indexOf(LANG)].replace(/\{([a-z]+)\}/g,(_,k)=>String(args[k]??"")); }
function normalizedDigits(value){return String(value).replace(/[\u0660-\u0669\u06f0-\u06f9\u0966-\u096f\uff10-\uff19]/g,c=>String(c.charCodeAt(0)-(c.charCodeAt(0)>=0xff10?0xff10:c.charCodeAt(0)>=0x966?0x966:c.charCodeAt(0)>=0x6f0?0x6f0:0x660)));}
function buildPolicy(all, checked, cap, words, rounds) {
  function intValue(raw, low, high, name) {
    raw=normalizedDigits(raw);
    if (!/^[0-9]+$/.test(raw)) throw new Error(t("err_number",{name:t(name)}));
    const value = Number(raw);
    if (!Number.isSafeInteger(value) || value < low || value > high)
      throw new Error(t("err_range",{name:t(name),low,high}));
    return value;
  }
  const enabled = new Set(checked);
  const policy = {mode:"all", disable: all.filter(id => !enabled.has(id)),
    max_opinion_words: intValue(words,25,1000,"words"),
    challenge_rounds: intValue(rounds,0,2,"rounds")};
  if (String(cap).trim() !== "") policy.max_participants = intValue(cap,0,all.length,"cap");
  return policy;
}

const TEAM_PRESETS = Object.freeze({
  accounting:["roundtable_bookkeeping_close_reviewer","roundtable_tax_reporting_readiness","roundtable_payroll_accounting_readiness","roundtable_receivables_payables_reviewer","roundtable_business_controls_accounting_readiness","roundtable_financial_planning_analyst","roundtable_cash_runway_planner"],
  legal:["roundtable_corporate_governance_readiness","roundtable_corporate_contract_readiness","roundtable_intellectual_property_readiness","roundtable_regulatory_market_entry_readiness","roundtable_employment_compliance_readiness","roundtable_compliance_evidence_reviewer","roundtable_privacy_reviewer"],
  startup:["roundtable_startup_executive_strategist","roundtable_business_development_lead","roundtable_customer_problem_validation_reviewer","roundtable_market_sizing_analyst","roundtable_product_manager","roundtable_go_to_market_strategist","roundtable_venture_business_model_architect","roundtable_business_model_validation_reviewer","roundtable_financial_planning_analyst","roundtable_unit_economics_analyst","roundtable_feasibility_study_analyst","roundtable_business_plan_writer","roundtable_proposal_writer","roundtable_operating_model_architect","roundtable_corporate_governance_readiness","roundtable_launch_readiness_coordinator"],
  copy:["roundtable_product_copy_lead", "roundtable_action_consequence_microcopy_specialist", "roundtable_error_recovery_copy_specialist", "roundtable_onboarding_state_copy_specialist", "roundtable_conversion_copy_reviewer", "roundtable_consent_pricing_copy_reviewer", "roundtable_localized_ux_copy_reviewer", "roundtable_accessible_plain_language_reviewer"],
  feature:["roundtable_feature_discovery_specialist", "roundtable_feature_acceptance_experiment_reviewer", "roundtable_product_owner", "roundtable_product_manager", "roundtable_product_analytics", "roundtable_qa_lead"],
  venture:["roundtable_venture_business_model_architect","roundtable_financial_planning_analyst","roundtable_unit_economics_analyst","roundtable_cash_runway_planner","roundtable_budget_resource_planner","roundtable_product_strategy","roundtable_business_risk_continuity_reviewer","roundtable_launch_readiness_coordinator"],
  product:["roundtable_product_manager","roundtable_product_designer","roundtable_ui_ux",
    "roundtable_ux_writer","roundtable_ux_researcher","roundtable_accessibility_reviewer",
    "roundtable_frontend","roundtable_qa_automation"],
  engineering:["roundtable_software_architect","roundtable_backend","roundtable_frontend",
    "roundtable_api_contract","roundtable_database_reviewer","roundtable_code_reviewer",
    "roundtable_performance_reviewer","roundtable_qa_lead"],
  security:["roundtable_security_architect","roundtable_security_reviewer","roundtable_application_security_reviewer",
    "roundtable_dependency_security","roundtable_privacy_reviewer","roundtable_secrets_management_reviewer",
    "roundtable_qa_automation"],
  database:["roundtable_database_architect","roundtable_database_reviewer","roundtable_database_migration_reviewer",
    "roundtable_database_reliability","roundtable_database_tester","roundtable_performance_reviewer",
    "roundtable_load_tester","roundtable_sre_capacity_planner"],
  quality:["roundtable_qa_lead","roundtable_qa_automation","roundtable_e2e_tester",
    "roundtable_accessibility_tester","roundtable_browser_compatibility_tester",
    "roundtable_performance_reviewer","roundtable_release_manager"]
});
function presetRoles(all, preset) {
  if (preset === "all") return all.slice();
  if (!Object.hasOwn(TEAM_PRESETS,preset)) throw new Error(t("err_preset"));
  const members=TEAM_PRESETS[preset];
  if (!members.every(id=>all.includes(id))) throw new Error(t("err_unavailable"));
  return all.filter(id=>members.includes(id));
}

// Only all-mode policies are representable by this editor. Reject other planner
// features rather than silently changing selections, ranking or availability.
function parseImportedPolicy(all, raw) {
  if (typeof raw !== "string" || new TextEncoder().encode(raw).length > 65536)
    throw new Error(t("err_size"));
  let value;
  try { value=JSON.parse(raw); } catch { throw new Error(t("err_json")); }
  if (value===null || Array.isArray(value) || typeof value!=="object")
    throw new Error(t("err_object"));
  // JSON.parse validates syntax, but accepts duplicate keys and normalizes 2.0.
  // Scan lexemes outside strings to match the Python planner's duplicate-key
  // and integer-type checks. Nested shapes are rejected below.
  const tokens=raw.match(/"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|[{}\[\]:,]/gs) || [];
  const keys=new Set();
  for (let i=0;i<tokens.length;i++) {
    const token=tokens[i];
    if (token.startsWith('"') && tokens[i+1]===":") {
      const key=JSON.parse(token);
      if (keys.has(key)) throw new Error(t("err_duplicate"));
      keys.add(key);
    }
    if (/^-?\d/.test(token) && /[.eE]/.test(token))
      throw new Error(t("err_integer"));
  }
  const supported=new Set(["mode","disable","max_participants","max_opinion_words","challenge_rounds"]);
  if (Object.keys(value).some(key=>!supported.has(key)) || (Object.hasOwn(value,"mode") && value.mode!=="all"))
    throw new Error(t("err_mode"));
  const disabled=Object.hasOwn(value,"disable") ? value.disable : [];
  if (!Array.isArray(disabled) || disabled.length>all.length ||
      disabled.some(id=>typeof id!=="string" || !all.includes(id)) || new Set(disabled).size!==disabled.length)
    throw new Error(t("err_ids"));
  function integer(key, fallback, low, high) {
    if (!Object.hasOwn(value,key)) return fallback;
    const result=value[key];
    if (!Number.isSafeInteger(result) || result<low || result>high)
      throw new Error(t("err_budget"));
    return String(result);
  }
  const excluded=new Set(disabled);
  return {checked:all.filter(id=>!excluded.has(id)),
    cap:integer("max_participants","",0,all.length),
    words:integer("max_opinion_words","120",25,1000),
    rounds:integer("challenge_rounds","1",0,2)};
}

function startUI() {
  const byId=id=>document.getElementById(id);
  const seats=Array.from(document.querySelectorAll(".seat")).sort((a,b)=>Number(a.dataset.order)-Number(b.dataset.order));
  const checks=seats.map(seat=>seat.querySelector("input"));
  const all=checks.map(input=>input.value);
  const labels=seats.map(seat=>seat.querySelector(".state"));
  const searchText=seats.map(seat=>seat.querySelector(".role-search").textContent.toLowerCase());
  const index=new Map(seats.map((seat,i)=>[seat,i]));
  const groups=Array.from(document.querySelectorAll("[data-team]"));
  const teamViews=groups.map(group=>({group,count:group.querySelector(".team-count"),
    members:Array.from(group.querySelectorAll(".seat"),seat=>index.get(seat))}));
  const search=byId("search"),filter=byId("filter"),cap=byId("cap"),words=byId("words"),rounds=byId("rounds");
  const preset=byId("preset"),fileInput=byId("policy-file"),importButton=byId("import-policy");
  let current=null;
  function applyLanguage(language, initial=false) {
    LANG=LANGUAGES.includes(language)?language:"en";
    document.documentElement.lang=LANG;document.documentElement.dir=["fa","ar"].includes(LANG)?"rtl":"ltr";
    document.title=t("brand");
    document.querySelectorAll("[data-i18n]").forEach(el=>{
      const args=el.dataset.i18n==="intro"?{total:all.length}:{};
      el.textContent=t(el.dataset.i18n,args);
    });
    for(const attr of ["placeholder","aria-label"]) document.querySelectorAll("[data-i18n-"+attr+"]").forEach(el=>el.setAttribute(attr,t(el.getAttribute("data-i18n-"+attr))));
    byId("action-message").textContent=t(initial?"no_action":"current_review");
    byId("copy-status").textContent=t("nothing_sent");
    refresh();
  }
  function refreshPrompt() {
    const path=byId("policy-path").value.trim()||"/private/path/roundtable-roster.json";
    const topic=byId("decision-topic").value.trim()||t("placeholder_topic");
    byId("prompt").value=t("prompt_template",{path,topic});
  }
  // Selection, visibility and locale affect the roster. Budget edits do not.
  const setText=(node,text)=>{if(node.textContent!==text)node.textContent=text;};
  let selected=all;
  function refresh(){
    const query=search.value.toLowerCase().trim(), mode=filter.value;
    const enabled=t("enabled"), disabled=t("disabled");
    let visible=0;
    selected=[];
    for(let i=0;i<seats.length;i++){
      const checked=checks[i].checked;
      if(checked)selected.push(all[i]);
      setText(labels[i],checked?enabled:disabled);
      const match=(!query||searchText[i].includes(query))&&
        (mode==="all"||(mode==="enabled")===checked);
      if(seats[i].hidden===match)seats[i].hidden=!match;
      if(match)visible++;
    }
    for(const {group,count,members} of teamViews){
      let shown=0, on=0;
      for(const i of members){
        if(!seats[i].hidden)shown++;
        if(checks[i].checked)on++;
      }
      if(group.hidden!==(shown===0))group.hidden=shown===0;
      setText(count,t("group_count",{enabled:on,total:members.length,visible:shown}));
      if((query||mode!=="all")&&group.open!==(shown>0))group.open=shown>0;
    }
    setText(byId("enabled"),String(selected.length));
    setText(byId("disabled"),String(all.length-selected.length));
    setText(byId("visible"),t("visible",{count:visible}));
    byId("empty").hidden=visible!==0;
    byId("enable-visible").disabled=visible===0;byId("disable-visible").disabled=visible===0;
    setText(byId("summary-enabled"),t("enabled_count",{enabled:selected.length,total:all.length}));
    refreshBudget();
    refreshPrompt();
  }
  function refreshBudget(){
    try{
      current=buildPolicy(all,selected,cap.value,words.value,rounds.value);
      const planned=Math.min(selected.length,current.max_participants??all.length), calls=planned*(1+current.challenge_rounds);
      byId("planned").textContent=planned;byId("calls").textContent=calls;
      byId("preview").value=JSON.stringify(current,null,2);byId("message").textContent="";
      byId("download").disabled=false;byId("download-in-preview").disabled=false;byId("copy-prompt").disabled=false;
      byId("summary-plan").textContent=t("plan_count",{planned,calls});
    }catch(error){
      current=null;byId("planned").textContent="—";byId("calls").textContent="—";byId("preview").value="";
      byId("message").textContent=error.message;byId("download").disabled=true;byId("download-in-preview").disabled=true;
      byId("copy-prompt").disabled=true;byId("summary-plan").textContent=t("invalid_budget");
    }
  }
  function toggleVisible(checked){for(let i=0;i<seats.length;i++)if(!seats[i].hidden)checks[i].checked=checked;refresh();}
  function replaceSelected(ids){const selected=new Set(ids);checks.forEach(input=>{input.checked=selected.has(input.value);});search.value="";filter.value="all";refresh();}
  function actionMessage(text){byId("action-message").textContent=text;}
  for(const input of checks)input.addEventListener("change",refresh);
  search.addEventListener("input",refresh);
  filter.addEventListener("change",refresh);
  for(const item of [cap,words])item.addEventListener("input",refreshBudget);
  rounds.addEventListener("change",refreshBudget);
  byId("language").addEventListener("change",e=>applyLanguage(e.target.value));
  for(const input of [byId("decision-topic"),byId("policy-path")])input.addEventListener("input",refreshPrompt);
  for(const group of groups)for(const btn of group.querySelectorAll("[data-team-action]"))btn.addEventListener("click",()=>{
    group.querySelectorAll(".seat input").forEach(input=>{input.checked=btn.dataset.teamAction==="enable";});refresh();
  });
  byId("apply-preset").addEventListener("click",()=>{
    try{const ids=presetRoles(all,preset.value);if(!window.confirm(t("confirm_preset",{count:ids.length})))return;
      replaceSelected(ids);actionMessage(t("preset_done"));
    }catch(error){actionMessage(error.message);}
  });
  importButton.addEventListener("click",async()=>{
    const file=fileInput.files&&fileInput.files[0];
    if(!file){actionMessage(t("choose_file"));return;}
    if(file.size>65536){actionMessage(t("err_size")+" "+t("unchanged"));return;}
    importButton.disabled=true;
    try{
      let raw;try{raw=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer());}catch{throw new Error(t("err_json"));}
      const candidate=parseImportedPolicy(all,raw);
      if(!window.confirm(t("confirm_import")))return;
      cap.value=candidate.cap;words.value=candidate.words;rounds.value=candidate.rounds;replaceSelected(candidate.checked);
      preset.value="all";actionMessage(t("import_done"));
    }catch(error){actionMessage(t("import_refused")+" "+(error instanceof Error?error.message:t("err_json"))+" "+t("unchanged"));}
    finally{importButton.disabled=false;}
  });
  byId("copy-prompt").addEventListener("click",async()=>{
    if(!current)return;const prompt=byId("prompt");
    try{if(!navigator.clipboard||!navigator.clipboard.writeText)throw new Error();await navigator.clipboard.writeText(prompt.value);
      byId("copy-status").textContent=t("copied");
    }catch{prompt.focus();prompt.select();byId("copy-status").textContent=t("copy_fallback");}
  });
  byId("select-all").addEventListener("click",()=>{checks.forEach(input=>{input.checked=true;});refresh();});
  byId("enable-visible").addEventListener("click",()=>toggleVisible(true));
  byId("disable-visible").addEventListener("click",()=>toggleVisible(false));
  byId("clear-filters").addEventListener("click",()=>{search.value="";filter.value="all";groups.forEach(g=>{g.open=false;});refresh();});
  byId("restore").addEventListener("click",()=>{
    checks.forEach(input=>{input.checked=true;});search.value="";filter.value="all";cap.value="";words.value="120";rounds.value="1";preset.value="all";
    groups.forEach(g=>{g.open=false;});refresh();
  });
  function downloadPolicy(){
    if(!current)return;const blob=new Blob([JSON.stringify(current,null,2)+"\n"],{type:"application/json"});
    const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="roundtable-roster.json";
    document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  byId("download").addEventListener("click",downloadPolicy);
  byId("download-in-preview").addEventListener("click",downloadPolicy);
  applyLanguage(document.documentElement.lang,true);
}
if(typeof document!=="undefined")startUI();
""".strip()


def catalog():
    rows=ROLE_PATTERN.findall(CATALOG.read_text(encoding="utf-8"))
    if not rows or len(rows)!=len({name for name,_ in rows}):
        raise ValueError("Invalid bundled catalog")
    return rows


def team(name):
    """Presentation groups only; policy order always follows catalog indices."""
    if name in ('roundtable_startup_executive_strategist', 'roundtable_business_development_lead', 'roundtable_business_model_validation_reviewer', 'roundtable_business_plan_writer', 'roundtable_proposal_writer', 'roundtable_feasibility_study_analyst', 'roundtable_pitch_deck_writer', 'roundtable_fundraising_readiness_reviewer', 'roundtable_business_performance_okr_reviewer', 'roundtable_business_process_improvement_reviewer', 'roundtable_customer_support_operations_reviewer', 'roundtable_people_talent_operations_readiness'): return 'startup'
    if name in ('roundtable_market_sizing_analyst', 'roundtable_go_to_market_strategist', 'roundtable_sales_pipeline_reviewer', 'roundtable_commercial_negotiation_preparation'): return 'marketing'
    if name in ('roundtable_customer_problem_validation_reviewer', 'roundtable_product_monetization_experiment_reviewer', 'roundtable_product_ecosystem_strategist'): return 'product'
    if name in ('roundtable_corporate_governance_readiness', 'roundtable_corporate_contract_readiness', 'roundtable_intellectual_property_readiness', 'roundtable_regulatory_market_entry_readiness', 'roundtable_employment_compliance_readiness'): return 'legal'
    if name in ('roundtable_bookkeeping_close_reviewer', 'roundtable_tax_reporting_readiness', 'roundtable_payroll_accounting_readiness', 'roundtable_receivables_payables_reviewer', 'roundtable_business_controls_accounting_readiness'): return 'accounting'
    if name in ('roundtable_product_copy_lead', 'roundtable_action_consequence_microcopy_specialist', 'roundtable_error_recovery_copy_specialist', 'roundtable_onboarding_state_copy_specialist', 'roundtable_conversion_copy_reviewer', 'roundtable_consent_pricing_copy_reviewer', 'roundtable_localized_ux_copy_reviewer', 'roundtable_accessible_plain_language_reviewer', 'roundtable_feature_discovery_specialist', 'roundtable_feature_acceptance_experiment_reviewer'):return "copy"
    if name in ('roundtable_budget_resource_planner', 'roundtable_business_analyst', 'roundtable_business_controls_accounting_readiness', 'roundtable_business_risk_continuity_reviewer', 'roundtable_cash_runway_planner', 'roundtable_cloud_cost_forecaster', 'roundtable_delivery_manager', 'roundtable_financial_planning_analyst', 'roundtable_financial_reviewer', 'roundtable_finops_reviewer', 'roundtable_investment_case_reviewer', 'roundtable_launch_readiness_coordinator', 'roundtable_operating_model_architect', 'roundtable_organization_workforce_planner', 'roundtable_pmo', 'roundtable_portfolio_prioritization_advisor', 'roundtable_pricing_packaging_strategist', 'roundtable_procurement_vendor_evaluator', 'roundtable_product_operations', 'roundtable_revenue_operations_analyst', 'roundtable_unit_economics_analyst', 'roundtable_venture_business_model_architect'):return "venture"
    if any(k in name for k in ("security","privacy","cryptography","identity_access","secrets","vulnerability","devsecops","compliance")):return "security"
    if any(k in name for k in ("tester","qa_","test_build","regression","uat","test_")):return "quality"
    if any(k in name for k in ("database","postgres","mysql","sqlserver","oracle","mongodb","redis","data_","storage","cache","queue","sre","reliability","observability","cloud","network","kubernetes","infrastructure","load","performance","incident","stream","disaster","edge_delivery")):return "data"
    if any(k in name for k in ("product","ux_","ui_","design","accessibility","usability","user_","interaction","localization","information_architect")):return "product"
    if any(k in name for k in ("marketing","marketer","market_","brand","seo","content","linkedin","sales","pricing","customer_success","competitor","channel","communications","editorial")):return "marketing"
    if any(k in name for k in ("delivery","release","scrum","pmo","agile","operations","people","documentation","technical_writer","check_run","finops")):return "delivery"
    if any(k in name for k in ("senior_","architect","developer","backend","frontend","engineer","api_","code_","integration","language_generalist","cto","ml_","llm_","rag_")):return "engineering"
    return "other"


def render(rows=None, lang="en"):
    rows=catalog() if rows is None else list(rows)
    if lang not in LANGUAGES or not rows or len(rows)!=len({name for name,_ in rows}):
        raise ValueError("Invalid bundled catalog or locale")
    if any(not re.fullmatch(r"roundtable_[a-z0-9_]+",name) for name,_ in rows):
        raise ValueError("Invalid bundled role")
    def tr(key,**kwargs):
        value=MESSAGES[key][LANGUAGES.index(lang)]
        for k,v in kwargs.items():value=value.replace("{"+k+"}",str(v))
        return html.escape(value,quote=True)
    def i(key,**kwargs):return '<span data-i18n="'+key+'">'+tr(key,**kwargs)+'</span>'
    def a(attr,key):return ' '+attr+'="'+tr(key)+'" data-i18n-'+attr+'="'+key+'"'
    def opt(value,key):return '<option value="'+value+'" data-i18n="'+key+'">'+tr(key)+'</option>'
    def button(id,key,extra=""):return '<button type="button" id="'+id+'" '+extra+'>'+i(key)+'</button>'
    total=len(rows)
    digest=base64.b64encode(hashlib.sha256(JS.encode()).digest()).decode()
    csp="default-src 'none'; script-src 'sha256-"+digest+"'; style-src 'unsafe-inline'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"
    direction="rtl" if lang in ("fa","ar") else "ltr"
    parts=['<!doctype html><html lang="'+lang+'" dir="'+direction+'"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<meta http-equiv="Content-Security-Policy" content="'+csp+'">',
           '<title>'+tr("brand")+'</title><style>'+CSS+'</style></head><body><a class="skip" href="#plan">'+i("skip")+'</a><main>',
           '<header><div class="top"><p class="eyebrow">'+i("brand")+'</p><label class="language" for="language">'+i("language")+' <select id="language">']
    for value,label in zip(LANGUAGES,("English","فارسی","العربية","简体中文","हिन्दी")):
        parts.append('<option value="'+value+'"'+(' selected' if value==lang else '')+' lang="'+value+'">'+label+'</option>')
    parts.extend(['</select></label></div><h1>'+i("title")+'</h1><p class="workspace-intro">'+i("intro",total=total)+'</p>',
        '<nav class="nav"'+a("aria-label","nav")+'><a href="#plan">'+i("plan")+'</a><a href="#run">'+i("run")+'</a><a href="#review">'+i("review")+'</a></nav>',
        '<details class="notice"><summary>'+i("local")+'</summary><p>'+i("notice")+'</p></details></header>',
        '<noscript><p class="notice">'+i("noscript")+'</p></noscript>',
        '<section id="plan" aria-labelledby="plan-heading"><h2 id="plan-heading">'+i("choose")+'</h2>',
        '<div id="summary"'+a("aria-label","summary")+'><div class="summary-text" aria-live="polite"><p><strong id="summary-enabled">'+tr("enabled_count",enabled=total,total=total)+'</strong></p><p id="summary-plan">'+tr("plan_count",planned=total,calls=total*2)+'</p></div>',
        '<div class="summary-actions"><a href="#policy-preview">'+i("json")+'</a>'+button("download","download",'class="primary" disabled')+'</div></div>',
        '<div class="grid stats"'+a("aria-label","detail")+'>',
        '<div class="stat"><strong id="enabled">'+str(total)+'</strong>'+i("enabled")+'</div>',
        '<div class="stat"><strong id="disabled">0</strong>'+i("disabled")+'</div>',
        '<div class="stat"><strong id="planned">'+str(total)+'</strong>'+i("planned")+'</div>',
        '<div class="stat"><strong id="calls">'+str(total*2)+'</strong>'+i("calls")+'</div></div>',
        '<div class="workspace"><div class="roster-main">',
        '<div class="panel"><h3>'+i("manage")+'</h3><p class="muted">'+i("role_help")+'</p><div class="budgets">',
        '<label for="search" class="field">'+i("search")+'<input type="search" id="search"'+a("placeholder","search_hint")+'></label>',
        '<label for="filter" class="field">'+i("show")+'<select id="filter">'+opt("all","all_roles")+opt("enabled","enabled")+opt("disabled","disabled")+'</select></label></div>',
        '<div class="controls">'+button("select-all","enable_all")+button("enable-visible","enable_visible")+button("disable-visible","disable_visible")+button("clear-filters","clear")+button("restore","restore")+'</div>',
        '<p id="visible" class="muted" aria-live="polite">'+tr("visible",count=total)+'</p><p id="empty" class="empty" hidden>'+i("empty")+'</p></div>',
    ])
    teams={}
    for idx,(name,scope) in enumerate(rows):teams.setdefault(team(name),[]).append((idx,name,scope))
    for group in ("startup","venture","accounting","legal","copy","product","engineering","security","quality","data","marketing","delivery","other"):
        if group not in teams:continue
        members=teams[group]
        parts.append('<details class="team" data-team="'+group+'"><summary><span>'+i("g_"+group)+'</span><small class="team-count">'+tr("group_count",enabled=len(members),total=len(members),visible=len(members))+'</small></summary><div class="controls"><button type="button" data-team-action="enable">'+i("group_enable")+'</button><button type="button" data-team-action="disable">'+i("group_disable")+'</button></div><ul class="seats"'+a("aria-label","role_choices")+'>')
        for idx,name,scope in members:
            role=html.escape(name,quote=True);desc=html.escape(scope,quote=True)
            title=html.escape(name.removeprefix("roundtable_").replace("_"," ").title(),quote=True)
            parts.append('<li class="seat" data-order="'+str(idx)+'"><label><input type="checkbox" value="'+role+'" checked aria-labelledby="title-'+role+'" aria-describedby="desc-'+role+'"><span><span class="role-search" lang="en" dir="ltr"><span class="seat-title" id="title-'+role+'">'+title+'</span><code>'+role+'</code><small id="desc-'+role+'">'+desc+'</small></span><small class="state">'+tr("enabled")+'</small></span></label></li>')
        parts.append('</ul></details>')
    parts.extend(['</div><aside class="rail"><div class="panel"><h3>'+i("detail")+'</h3><div class="budgets">',
        '<label class="field" for="cap">'+i("cap")+'<input id="cap" aria-describedby="message" type="text" inputmode="numeric" maxlength="6" dir="ltr"'+a("placeholder","all_enabled")+'></label>',
        '<label class="field" for="words">'+i("words")+'<input id="words" aria-describedby="message" type="text" inputmode="numeric" maxlength="6" dir="ltr" value="120" required></label>',
        '<label class="field" for="rounds">'+i("rounds")+'<select id="rounds" aria-describedby="message"><option value="0">0</option><option value="1" selected>1</option><option value="2">2</option></select></label></div>',
        '<p class="muted">'+i("limits")+'</p><p class="error" id="message" role="status" aria-live="polite"></p></div>',
        '<div class="panel"><h3>'+i("presets")+'</h3><p class="muted">'+i("preset_help")+'</p><div class="preset-row"><label class="field" for="preset">'+i("preset")+'<select id="preset">'+opt("all","preset_all")+opt("product","p_product")+opt("engineering","p_engineering")+opt("security","p_security")+opt("quality","p_quality")+opt("database","p_database")+opt("venture","p_venture")+opt("startup","p_startup")+opt("accounting","p_accounting")+opt("legal","p_legal")+opt("copy","p_copy")+opt("feature","p_feature")+'</select></label>'+button("apply-preset","apply")+'</div>',
        '<details><summary>'+i("import")+'</summary><p class="muted">'+i("import_help")+'</p><label class="field" for="policy-file">'+i("file")+'<input id="policy-file" type="file" accept=".json,application/json" aria-describedby="import-help"></label><p class="muted" id="import-help">'+i("file_limit")+'</p>'+button("import-policy","validate_import")+'</details><p id="action-message" role="status" aria-live="polite">'+tr("no_action")+'</p></div>',
        '<div class="panel" id="policy-preview"><h3>'+i("review_json")+'</h3><p>'+i("review_help")+'</p><label class="field" for="preview">'+i("policy_preview")+'<textarea id="preview" readonly rows="8" dir="ltr"></textarea></label>'+button("download-in-preview","download",'disabled')+'<p class="muted">'+i("no_execute")+'</p></div></aside></div></section>',
        '<section id="run" aria-labelledby="run-heading"><h2 id="run-heading">'+i("handoff")+'</h2><div class="panel handoff"><h3>'+i("native")+'</h3><p>'+i("handoff_help")+'</p>',
        '<div class="budgets"><label for="decision-topic" class="field">'+i("topic")+'<input type="text" id="decision-topic" maxlength="600" dir="auto"></label><label for="policy-path" class="field">'+i("path")+'<input type="text" id="policy-path" maxlength="300" dir="ltr" placeholder="/private/path/roundtable-roster.json"></label></div>',
        '<label class="field" for="prompt">'+i("prompt")+'<textarea id="prompt" readonly rows="5" dir="auto">'+tr("prompt_template",path="/private/path/roundtable-roster.json",topic=MESSAGES["placeholder_topic"][LANGUAGES.index(lang)])+'</textarea></label>',
        '<div class="controls">'+button("copy-prompt","copy",'disabled')+'</div><p id="copy-status" role="status" aria-live="polite" class="muted">'+tr("nothing_sent")+'</p></div>',
        '<div class="panel"><h3>'+i("api")+'</h3><p>'+i("api_help")+'</p><pre id="api-command" class="code-block" dir="ltr">python3 plugins/agent-roundtable/skills/multi-model-council/scripts/panel-ui.py</pre><p class="muted">'+i("manual_commands")+'</p></div></section>',
        '<section id="review" aria-labelledby="review-heading"><h2 id="review-heading">'+i("review_evidence")+'</h2><div class="panel handoff"><p>'+i("review_evidence_help")+'</p><pre id="report-command" class="code-block" dir="ltr">python3 plugins/agent-roundtable/skills/roundtable/scripts/render-report.py --input /private/path/report.json --output /private/path/report.html</pre><p>'+i("review_paths")+'</p><p class="muted">'+i("unknown")+'</p></div></section>',
        '<footer class="muted">'+i("footer")+'</footer><script>'+JS+'</script></main></body></html>'])
    return "\n".join(parts)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path,help="Explicit new private HTML file")
    parser.add_argument("--lang",choices=LANGUAGES,default="en",help="Workspace language")
    args=parser.parse_args(argv)
    try:
        page=render(lang=args.lang)
        fd=os.open(args.output,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            file.write(page)
    except (OSError,ValueError,UnicodeError):
        print("Cannot generate editor; check bundled catalog and choose a new writable output path.",file=sys.stderr)
        return 2
    print("Offline roster editor created. No model calls made.")
    return 0


if __name__=="__main__":
    sys.exit(main())
