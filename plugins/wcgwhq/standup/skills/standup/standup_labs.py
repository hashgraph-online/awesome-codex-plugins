"""Who the year was worked with: the labs behind the models, the models, and the agents month by month.

    of(by_model, asks) -> {"labs": [...], "agents": [...], "model_count": n}

A lab is ranked by what its models wrote. An agent's months come from the prompts it took, which
last longer than the token logs do. `mark` is the logo wrapped/labs.js draws, or "" for none.
"""
from __future__ import annotations

import re

import standup

# What a model's id starts with, its lab, the lab's logo.
LABS = [
    (r"(\d[\d-]*)?(opus|sonnet|haiku|fable|instant|claude)", "Anthropic", "anthropic"),
    (r"gpt|codex|o\d\b|chatgpt", "OpenAI", "openai"),
    (r"gemini|gemma|antigravity", "Google", "google"),
    (r"grok", "xAI", "xai"),
    (r"cursor|composer", "Cursor", "cursor"),
    (r"deepseek", "DeepSeek", "deepseek"),
    (r"qwen|qwq", "Qwen", "qwen"),
    (r"kimi|moonshot", "Moonshot AI", "moonshot"),
    (r"glm|zai", "Z.ai", "zai"),
    (r"mistral|devstral|codestral|magistral|mixtral|ministral", "Mistral AI", "mistral"),
    (r"llama|muse", "Meta", "meta"),
    (r"minimax", "MiniMax", "minimax"),
]
OTHER = "Other labs"
# The agent as the report names it: the name on a poster, whose it is, its logo.
AGENTS = {
    "Claude Code": ("Claude Code", "Anthropic", "claude"),
    "Cowork": ("Claude Cowork", "Anthropic", "cowork"),
    "Codex": ("Codex", "OpenAI", "codex"),
    "Gemini CLI": ("Gemini CLI", "Google", "gemini"),
    "Antigravity": ("Antigravity", "Google", "antigravity"),
    "Grok": ("Grok", "xAI", "grok"),
    "Cursor": ("Cursor", "Cursor", "cursor"),
    "opencode": ("opencode", "", "opencode"),
}
# What an id carries that is not the model: who served it, how hard it thought, its context size.
_TAGS = re.compile(r"^[a-z0-9.-]+/|(-tiered)?-(minimal|low|medium|high|xhigh|max|fast|thinking|preview|latest|free|exp)$|-build$|-\d+k$|:[a-z0-9]+$")
_NO_MODEL = {"gemini", "cursor", "gpt", "grok", "claude", "unknown-model", "synthetic", "auto", "cursor-auto"}


def model_name(bucket: str) -> str:
    """"opus-5-5" -> "Opus 5.5", "gpt-6.2-sol" -> "GPT-6.2 Sol"; "" when the log did not say which model it was."""
    base, prev = bucket, None
    while base != prev:
        prev, base = base, _TAGS.sub("", base)
    if not base or base in _NO_MODEL:
        return ""
    base = re.sub(r"(?<=\d)-(?=\d{1,2}(\D|$))", ".", base)
    words = [w if re.match(r"\d|[a-z]\d", w) else w.capitalize() for w in base.split("-")]
    text = " ".join(words)
    for old, new in (("Gpt ", "GPT-"), ("Glm ", "GLM-"), ("Deepseek", "DeepSeek"), ("Minimax", "MiniMax")):
        text = text.replace(old, new)
    return text[:28]


def lab_of(bucket: str) -> tuple:
    base = bucket.rsplit("/", 1)[-1]
    return next(((name, mark) for starts, name, mark in LABS if re.match(starts, base)), (OTHER, ""))


def of(by_model: dict, asks: dict) -> dict:
    labs: dict = {}
    for bucket, b in by_model.items():
        wrote = int(b.get("output") or 0)
        if bucket == "synthetic" or not wrote:
            continue
        name, mark = lab_of(bucket)
        lab = labs.setdefault(name, {"name": name, "mark": mark, "output": 0, "models": {}})
        lab["output"] += wrote
        model = model_name(bucket)
        if model:
            lab["models"][model] = lab["models"].get(model, 0) + wrote

    agents: dict = {}
    for row in asks.get("rows") or []:
        name, lab, mark = AGENTS.get(row["agent"], (row["agent"], "", ""))
        agent = agents.setdefault(name, {"name": name, "lab": lab, "mark": mark, "prompts": 0, "on": set()})
        agent["on"].update(t["at"][:10] for t in row["turns"])
    for a in asks.get("by_agent") or []:
        name, lab, mark = AGENTS.get(a["name"], (a["name"], "", ""))
        agents.setdefault(name, {"name": name, "lab": lab, "mark": mark, "prompts": 0, "on": set()})["prompts"] += int(a["asks"])

    # A lab whose agent was used and left no tokens still counts.
    for a in agents.values():
        if a["prompts"] and a["lab"] and a["lab"] not in labs:
            labs[a["lab"]] = {"name": a["lab"], "mark": next(m for _, n, m in LABS if n == a["lab"]), "output": 0, "models": {}}

    total = sum(lab["output"] for lab in labs.values())
    out = []
    for lab in sorted(labs.values(), key=lambda x: (x["name"] == OTHER, -x["output"], x["name"])):
        models = sorted(lab["models"].items(), key=lambda kv: -kv[1])
        theirs = [a for a in agents.values() if a["prompts"] and a["lab"] == lab["name"]]
        out.append({**lab, "output_human": standup.human(lab["output"]), "share": lab["output"] / total if total else 0,
                    "prompts": sum(a["prompts"] for a in theirs),
                    "models": [{"name": n, "output": v, "output_human": standup.human(v)} for n, v in models]})
    people = []
    for a in sorted(agents.values(), key=lambda a: (-a["prompts"], a["name"])):
        if a["prompts"]:
            months: dict = {}
            for day in a["on"]:
                months[day[:7]] = months.get(day[:7], 0) + 1
            people.append({"name": a["name"], "lab": a["lab"], "mark": a["mark"], "prompts": a["prompts"],
                           "days": len(a["on"]), "months": dict(sorted(months.items()))})
    return {"labs": out, "agents": people, "model_count": sum(len(lab["models"]) for lab in out)}
