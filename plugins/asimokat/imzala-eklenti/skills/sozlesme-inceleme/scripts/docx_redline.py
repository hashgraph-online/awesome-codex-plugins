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
  "hedef" tek paragrafin icinde gecmelidir; paragrafin bir parcasi da olabilir.
  "yeni" bos metin ("") ise hedef silinir; "yeni" hic yazilmazsa metne dokunulmaz, yalniz yorum eklenir.

Paragrafin bicimi, koprusu, dipnotu ve baskasinin onceki degisiklikleri korunur.
Cikis kodu: 0 hepsi uygulandi, 1 uygulanamayan madde var ya da dosya okunamadi, 2 kullanim hatasi.
"""
import copy
import datetime
import difflib
import io
import json
import os
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_NS = "http://www.w3.org/XML/1998/namespace"

MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"

DOCUMENT_REL_TYPE = R_NS + "/officeDocument"
COMMENTS_REL_TYPE = R_NS + "/comments"
SETTINGS_REL_TYPE = R_NS + "/settings"
WML_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.%s+xml"

# CT_Settings semasinda <w:trackRevisions> ogesinden once gelen ogeler
SETTINGS_BEFORE_TRACK = (
    "writeProtection view zoom removePersonalInformation removeDateAndTime doNotDisplayPageBoundaries "
    "displayBackgroundShape printPostScriptOverText printFractionalCharacterWidth printFormsData "
    "embedTrueTypeFonts embedSystemFonts saveSubsetFonts saveFormsData mirrorMargins alignBordersAndEdges "
    "bordersDoNotSurroundHeader bordersDoNotSurroundFooter gutterAtTop hideSpellingErrors "
    "hideGrammaticalErrors activeWritingStyle proofState formsDesign attachedTemplate linkStyles "
    "stylePaneFormatFilter stylePaneSortMethod documentType mailMerge revisionView"
).split()

# Paragraf icinde metin tasiyan <w:r> ogelerinin bulunabilecegi kapsayicilar (<w:del> bilerek yok)
RUN_CONTAINERS = ("hyperlink", "ins", "moveTo", "smartTag", "sdt", "sdtContent", "customXml", "fldSimple")

# Bu aracin ayni paragrafa daha once dokundugu yer; hicbir hedefle eslesmez
BARRIER = "\ue000"


def qn(ns, tag):
    return "{%s}%s" % (ns, tag)


W_P, W_R, W_T = qn(W_NS, "p"), qn(W_NS, "r"), qn(W_NS, "t")
W_TAB, W_BR, W_RPR, W_PPR = qn(W_NS, "tab"), qn(W_NS, "br"), qn(W_NS, "rPr"), qn(W_NS, "pPr")
W_INS, W_DEL, W_ID = qn(W_NS, "ins"), qn(W_NS, "del"), qn(W_NS, "id")


def parse_part(data):
    """(kok oge, {onek: ad alani}) dondurur; onekler yeniden yazarken korunur."""
    prefixes = {}
    for _, (prefix, uri) in ET.iterparse(io.BytesIO(data), events=("start-ns",)):
        prefixes.setdefault(prefix or "", uri)
    return ET.fromstring(data), prefixes


def serialize_part(root, prefixes):
    """ElementTree kullanilmayan ad alani tanimlarini atar; Word ise mc:Ignorable icinde adi gecen
    her onekin tanimli olmasini ister. Eksik kalan tanimlar kok ogeye geri yazilir."""
    for prefix, uri in prefixes.items():
        if not re.match(r"ns\d+$", prefix):
            ET.register_namespace(prefix, uri)
    xml = ET.tostring(root, encoding="unicode")
    head_end = re.match(r"<[^\s/>]+", xml).end()
    head = xml[:xml.index(">")]
    missing = "".join(
        ' xmlns%s="%s"' % (":" + p if p else "", u.replace("&", "&amp;").replace('"', "&quot;"))
        for p, u in prefixes.items()
        if p and p != "xml" and (" xmlns:%s=" % p) not in head
    )
    xml = xml[:head_end] + missing + xml[head_end:]
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + xml).encode("utf-8")


def say(msg):
    """Konsol kodlamasinin tasiyamadigi karaktere ? koyarak yazar."""
    enc = sys.stdout.encoding or "utf-8"
    print(msg.encode(enc, "replace").decode(enc))


def iso_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def initials_of(author):
    parts = [p for p in re.split(r"\s+", author.strip()) if p]
    return "".join(p[0].upper() for p in parts[:3]) or "HI"


FOLD = {"\u00a0": " ", "“": '"', "”": '"', "’": "'", "‘": "'"}


def fold_with_map(s):
    """Tirnaklari duzlestirir, bosluk dizilerini tek bosluga indirir.
    (metin, her karakterin s icindeki konumu) dondurur."""
    out, pos = [], []
    for i, ch in enumerate(s):
        ch = FOLD.get(ch, ch)
        if ch.isspace():
            if out and out[-1] == " ":
                continue
            ch = " "
        out.append(ch)
        pos.append(i)
    return "".join(out), pos


def find_spans(hedef, text):
    """hedef'in text icindeki (bas, son) araliklari; once birebir, yoksa bosluk ve tirnak farkina bakmadan."""
    spans = [(m.start(), m.end()) for m in re.finditer(re.escape(hedef), text)]
    if spans:
        return spans
    folded, pos = fold_with_map(text)
    wanted = fold_with_map(hedef)[0].strip()
    if not wanted:
        return []
    return [(pos[m.start()], pos[m.end() - 1] + 1) for m in re.finditer(re.escape(wanted), folded)]


