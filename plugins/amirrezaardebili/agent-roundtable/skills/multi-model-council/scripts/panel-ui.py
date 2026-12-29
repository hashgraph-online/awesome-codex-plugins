#!/usr/bin/env python3
"""Optional local desktop UI for an explicitly authorized multi-model panel."""
import importlib.util
import json
import os
from pathlib import Path
import queue
import threading
import textwrap
import sys
import council
from panel_locale import LANGUAGES, MESSAGES, PanelLanguage

PROVIDERS = tuple(council.PROVIDERS)


def panel_policy(blind, evidence, reported_tokens):
    """Construct optional policy without storing keys or mutating the panel."""
    if type(blind) is not bool or type(evidence) is not bool or not isinstance(reported_tokens,str):
        raise ValueError("Invalid review policy.")
    policy={}
    if blind: policy["blind_peer_review"]=True
    if evidence: policy["structured_evidence"]=True
    if reported_tokens!="":
        if (not reported_tokens.isascii() or not reported_tokens.isdecimal()
                or len(reported_tokens)>12 or int(reported_tokens)<1):
            raise ValueError("Reported-token stop: enter 1–12 ASCII digits and a positive value, or leave blank.")
        policy["max_reported_tokens"]=int(reported_tokens)
    return policy


def policy_preview(cfg,local):
    """Same exact opt-in policy and caveats in preview and final confirmation."""
    on=lambda flag:local("yes" if cfg.get(flag,False) else "no")
    reported=cfg.get("max_reported_tokens")
    return [local("preview_blind",value=on("blind_peer_review")),
            local("preview_evidence",value=on("structured_evidence")),
            local("preview_reported",tokens=str(reported) if reported is not None else local("policy_disabled")),
            local("preview_policy_limits")]


def checked_panel(raw, topic):
    if not isinstance(topic,str) or not topic.strip() or len(topic)>council.MAX_PROMPT:
        raise ValueError("Enter a nonempty topic within the supported size.")
    if council.redact(topic,[])!=topic:
        raise ValueError("Possible secret in topic.")
    if isinstance(raw,dict) and isinstance(raw.get("participants"),list):
        for index,p in enumerate(raw["participants"]+[raw.get("moderator")]):
            name="Moderator" if index==len(raw["participants"]) else f"Participant {index+1}"
            if isinstance(p,dict):
                model=p.get("model")
                if not isinstance(model,str) or not council.MODEL.fullmatch(model) or model.startswith("REPLACE_WITH_"):
                    raise ValueError(name+": enter a valid exact model ID.")
    config=council.validate_config(raw)
    return config


def preview_panel(raw, topic, *, lang="en"):
    cfg=checked_panel(raw,topic)
    local=PanelLanguage(lang).text
    active=cfg["participants"]+[cfg["moderator"]]
    lines=[local("preview_header"),
           local("preview_mode",mode=cfg["mode"],rounds=cfg["rounds"]),
           local("preview_providers",providers=", ".join(sorted({p["provider"] for p in active}))),
           local("preview_calls",calls=cfg["planned_calls"]),
           local("preview_each",tokens=cfg["max_output_tokens"]),
           local("preview_total",tokens=cfg["planned_calls"]*cfg["max_output_tokens"]),
           local("preview_cost"), "",*policy_preview(cfg,local),"",local("preview_roles")]
    for p in cfg["participants"]:
        lines.append(local("preview_active",role=p["role"],provider=p["provider"],model=p["model"],
                           challenge=local("yes" if p["role"] in cfg["challenge_roles"] else "no")))
    for p in cfg.get("disabled_participants",[]):
        lines.append(local("preview_disabled",role=p["role"],provider=p["provider"],model=p["model"]))
    p=cfg["moderator"]
    lines.extend(["",local("preview_moderator",role=p["role"],provider=p["provider"],model=p["model"]),
                  "",local("preview_topic"),topic,"",local("preview_sharing")])
    return "\n".join(lines)


