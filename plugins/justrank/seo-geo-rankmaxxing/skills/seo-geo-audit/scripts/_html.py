"""One pass HTML reader shared by page_audit.py, structured_data.py and fetch.py."""
import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
        "track", "wbr"}
# Elements whose text a reader without JavaScript never sees.
HIDDEN = {"script", "style", "noscript", "template", "svg", "title", "iframe"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
BLOCKS = HEADINGS | {"p", "div", "li", "br", "tr", "td", "section", "article", "header", "footer", "nav"}
UNLABELLED_TYPES = {"hidden", "submit", "button", "image", "reset"}


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.base = None
        self.title = None
        self.meta = {}
        self.links = []          # <link> attribute dicts
        self.anchors = []        # {href, rel, name}
        self.buttons = []        # accessible names
        self.fields = []         # {type, id, labelled}
        self.label_targets = set()
        self.images = []         # attribute dicts
        self.headings = []       # (level, text)
        self.jsonld = []         # raw strings
        self.scripts = 0
        self.landmarks = set()
        self.times = []
        self.resources = []      # URLs the browser loads
        self._text = []
        self._hidden = []
        self._open = []          # [tag, parts] for elements whose text we collect
        self._label_depth = 0
        self._jsonld = None
        self.feed(html)
        self.close()
        while self._open:
            self._finish(self._open.pop())

    @property
    def text(self):
        return squash("".join(self._text))

    def handle_starttag(self, tag, attrs):
        attrs = {name: (value or "") for name, value in attrs}
        if tag in ("img", "a", "button", "input") and {"noscript", "template"} & set(self._hidden):
            return
        if tag in BLOCKS:
            self._text.append(" ")
        if tag == "html":
            self.lang = attrs.get("lang")
        elif tag == "base":
            self.base = self.base or attrs.get("href")
        elif tag == "meta":
            key = (attrs.get("name") or attrs.get("property") or "").lower()
            if key and key not in self.meta:
                self.meta[key] = attrs.get("content", "").strip()
        elif tag == "link":
            self.links.append(attrs)
            if {"stylesheet", "preload", "icon"} & set(attrs.get("rel", "").lower().split()):
                self.resources.append(attrs.get("href", ""))
        elif tag == "script":
            if attrs.get("type", "").lower() == "application/ld+json":
                self._jsonld = []
            else:
                self.scripts += 1
                self.resources.append(attrs.get("src", ""))
        elif tag == "img":
            self.images.append(attrs)
            self.resources.append(attrs.get("src", ""))
            self._add_text(attrs.get("alt", ""), visible=False)
        elif tag in ("iframe", "video", "audio", "source"):
            self.resources.append(attrs.get("src", ""))
        elif tag in ("input", "select", "textarea"):
            kind = attrs.get("type", "text").lower() if tag == "input" else tag
            if kind in ("submit", "button", "reset", "image"):
                self.buttons.append(squash(attrs.get("value") or attrs.get("alt") or attrs.get("aria-label", "")))
            if kind not in UNLABELLED_TYPES:
                self.fields.append({
                    "type": kind, "id": attrs.get("id"),
                    "labelled": bool(self._label_depth or attrs.get("aria-label")
                                     or attrs.get("aria-labelledby") or attrs.get("title")),
                })
        elif tag == "label":
            self._label_depth += 1
            if attrs.get("for"):
                self.label_targets.add(attrs["for"])
        elif tag in ("main", "nav", "header", "footer"):
            self.landmarks.add(tag)
        elif tag == "time" and attrs.get("datetime"):
            self.times.append(attrs["datetime"])
        if tag in HIDDEN and tag not in VOID:
            self._hidden.append(tag)
        if tag in ("a", "button", "title") or tag in HEADINGS:
            label = attrs.get("aria-label") or attrs.get("title") or ""
            if attrs.get("aria-labelledby"):
                label = label or attrs["aria-labelledby"]
            self._open.append([tag, [], attrs, label])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "script" and self._jsonld is not None:
            self.jsonld.append("".join(self._jsonld))
            self._jsonld = None
        if tag == "label":
            self._label_depth = max(0, self._label_depth - 1)
        if tag in self._hidden:
            while self._hidden.pop() != tag:
                pass
        for index in range(len(self._open) - 1, -1, -1):
            if self._open[index][0] == tag:
                self._finish(self._open.pop(index))
                break
        if tag in BLOCKS:
            self._text.append(" ")

    def handle_data(self, data):
        if self._jsonld is not None:
            self._jsonld.append(data)
            return
        self._add_text(data, visible=not self._hidden)

    def _add_text(self, data, visible):
        if visible:
            self._text.append(data)
        # <title> and svg text still name the element around them; script and style never do.
        if not self._hidden or self._hidden[-1] in ("title", "svg"):
            for element in self._open:
                element[1].append(data)

    def _finish(self, element):
        tag, parts, attrs, label = element
        text = squash("".join(parts))
        if tag == "title":
            # An svg <title> names an icon, it is not the page title.
            if self.title is None and "svg" not in self._hidden:
                self.title = text
        elif tag in HEADINGS:
            self.headings.append((int(tag[1]), text or label))
        elif tag == "button":
            self.buttons.append(text or label)
        elif "href" in attrs:
            self.anchors.append({"href": attrs["href"].strip(), "rel": attrs.get("rel", ""),
                                 "name": text or label})