def make_run(text, rpr=None, deleted=False):
    r = ET.Element(W_R)
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    for part in re.split(r"([\t\n])", text):
        if part == "\t":
            ET.SubElement(r, W_TAB)
        elif part == "\n":
            ET.SubElement(r, W_BR)
        elif part:
            t = ET.SubElement(r, qn(W_NS, "delText" if deleted else "t"))
            t.set(qn(XML_NS, "space"), "preserve")
            t.text = part
    return r


def diff_ops(old_text, new_text):
    """Kelime bazli degisiklikler: [(bas, son, eklenecek metin)]. Aralarinda yalniz bosluk
    kalan komsu degisiklikler birlesir; boylece cumle kelime kelime parcalanmaz.
    Yalniz bosluk sayisi ya da tirnak bicimi farkli olan yer degisiklik sayilmaz."""
    a = [x for x in re.split(r"(\s+)", old_text) if x]
    b = [x for x in re.split(r"(\s+)", new_text) if x]
    ka, kb = [[fold_with_map(x)[0] if not re.search(r"[\t\n]", x) else x for x in s] for s in (a, b)]
    if ka == kb:
        ka, kb = a, b       # tek fark buysa kullanici onu istiyordur
    at = [0]
    for tok in a:
        at.append(at[-1] + len(tok))
    ops = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ka, kb, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        new = "".join(b[j1:j2])
        gap = old_text[ops[-1][1]:at[i1]] if ops else None
        if gap is not None and not gap.strip():
            ops[-1] = (ops[-1][0], at[i2], ops[-1][2] + gap + new)
        else:
            ops.append((at[i1], at[i2], new))
    return ops


def run_text_items(run):
    """[(cocuk oge, metni)]; metin tasimayan ogelerin metni None."""
    items = []
    for ch in run:
        if ch.tag == W_T:
            items.append((ch, ch.text or ""))
        elif ch.tag == W_TAB:
            items.append((ch, "\t"))
        elif ch.tag == qn(W_NS, "cr") or (ch.tag == W_BR and ch.get(qn(W_NS, "type")) in (None, "textWrapping")):
            items.append((ch, "\n"))
        elif ch.tag == qn(W_NS, "noBreakHyphen"):
            items.append((ch, "-"))
        elif ch.tag != W_RPR:
            items.append((ch, None))
    return items