def preflight_panel(raw, topic, provider_keys):
    """Validate all required local key slots without requests or mutation."""
    cfg=checked_panel(raw,topic)
    if not isinstance(provider_keys,dict) or set(provider_keys)-set(PROVIDERS):
        raise ValueError("Invalid key slots.")
    for provider,value in provider_keys.items():
        if not isinstance(value,str) or len(value)>4096:
            raise ValueError("Invalid key slot for "+provider+".")
    required={p["provider"] for p in cfg["participants"]+[cfg["moderator"]]}
    invalid=[]
    for provider in sorted(required):
        value=provider_keys.get(provider)
        if not value or any(ord(c)<33 or ord(c)>126 for c in value):
            invalid.append(provider)
    if invalid:
        raise ValueError("Missing or invalid required key slot: "+", ".join(invalid)+".")
    if any(p["key_env"]!=council.PROVIDERS[p["provider"]][1] for p in cfg["participants"]+[cfg["moderator"]]):
        raise ValueError("Only dedicated provider key slots are supported.")
    entered=[v for v in provider_keys.values() if v]
    if council.redact(topic,entered)!=topic or any(
        council.redact(p["role"],entered)!=p["role"] or council.redact(p["model"],entered)!=p["model"]
        for p in cfg["participants"]+[cfg["moderator"]]+cfg.get("disabled_participants",[])):
        raise ValueError("Possible credential in topic or panel label; remove it before approval.")
    return cfg


def sanitize(value,secrets):
    # Preserve JSON structure while defensively redacting literal string data.
    if isinstance(value,str):
        return council.redact(value,secrets)
    if isinstance(value,list):
        return [sanitize(v,secrets) for v in value]
    if isinstance(value,dict):
        clean={}
        for key,v in value.items():
            safe=council.redact(key,secrets)
            if safe in clean:
                raise ValueError("Cannot safely represent report labels.")
            clean[safe]=sanitize(v,secrets)
        return clean
    return value


def run_panel_result(raw, topic, provider_keys, *, confirmed=False, ask=None):
    """Return inert Markdown and defensive JSON from one approved panel."""
    if confirmed is not True:
        raise ValueError("Explicit sharing and cost consent required.")
    cfg=preflight_panel(raw,topic,provider_keys)
    required={p["provider"] for p in cfg["participants"]+[cfg["moderator"]]}
    keys={council.PROVIDERS[provider][1]:provider_keys[provider] for provider in required}
    entered=[v for v in provider_keys.values() if v]
    try:
        provider_ask=ask if ask is not None else council.ask_provider
        result=council.deliberate(cfg,topic,
            lambda role,system,prompt,limit:provider_ask(role,system,prompt,limit,keys),entered)
        text=council.redact(council.render_markdown(cfg,result),entered)
        return text,sanitize(result,entered)
    finally:
        keys.clear()
        entered.clear()


def run_panel(raw, topic, provider_keys, *, confirmed=False, ask=None):
    """Backward-compatible inert-text interface."""
    text,_=run_panel_result(raw,topic,provider_keys,confirmed=confirmed,ask=ask)
    return text


