"""Which decisions an agent takes by itself, which it takes for now while it asks, and which wait for the user."""
from __future__ import annotations

from collections.abc import Mapping
import difflib
from pathlib import Path

from ..core import storage as _storage
from ..implement import usage as _usage
from ..overnight import unattended as _unattended

LEVELS = {  # From the widest to the strictest.
    "decide": "decides by itself and logs it",
    "assume": "asks, and goes on with its recommendation until you answer",
    "wait": "asks, and builds nothing that depends on it until you answer",
}
TOPICS = {
    "naming": ("decide", "names in the code"),
    "structure": ("decide", "how the code is organized inside"),
    "tests": ("decide", "how it is tested"),
    "defaults": ("decide", "default values that are easy to change"),
    "wording": ("decide", "labels, messages and other small texts"),
    "dependencies": ("assume", "libraries and services the project comes to depend on"),
    "interface": ("assume", "what others build on, such as public APIs, options and file formats"),
    "schema": ("assume", "how stored data is laid out, and its migrations"),
    "scope": ("assume", "what the product does where the brief says nothing"),
    "money": ("wait", "prices, payments and anything that spends money"),
    "data": ("wait", "deleting or overwriting what cannot be restored"),
    "security": ("wait", "sign-in, permissions, secrets and personal data"),
    "legal": ("wait", "licenses, legal texts and what users agree to"),
    "publishing": ("wait", "releases, deployments and messages to others"),
}
# Going on with a guess would already have spent, deleted or sent something, and silence is never a yes.
NEVER_ASSUMED = ("money", "data", "publishing")


def read(target: Path) -> dict[str, str]:
    """Each topic's level: the user's own over the defaults."""
    path = target / _usage.CONFIG
    config = _storage.load_json(path) if _storage.looked_up(path).exists() else {}
    chosen = config.get("decisions", {}) if isinstance(config, dict) else None
    if not isinstance(chosen, dict):
        raise ValueError(f'{path}: `decisions` gives topics their levels, as in {{"dependencies": "wait"}}.')
    for topic, level in chosen.items():
        near = [] if topic in TOPICS else difflib.get_close_matches(topic.lower(), TOPICS, 1, .7)
        if near:
            raise ValueError(f"{path}: there is no topic `{topic}` in `decisions`; the nearest is `{near[0]}`.")
        if not isinstance(level, str) or level not in LEVELS:
            raise ValueError(f"{path}: `decisions.{topic}` is one of {', '.join(LEVELS)}, not {level!r}.")
        if level == "assume" and topic in NEVER_ASSUMED:
            raise ValueError(f"{path}: `decisions.{topic}` cannot be `assume`: a guess about {TOPICS[topic][1]} cannot be taken "
                             "back. Choose `wait`, or `decide` to leave it to the agent.")
    return {**{topic: level for topic, (level, _) in TOPICS.items()}, **chosen}


def in_force(target: Path) -> dict[str, str]:
    """The levels that hold here. An agent can write the file, so a session nobody watches goes by what the user
    approved, or by the file where that is stricter."""
    levels = read(target)
    if (approved := _unattended.approval()) is None:
        return levels
    return {topic: max(level, levels.get(topic, level), key=list(LEVELS).index)
            for topic, level in approved["decisions"].items()}


def decided_by(topic: str) -> str:
    """Who a decision log names for what the policy leaves to the agent. A costly choice is the user's there, and is
    allowed only where they said so."""
    if topic in TOPICS and TOPICS[topic][0] == "decide":
        return "decided by `default`"
    return f"decided by `user`, with “{_usage.CONFIG} leaves {topic} to the agent” as the rationale"


def about(levels: Mapping[str, str]) -> dict[str, str]:
    """What each topic covers. One that the user added says it by its name."""
    return {topic: TOPICS[topic][1] if topic in TOPICS else topic for topic in levels}


def described(levels: Mapping[str, str]) -> list[str]:
    """The policy in plain words, one line for each level."""
    lines, topics = [], about(levels)
    for level, meaning in LEVELS.items():
        if chosen := [topics[topic] for topic in levels if levels[topic] == level]:
            lines.append(f"{meaning[0].upper()}{meaning[1:]}: {'; '.join(chosen)}.")
    return lines


def listed(levels: Mapping[str, str]) -> list[str]:
    """The policy with the name of each topic, as the settings and `question ask` take it."""
    lines, topics = [], about(levels)
    for level, meaning in LEVELS.items():
        if chosen := [f"  {topic:<14}{topics[topic]}" for topic in levels if levels[topic] == level]:
            lines += [*([""] if lines else []), f"{level}: the agent {meaning.replace('you answer', 'the user answers')}", *chosen]
    return lines