class ParagraphEditor:
    """Paragrafi bozmadan icindeki bir metin araligina izlenen degisiklik ve yorum isler."""

    def __init__(self, p_el):
        self.p = p_el
        self.own = set()        # bu aracin ekledigi <w:ins>/<w:del> ogeleri

    def runs(self):
        """[(run, metin)] belge sirasiyla; silinmis metin yoktur, kendi degisikligimizin yerinde BARRIER vardir."""
        out = []

        def walk(el):
            for ch in el:
                if ch in self.own:
                    out.append((None, BARRIER))
                elif ch.tag == W_R:
                    out.append((ch, "".join(s for _, s in run_text_items(ch) if s)))
                elif ch.tag.startswith("{%s}" % W_NS) and ch.tag.split("}")[1] in RUN_CONTAINERS:
                    walk(ch)
        walk(self.p)
        return out

    def text(self):
        return "".join(s for _, s in self.runs())

    def parents(self):
        return {ch: el for el in self.p.iter() for ch in el}

    def split_at(self, pos):
        """pos konumunda bir run siniri olusturur."""
        start = 0
        for run, s in self.runs():
            if start < pos < start + len(s):
                self._split_run(run, pos - start)
                return
            start += len(s)

    def _split_run(self, run, offset):
        parent = self.parents()[run]
        right = ET.Element(W_R, dict(run.attrib))
        rpr = run.find(W_RPR)
        if rpr is not None:
            right.append(copy.deepcopy(rpr))
        seen = 0
        for ch, s in run_text_items(run):
            size = len(s or "")
            if seen >= offset:
                run.remove(ch)
                right.append(ch)
            elif seen + size > offset:      # yalniz <w:t> bolunebilir, digerleri tek karakter
                cut = offset - seen
                t = ET.SubElement(right, W_T)
                t.text, ch.text = s[cut:], s[:cut]
                for el in (t, ch):
                    el.set(qn(XML_NS, "space"), "preserve")
            seen += size
        parent.insert(list(parent).index(run) + 1, right)

    def _isolate(self, run):
        """Metin disi icerigi (dipnot isareti, cizim, alan kodu) silinecek metinden ayirir; metin run'larini dondurur."""
        items = run_text_items(run)
        if all(s is not None for _, s in items):
            return [run]
        parent, rpr = self.parents()[run], run.find(W_RPR)
        at = list(parent).index(run)
        parent.remove(run)
        texts, last_kind, cur = [], None, None
        for ch, s in items:
            kind = s is not None
            if kind != last_kind:
                cur = ET.Element(W_R, dict(run.attrib))
                if rpr is not None:
                    cur.append(copy.deepcopy(rpr))
                parent.insert(at, cur)
                at += 1
                if kind:
                    texts.append(cur)
                last_kind = kind
            cur.append(ch)
        return texts

    def _mark(self, tag, stamp):
        el = ET.Element(tag, stamp())
        self.own.add(el)
        return el

    def _delete(self, run, stamp):
        parent = self.parents()[run]
        at = list(parent).index(run)
        parent.remove(run)
        box = self._mark(W_DEL, stamp)
        parent.insert(at, box)
        for t in run.findall(W_T):
            t.tag = qn(W_NS, "delText")
            t.set(qn(XML_NS, "space"), "preserve")
        box.append(run)
        return box

    def _insert(self, anchor, after, text, rpr, stamp):
        box = self._mark(W_INS, stamp)
        box.append(make_run(text, rpr=rpr))
        parents = self.parents()
        parent = parents[anchor]
        at = list(parent).index(anchor) + (1 if after else 0)
        if parent.tag in (W_INS, qn(W_NS, "moveTo")):
            # Baskasinin eklemesinin icine ekleme yazilamaz: o ekleme ikiye bolunur
            tail = ET.Element(parent.tag, dict(parent.attrib))
            tail.set(W_ID, stamp()[W_ID])
            for ch in list(parent)[at:]:
                parent.remove(ch)
                tail.append(ch)
            outer = parents[parent]
            at = list(outer).index(parent) + 1
            if len(tail):
                outer.insert(at, tail)
            parent = outer
        parent.insert(at, box)
        return box

    def _top(self, el):
        parents = self.parents()
        while parents[el] is not self.p:
            el = parents[el]
        return el

    def edit(self, start, end, new_text, stamp, comment_id=None):
        """[start, end) araligini new_text yapar; new_text None ise metne dokunmaz."""
        old = self.text()[start:end]
        ops = [] if new_text is None else [(start + a, start + b, s) for a, b, s in diff_ops(old, new_text)]
        for pos in {start, end} | {x for a, b, _ in ops for x in (a, b)}:
            self.split_at(pos)
        spans, at = [], 0
        for run, s in self.runs():
            if s and run is not None:
                spans.append((at, at + len(s), run))
            at += len(s)
        touched = [run for a, b, run in spans if a >= start and b <= end]
        for a, b, s in ops:
            hit = [run for x, y, run in spans if x >= a and y <= b]
            anchor, after = None, True
            rpr = None
            if hit:
                rpr = hit[0].find(W_RPR)
                for run in hit:
                    for piece in self._isolate(run):
                        anchor = self._delete(piece, stamp)
                        touched.append(anchor)
            else:
                before = [run for x, y, run in spans if y == a]
                anchor = before[0] if before else next(run for x, y, run in spans if x == a)
                after = bool(before)
                rpr = anchor.find(W_RPR)
            if s:
                touched.append(self._insert(anchor, after, s, rpr, stamp))
        if comment_id is not None:
            alive = set(self.p.iter())
            order = [list(self.p).index(self._top(el)) for el in touched if el in alive]
            cid = {W_ID: str(comment_id)}
            ref = ET.Element(W_R)
            ET.SubElement(ref, qn(W_NS, "commentReference"), cid)
            self.p.insert(max(order) + 1, ref)
            self.p.insert(max(order) + 1, ET.Element(qn(W_NS, "commentRangeEnd"), cid))
            self.p.insert(min(order), ET.Element(qn(W_NS, "commentRangeStart"), cid))

    def mark_paragraph(self, tag, stamp):
        """Paragraf isaretini de eklenmis ya da silinmis sayar; kabul edilince bos satir kalmaz."""
        ppr = self.p.find(W_PPR)
        if ppr is None:
            ppr = ET.Element(W_PPR)
            self.p.insert(0, ppr)
        if ppr.find(qn(W_NS, "sectPr")) is not None:
            return
        rpr = ppr.find(W_RPR)
        if rpr is None:
            rpr = ET.Element(W_RPR)
            change = ppr.find(qn(W_NS, "pPrChange"))
            ppr.insert(len(ppr) if change is None else list(ppr).index(change), rpr)
        rpr.insert(0, ET.Element(tag, stamp()))


