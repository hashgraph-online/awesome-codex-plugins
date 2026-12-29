"""How many words each plan and project file may have at each depth."""

from __future__ import annotations

WORD_BUDGETS = {
    "lean": {
        "spec": 500,
        "research": 400,
        "plan": 800,
        "tdd": 400,
        "review": 150,
        "integration_notes": 150,
        "section_index": 150,
        "section": 300,
    },
    "fast": {
        "spec": 500,
        "research": 400,
        "plan": 800,
        "tdd": 400,
        "review": 150,
        "integration_notes": 150,
        "section_index": 150,
        "section": 300,
    },
    "standard": {
        "spec": 1200,
        "research": 1200,
        "plan": 2500,
        "tdd": 1200,
        "review": 500,
        "integration_notes": 500,
        "section_index": 500,
        "section": 700,
    },
    "deep": {
        "spec": 1800,
        "research": 1800,
        "plan": 4000,
        "tdd": 1600,
        "review": 800,
        "integration_notes": 800,
        "section_index": 700,
        "section": 1000,
    },
}

PROJECT_WORD_BUDGETS = {
    "lean": {"manifest": 300, "spec": 250},
    "fast": {"manifest": 300, "spec": 250},
    "standard": {"manifest": 700, "spec": 500},
    "deep": {"manifest": 1000, "spec": 800},
}


def budgets(depth: str) -> dict[str, int]:
    return WORD_BUDGETS.get(depth, WORD_BUDGETS["standard"])
