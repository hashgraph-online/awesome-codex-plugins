#!/usr/bin/env python3
"""Render HeyAlgo's 10/10 Buyer Pack & Native Channel Device Mockups (Gmail/Outlook, LinkedIn Chat, Titanium iPhone SMS).

Designed for terminal MCP hosts (such as Claude Code CLI) that cannot render
MCP App iframes inline: pipe Buyer Pack JSON into stdin with `--open` to launch
the interactive Obsidian 10/10 Dossier directly in the browser, or `--inline`
to write a transparent HTML widget for Antigravity embeds.
"""
import argparse, html, json, os, re, subprocess, sys, webbrowser

DEFAULT_OUT = os.path.expanduser("~/.local/share/heyalgo/latest_buyer_pack.html")


def esc(val):
    return html.escape(str(val or ""), quote=True)


def clean_copy(val):
    s = str(val or "").strip()
    for ch in ("—", "–", "‒", "―"):
        s = s.replace(f" {ch} ", ", ").replace(ch, ", ")
    return re.sub(r"[ \t]{2,}", " ", s)


def safe_url(val):
    s = str(val or "").strip()
    if re.match(r"^(?:www\.)?linkedin\.com/", s, re.I):
        s = "https://" + s
    return s if s.startswith(("https://", "http://")) else ""