def load_spec(json_path):
    with open(json_path, encoding="utf-8-sig") as f:
        raw = json.load(f)
    items = raw if isinstance(raw, list) else raw.get("maddeler") or raw.get("edits") or []
    if not items or not all(isinstance(m, dict) for m in items):
        raise ValueError("revizeler.json icinde {hedef, yeni, yorum} nesnelerinden olusan dolu bir liste olmali")
    if isinstance(raw, list):
        return {"baslik": "SÖZLEŞME REVİZYON TASLAĞI", "yazar": "Hukuk İncelemesi", "maddeler": raw}
    return {
        "baslik": raw.get("baslik") or "SÖZLEŞME REVİZYON TASLAĞI",
        "yazar": raw.get("yazar") or "Hukuk İncelemesi",
        "maddeler": items,
    }


def rels_name(part):
    folder, _, name = part.rpartition("/")
    return (folder + "/" if folder else "") + "_rels/" + name + ".rels"


def find_part(entries, source, rel_type):
    """source parcasinin rel_type iliskisiyle bagli oldugu parcanin ZIP icindeki adi; yoksa None."""
    data = entries.get(rels_name(source))
    if data is None:
        return None
    for el in ET.fromstring(data):
        if el.get("Type") == rel_type and el.get("TargetMode") != "External":
            target = el.get("Target", "")
            path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(
                posixpath.join(posixpath.dirname(source), target))
            return path if path in entries else None
    return None


