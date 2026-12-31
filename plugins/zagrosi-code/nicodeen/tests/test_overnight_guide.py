"""The guides on unattended runs say what the code does: its policy, its commands and the words of its pages."""
from __future__ import annotations

import json
import re
import shlex

import pytest

from attestation_support import forge
from forge_test_helpers import ROOT
from test_overnight_start import House
from test_policy import config

PERSON = (ROOT / "docs7/overnight.mdx").read_text(encoding="utf-8")
AGENT = (ROOT / "skills/nicodeen/references/overnight.md").read_text(encoding="utf-8")


def blocks(text: str, language: str) -> list[str]:
    return [re.sub(r"\\\n\s*", "", block) for block in re.findall(rf"^ *```{language}\n(.*?)^ *```", text, re.M | re.S)]


def test_the_policy_table_is_the_default_policy(tmp_path):
    rows = re.findall(r"^\| `(\w+)` \| [^|]+ \| ([^|]+) \|$", PERSON, re.M)
    policy = forge().decision_policy.read(tmp_path)
    assert {topic: level for level, topics in rows for topic in re.findall(r"`(\w+)`", topics)} == policy
    assert "Money, deleted data and published work can't be assumed." in PERSON
    assert set(forge().decision_policy.NEVER_ASSUMED) == {"money", "data", "publishing"}


def test_the_words_for_a_proof_mean_the_same_in_the_guide_as_on_the_page():
    rows = re.findall(r"^\| (Proven|Checked|Claimed) \| (.+) \|$", PERSON, re.M)
    assert {word.lower(): meaning[0].lower() + meaning[1:] for word, meaning in rows} == forge().overnight_report.PROOFS


@pytest.mark.parametrize("text", [PERSON, AGENT], ids=["person", "agent"])
def test_an_example_policy_is_one_the_helper_takes(text, tmp_path):
    examples = [json.loads(found) for found in re.findall(r'\{ ?"decisions": \{.*?\} ?\}', text)]
    assert examples
    for example in examples:
        config(tmp_path, example["decisions"])
        assert example["decisions"].items() <= forge().decision_policy.read(tmp_path).items()


def commands() -> list[str]:
    typed = [line for block in blocks(PERSON, "bash") for line in block.splitlines() if line.startswith("python3")]
    inline = re.findall(r"`(\{helper\} [^`]+|(?:overnight|question|undo) \w+)`", AGENT)
    return [*typed, *(line.strip() for block in blocks(AGENT, "bash") for line in block.splitlines()), *inline]


@pytest.mark.parametrize("line", commands())
def test_every_command_in_the_guides_exists(line):
    argv = [word for word in shlex.split(line.replace('python3 "$helper"', "").replace("{helper}", "")) if word != "--pretty"]
    parser = forge().cli.build_parser()
    if len(argv) == 2:  # A name in the text: what it takes is elsewhere.
        with pytest.raises(SystemExit) as end:
            parser.parse_args([*argv, "--help"])
        assert end.value.code == 0
    else:
        parser.parse_args(argv)


def test_the_topics_the_agent_is_told_about_exist():
    topics = set(forge().decision_policy.TOPICS)
    assert set(re.findall(r"--topic (\w+)", AGENT)) <= topics
    named, = re.findall(r"with the topic\s+((?:`\w+`(?:, | or )?)+)", AGENT)
    assert set(re.findall(r"`(\w+)`", named)) <= topics


def test_the_preview_in_the_guide_reads_like_the_real_one(tmp_path, monkeypatch):
    house = House(tmp_path, monkeypatch)
    real = forge().overnight_start._text(house.start("--until", "07:00")[1])
    shown = next(block for block in blocks(PERSON, "text") if "It may not" in block).splitlines()
    titles = [line for line in shown if line and not line.startswith((" ", "Build "))]
    assert titles == ["It may", "On questions, it", "It may not", "It ends"] and set(titles) <= set(real)
    for line in shown:
        if line.startswith("  - "):  # Up to where the names of this one project begin.
            words = re.split(r"[/`:\d]", line)[0]
            assert any(said.startswith(words) for said in real), line