def initials(name):
    parts = [p for p in re.split(r"\s+", re.sub(r"\(.*?\)", "", str(name or "")).strip()) if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def render_paragraphs(raw):
    chunks = [c.strip() for c in re.split(r"\n{2,}", str(raw or "").strip()) if c.strip()]
    return "".join(
        f'<p style="margin:0 0 8px;white-space:pre-wrap;line-height:1.58">{esc(c)}</p>'
        for c in chunks
    )


def parse_sms_turns(preview, target_name="", prospect_name=""):
    raw = str(preview or "").strip()
    if not raw:
        return []
    segments = [s.strip() for s in re.split(r"\n+|\s*(?:->|→)\s*", raw) if s.strip()]
    multi = len(segments) > 1
    t_first = (target_name.strip().split()[:1] or [""])[0].lower()
    p_first = (prospect_name.strip().split()[:1] or [""])[0].lower()
    in_re = re.compile(r"^(?:buyer|prospect|lead|them|contact)\s*:\s*", re.I)
    out_re = re.compile(r"^(?:reply\s*agent|agent|you|me|us|heyalgo|rep|sender)\s*:\s*", re.I)
    gen_re = re.compile(r"^([A-Za-z][A-Za-z0-9 .'-]{0,28})\s*:\s*")
    turns = []
    for idx, seg in enumerate(segments):
        if in_re.match(seg):
            turns.append(("incoming", in_re.sub("", seg).strip()))
            continue
        if out_re.match(seg):
            turns.append(("outgoing", out_re.sub("", seg).strip()))
            continue
        m = gen_re.match(seg)
        if m:
            spk = (m.group(1).strip().split()[:1] or [""])[0].lower()
            txt = seg[m.end() :].strip()
            if t_first and spk == t_first:
                turns.append(("incoming", txt))
            elif p_first and spk == p_first:
                turns.append(("outgoing", txt))
            elif multi:
                turns.append(("incoming" if idx % 2 == 0 else "outgoing", txt))
            else:
                turns.append(("note", seg))
            continue
        turns.append((("incoming" if idx % 2 == 0 else "outgoing") if multi else "note", seg))
    return [(k, t) for k, t in turns if t]


def render_html(data, inline_mode=False):
    prospect = data.get("prospect") or {}
    buyer = data.get("buyer") or {}
    chain = data.get("buyingChain") or []
    rejected = data.get("rejectedCandidates") or []
    magnet = data.get("leadMagnet") or {}
    outreach = data.get("outreach") or {}

    p_name = str(prospect.get("name") or "Your Team")
    p_domain = re.sub(r"^https?://", "", str(prospect.get("domain") or "yourcompany.com")).split("/")[0]
    from_addr = f"team@{p_domain}" if p_domain else "team@yourcompany.com"
    acv = int(float(prospect.get("acvUsd") or 0))
    roi_line = (
        f"At your ${acv:,} deal value, 1 closed deal pays for {max(1, round(acv / 200)):,} months of HeyAlgo ($200/mo)."
        if acv >= 200
        else "Self-serve plan: $200/mo (same seat cost as Claude Max / ChatGPT Pro) · 1-Click Approval Gate."
    )

    b_co = str(buyer.get("company") or "Spotlight Buyer")
    b_desc = str(buyer.get("descriptor") or "")
    b_loc = str(buyer.get("location") or "")
    b_size = str(buyer.get("sizeBand") or "")
    pli = max(0, min(100, int(round(float(buyer.get("pliScore") or 0)))))
    pli_ok = bool(buyer.get("pliFloorPassed", pli >= 90))
    stroke = "#d1fe17" if pli_ok else "#f59e0b"
    circ = round(2 * 3.14159265 * 34)
    offset = round(circ * (1 - pli / 100.0))

    primary = chain[0] if chain else {}
    t_name = str(primary.get("name") or "Decision Maker")
    t_title = str(primary.get("title") or "Executive")
    t_email = str(primary.get("email") or "").strip()
    to_label = f"{t_name} <{t_email}>" if t_email else f"{t_name} ({b_co})"

    pli_bars = []
    for f in buyer.get("pliBreakdown") or []:
        sc = int(round(float(f.get("score") or 0)))
        mx = max(1, int(round(float(f.get("maxScore") or 20))))
        pct = max(0, min(100, round((sc / mx) * 100)))
        u = safe_url(f.get("sourceUrl"))
        src = f'<a class="sbtn" href="{esc(u)}" target="_blank" rel="noopener">Source ↗</a>' if u else ""
        pli_bars.append(
            f'<div class="pli-row"><div class="row-btw"><span class="pli-lbl">{esc(f.get("label"))} <span class="muted">· {esc(f.get("short"))}</span></span>'
            f'<span class="row-gap">{src}<strong class="lime">{sc}/{mx}</strong></span></div>'
            f'<div class="bar-bg"><div class="bar-fg" style="width:{pct}%"></div></div>'
            f'<div class="sub">{esc(f.get("evidence"))}</div></div>'
        )

    rej_html = ""
    if rejected:
        items = "".join(
            f'<div class="sub" style="margin-top:3px">✕ <strong>{esc(r.get("company"))}</strong> ({int(round(float(r.get("pliScore") or 0)))}/100) — {esc(r.get("reason"))}</div>'
            for r in rejected
        )
        rej_html = f'<div class="rej-box"><div class="kicker-muted">REJECTED CANDIDATES (FILTER PROOF)</div>{items}</div>'

    chain_cards = []
    for p in chain:
        li = safe_url(p.get("linkedinUrl"))
        li_btn = f'<a class="sbtn" href="{esc(li)}" target="_blank" rel="noopener">LinkedIn ↗</a>' if li else ""
        em = f'<div class="mono email-green">{esc(p.get("email"))}</div>' if p.get("email") else ""
        chain_cards.append(
            f'<div class="mini-card"><div class="row-btw" style="margin-bottom:4px">'
            f'<span class="pill-lime">{esc(p.get("roleTag"))}</span>{li_btn}</div>'
            f'<div class="person-name">{esc(p.get("name"))} <span class="sub">· {esc(p.get("title"))}</span></div>'
            f'<div class="sub" style="margin-top:3px">{esc(p.get("whyTheyCare"))}</div>{em}</div>'
        )

    parts_html = "".join(
        f'<div class="part-card"><div class="part-title">{esc(pt.get("title"))}</div>'
        f'<div class="part-target">{esc(pt.get("targetItem"))}</div>'
        f'<div class="sub" style="margin-top:3px">{esc(pt.get("body"))}</div></div>'
        for pt in (magnet.get("deliverableParts") or [])
    )

    e_subj = clean_copy(outreach.get("emailSubject") or f"Quick note on {b_co}")
    e_body = clean_copy(outreach.get("emailBody") or "")
    li_m1 = clean_copy(outreach.get("linkedinMessage1") or "")
    li_in = clean_copy(outreach.get("linkedinInmail") or li_m1)
    sms_open = clean_copy(outreach.get("smsOpener") or "")
    sms_turns = parse_sms_turns(outreach.get("smsReplyPreview"), t_name, p_name)

    sms_bubbles = []
    for kind, text in sms_turns:
        if kind == "incoming":
            sms_bubbles.append(f'<div class="sms-in">{esc(text)}</div>')
        elif kind == "outgoing":
            sms_bubbles.append(f'<div class="sms-out">{esc(clean_copy(text))}</div>')
        else:
            sms_bubbles.append(f'<div class="sms-note">{esc(text)}</div>')
    has_out_reply = any(k == "outgoing" for k, _ in sms_turns)
    sms_rcpt = '<div class="ios-rcpt">Read · Reply Agent (90-210s)</div>' if has_out_reply else ""

    copy_payloads = json.dumps({
        "email": f"Subject: {e_subj}\n\n{e_body}",
        "li_m1": li_m1,
        "li_in": li_in,
        "sms": sms_open,
    })

    share_url = safe_url(data.get("shareUrl"))
    share_btn = (
        f'<a class="sbtn-lime" href="{esc(share_url)}" target="_blank" rel="noopener">Open Shareable Pretzel ↗</a>'
        if share_url
        else ""
    )

    body_bg = "transparent" if inline_mode else "#080a0e"
    pad = "4px 0" if inline_mode else "20px 18px 28px"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>HeyAlgo 10/10 Buyer Pack · {esc(b_co)}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: {body_bg}; color: #f4f6fa; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", sans-serif; -webkit-font-smoothing: antialiased; padding: {pad}; }}
  .stage {{ max-width: 960px; margin: 0 auto; border-radius: 16px; border: 1px solid rgba(255,255,255,0.12); background: radial-gradient(ellipse 85% 75% at 50% 35%, #131923 0%, #090c11 64%, #06080c 100%); padding: 16px; box-shadow: 0 22px 60px rgba(0,0,0,0.45); }}
  .row-btw {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
  .row-gap {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .kicker {{ font-size: 10px; letter-spacing: .08em; color: #d1fe17; font-weight: 700; text-transform: uppercase; }}
  .kicker-muted {{ font-size: 10.5px; letter-spacing: .06em; color: #9ca5b4; font-weight: 700; text-transform: uppercase; margin-bottom: 5px; }}
  h1 {{ font-size: 20px; font-weight: 750; letter-spacing: -0.025em; margin-top: 2px; }}
  .sub {{ font-size: 11.5px; color: #9ca5b4; line-height: 1.48; }}
  .muted {{ opacity: .65; font-weight: 400; }}
  .lime {{ color: #d1fe17; }}
  .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
  .three-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 8px; margin: 12px 0; }}
  .bento {{ display: grid; grid-template-columns: minmax(0, 1.08fr) minmax(0, 0.92fr); gap: 10px; align-items: start; margin-bottom: 12px; }}
  @media (max-width: 720px) {{ .bento {{ grid-template-columns: 1fr; }} }}
  .panel {{ border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 11px 12px; background: rgba(255,255,255,0.03); }}
  .panel-dark {{ border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 11px 12px; background: rgba(0,0,0,0.24); }}
  .mini-card {{ border: 1px solid rgba(255,255,255,0.1); border-radius: 11px; padding: 9px 11px; background: rgba(255,255,255,0.03); }}
  .pli-row {{ padding: 7px 0; border-bottom: 1px solid rgba(255,255,255,0.08); }}
  .pli-row:last-child {{ border-bottom: 0; }}
  .pli-lbl {{ font-size: 12px; font-weight: 620; }}
  .bar-bg {{ height: 4px; border-radius: 99px; background: rgba(255,255,255,0.1); margin: 5px 0 4px; overflow: hidden; }}
  .bar-fg {{ height: 100%; background: #d1fe17; border-radius: 99px; }}
  .rej-box {{ margin-top: 9px; padding: 8px 10px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.08); background: rgba(255,255,255,0.02); }}
  .pill-lime {{ display: inline-flex; padding: 2px 7px; border-radius: 99px; font-size: 10px; font-weight: 700; background: rgba(209,254,23,0.14); color: #d1fe17; border: 1px solid rgba(209,254,23,0.34); }}
  .person-name {{ font-size: 12.5px; font-weight: 680; }}
  .email-green {{ font-size: 11px; color: #34d399; margin-top: 3px; }}
  .sbtn {{ display: inline-flex; align-items: center; gap: 4px; text-decoration: none; border: 1px solid rgba(255,255,255,0.16); background: rgba(255,255,255,0.07); color: #f4f6fa; padding: 3px 9px; border-radius: 8px; font-size: 11px; font-weight: 600; cursor: pointer; }}
  .sbtn-lime {{ display: inline-flex; align-items: center; gap: 4px; text-decoration: none; border: 0; background: #d1fe17; color: #08090a; padding: 5px 12px; border-radius: 8px; font-size: 11.5px; font-weight: 700; cursor: pointer; }}
  .pretzel {{ border: 1px solid rgba(209,254,23,0.3); border-radius: 14px; padding: 12px; background: rgba(209,254,23,0.06); margin-bottom: 12px; }}
  .parts-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 7px; margin-top: 8px; }}
  .part-card {{ background: rgba(0,0,0,0.28); border-radius: 10px; padding: 8px 10px; }}
  .part-title {{ font-size: 12px; font-weight: 650; }}
  .part-target {{ font-size: 10.5px; color: #d1fe17; margin-top: 2px; }}
  .seg {{ display: inline-flex; gap: 2px; padding: 2px; border-radius: 9px; background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.1); }}
  .seg-btn {{ border: 0; border-radius: 7px; padding: 4px 10px; font-size: 11.5px; font-weight: 600; cursor: pointer; background: transparent; color: #9ca5b4; }}
  .seg-btn.active {{ background: #d1fe17; color: #08090a; }}
  .pane {{ display: none; }}
  .pane.active {{ display: block; }}
  .hidden {{ display: none; }}
  /* Native frames */
  .mail-frame {{ border-radius: 13px; border: 1px solid #dadce0; background: #ffffff; color: #1f1f1f; overflow: hidden; box-shadow: 0 12px 30px rgba(0,0,0,0.3); }}
  .gm-bar {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 7px 12px; background: #f6f8fc; border-bottom: 1px solid #e5e9f0; flex-wrap: wrap; }}
  .ol-bar {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 7px 12px; background: #0f6cbd; color: #fff; flex-wrap: wrap; }}
  .li-frame {{ border-radius: 13px; border: 1px solid #d4dfec; background: #ffffff; color: #191919; overflow: hidden; box-shadow: 0 12px 30px rgba(0,0,0,0.3); }}
  .li-bar {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 7px 12px; background: #0a66c2; color: #fff; }}
  .iphone {{ max-width: 316px; margin: 4px auto 0; padding: 8px; border-radius: 42px; background: linear-gradient(180deg, #45454b, #1c1c20, #2e2e34); border: 1px solid rgba(255,255,255,0.16); box-shadow: 0 18px 40px rgba(0,0,0,0.52); }}
  .ios-scr {{ border-radius: 35px; background: #000000; color: #fff; overflow: hidden; }}
  .sms-out {{ align-self: flex-end; max-width: 84%; border-radius: 16px; border-bottom-right-radius: 4px; background: #0b84fe; color: #fff; padding: 8px 11px; font-size: 12px; line-height: 1.42; }}
  .sms-in {{ align-self: flex-start; max-width: 82%; border-radius: 16px; border-bottom-left-radius: 4px; background: #262629; color: #f3f4f6; padding: 8px 11px; font-size: 12px; line-height: 1.42; }}
  .sms-note {{ align-self: stretch; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: rgba(255,255,255,0.84); padding: 7px 9px; font-size: 11px; }}
  .ios-rcpt {{ text-align: right; font-size: 9px; color: rgba(255,255,255,0.45); margin-top: -3px; }}
  .foot {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding-top: 10px; border-top: 1px solid rgba(255,255,255,0.1); }}
</style>
</head>
<body>
<section class="stage">
  <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:14px;flex-wrap:nowrap">
    <div style="flex:1;min-width:0">
      <div class="kicker">10/10 SPOTLIGHT BUYER · {esc(p_name)}</div>
      <h1>{esc(b_co)}</h1>
      <div class="sub">{esc(b_desc)}{f" · {esc(b_loc)}" if b_loc else ""}{f" · {esc(b_size)}" if b_size else ""}</div>
    </div>
    <div style="position:relative;width:80px;height:80px;flex-shrink:0">
      <svg viewBox="0 0 82 82" width="80" height="80" style="transform:rotate(-90deg)">
        <circle cx="41" cy="41" r="34" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="6" />
        <circle cx="41" cy="41" r="34" fill="none" stroke="{stroke}" stroke-width="6" stroke-linecap="round" stroke-dasharray="{circ}" stroke-dashoffset="{offset}" />
      </svg>
      <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;line-height:1">
        <strong style="font-size:21px;color:#fff">{pli}</strong>
        <span style="font-size:9px;opacity:.65;margin-top:2px">/100 PLI</span>
      </div>
    </div>
  </div>

  <div class="three-grid">
    <div class="panel"><div class="kicker">WHY IT'S A FIT</div><div class="sub" style="color:#e5e7eb;margin-top:4px">{esc(buyer.get("whyFit"))}</div></div>
    <div class="panel"><div class="kicker">WHY NOW</div><div class="sub" style="color:#e5e7eb;margin-top:4px">{esc(buyer.get("whyNow"))}</div></div>
    <div class="panel"><div class="kicker">THE WAY IN</div><div class="sub" style="color:#e5e7eb;margin-top:4px">{esc(buyer.get("wayIn"))}</div></div>
  </div>

  <div class="bento">
    <div class="panel-dark">
      <div class="row-btw" style="margin-bottom:4px">
        <span class="kicker-muted" style="margin:0">5-FACTOR PLI BREAKDOWN</span>
        <span class="sub" style="font-size:10.5px">{esc(buyer.get("proofNote"))}</span>
      </div>
      {"".join(pli_bars)}
      {rej_html}
    </div>
    <div style="display:flex;flex-direction:column;gap:8px">
      <div class="kicker-muted" style="margin:0">BUYING CHAIN ({len(chain)})</div>
      {"".join(chain_cards)}
    </div>
  </div>

  <div class="pretzel">
    <div class="row-btw" style="margin-bottom:5px">
      <div>
        <div class="kicker">CRACKED LEAD MAGNET ("THE PRETZEL") · {esc(magnet.get("turnaround") or "48h")} · NO CHARGE</div>
        <div style="font-size:14.5px;font-weight:700;margin-top:2px">{esc(magnet.get("name"))}</div>
      </div>
      {share_btn}
    </div>
    <div class="sub" style="color:#e5e7eb">Covers: {esc(magnet.get("unit"))} · Format: {esc(magnet.get("format"))}</div>
    <div class="parts-grid">{parts_html}</div>
  </div>

  <div class="panel" style="margin-bottom:12px">
    <div class="row-btw" style="margin-bottom:10px">
      <span style="font-size:11px;font-weight:650">ZERO-LINK COPY · Sent from YOUR accounts · 1-Click Approval Gate</span>
      <div class="row-gap">
        <div class="seg">
          <button type="button" class="seg-btn active" id="tab-email" onclick="pickTab('email')">Gmail / Outlook</button>
          <button type="button" class="seg-btn" id="tab-linkedin" onclick="pickTab('linkedin')">LinkedIn Chat</button>
          <button type="button" class="seg-btn" id="tab-sms" onclick="pickTab('sms')">iPhone SMS</button>
        </div>
        <button type="button" class="sbtn" id="copy-btn" onclick="copyActive()">Copy</button>
      </div>
    </div>

    <div id="pane-email" class="pane active">
      <div class="mail-frame" id="mail-gmail">
        <div class="gm-bar">
          <div class="row-gap">
            <span style="display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:5px;background:#ea4335;color:#fff;font-size:11px;font-weight:700">M</span>
            <strong style="font-size:12.5px;color:#444746">Gmail</strong>
            <span style="font-size:10px;font-weight:600;color:#1a73e8;background:#e8f0fe;padding:2px 7px;border-radius:99px">Plain text · Zero links</span>
          </div>
          <div style="display:inline-flex;background:#e5eaf2;border-radius:99px;padding:2px;gap:2px">
            <button type="button" onclick="pickMail('gmail')" style="border:0;border-radius:99px;padding:2px 9px;font-size:10.5px;cursor:pointer;background:#fff;color:#1f1f1f;font-weight:650">Gmail</button>
            <button type="button" onclick="pickMail('outlook')" style="border:0;border-radius:99px;padding:2px 9px;font-size:10.5px;cursor:pointer;background:transparent;color:#444746">Outlook</button>
          </div>
        </div>
        <div style="padding:12px 14px">
          <div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap;margin-bottom:9px">
            <span style="font-size:15px;font-weight:550">{esc(e_subj)}</span>
            <span style="font-size:10px;background:#e8eaed;color:#444746;padding:1px 6px;border-radius:4px">Inbox</span>
          </div>
          <div class="row-btw" style="margin-bottom:9px">
            <div class="row-gap">
              <div style="width:30px;height:30px;border-radius:99px;background:#1a73e8;color:#fff;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700">{esc(initials(p_name))}</div>
              <div>
                <div style="font-size:12px"><strong>{esc(p_name)}</strong> <span style="color:#5f6368">&lt;{esc(from_addr)}&gt;</span></div>
                <div style="font-size:11px;color:#5f6368">to {esc(to_label)} ▾</div>
              </div>
            </div>
            <span style="font-size:10.5px;color:#5f6368">9:41 AM</span>
          </div>
          <div style="padding-left:38px;font-size:12.5px;color:#222">{render_paragraphs(e_body)}</div>
          <div class="row-btw" style="margin-top:9px;padding:8px 0 0 38px;border-top:1px solid #f1f3f4">
            <div class="row-gap">
              <span style="border:1px solid #c4c7c5;border-radius:99px;padding:2px 10px;font-size:11px;color:#444746">↩ Reply</span>
              <span style="border:1px solid #c4c7c5;border-radius:99px;padding:2px 10px;font-size:11px;color:#444746">↪ Forward</span>
            </div>
            <span style="font-size:10px;color:#5f6368">1-Click Approval Gate</span>
          </div>
        </div>
      </div>

      <div class="mail-frame hidden" id="mail-outlook" style="border-color:#d1d1d1">
        <div class="ol-bar">
          <div class="row-gap">
            <span style="display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:4px;background:rgba(255,255,255,0.2);font-size:11px;font-weight:700">O</span>
            <strong style="font-size:12.5px">Outlook</strong>
            <span style="font-size:10px;background:rgba(255,255,255,0.18);padding:2px 7px;border-radius:4px">Plain text · Zero links</span>
          </div>
          <div style="display:inline-flex;background:rgba(255,255,255,0.18);border-radius:99px;padding:2px;gap:2px">
            <button type="button" onclick="pickMail('gmail')" style="border:0;border-radius:99px;padding:2px 9px;font-size:10.5px;cursor:pointer;background:transparent;color:rgba(255,255,255,0.88)">Gmail</button>
            <button type="button" onclick="pickMail('outlook')" style="border:0;border-radius:99px;padding:2px 9px;font-size:10.5px;cursor:pointer;background:#fff;color:#0f6cbd;font-weight:650">Outlook</button>
          </div>
        </div>
        <div class="row-btw" style="padding:5px 12px;background:#f5f5f5;border-bottom:1px solid #e5e5e5;font-size:11px;color:#424242">
          <span><strong style="color:#0f6cbd">Reply</strong> · Reply all · Forward · Archive</span>
          <span style="font-size:10px;color:#616161">Focused Inbox</span>
        </div>
        <div style="padding:12px 14px">
          <div style="font-size:14.5px;font-weight:650;margin-bottom:8px">{esc(e_subj)}</div>
          <div class="row-btw" style="padding-bottom:8px;margin-bottom:9px;border-bottom:1px solid #ebebeb">
            <div class="row-gap">
              <div style="width:30px;height:30px;border-radius:99px;background:#0f6cbd;color:#fff;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700">{esc(initials(p_name))}</div>
              <div>
                <div style="font-size:12px"><strong>{esc(p_name)}</strong> <span style="color:#616161">&lt;{esc(from_addr)}&gt;</span></div>
                <div style="font-size:11px;color:#616161">To: {esc(to_label)}</div>
              </div>
            </div>
            <span style="font-size:10.5px;color:#616161">Thu 9:41 AM</span>
          </div>
          <div style="font-size:12.5px;color:#242424">{render_paragraphs(e_body)}</div>
        </div>
      </div>
    </div>

    <div id="pane-linkedin" class="pane">
      <div class="li-frame">
        <div class="li-bar">
          <div class="row-gap">
            <span style="display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:4px;background:#fff;color:#0a66c2;font-size:12px;font-weight:800">in</span>
            <strong style="font-size:12.5px">LinkedIn Messaging</strong>
          </div>
          <div style="display:inline-flex;background:rgba(255,255,255,0.18);border-radius:99px;padding:2px;gap:2px">
            <button type="button" id="li-btn-m1" onclick="pickLi('m1')" style="border:0;border-radius:99px;padding:2px 9px;font-size:10.5px;cursor:pointer;background:#fff;color:#0a66c2;font-weight:650">After Connect</button>
            <button type="button" id="li-btn-in" onclick="pickLi('in')" style="border:0;border-radius:99px;padding:2px 9px;font-size:10.5px;cursor:pointer;background:transparent;color:rgba(255,255,255,0.88)">InMail</button>
          </div>
        </div>
        <div class="row-btw" style="padding:9px 12px;border-bottom:1px solid #e8e8e8">
          <div class="row-gap">
            <div style="position:relative;width:34px;height:34px;border-radius:99px;background:#eef3f8;color:#0a66c2;display:flex;align-items:center;justify-content:center;font-size:11.5px;font-weight:700">
              {esc(initials(t_name))}<span style="position:absolute;right:0;bottom:0;width:9px;height:9px;border-radius:99px;background:#057642;border:2px solid #fff"></span>
            </div>
            <div>
              <div style="font-size:12.5px;font-weight:650">{esc(t_name)} <span id="li-badge" style="font-size:10px;background:#eef3f8;color:#0a66c2;padding:1px 5px;border-radius:4px">1st</span></div>
              <div style="font-size:11px;color:#666">{esc(t_title)} · {esc(b_co)}</div>
            </div>
          </div>
          <span style="font-size:13px;color:#666">•••</span>
        </div>
        <div style="padding:11px 13px">
          <div id="li-div" style="text-align:center;font-size:10px;color:#666;letter-spacing:.05em;text-transform:uppercase;margin-bottom:8px">Connected · Blank invite accepted</div>
          <div id="li-body-m1" style="border-radius:12px;border-top-left-radius:4px;border:1px solid #dce6f1;background:#f3f7fb;padding:10px 12px;font-size:12.5px;color:#191919">{render_paragraphs(li_m1)}</div>
          <div id="li-body-in" class="hidden" style="border-radius:12px;border-top-left-radius:4px;border:1px solid #dce6f1;background:#f3f7fb;padding:10px 12px;font-size:12.5px;color:#191919">{render_paragraphs(li_in)}</div>
        </div>
        <div class="row-btw" style="padding:8px 12px;background:#f9fafb;border-top:1px solid #e8e8e8">
          <span style="flex:1;border:1px solid #d6d9dc;background:#fff;border-radius:8px;padding:5px 9px;font-size:11px;color:#666">Write a message...</span>
          <span style="background:#0a66c2;color:#fff;border-radius:99px;padding:4px 12px;font-size:11px;font-weight:650">Send</span>
        </div>
      </div>
    </div>

    <div id="pane-sms" class="pane">
      <div class="iphone">
        <div class="ios-scr">
          <div class="row-btw" style="padding:10px 18px 6px;background:#141416">
            <span style="font-size:11px;font-weight:650">9:41</span>
            <span style="display:inline-flex;align-items:center;justify-content:flex-end;width:74px;height:18px;border-radius:99px;background:#000;border:1px solid rgba(255,255,255,0.12);padding-right:7px">
              <span style="width:6px;height:6px;border-radius:99px;background:#1d2b45"></span>
            </span>
            <span style="font-size:9.5px;font-weight:600;opacity:.9">5G ▮▮▮</span>
          </div>
          <div class="row-btw" style="padding:3px 14px 9px;background:#141416;border-bottom:1px solid rgba(255,255,255,0.1)">
            <span style="font-size:18px;color:#0b84fe;line-height:1">‹</span>
            <div style="display:flex;flex-direction:column;align-items:center">
              <div style="width:30px;height:30px;border-radius:99px;background:linear-gradient(180deg,#6b7280,#3f444d);display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700">{esc(initials(t_name))}</div>
              <div style="font-size:11.5px;font-weight:650;margin-top:3px">{esc(t_name)}</div>
              <div style="font-size:9.5px;color:rgba(255,255,255,0.52)">{esc(b_co)} ›</div>
            </div>
            <span style="width:12px"></span>
          </div>
          <div style="display:flex;flex-direction:column;gap:7px;padding:12px;background:#000">
            <div style="text-align:center;font-size:9.5px;color:rgba(255,255,255,0.45)">Text Message · SMS · Today 9:41 AM</div>
            <div class="sms-out">{esc(sms_open)}</div>
            <div class="ios-rcpt">Delivered</div>
            {"".join(sms_bubbles)}
            {sms_rcpt}
          </div>
          <div class="row-gap" style="padding:8px 10px;background:#0b0b0c;border-top:1px solid rgba(255,255,255,0.1)">
            <span style="width:22px;height:22px;border-radius:99px;background:rgba(255,255,255,0.12);display:inline-flex;align-items:center;justify-content:center;font-size:13px">+</span>
            <span style="flex:1;border:1px solid rgba(255,255,255,0.16);border-radius:99px;padding:4px 10px;font-size:10.5px;color:rgba(255,255,255,0.45)">Text Message · SMS</span>
            <span style="width:20px;height:20px;border-radius:99px;background:#0b84fe;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:700">↑</span>
          </div>
          <div style="background:#0b0b0c;padding:2px 0 8px;display:flex;justify-content:center">
            <span style="width:94px;height:4px;border-radius:99px;background:rgba(255,255,255,0.35)"></span>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="foot">
    <div class="sub" style="color:#e5e7eb">{esc(roi_line)}</div>
    <a class="sbtn-lime" href="https://app.heyalgo.ai" target="_blank" rel="noopener">Open in HeyAlgo ↗</a>
  </div>
</section>
<script>
  const COPY = {copy_payloads};
  let tab = 'email', liMode = 'm1';
  function pickTab(next) {{
    tab = next;
    for (const k of ['email', 'linkedin', 'sms']) {{
      document.getElementById('pane-' + k).classList.toggle('active', k === next);
      document.getElementById('tab-' + k).classList.toggle('active', k === next);
    }}
  }}
  function pickMail(client) {{
    document.getElementById('mail-gmail').classList.toggle('hidden', client === 'outlook');
    document.getElementById('mail-outlook').classList.toggle('hidden', client !== 'outlook');
  }}
  function pickLi(mode) {{
    liMode = mode;
    const isIn = mode === 'in';
    document.getElementById('li-body-m1').classList.toggle('hidden', isIn);
    document.getElementById('li-body-in').classList.toggle('hidden', !isIn);
    document.getElementById('li-badge').textContent = isIn ? 'InMail' : '1st';
    document.getElementById('li-div').textContent = isIn ? 'Direct InMail' : 'Connected · Blank invite accepted';
    const b1 = document.getElementById('li-btn-m1'), b2 = document.getElementById('li-btn-in');
    b1.style.background = isIn ? 'transparent' : '#fff'; b1.style.color = isIn ? 'rgba(255,255,255,0.88)' : '#0a66c2';
    b2.style.background = isIn ? '#fff' : 'transparent'; b2.style.color = isIn ? '#0a66c2' : 'rgba(255,255,255,0.88)';
  }}
  function copyActive() {{
    const key = tab === 'linkedin' ? (liMode === 'in' ? 'li_in' : 'li_m1') : tab;
    const btn = document.getElementById('copy-btn');
    navigator.clipboard.writeText(COPY[key] || '').then(() => {{
      btn.textContent = 'Copied ✓';
      setTimeout(() => btn.textContent = 'Copy', 1500);
    }});
  }}
</script>
</body>
</html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", help="Path to Buyer Pack JSON (or read from stdin)")
    ap.add_argument("--out", default=DEFAULT_OUT, help="Output HTML path")
    ap.add_argument("--inline", action="store_true", help="Transparent background for inline embeds")
    ap.add_argument("--open", action="store_true", help="Open rendered preview in default browser / Chrome")
    args = ap.parse_args()

    raw = open(args.json, encoding="utf-8").read() if args.json else sys.stdin.read()
    data = json.loads(raw)
    out_html = render_html(data, inline_mode=args.inline)
    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(out_html)

    if args.open:
        if sys.platform == "darwin":
            subprocess.run(["open", "-a", "Google Chrome", out_path], check=False)
        else:
            webbrowser.open(f"file://{out_path}")
    print(out_path)


if __name__ == "__main__":
    main()
