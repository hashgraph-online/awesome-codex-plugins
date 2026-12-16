# -*- coding: utf-8 -*-
"""Cevrimdisi Microsoft Word (.docx) Degisiklikleri Izle (Track Changes / Redline) ve Yorum Balonu araci.

Yalniz Python standart kutuphanelerini (difflib, json, os, re, sys, zipfile, xml.etree.ElementTree, datetime)
kullanir; aga baglanmaz, dis paket gerektirmez.

Kullanim:
  1) Mevcut bir .docx sozlesmeye Track Changes (<w:del>/<w:ins>) ve yorum balonu (<w:comment>) islemek:
       python docx_redline.py girdi.docx revizeler.json cikti-redline.docx

  2) Sohbette yapistirilan sozlesme maddelerinden sifirdan Track Changes'li .docx uretmek:
       python docx_redline.py --yeni-docx revizeler.json cikti-redline.docx

revizeler.json bicimi (liste veya {"baslik": "...", "yazar": "...", "maddeler": [...]}):
  [
    {
      "hedef": "Mevcut sozlesmedeki eski madde veya paragraf metni",
      "yeni": "Revize edilmis temiz madde metni",
      "yorum": "[KIRMIZI - TBK m. 346] Kira bedelinin gecikmesi halinde muacceliyet ve cezai sart gecersizdir."
    }
  ]
"""
import copy
import datetime
import difflib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_NS = "http://www.w3.org/XML/1998/namespace"

COMMENTS_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
COMMENTS_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"

ET.register_namespace("w", W_NS)
ET.register_namespace("r", R_NS)


def qn(ns, tag):
    return "{%s}%s" % (ns, tag)


def iso_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def initials_of(author):
    parts = [p for p in re.split(r"\s+", author.strip()) if p]
    return "".join(p[0].upper() for p in parts[:3]) or "HI"


def normalize_ws(s):
    s = s.replace("\u00a0", " ").replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", s).strip()


def tokenize_words(s):
    """Kelime ve bosluk sinirlarini koruyarak diff token listesi uretir."""
    return [t for t in re.split(r"(\s+)", s) if t != ""]


def make_run(text, rpr=None, deleted=False):
    r = ET.Element(qn(W_NS, "r"))
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    t_tag = "delText" if deleted else "t"
    t = ET.SubElement(r, qn(W_NS, t_tag))
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        t.set(qn(XML_NS, "space"), "preserve")
    t.text = text
    return r


def build_diff_elements(old_text, new_text, rpr, author, date_str, next_id_fn):
    """old_text -> new_text kelime bazli OOXML <w:r>, <w:del>, <w:ins> listesi dondurur."""
    if old_text == new_text:
        return [make_run(old_text, rpr=rpr, deleted=False)] if old_text else []

    a = tokenize_words(old_text)
    b = tokenize_words(new_text)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    elems = []

    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            seg = "".join(a[i1:i2])
            if seg:
                elems.append(make_run(seg, rpr=rpr, deleted=False))
        elif op in ("delete", "replace"):
            del_seg = "".join(a[i1:i2])
            if del_seg:
                d_el = ET.Element(qn(W_NS, "del"), {
                    qn(W_NS, "id"): str(next_id_fn()),
                    qn(W_NS, "author"): author,
                    qn(W_NS, "date"): date_str,
                })
                d_el.append(make_run(del_seg, rpr=rpr, deleted=True))
                elems.append(d_el)
            if op == "replace":
                ins_seg = "".join(b[j1:j2])
                if ins_seg:
                    i_el = ET.Element(qn(W_NS, "ins"), {
                        qn(W_NS, "id"): str(next_id_fn()),
                        qn(W_NS, "author"): author,
                        qn(W_NS, "date"): date_str,
                    })
                    i_el.append(make_run(ins_seg, rpr=rpr, deleted=False))
                    elems.append(i_el)
        elif op == "insert":
            ins_seg = "".join(b[j1:j2])
            if ins_seg:
                i_el = ET.Element(qn(W_NS, "ins"), {
                    qn(W_NS, "id"): str(next_id_fn()),
                    qn(W_NS, "author"): author,
                    qn(W_NS, "date"): date_str,
                })
                i_el.append(make_run(ins_seg, rpr=rpr, deleted=False))
                elems.append(i_el)
    return elems


