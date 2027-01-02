"""Shared constants, privacy sanitization, and report defaults."""

import re
import unicodedata

DEFAULT_BROWSER_THRESHOLD = 120.0
MAX_TITLE_LENGTH = 160
URL_PATTERN = re.compile(
    r"(?:[a-z][a-z0-9+.-]*://|www\.|\b[\w.-]+\.(?:com|net|org|cn|io|app|dev)\b)", re.IGNORECASE
)
BROWSER_APP_PATTERN = re.compile(
    r"(?:ego[ -]lite|chrome|firefox|safari|edge|brave|arc|browser|浏览器)", re.IGNORECASE
)
BROWSER_TITLE_SUFFIXES = (
    re.compile(r"\s+-\s+Google Chrome(?:\s+-\s+.+)?$", re.IGNORECASE),
    re.compile(r"\s+-\s+(?:Doubao Browser|豆包浏览器)$", re.IGNORECASE),
)
MEMORY_SUFFIX = re.compile(
    r"\s+-\s+内存用量高\s+-\s+[\d.,]+\s*(?:MB|GB)", re.IGNORECASE
)


SENSITIVE = re.compile(
    r"@|api[ _-]?key|bearer|password|passcode|secret|token|sk-|ghp_|github_pat_|"
    r"密码|验证码|登录|sign in|login|密钥|身份证|银行卡|(?:\d[ -]?){13,19}|"
    r"[a-z0-9_-]{32,}|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|<|>|\]\(|"
    r"ignore (?:all |any )?(?:previous|prior)|system prompt|忽略.{0,10}指令",
    re.IGNORECASE,
)


def safe_title(title):
    """Remove URL-like titles and bound the remaining sensitive context."""
    title = " ".join((title or "").split())
    if URL_PATTERN.search(title):
        return "[URL omitted]"
    return "[已隐藏]" if SENSITIVE.search(title) else title[:MAX_TITLE_LENGTH]


def normalize_title(title):
    """Normalize watcher noise before grouping or classifying titles."""
    title = unicodedata.normalize("NFKC", title or "")
    title = "".join(
        character for character in title if unicodedata.category(character) != "Cf"
    )
    title = MEMORY_SUFFIX.sub("", " ".join(title.split()))
    for suffix in BROWSER_TITLE_SUFFIXES:
        title = suffix.sub("", title)
    return safe_title(title) or "(untitled)"


def format_duration(value):
    total = round(value)
    hours, remainder = divmod(total, 3600)
    minutes, seconds_value = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{seconds_value:02}"


def safe_cell(value):
    """Prevent spreadsheet formula evaluation when a cell is pasted/imported."""
    text = str(value)
    return f"'{text}" if unicodedata.normalize("NFKC", text).lstrip().startswith(("=", "+", "-", "@")) else text
