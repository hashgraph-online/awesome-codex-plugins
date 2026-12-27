"""Opt-in local gist of foreground blocks.

Only short sanitized summaries leave this module; raw window titles never do.
Enable with {"matter_summary": true} in the private review config.
"""

import datetime as dt
import re
from collections import Counter

from .intervals import clip_event, overlap
from .models import normalize_title

MAX_MATTER = 30
MAX_TOPIC = 30
GENERIC = {
    "",
    "(untitled)",
    "无标题",
    "新标签页",
    "登录",
    "首页",
    "主会话",
    "主对话",
    "简单问答",
    "查看网站引擎",
    "全局",
    "小程序",
    "询问",
    "账号信息",
    "新对话",
    "新建对话",
    "new chat",
    "[URL omitted]",
    "[已隐藏]",
    "未知",
    "Messages",
}
APP_WORDS = {
    "chatgpt",
    "codex",
    "豆包",
    "grok",
    "claude",
    "deepseek",
    "ego lite",
    "google",
    "百度翻译",
    "百度",
    "browser",
    "飞书",
    "微信",
    "微信 (窗口",
    "网易邮箱大师",
    "upwork",
    "docs",
    "sheet",
}
HEADING = re.compile(
    r"^#{1,6}\s*|^(?:github|gitlab)\s*$|^[\W\d_]+$",
    re.IGNORECASE,
)
SUFFIX = re.compile(
    r"\s*[-–—|｜·]\s*(?:chatgpt|codex|豆包|grok|claude|deepseek|ego lite|google(?:\s+chrome)?|"
    r"百度翻译|豆包浏览器|飞书|微信|网易邮箱大师|docs|sheet)\s*$",
    re.IGNORECASE,
)
ALLOWED = re.compile(r"[^\w\u4e00-\u9fff ()（）\-、·]")
TOPIC_GENERIC = {
    "skill 详情",
    "skill详情",
    "搜索",
    "搜索结果",
    "首页",
    "主页",
    "详情",
    "详情页",
    "登录",
    "登录页",
    "新标签页",
    "new tab",
    "search",
    "home",
}
TOPIC_TAIL = re.compile(
    r"\s*[-–—·|｜]\s*(?:skill\s*详情|搜索|搜索结果|首页|主页|详情页?|登录页?|new\s*tab)\s*$",
    re.IGNORECASE,
)
TOPIC_FILLER = {
    "ai",
    "app",
    "apps",
    "home",
    "powered",
    "power",
    "pro",
    "plus",
    "official",
    "online",
    "website",
    "site",
    "web",
    "tool",
    "tools",
    "平台",
    "官网",
    "工具",
    "免费",
    "在线",
}
# Split on spaced hyphens/dashes only; keep intra-word hyphens (AI-Powered, Foo-Bar).
TOPIC_SPLIT = re.compile(r"[|｜·・_–—]|\s+-\s*|\s*-\s+")
TOPIC_WORD = re.compile(r"[^0-9A-Za-z\u4e00-\u9fff]+")


def parse_topics(value):
    """Validate the optional private browser_topics mapping."""
    from .ledger import label as ledger_label

    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(
            "配置里的 browser_topics 必须是数组：每项 {\"phrases\": [...], \"label\": \"主题\", \"example\": \"示例标题\"}"
        )
    result = []
    for entry in value:
        if not isinstance(entry, dict):
            raise ValueError("browser_topics 每项必须是对象")
        extra = sorted(set(entry) - {"phrases", "label", "example"})
        if extra:
            raise ValueError("browser_topics 有不认识的字段：" + "、".join(extra))
        phrases = entry.get("phrases")
        name = entry.get("label")
        example = entry.get("example")
        if (
            not isinstance(phrases, list)
            or not phrases
            or not all(isinstance(item, str) and item.strip() for item in phrases)
        ):
            raise ValueError("browser_topics 每项的 phrases 必须是非空字符串数组")
        if not isinstance(name, str) or name.strip() != name:
            raise ValueError("browser_topics 每项的 label 必须是短主题名")
        try:
            ledger_label(name)
        except ValueError:
            raise ValueError(
                "browser_topics 每项的 label 必须是短主题名，不能含网址或公式"
            ) from None
        if example is not None and not isinstance(example, str):
            raise ValueError("browser_topics 每项的 example 必须是字符串")
        result.append((tuple(item.strip() for item in phrases), name))
    return result


def is_fragment(text):
    """True when every word is a generic filler (powered/ai/app/home...)."""
    words = [word for word in TOPIC_WORD.split((text or "").casefold()) if word]
    return bool(words) and all(word in TOPIC_FILLER for word in words)