def load_spec(json_path):
    raw = json.load(open(json_path, encoding="utf-8"))
    if isinstance(raw, list):
        return {"baslik": "SÖZLEŞME REVİZYON TASLAĞI", "yazar": "Hukuk İncelemesi", "maddeler": raw}
    return {
        "baslik": raw.get("baslik") or "SÖZLEŞME REVİZYON TASLAĞI",
        "yazar": raw.get("yazar") or "Hukuk İncelemesi",
        "maddeler": raw.get("maddeler") or raw.get("edits") or [],
    }


def paragraph_text(p_el):
    return "".join((t.text or "") for t in p_el.iter(qn(W_NS, "t")))


def first_rpr(p_el):
    for r in p_el.findall(qn(W_NS, "r")):
        rpr = r.find(qn(W_NS, "rPr"))
        if rpr is not None:
            return copy.deepcopy(rpr)
    return None


def max_existing_id(xml_bytes_list):
    mx = 0
    for b in xml_bytes_list:
        if not b:
            continue
        for m in re.finditer(rb'w:id="(\d+)"', b):
            v = int(m.group(1))
            if v > mx:
                mx = v
    return mx


def ensure_comments_wiring(entries, new_comments):
    """word/comments.xml, [Content_Types].xml ve word/_rels/document.xml.rels dosyalarini gunceller."""
    if not new_comments:
        return

    # 1) word/comments.xml
    if "word/comments.xml" in entries:
        c_root = ET.fromstring(entries["word/comments.xml"])
    else:
        c_root = ET.Element(qn(W_NS, "comments"))

    for cid, author, date_str, text in new_comments:
        cm = ET.SubElement(c_root, qn(W_NS, "comment"), {
            qn(W_NS, "id"): str(cid),
            qn(W_NS, "author"): author,
            qn(W_NS, "date"): date_str,
            qn(W_NS, "initials"): initials_of(author),
        })
        for line in str(text).split("\n"):
            cp = ET.SubElement(cm, qn(W_NS, "p"))
            cp.append(make_run(line, rpr=None, deleted=False))

    entries["word/comments.xml"] = ET.tostring(c_root, encoding="utf-8", xml_declaration=True)

    # 2) [Content_Types].xml
    if "[Content_Types].xml" in entries:
        ET.register_namespace("", CT_NS)
        ct_root = ET.fromstring(entries["[Content_Types].xml"])
        has_override = any(
            el.attrib.get("PartName") == "/word/comments.xml"
            for el in ct_root.findall(qn(CT_NS, "Override"))
        )
        if not has_override:
            ET.SubElement(ct_root, qn(CT_NS, "Override"), {
                "PartName": "/word/comments.xml",
                "ContentType": COMMENTS_CONTENT_TYPE,
            })
        entries["[Content_Types].xml"] = ET.tostring(ct_root, encoding="utf-8", xml_declaration=True)

    # 3) word/_rels/document.xml.rels
    rels_key = "word/_rels/document.xml.rels"
    ET.register_namespace("", PKG_REL_NS)
    if rels_key in entries:
        r_root = ET.fromstring(entries[rels_key])
    else:
        r_root = ET.Element(qn(PKG_REL_NS, "Relationships"))

    has_rel = any(
        el.attrib.get("Type") == COMMENTS_REL_TYPE
        for el in r_root.findall(qn(PKG_REL_NS, "Relationship"))
    )
    if not has_rel:
        used_ids = {el.attrib.get("Id", "") for el in r_root.findall(qn(PKG_REL_NS, "Relationship"))}
        idx = 1
        while ("rIdImz%d" % idx) in used_ids:
            idx += 1
        ET.SubElement(r_root, qn(PKG_REL_NS, "Relationship"), {
            "Id": "rIdImz%d" % idx,
            "Type": COMMENTS_REL_TYPE,
            "Target": "comments.xml",
        })
    entries[rels_key] = ET.tostring(r_root, encoding="utf-8", xml_declaration=True)