def add_part(entries, source, kind, rel_type, data):
    """Yeni bir parcayi icerik turu ve iliskisiyle birlikte pakete ekler; adini dondurur."""
    folder = posixpath.dirname(source)
    part = posixpath.join(folder, kind + ".xml")
    root, prefixes = parse_part(entries["[Content_Types].xml"])
    if not any(el.get("PartName") == "/" + part for el in root):
        ET.SubElement(root, qn(CT_NS, "Override"), {
            "PartName": "/" + part, "ContentType": WML_CONTENT_TYPE % kind})
        entries["[Content_Types].xml"] = serialize_part(root, prefixes)
    key = rels_name(source)
    if key in entries:
        root, prefixes = parse_part(entries[key])
    else:
        root, prefixes = ET.Element(qn(PKG_REL_NS, "Relationships")), {"": PKG_REL_NS}
    used = {el.get("Id") for el in root}
    idx = 1
    while "rIdImz%d" % idx in used:
        idx += 1
    ET.SubElement(root, qn(PKG_REL_NS, "Relationship"), {
        "Id": "rIdImz%d" % idx, "Type": rel_type, "Target": kind + ".xml"})
    entries[key] = serialize_part(root, prefixes)
    entries[part] = data
    return part


def empty_part(kind):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:%s xmlns:w="%s"/>' % (kind, W_NS)).encode("utf-8")


def add_comments(entries, main_part, new_comments):
    if not new_comments:
        return
    part = find_part(entries, main_part, COMMENTS_REL_TYPE) or add_part(
        entries, main_part, "comments", COMMENTS_REL_TYPE, empty_part("comments"))
    root, prefixes = parse_part(entries[part])
    for cid, author, date_str, text in new_comments:
        cm = ET.SubElement(root, qn(W_NS, "comment"), {
            W_ID: str(cid),
            qn(W_NS, "author"): author,
            qn(W_NS, "date"): date_str,
            qn(W_NS, "initials"): initials_of(author),
        })
        for line in text.split("\n"):
            ET.SubElement(cm, W_P).append(make_run(line))
    entries[part] = serialize_part(root, prefixes)


def enable_track_revisions(entries, main_part):
    """settings.xml icinde <w:trackRevisions/> bayragini semadaki yerinde etkinlestirir."""
    part = find_part(entries, main_part, SETTINGS_REL_TYPE) or add_part(
        entries, main_part, "settings", SETTINGS_REL_TYPE, empty_part("settings"))
    root, prefixes = parse_part(entries[part])
    flag = root.find(qn(W_NS, "trackRevisions"))
    if flag is not None:
        flag.attrib.clear()
    else:
        before = {qn(W_NS, name) for name in SETTINGS_BEFORE_TRACK}
        at = max([i + 1 for i, el in enumerate(root) if el.tag in before] or [0])
        root.insert(at, ET.Element(qn(W_NS, "trackRevisions")))
    entries[part] = serialize_part(root, prefixes)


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
        "word/document.xml": serialize_part(doc, {"w": W_NS}),
    }


def id_source(entries):
    """Paketteki hicbir numarayla cakismayan artan numara ureteci."""
    used = {int(n) for name, data in entries.items() if name.endswith(".xml")
            for n in re.findall(rb':id="(\d{1,10})"', data)}
    cur = max([n for n in used if n < 10 ** 9] or [0])

    def next_id():
        nonlocal cur
        cur += 1
        while cur in used:
            cur += 1
        return cur
    return next_id


