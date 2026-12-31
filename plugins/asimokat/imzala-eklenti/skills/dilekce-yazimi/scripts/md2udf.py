# -*- coding: utf-8 -*-
"""Markdown -> UYAP UDF donusturucu.

Destek: ### baslik (bold, ortali/sol), **kalin**, *italik*, "> " alinti blogu,
"- " madde, normal paragraf (iki yana yasli).
UDF = ZIP( content.xml ). Offsetler CDATA metnindeki karakter indeksleridir;
her paragraf kendi satir sonu karakterini de kapsar.
Uzunluk UTF-16 birimiyle sayilir: UYAP editoru Java'dir, orada emoji iki karakterdir.
Metinde duzeltilmesi gereken bir sey varsa (tirnak disinda uzun tire, simge, silinen
karakter, tablo) satir numarasiyla stderr'e UYARI yazar.
Dosya yazildiktan sonra ZIP yeniden acilir ve offsetler dogrulanir; hata varsa cikis kodu 1'dir.

Kullanim: python md2udf.py dilekce.md dilekce.udf
"""
import re, sys, zipfile, os
import xml.etree.ElementTree as ET

FONT = "Times New Roman"
SIZE = 12


def uzunluk(s):
    return len(s.encode("utf-16-le")) // 2


class Doc:
    def __init__(self):
        self.text = []          # CDATA parcalari
        self.pos = 0
        self.paragraphs = []    # (alignment, indent, [(start, length, bold, italic)])

    def add(self, runs, alignment=3, indent=0.0):
        """runs: [(metin, bold, italic)], paragraf sonuna \n eklenir."""
        spans = []
        for txt, bold, ital in runs:
            if txt == "":
                continue
            self.text.append(txt)
            spans.append((self.pos, uzunluk(txt), bold, ital))
            self.pos += uzunluk(txt)
        # satir sonu: son span'a dahil et (UDF boyle bekliyor)
        self.text.append("\n")
        if spans:
            s, l, b, i = spans[-1]
            spans[-1] = (s, l + 1, b, i)
        else:
            spans.append((self.pos, 1, False, False))
        self.pos += 1
        self.paragraphs.append((alignment, indent, spans))


YILDIZ = re.compile(r"(\*{1,3})")
UZUN_TIRE = "\u2014"
TIRNAK = re.compile(r'"[^"\n]*"|“[^”\n]*”')
XML_YASAK = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
SIMGE = re.compile("[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]")
TABLO = re.compile(r"^\|.*\|$")
NUMARA = re.compile(r"^(\d{1,3})[.)]\s+\S")


def parse_inline(s):
    """**kalin**, *italik* ve ic ice kullanimlarini runs listesine cevirir.
    Karsiligi olmayan yildiz metinde oldugu gibi kalir."""
    parts = YILDIZ.split(s)
    cift = {}                       # acilis parcasi -> kapanis parcasi
    acik = []
    for i in range(1, len(parts), 2):
        n = len(parts[i])
        once, sonra = parts[i - 1], parts[i + 1]
        kapatir = (once and not once[-1].isspace()) or (not once and i > 1)
        acar = (sonra and not sonra[0].isspace()) or (not sonra and i + 2 < len(parts))
        yer = next((k for k in range(len(acik) - 1, -1, -1) if len(parts[acik[k]]) == n), None)
        if kapatir and yer is not None:
            cift[acik[yer]] = i
            del acik[yer:]
        elif acar:
            acik.append(i)
    kapanis = set(cift.values())
    out, bold, ital = [], False, False
    for i, part in enumerate(parts):
        if i % 2 and (i in cift or i in kapanis):
            ac = i in cift
            if len(part) >= 2:
                bold = ac
            if len(part) != 2:
                ital = ac
        elif part:
            out.append((part, bold, ital))
    return out or [(s, False, False)]


def uzun_tire_satirlari(lines):
    """Tirnak disinda uzun tire gecen satirlar: [(satir no, satir)].
    Karar alintisi birebir kalir; tirnak icindeki uzun tire sayilmaz."""
    return [(no, s.strip()) for no, s in enumerate(lines, 1)
            if UZUN_TIRE in TIRNAK.sub("", s)]


def uyar(msg):
    """stderr'e yazar; konsol kodlamasinin tasiyamadigi karaktere ? koyar."""
    enc = sys.stderr.encoding or "utf-8"
    print(msg.encode(enc, "replace").decode(enc), file=sys.stderr)