def _shorten_topic(text):
    text = ALLOWED.sub(" ", text)
    text = re.sub(r"^\([^)]*\)\s*", "", " ".join(text.split()))
    text = text.strip(" ()（）-、·")
    if len(text) > MAX_TOPIC:
        head, tail = text[:MAX_TOPIC], text[MAX_TOPIC:]
        if re.match(r"[A-Za-z0-9]", head[-1]) and re.match(r"[A-Za-z0-9]", tail):
            if " " in head:
                head = head.rsplit(" ", 1)[0]
            else:
                word = re.match(r"^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", text)
                head = word.group(0) if word else ""
        text = head.strip(" ()（）-、·")
    if len(text) < 2 or text[0] in "=+-@":
        return ""
    return text


def mechanical_topic(text):
    """Shorten an already-normalized safe title; never return a partial English word."""
    if text.casefold() in {item.casefold() for item in GENERIC}:
        return ""
    previous = None
    while previous != text:
        previous = text
        text = SUFFIX.sub("", text).strip()
        text = TOPIC_TAIL.sub("", text).strip()
    parts = [part.strip() for part in TOPIC_SPLIT.split(text)]
    parts = [
        part
        for part in parts
        if part
        and part.casefold() not in APP_WORDS
        and part.casefold() not in TOPIC_GENERIC
        and part.casefold() not in {item.casefold() for item in GENERIC}
    ]
    if not parts:
        return ""
    # Longest segment first; skip any segment that shortens to filler words only.
    for part in sorted(parts, key=lambda item: (len(item), item), reverse=True):
        short = _shorten_topic(part)
        if short and not is_fragment(short):
            return short
    # If splitting left only generic filler words, fall back to the whole title.
    return _shorten_topic(" ".join(text.split()))


def browser_topic(title, safe, topics=()):
    """Private mapping first, then mechanical shortening; '' only for unsafe/generic titles."""
    text = normalize_title(title or "")
    if safe(text) != text or re.search(r"窗口|封私信|新标签页", text):
        return ""
    if text.casefold() in {item.casefold() for item in GENERIC}:
        return ""
    folded = text.casefold()
    for phrases, name in topics:
        if all(phrase.casefold() in folded for phrase in phrases):
            return name
    return mechanical_topic(text)


def gist(title, safe, projects=()):
    """Return a short local summary or '' when nothing safe remains."""
    text = normalize_title(title or "")
    if text.casefold() in {item.casefold() for item in GENERIC}:
        return ""
    if safe(text) != text or re.search(r"窗口|封私信|新标签页", text):
        return ""
    previous = None
    while previous != text:
        previous = text
        text = SUFFIX.sub("", text).strip()
    parts = [p.strip() for p in re.split(r"[|｜]", text)]
    parts = [p for p in parts if p and p.casefold() not in APP_WORDS]
    parts = [p for p in parts if p.casefold() not in {x.casefold() for x in projects}]
    parts = [p for p in parts if p.casefold() not in {item.casefold() for item in GENERIC}]
    if not parts:
        return ""
    text = max(parts, key=lambda p: (len(p), p))
    text = SUFFIX.sub("", text).strip(" -–—:：·、")
    text = ALLOWED.sub(" ", text)
    text = re.sub(r"^\([^)]*\)\s*", "", " ".join(text.split()))
    text = text.strip(" ()（）-、·")
    if len(text) > MAX_MATTER:
        head = text[:MAX_MATTER]
        if re.search(r"[a-z0-9]$", head) and " " in head:
            head = head.rsplit(" ", 1)[0]
        text = head.strip(" ()（）-、·")
    if HEADING.match(text) or len(text) < 2:
        return ""
    if len(text) == 2 and text not in {"热榜", "映稿"}:
        return ""
    if text[0] in "=+-@":
        return ""
    return text


def annotate(blocks, windows, active, start, end, safe, topics=(), with_matter=True):
    """Attach block['matter'] / browsing block['topic'] from sanitized titles."""
    spans = [
        (dt.datetime.fromisoformat(block["start"]), dt.datetime.fromisoformat(block["end"]))
        for block in blocks
    ]
    scores = [Counter() for _ in blocks]
    for event in windows:
        left, right = clip_event(event, start, end)
        if right <= left:
            continue
        seconds = overlap(left, right, active)
        if seconds <= 0:
            continue
        title = (event.get("data") or {}).get("title") or ""
        for index, (opened, closed) in enumerate(spans):
            shared = min(right, closed) - max(left, opened)
            if shared.total_seconds() > 0:
                scores[index][title] += seconds * (shared / (right - left))
    for block, score in zip(blocks, scores):
        names = [name for name in block.get("projects", []) if isinstance(name, str)]
        best, best_seconds = "", 0.0
        topic, topic_seconds = "", 0.0
        browsing = block.get("category") == "browsing"
        for title, seconds in score.most_common(12):
            if browsing:
                text = browser_topic(title, safe, topics)
                if text and seconds > topic_seconds:
                    topic, topic_seconds = text, seconds
            if with_matter:
                text = gist(title, safe, names)
                if text and seconds > best_seconds:
                    best, best_seconds = text, seconds
        if topic:
            block["topic"] = topic
            block["topic_seconds"] = round(topic_seconds, 1)
        if best:
            block["matter"] = best
            block["matter_seconds"] = round(best_seconds, 1)
    return blocks