def apply_redlines_to_entries(entries, spec):
    """(uygulanan sayisi, yorum sayisi, uygulanamayan hedefler, birden cok yerde gecen hedefler) dondurur."""
    date_str = iso_now()
    next_id = id_source(entries)
    main_part = find_part(entries, "", DOCUMENT_REL_TYPE)
    if main_part is None:
        raise ValueError("dosya gecerli bir .docx degil: ana belge parcasi bulunamadi")
    doc_root, prefixes = parse_part(entries[main_part])
    parents = {ch: el for el in doc_root.iter() for ch in el}

    # mc:Fallback, mc:Choice icindeki metnin eski surumler icin kopyasidir; Word onu gostermez
    skip = {p for fb in doc_root.iter(qn(MC_NS, "Fallback")) for p in fb.iter(W_P)}
    editors = [ParagraphEditor(p) for p in doc_root.iter(W_P) if p not in skip]

    applied, unmatched, repeated, new_comments = 0, [], [], []
    for item in spec["maddeler"]:
        hedef = (item.get("hedef") or item.get("eski") or "").strip()
        yeni = item.get("yeni")
        yorum = str(item.get("yorum") or "").strip()
        author = str(item.get("yazar") or spec["yazar"]).strip()

        def stamp():
            return {W_ID: str(next_id()), qn(W_NS, "author"): author, qn(W_NS, "date"): date_str}

        if not hedef and item.get("_paragraf") is None:
            unmatched.append("(hedef yok) " + str(yeni or yorum)[:80])
            continue
        if hedef:
            hits = [(ed, a, b) for ed in editors for a, b in find_spans(hedef, ed.text())]
        else:
            ed = editors[item["_paragraf"]]
            hits = [(ed, 0, len(ed.text()))]
        if not hits or (yeni is None and not yorum):
            unmatched.append(hedef[:80])
            continue
        if len(hits) > 1:
            repeated.append("%s (%d yerde)" % (hedef[:80], len(hits)))
        ed, start, end = hits[0]
        cid = next_id() if yorum else None
        if cid is not None:
            new_comments.append((cid, author, date_str, yorum))
        whole = (start, end) == (0, len(ed.text())) and parents[ed.p].tag == qn(W_NS, "body")
        if hedef:
            ed.edit(start, end, yeni, stamp, cid)
            if yeni == "" and whole:
                ed.mark_paragraph(W_DEL, stamp)
        else:                               # --yeni-docx: tamamen yeni madde
            run = ed.p.find(W_R)
            ed.edit(start, end, None, stamp, cid)
            at = list(ed.p).index(run)
            box = ed._mark(W_INS, stamp)
            ed.p.remove(run)
            box.append(run)
            ed.p.insert(at, box)
            ed.mark_paragraph(W_INS, stamp)
        applied += 1

    entries[main_part] = serialize_part(doc_root, prefixes)
    add_comments(entries, main_part, new_comments)
    enable_track_revisions(entries, main_part)
    return applied, len(new_comments), unmatched, repeated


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

    mode, spec_path, out_path = argv[1:4]
    if mode != "--yeni-docx" and os.path.abspath(mode) == os.path.abspath(out_path):
        say("HATA cikti dosyasi girdiyle ayni olamaz: asil sozlesmenin uzerine yazilmaz")
        return 2
    try:
        spec = load_spec(spec_path)
        if mode == "--yeni-docx":
            base_paragraphs = []
            for m in spec["maddeler"]:
                base = (m.get("hedef") or m.get("eski") or m.get("yeni") or "").strip()
                if not base:
                    continue
                if not (m.get("hedef") or m.get("eski")):
                    m["_paragraf"] = len(base_paragraphs) + 1       # 0. paragraf baslik
                base_paragraphs.append(base)
            entries = create_minimal_docx_entries(spec["baslik"], base_paragraphs)
        else:
            with zipfile.ZipFile(mode, "r") as zin:
                entries = {name: zin.read(name) for name in zin.namelist()}
        applied, comment_count, unmatched, repeated = apply_redlines_to_entries(entries, spec)
        write_docx(entries, out_path)
    except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError) as e:
        say("HATA %s" % e)
        return 1
    say(
        "OK %s | %d madde revize edildi (Track Changes), %d yorum balonu eklendi, %d bayt"
        % (os.path.basename(out_path), applied, comment_count, os.path.getsize(out_path))
    )
    if repeated:
        say("UYARI birden cok yerde gecen hedefin yalniz ilki degisti (%d): %s" % (len(repeated), "; ".join(repeated)))
    if unmatched:
        say("UYARI eslesmeyen hedef sayisi (%d): %s" % (len(unmatched), "; ".join(unmatched)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