class ReviewGate:
    """A preview unlocks execution only for the reviewed panel and topic."""
    def __init__(self):
        self.confirming=False
        self.revision=0
        self.invalidate()

    @staticmethod
    def signature(raw,topic):
        return json.dumps(raw,sort_keys=True,ensure_ascii=False),topic

    def remember(self,raw,topic):
        self.revision+=1
        self.pending=self.signature(raw,topic)

    def invalidate(self):
        self.revision+=1
        self.pending=None

    def ready(self,raw,topic,topic_confirmed,sharing_confirmed):
        return (topic_confirmed is True and sharing_confirmed is True and
                self.pending==self.signature(raw,topic))

    def authorize(self,snapshot,read_keys,read_consents,confirm):
        """Obtain one exact approved snapshot, or fail closed during a nested modal."""
        if self.confirming:
            self.invalidate()
            raise ValueError("A confirmation is already in progress. Create a fresh preview.")
        self.confirming=True
        approved=False
        keys={}
        try:
            raw,topic=snapshot()
            sig=self.signature(raw,topic)
            # Copy the configuration and credentials before the modal. The
            # UI may have a nested event loop; mutable data must not leak through.
            raw=json.loads(sig[0])
            keys=dict(read_keys())
            if not self.ready(raw,topic,*read_consents()):
                raise ValueError("Create a fresh preview and explicitly approve both statements.")
            revision=self.revision
            preflight_panel(raw,topic,keys)
            if confirm() is not True:
                return None
            fresh_raw,fresh_topic=snapshot()
            fresh_keys=dict(read_keys())
            try:
                if (self.revision!=revision or self.signature(fresh_raw,fresh_topic)!=sig
                        or fresh_keys!=keys or not self.ready(fresh_raw,fresh_topic,*read_consents())):
                    raise ValueError("Panel, key slots, topic or consent changed during confirmation. Create a fresh preview.")
                preflight_panel(raw,topic,keys)
            finally:
                fresh_keys.clear()
            self.invalidate()
            approved=True
            return raw,topic,keys
        except Exception:
            self.invalidate()
            raise
        finally:
            self.confirming=False
            if not approved: keys.clear()