def enable_track_revisions(entries):
    """word/settings.xml icinde <w:trackRevisions/> bayragini etkinlestirir."""
    key = "word/settings.xml"
    if key in entries:
        s_root = ET.fromstring(entries[key])
    else:
        s_root = ET.Element(qn(W_NS, "settings"))
    if s_root.find(qn(W_NS, "trackRevisions")) is None:
        ET.SubElement(s_root, qn(W_NS, "trackRevisions"))
    entries[key] = ET.tostring(s_root, encoding="utf-8", xml_declaration=True)


def create_minimal_docx_entries(title, paragraphs_text):
    """Sifirdan standart, gecerli bir .docx ZIP girdi sozlugu uretir."""
    default_rpr = ET.Element(qn(W_NS, "rPr"))
    ET.SubElement(default_rpr, qn(W_NS, "rFonts"), {
        qn(W_NS, "ascii"): "Times New Roman",
        qn(W_NS, "hAnsi"): "Times New Roman",
        qn(W_NS, "cs"): "Times New Roman",
    })
    ET.SubElement(default_rpr, qn(W_NS, "sz"), {qn(W_NS, "val"): "24"})

    doc = ET.Element(qn(W_NS, "document"))
    body = ET.SubElement(doc, qn(W_NS, "body"))

    if title:
        hp = ET.SubElement(body, qn(W_NS, "p"))
        hppr = ET.SubElement(hp, qn(W_NS, "pPr"))
        ET.SubElement(hppr, qn(W_NS, "jc"), {qn(W_NS, "val"): "center"})
        hrpr = copy.deepcopy(default_rpr)
        ET.SubElement(hrpr, qn(W_NS, "b"))
        hp.append(make_run(title, rpr=hrpr, deleted=False))

    for ptxt in paragraphs_text:
        p = ET.SubElement(body, qn(W_NS, "p"))
        ppr = ET.SubElement(p, qn(W_NS, "pPr"))
        ET.SubElement(ppr, qn(W_NS, "jc"), {qn(W_NS, "val"): "both"})
        p.append(make_run(ptxt, rpr=default_rpr, deleted=False))

    sect = ET.SubElement(body, qn(W_NS, "sectPr"))
    ET.SubElement(sect, qn(W_NS, "pgSz"), {qn(W_NS, "w"): "11906", qn(W_NS, "h"): "16838"})
    ET.SubElement(sect, qn(W_NS, "pgMar"), {
        qn(W_NS, "top"): "1440", qn(W_NS, "right"): "1440",
        qn(W_NS, "bottom"): "1440", qn(W_NS, "left"): "1440",
    })

    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
        '</Types>'
    ).encode("utf-8")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    ).encode("utf-8")

    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
        '</Relationships>'
    ).encode("utf-8")

    settings_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:trackRevisions/>'
        '</w:settings>'
    ).encode("utf-8")

    return {
        "[Content_Types].xml": ct_xml,
        "_rels/.rels": root_rels,
        "word/_rels/document.xml.rels": doc_rels,
        "word/settings.xml": settings_xml,
        "word/document.xml": ET.tostring(doc, encoding="utf-8", xml_declaration=True),
    }