def dogrula(udf_path):
    """Yazilan UDF'yi yeniden acar; yapi ya da offset bozuksa ValueError firlatir."""
    with zipfile.ZipFile(udf_path) as z:
        if z.namelist() != ["content.xml"]:
            raise ValueError("ZIP icinde yalniz content.xml olmali: %s" % z.namelist())
        veri = z.read("content.xml")
    if veri.startswith(b"\xef\xbb\xbf"):
        raise ValueError("content.xml BOM ile basliyor")
    kok = ET.fromstring(veri)
    metin = (kok.findtext("content") or "").encode("utf-16-le")
    beklenen = 0
    for no, p in enumerate(kok.find("elements").findall("paragraph"), 1):
        for c in p.findall("content"):
            bas, boy = int(c.get("startOffset")), int(c.get("length"))
            if bas != beklenen or boy < 1:
                raise ValueError("%d. paragrafta offset %d, beklenen %d" % (no, bas, beklenen))
            beklenen = bas + boy
        if metin[2 * (beklenen - 1):2 * beklenen] != "\n".encode("utf-16-le"):
            raise ValueError("%d. paragraf satir sonuyla bitmiyor" % no)
    if beklenen == 0 or beklenen != len(metin) // 2:
        raise ValueError("offset toplami %d, metin %d karakter" % (beklenen, len(metin) // 2))


def build(md_path, udf_path):
    with open(md_path, encoding="utf-8-sig") as f:
        raw = f.read().replace("\r", "")
    # Metni degistiren temizlikler offset hesabindan ONCE biter
    for no, s in enumerate(raw.split("\n"), 1):
        if XML_YASAK.search(s):
            uyar("UYARI XML'de yasak karakter silindi, satir %d" % no)
        if SIMGE.search(s):
            uyar("UYARI simge/emoji satir %d: %s" % (no, s.strip()[:100]))
        if TABLO.match(s.strip()):
            uyar("UYARI tablo UDF'ye duz metin olarak gecer, satir %d" % no)
    raw = XML_YASAK.sub("", raw).replace("]]>", "] ]>")
    # UYAP editorunde sorun cikarmamasi icin ozel parantezleri sadelestir
    raw = raw.replace("【", "[").replace("】", "]")
    # yorum/talimat bloklarini at
    lines = raw.split("\n")
    for no, s in uzun_tire_satirlari(lines):
        uyar("UYARI uzun tire (\u2014) satir %d: %s" % (no, s[:100]))
    doc = Doc()

    buf, mode, sira = [], None, 0

    def flush():
        nonlocal buf, mode
        if not buf:
            return
        text = " ".join(x.strip() for x in buf).strip()
        text = re.sub(r"\s+", " ", text)
        if text:
            if mode == "quote":
                doc.add(parse_inline(text), alignment=3, indent=14.0)
            elif mode == "bullet":
                doc.add(parse_inline("– " + text), alignment=3, indent=10.0)
            else:
                doc.add(parse_inline(text), alignment=3)
        buf, mode = [], None

    for raw_line in lines:
        line = raw_line.rstrip()
        st = line.strip()
        if st == "":
            flush()
            continue
        if st == "---":
            flush()
            continue
        # Markdown'da satir sonundaki iki bosluk zorunlu satir sonudur
        kir = raw_line.endswith("  ")
        m = re.match(r"^(#{1,6})\s+(.*)$", st)
        if m:
            flush()
            lvl, txt = len(m.group(1)), m.group(2).strip()
            txt = re.sub(r"\*+", "", txt)
            doc.add([(txt, True, False)], alignment=1 if lvl <= 2 else 0)
            continue
        if st.startswith(">"):
            t = re.sub(r"^>\s?", "", st)
            if mode != "quote":
                flush()
            if not t.strip():
                flush()
                continue
            mode = "quote"
            buf.append(t)
            if kir:
                flush()
            continue
        if re.match(r"^[-•]\s+", st):
            flush()
            mode = "bullet"
            buf.append(re.sub(r"^[-•]\s+", "", st))
            if kir:
                flush()
            continue
        # Numarali liste: her madde ayri paragraf. "18. maddesi" gibi alt satira
        # kaymis metin, sirayi surdurmedigi icin paragrafi bolmez.
        m = NUMARA.match(st)
        if m and (not buf or int(m.group(1)) in (1, sira + 1)):
            flush()
            sira = int(m.group(1))
            mode = "p"
        elif mode not in ("quote", "bullet"):
            mode = "p"
        buf.append(st)
        if kir:
            flush()
    flush()

    body = "".join(doc.text)
    if not body:
        raise ValueError("kaynak dosyada metin yok")

    els = []
    for align, indent, spans in doc.paragraphs:
        runs = []
        for (s, l, b, i) in spans:
            attrs = ['family="%s"' % FONT, 'size="%d"' % SIZE,
                     'startOffset="%d"' % s, 'length="%d"' % l]
            if b:
                attrs.append('bold="true"')
            if i:
                attrs.append('italic="true"')
            runs.append("<content " + " ".join(attrs) + " />")
        pattrs = ['Alignment="%d"' % align, 'LineSpacing="0.0"',
                  'SpaceAbove="2.0"', 'SpaceBelow="4.0"', 'RightIndent="0.0"',
                  'LeftIndent="%.1f"' % indent]
        els.append("<paragraph " + " ".join(pattrs) + ">" + "".join(runs) + "</paragraph>")

    xml = (
        '<?xml version="1.0" encoding="UTF-8" ?>\n\n'
        '<template format_id="1.8" >\n'
        '<content><![CDATA[' + body + ']]></content>'
        '<properties><pageFormat mediaSizeName="1" leftMargin="70.0" rightMargin="50.0" '
        'topMargin="60.0" bottomMargin="50.0" paperOrientation="1" headerFOffset="20.0" '
        'footerFOffset="20.0" /></properties>\n'
        '<elements resolver="hvl-default" >\n' + "\n".join(els) + '\n</elements>\n'
        '<styles><style name="default" family="Dialog" size="12" description="Geçerli" />'
        '<style name="hvl-default" family="' + FONT + '" size="' + str(SIZE) + '" description="Gövde" /></styles>\n'
        '</template>'
    )

    with zipfile.ZipFile(udf_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("content.xml", xml.encode("utf-8"))
    dogrula(udf_path)
    return len(doc.paragraphs), len(body)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        uyar("Kullanim: python md2udf.py dilekce.md dilekce.udf")
        sys.exit(2)
    src, dst = sys.argv[1], sys.argv[2]
    try:
        p, c = build(src, dst)
    except (OSError, ValueError, ET.ParseError) as e:
        uyar("HATA %s" % e)
        sys.exit(1)
    print("OK %s | %d paragraf, %d karakter, %d bayt" % (os.path.basename(dst), p, c, os.path.getsize(dst)))