def export_report(report, path):
    """Write sanitized panel data as private JSON or a local inert HTML snapshot."""
    if not isinstance(report,dict) or not isinstance(report.get("records"),list):
        raise ValueError("No report available.")
    path=Path(path).expanduser()
    suffix=path.suffix.lower()
    if suffix not in (".json",".html") or path.is_symlink() or not path.parent.is_dir():
        raise ValueError("Choose a new JSON or HTML path in an existing private directory.")
    parent=path.parent.resolve()
    # Do not publish reports into a Git checkout (including worktree .git files).
    for directory in (parent,*parent.parents):
        marker=directory/".git"
        if marker.is_symlink() or marker.is_file() or (marker/"HEAD").exists():
            raise ValueError("Choose a private directory outside Git checkouts.")
    safe=sanitize(report,[])
    if safe!=report:
        raise ValueError("Possible credential pattern in report; export refused.")
    if suffix==".html":
        # Use the same sibling renderer in a checkout or project installation.
        # No runtime dependency, browser launch, intermediate report file or request.
        renderer=Path(__file__).resolve().parents[2]/"roundtable"/"scripts"/"render-report.py"
        if not renderer.is_file():
            raise ValueError("The offline renderer is unavailable; use JSON export instead.")
        spec=importlib.util.spec_from_file_location("_roundtable_offline_renderer",renderer)
        if spec is None or spec.loader is None:
            raise ValueError("The offline renderer is unavailable; use JSON export instead.")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        payload=module.render(safe).encode("utf-8")
    else:
        payload=(json.dumps(safe,ensure_ascii=True,indent=2)+"\n").encode("utf-8")
    fd=os.open(parent/path.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as stream:
        stream.write(payload)


def localized_error(local, error):
    """Translate known validation errors without altering IDs or exposing exception details."""
    if type(error) is not ValueError:
        return local.text("invalid_field")
    message=str(error)
    if local.code=="en":
        return message
    prefix="Missing or invalid required key slot: "
    if message.startswith(prefix):
        return local.text("missing_keys",providers=message[len(prefix):].rstrip("."))
    if message.endswith(": enter a valid exact model ID."):
        name=message.split(":",1)[0]
        if name=="Moderator":
            name=local.text("label_moderator")
        elif name.startswith("Participant "):
            name=local.text("label_participant",number=name[len("Participant "):])
        return local.text("invalid_model",name=name)
    if message.startswith("Reported-token stop:"):
        return local.text("invalid_reported_stop")
    if message=="Enter a nonempty topic within the supported size.":
        return local.text("invalid_topic")
    if message.startswith("Possible secret") or message.startswith("Possible credential"):
        return local.text("possible_secret")
    return local.text("invalid_field")


def launch():
    # Keep Tk optional: helpers and headless tests need no Tk or window server.
    try:
        import tkinter as tk
        from tkinter import ttk, messagebox, filedialog
        from tkinter.scrolledtext import ScrolledText
        root=tk.Tk()
    except Exception:
        print("Desktop UI unavailable. Install Python with Tk support or use the existing council CLI.",file=sys.stderr)
        return 2

    local=PanelLanguage()
    widgets=[]
    def display_text(widget_type,key):
        value=local.text(key)
        # Keep both consent statements fully readable in small windows.
        return textwrap.fill(value,width=74,break_long_words=False,break_on_hyphens=False) if widget_type is ttk.Checkbutton else value

    def local_widget(widget_type,parent,key,**options):
        widget=widget_type(parent,text=display_text(widget_type,key),**options)
        widgets.append((widget,widget_type,key))
        return widget

    def update_locale_widgets():
        root.title(local.text("window_title"))
        for widget,widget_type,key in widgets:
            widget.configure(text=display_text(widget_type,key))
            if widget_type is ttk.Label:
                widget.configure(justify="right" if local.rtl else "left")
        for tab,key in ((setup_page,"setup_tab"),(review,"review_tab"),(result_tab,"report_tab")):
            notebook.tab(tab,text=local.text(key))
        # Tk supports paragraph alignment, but glyph shaping/bidi depends on the host.
        for widget in (topic_widget,preview_area):
            widget.tag_configure("display_direction",justify="right" if local.rtl else "left")
            widget.tag_add("display_direction","1.0","end")

    root.title(local.text("window_title"))
    root.geometry("1000x840")
    root.minsize(750,650)
    root.columnconfigure(0,weight=1)
    root.rowconfigure(1,weight=1)
    header=ttk.Frame(root,padding=(14,12))
    header.grid(row=0,column=0,sticky="ew")
    local_widget(ttk.Label,header,"heading",font=("",16,"bold")).pack(anchor="w")
    local_widget(ttk.Label,header,"subtitle",wraplength=930).pack(anchor="w")
    local_widget(ttk.Label,header,"privacy_intro",wraplength=930).pack(anchor="w")
    language_row=ttk.Frame(header)
    language_row.pack(anchor="e")
    local_widget(ttk.Label,language_row,"language").pack(side="left",padx=(0,8))
    language_display=tk.StringVar(value=LANGUAGES["en"])
    language_selector=ttk.Combobox(language_row,textvariable=language_display,values=tuple(LANGUAGES.values()),state="readonly",width=14)
    language_selector.pack(side="left")
    notebook=ttk.Notebook(root)
    notebook.grid(row=1,column=0,sticky="nsew",padx=12,pady=4)
    setup_page=ttk.Frame(notebook)
    setup_page.columnconfigure(0,weight=1);setup_page.rowconfigure(0,weight=1)
    canvas=tk.Canvas(setup_page,highlightthickness=0,background=ttk.Style().lookup("TFrame","background"))
    scrollbar=ttk.Scrollbar(setup_page,orient="vertical",command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.grid(row=0,column=0,sticky="nsew");scrollbar.grid(row=0,column=1,sticky="ns")
    setup=ttk.Frame(canvas,padding=10)
    content_id=canvas.create_window(0,0,anchor="nw",window=setup)
    setup.bind("<Configure>",lambda _event:canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>",lambda event:canvas.itemconfigure(content_id,width=event.width))
    review=ttk.Frame(notebook,padding=10)
    result_tab=ttk.Frame(notebook,padding=10)
    notebook.add(setup_page,text=local.text("setup_tab"))
    notebook.add(review,text=local.text("review_tab"))
    notebook.add(result_tab,text=local.text("report_tab"))
    setup.columnconfigure(0,weight=1)
    table=local_widget(ttk.LabelFrame,setup,"participants",padding=8)
    table.grid(row=0,column=0,sticky="ew",pady=(0,8))
    table.columnconfigure(2,weight=1)
    table.columnconfigure(4,weight=1)
    for i,key in enumerate(("use","critique","role_label","provider","exact_model")):
        local_widget(ttk.Label,table,key).grid(row=0,column=i,sticky="w",padx=3)
    slots=[]
    for i in range(8):
        enabled=tk.BooleanVar(value=i<2)
        critique=tk.BooleanVar(value=i<2)
        role=tk.StringVar(value=f"Specialist {i+1}")
        provider=tk.StringVar(value=PROVIDERS[i%len(PROVIDERS)])
        model=tk.StringVar()
        slots.append((enabled,critique,role,provider,model))
        for col,widget in enumerate((
            ttk.Checkbutton(table,variable=enabled),
            ttk.Checkbutton(table,variable=critique),
            ttk.Entry(table,textvariable=role),
            ttk.Combobox(table,textvariable=provider,values=PROVIDERS,state="readonly",width=14),
            ttk.Entry(table,textvariable=model))):
            widget.grid(row=i+1,column=col,sticky="ew",padx=3,pady=2)
    local_widget(ttk.Label,table,"unchecked_note",wraplength=700).grid(row=9,column=0,columnspan=5,sticky="w",pady=(4,0))
    moderator=local_widget(ttk.LabelFrame,setup,"moderator",padding=7)
    moderator.grid(row=1,column=0,sticky="ew",pady=(0,8))
    moderator.columnconfigure(0,weight=1);moderator.columnconfigure(2,weight=1)
    mod_role=tk.StringVar(value="Moderator");mod_provider=tk.StringVar(value="openai");mod_model=tk.StringVar()
    for col,(label,widget) in enumerate((
        ("role_label",ttk.Entry(moderator,textvariable=mod_role)),
        ("provider",ttk.Combobox(moderator,textvariable=mod_provider,values=PROVIDERS,state="readonly",width=14)),
        ("exact_model",ttk.Entry(moderator,textvariable=mod_model)))):
        local_widget(ttk.Label,moderator,label).grid(row=0,column=col,sticky="w",padx=3)
        widget.grid(row=1,column=col,sticky="ew",padx=3)

    budget=local_widget(ttk.LabelFrame,setup,"limits",padding=7)
    budget.grid(row=2,column=0,sticky="ew",pady=(0,8))
    mode=tk.StringVar(value="debate");rounds=tk.StringVar(value="1");tokens=tk.StringVar(value="512");calls=tk.StringVar(value="17")
    for col,(label,widget) in enumerate((
        ("mode",ttk.Combobox(budget,values=tuple(council.MODES),textvariable=mode,state="readonly",width=14)),
        ("rounds",ttk.Spinbox(budget,textvariable=rounds,from_=0,to=2,width=10)),
        ("output_tokens",ttk.Spinbox(budget,textvariable=tokens,from_=256,to=2048,width=12)),
        ("max_calls",ttk.Spinbox(budget,textvariable=calls,from_=3,to=25,width=12)))):
        local_widget(ttk.Label,budget,label,wraplength=200).grid(row=0,column=col,sticky="w",padx=6)
        widget.grid(row=1,column=col,sticky="ew",padx=6)
    policy=local_widget(ttk.LabelFrame,setup,"review_policy",padding=7)
    policy.grid(row=3,column=0,sticky="ew",pady=(0,8))
    policy.columnconfigure(1,weight=1)
    blind=tk.BooleanVar(value=False);evidence=tk.BooleanVar(value=False)
    reported_tokens=tk.StringVar()
    local_widget(ttk.Checkbutton,policy,"blind_review",variable=blind).grid(row=0,column=0,columnspan=2,sticky="w",padx=4)
    local_widget(ttk.Checkbutton,policy,"structured_evidence",variable=evidence).grid(row=1,column=0,columnspan=2,sticky="w",padx=4)
    local_widget(ttk.Label,policy,"reported_stop",wraplength=410).grid(row=2,column=0,sticky="w",padx=4)
    ttk.Entry(policy,textvariable=reported_tokens,width=16).grid(row=2,column=1,sticky="w",padx=4)
    local_widget(ttk.Label,policy,"policy_setup_note",wraplength=670).grid(row=3,column=0,columnspan=2,sticky="w",padx=4)
    key_frame=local_widget(ttk.LabelFrame,setup,"key_slots",padding=7)
    key_frame.grid(row=4,column=0,sticky="ew")
    key_frame.columnconfigure(1,weight=1)
    key_vars={}
    names={"openai":"OpenAI","anthropic":"Anthropic","gemini":"Gemini","xai":"xAI / Grok","deepseek":"DeepSeek"}
    for i,p in enumerate(PROVIDERS):
        key_vars[p]=tk.StringVar()
        ttk.Label(key_frame,text=names[p]).grid(row=i,column=0,sticky="w",padx=3,pady=2)
        ttk.Entry(key_frame,textvariable=key_vars[p],show="*").grid(row=i,column=1,sticky="ew",padx=3,pady=2)
    local_widget(ttk.Label,key_frame,"key_note",wraplength=700).grid(row=5,column=0,columnspan=2,sticky="w")
    local_widget(ttk.Button,setup,"continue",command=lambda:(notebook.select(review),topic_widget.focus_set())).grid(row=5,column=0,sticky="e",pady=8)

    review.columnconfigure(0,weight=1);review.rowconfigure(3,weight=1)
    local_widget(ttk.Label,review,"topic_label",wraplength=700).grid(row=0,column=0,sticky="w")
    topic_widget=ScrolledText(review,height=5,wrap="word")
    topic_widget.grid(row=1,column=0,sticky="ew",pady=(3,8))
    preview_area=ScrolledText(review,height=16,state="disabled",wrap="word")
    preview_area.grid(row=3,column=0,sticky="nsew",pady=6)
    consent_topic=tk.BooleanVar();consent_share=tk.BooleanVar()
    local_widget(ttk.Checkbutton,review,"consent_topic",variable=consent_topic).grid(row=4,column=0,sticky="w")
    local_widget(ttk.Checkbutton,review,"consent_share",variable=consent_share).grid(row=5,column=0,sticky="w")
    result_tab.columnconfigure(0,weight=1);result_tab.rowconfigure(0,weight=1)
    result_area=ScrolledText(result_tab,state="disabled",wrap="word")
    result_area.grid(row=0,column=0,sticky="nsew")
    local_widget(ttk.Label,result_tab,"report_note",wraplength=720).grid(row=1,column=0,sticky="w")
    status=tk.StringVar(value=local.text("ready"))
    ttk.Label(root,textvariable=status,padding=8,wraplength=950).grid(row=2,column=0,sticky="ew")
    gate=ReviewGate()
    current_report=None
    busy=False
    exporting=False
    done=queue.Queue()

    def set_text(widget,value):
        widget.configure(state="normal");widget.delete("1.0","end");widget.insert("1.0",value)
        if widget is preview_area:
            widget.tag_configure("display_direction",justify="right" if local.rtl else "left")
            widget.tag_add("display_direction","1.0","end")
        widget.configure(state="disabled")

    def snapshot():
        people=[];challenge=[]
        for enabled,critique,role,provider,model in slots:
            if not enabled.get() and not model.get().strip(): continue
            p={"role":role.get().strip(),"provider":provider.get(),"model":model.get().strip(),"enabled":bool(enabled.get())}
            people.append(p)
            if enabled.get() and critique.get(): challenge.append(p["role"])
        def number(var,name):
            value=var.get()
            if not value.isascii() or not value.isdecimal() or len(value)>5:
                raise ValueError(name+": enter a whole number.")
            return int(value)
        raw={"participants":people,"moderator":{"role":mod_role.get().strip(),"provider":mod_provider.get(),"model":mod_model.get().strip()},
             "challenge_roles":challenge,"mode":mode.get(),"rounds":number(rounds,"Challenge rounds"),
             "max_output_tokens":number(tokens,"Output token ceiling"),"max_calls":number(calls,"Maximum requests"),
             **panel_policy(blind.get(),evidence.get(),reported_tokens.get())}
        return raw,topic_widget.get("1.0","end-1c").strip()

    def refresh_run_button(*_args):
        try:
            raw,topic=snapshot()
            ready=not busy and not exporting and not gate.confirming and gate.ready(raw,topic,consent_topic.get(),consent_share.get())
        except (ValueError,TypeError):
            ready=False
        run_button.configure(state="normal" if ready else "disabled")
        language_selector.configure(state="disabled" if busy or exporting or gate.confirming else "readonly")

    def invalidate_review(*_args):
        if busy:return
        had_preview=gate.pending is not None
        gate.invalidate();consent_topic.set(False);consent_share.set(False)
        if had_preview:
            set_text(preview_area,local.text("review_invalidated"))
            status.set(local.text("review_changed"))
        refresh_run_button()

    def topic_changed(_event):
        if topic_widget.edit_modified():
            topic_widget.edit_modified(False)
            topic_widget.tag_configure("display_direction",justify="right" if local.rtl else "left")
            topic_widget.tag_add("display_direction","1.0","end")
            invalidate_review()

    def preview():
        if busy or exporting or gate.confirming:return
        invalidate_review()
        try:
            raw,topic=snapshot()
            preflight_panel(raw,topic,{p:v.get() for p,v in key_vars.items()})
            value=preview_panel(raw,topic,lang=local.code)
        except (ValueError,TypeError) as error:
            set_text(preview_area,local.text("preview_refused_detail",error=localized_error(local,error)))
            status.set(local.text("preview_refused"))
            preview_area.focus_set()
            return
        set_text(preview_area,value);gate.remember(raw,topic)
        preview_area.focus_set()
        status.set(local.text("preview_ready"))
        refresh_run_button()

    review_actions=ttk.Frame(review)
    review_actions.grid(row=2,column=0,sticky="ew")
    local_widget(ttk.Button,review_actions,"edit_setup",command=lambda:notebook.select(setup_page)).pack(side="left",padx=(0,8))
    local_widget(ttk.Button,review_actions,"preview_action",command=preview).pack(side="left")

    def clear_keys():
        for var in key_vars.values(): var.set("")

    def poll():
        nonlocal busy,current_report
        try: successful,report,current_report=done.get_nowait()
        except queue.Empty:
            root.after(100,poll);return
        busy=False;gate.invalidate();clear_keys();consent_share.set(False);consent_topic.set(False)
        refresh_run_button()
        for button in export_buttons:
            button.configure(state="normal" if successful and current_report is not None else "disabled")
        set_text(result_area,report)
        notebook.select(result_tab)
        status.set(local.text("returned" if successful else "failed"))

    def execute():
        nonlocal busy,current_report
        if gate.confirming:
            gate.invalidate();refresh_run_button()
            return
        if busy or exporting:return
        def confirm_run():
            refresh_run_button()
            current_raw,current_topic=snapshot()
            policy_info="\n".join(policy_preview(checked_panel(current_raw,current_topic),local.text))
            return messagebox.askyesno(local.text("confirm_run_title"),local.text("confirm_run_body")+"\n\n"+policy_info,parent=root)
        try:
            approved=gate.authorize(snapshot,lambda:{p:v.get() for p,v in key_vars.items()},
                                   lambda:(consent_topic.get(),consent_share.get()),confirm_run)
        except (ValueError,TypeError) as error:
            invalidate_review()
            set_text(preview_area,local.text("confirmation_refused"))
            messagebox.showwarning(local.text("preflight_title"),local.text("confirmation_error",error=localized_error(local,error)),parent=root)
            return
        finally:
            refresh_run_button()
        if approved is None:return
        raw,topic,keys=approved
        busy=True;clear_keys();current_report=None;run_button.configure(state="disabled");language_selector.configure(state="disabled")
        for button in export_buttons: button.configure(state="disabled")
        set_text(result_area,local.text("running"))
        notebook.select(result_tab);status.set(local.text("running_status"))
        def worker():
            try:
                report,data=run_panel_result(raw,topic,keys,confirmed=True)
                done.put((True,report,data))
            except Exception:
                done.put((False,local.text("run_error"),None))
            finally:
                keys.clear()
        threading.Thread(target=worker,daemon=False).start()
        root.after(100,poll)

    def save_report(suffix):
        nonlocal exporting
        if current_report is None or busy or exporting or gate.confirming: return
        exporting=True
        report=current_report
        refresh_run_button()
        for button in export_buttons: button.configure(state="disabled")
        try:
            format_name=suffix[1:].upper()
            if not messagebox.askyesno(local.text("export_title"),local.text("export_confirm",format=format_name),parent=root):
                return
            target=filedialog.asksaveasfilename(parent=root,title=local.text("export_picker",format=format_name),defaultextension=suffix,filetypes=[(local.text("export_filetype",format=format_name),"*"+suffix)])
            if not target:return
            if Path(target).suffix.lower()!=suffix:
                raise ValueError(local.text("export_extension",format=format_name,suffix=suffix))
            export_report(report,target)
            status.set(local.text("export_saved",format=format_name))
        except (ValueError,OSError,RecursionError,UnicodeError) as error:
            messagebox.showwarning(local.text("export_refused"),str(error) if local.code=="en" and type(error) is ValueError else local.text("export_error"),parent=root)
        finally:
            exporting=False
            refresh_run_button()
            for button in export_buttons:
                button.configure(state="normal" if current_report is not None and not busy else "disabled")
    export_actions=ttk.Frame(result_tab)
    export_actions.grid(row=2,column=0,sticky="e",pady=6)
    export_buttons=[]
    for suffix,key in ((".json","save_json"),(".html","save_html")):
        button=local_widget(ttk.Button,export_actions,key,command=lambda suffix=suffix:save_report(suffix),state="disabled")
        button.pack(side="left",padx=(8,0));export_buttons.append(button)
    run_button=local_widget(ttk.Button,review,"run_action",command=execute,state="disabled")
    run_button.grid(row=6,column=0,sticky="e",pady=6)
    # Edits invalidate the review even if subsequently changed back. The Run
    # button reflects readiness; execute() still repeats all authorization checks.
    for var in [v for slot in slots for v in slot]+[mod_role,mod_provider,mod_model,mode,rounds,tokens,calls,blind,evidence,reported_tokens]+list(key_vars.values()):
        var.trace_add("write",invalidate_review)
    def consent_changed(*_args):
        if gate.confirming: gate.invalidate()
        refresh_run_button()
    for var in (consent_topic,consent_share): var.trace_add("write",consent_changed)
    topic_widget.bind("<<Modified>>",topic_changed)
    topic_widget.edit_modified(False)

    def language_changed(_event):
        chosen=next((code for code,label in LANGUAGES.items() if label==language_display.get()),local.code)
        if busy or exporting or gate.confirming:
            language_display.set(LANGUAGES[local.code])
            return
        if chosen==local.code:
            return
        had_review=gate.pending is not None
        local.switch(chosen,gate)
        consent_topic.set(False);consent_share.set(False)
        update_locale_widgets()
        set_text(preview_area,local.text("review_invalidated") if had_review else "")
        status.set(local.text("review_changed" if had_review else "ready"))
        refresh_run_button()

    language_selector.bind("<<ComboboxSelected>>",language_changed)
    update_locale_widgets()
    def close():
        if gate.confirming or exporting:
            status.set(local.text("active_dialog"))
            return
        if busy:
            messagebox.showinfo(local.text("running_title"),local.text("running_close"),parent=root)
            return
        clear_keys();root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    root.mainloop()
    return 0


if __name__=="__main__":
    sys.exit(launch())