def apply_redlines_to_entries(entries, spec):
    default_author = spec["yazar"]
    edits = spec["maddeler"]
    date_str = iso_now()

    cur_id = max_existing_id([entries.get("word/document.xml"), entries.get("word/comments.xml")])

    def next_id():
        nonlocal cur_id
        cur_id += 1
        return cur_id

    ET.register_namespace("w", W_NS)
    ET.register_namespace("r", R_NS)
    doc_root = ET.fromstring(entries["word/document.xml"])
    paragraphs = list(doc_root.iter(qn(W_NS, "p")))

    applied = 0
    unmatched = []
    new_comments = []

    for item in edits:
        hedef = (item.get("hedef") or item.get("eski") or "").strip()
        yeni = item.get("yeni")
        if yeni is None:
            yeni = ""
        yorum = (item.get("yorum") or "").strip()
        author = (item.get("yazar") or default_author).strip()
        if not hedef:
            continue

        norm_hedef = normalize_ws(hedef)
        matched_p = None
        exact_idx = -1

        for p in paragraphs:
            ptxt = paragraph_text(p)
            if hedef in ptxt:
                matched_p = p
                exact_idx = ptxt.find(hedef)
                break

        if matched_p is None:
            for p in paragraphs:
                if norm_hedef and norm_hedef in normalize_ws(paragraph_text(p)):
                    matched_p = p
                    exact_idx = -1
                    break

        if matched_p is None:
            unmatched.append(hedef[:80])
            continue

        ptxt = paragraph_text(matched_p)
        ppr = matched_p.find(qn(W_NS, "pPr"))
        ppr_copy = copy.deepcopy(ppr) if ppr is not None else None
        rpr = first_rpr(matched_p)

        if exact_idx >= 0:
            prefix = ptxt[:exact_idx]
            target_span = ptxt[exact_idx:exact_idx + len(hedef)]
            suffix = ptxt[exact_idx + len(hedef):]
        else:
            prefix = ""
            target_span = ptxt
            suffix = ""

        # Paragraf icerigini yeniden kur (pPr korunur)
        for ch in list(matched_p):
            matched_p.remove(ch)
        if ppr_copy is not None:
            matched_p.append(ppr_copy)

        if prefix:
            matched_p.append(make_run(prefix, rpr=rpr, deleted=False))

        cid = None
        if yorum:
            cid = next_id()
            matched_p.append(ET.Element(qn(W_NS, "commentRangeStart"), {qn(W_NS, "id"): str(cid)}))
            new_comments.append((cid, author, date_str, yorum))

        for el in build_diff_elements(target_span, yeni, rpr, author, date_str, next_id):
            matched_p.append(el)

        if cid is not None:
            matched_p.append(ET.Element(qn(W_NS, "commentRangeEnd"), {qn(W_NS, "id"): str(cid)}))
            cref_r = ET.Element(qn(W_NS, "r"))
            ET.SubElement(cref_r, qn(W_NS, "commentReference"), {qn(W_NS, "id"): str(cid)})
            matched_p.append(cref_r)

        if suffix:
            matched_p.append(make_run(suffix, rpr=rpr, deleted=False))

        applied += 1

    entries["word/document.xml"] = ET.tostring(doc_root, encoding="utf-8", xml_declaration=True)
    ensure_comments_wiring(entries, new_comments)
    enable_track_revisions(entries)
    return applied, len(new_comments), unmatched


def write_docx(entries, out_path):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries.items():
            z.writestr(name, data)


def main(argv):
    if len(argv) < 4:
        sys.stderr.write(
            "Kullanim:\n"
            "  python docx_redline.py girdi.docx revizeler.json cikti-redline.docx\n"
            "  python docx_redline.py --yeni-docx revizeler.json cikti-redline.docx\n"
        )
        return 2

    mode = argv[1]
    spec_path = argv[2]
    out_path = argv[3]
    spec = load_spec(spec_path)

    if mode == "--yeni-docx":
        base_paragraphs = [
            (m.get("hedef") or m.get("eski") or m.get("yeni") or "").strip()
            for m in spec["maddeler"]
            if (m.get("hedef") or m.get("eski") or m.get("yeni"))
        ]
        entries = create_minimal_docx_entries(spec["baslik"], base_paragraphs)
    else:
        with zipfile.ZipFile(mode, "r") as zin:
            entries = {name: zin.read(name) for name in zin.namelist()}

    applied, comment_count, unmatched = apply_redlines_to_entries(entries, spec)
    write_docx(entries, out_path)
    print(
        "OK %s | %d madde revize edildi (Track Changes), %d yorum balonu eklendi, %d bayt"
        % (os.path.basename(out_path), applied, comment_count, os.path.getsize(out_path))
    )
    if unmatched:
        print("UYARI eslesmeyen hedef sayisi (%d): %s" % (len(unmatched), "; ".join(unmatched)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
