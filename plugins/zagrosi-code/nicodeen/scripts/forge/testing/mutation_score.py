"""Score mutants: how many the tests detected, by package and together, and what a failed score says."""

from __future__ import annotations

from collections import Counter

from ..core.policy import PRODUCT
from .proof_inputs import HAND_WRITTEN
from .sealed import SealError

MIN_SCORED = 5
SURVIVOR_LIMIT = 10
DETECTED, UNDETECTED = ("killed", "timeout"), ("survived", "no_coverage")
STATUSES = frozenset({*DETECTED, *UNDETECTED, "error", "skipped"})
AUTOMATIC = frozenset({"python+stryker", "stryker-vitest"})


def _rate(records: list[dict]) -> tuple[float | None, int]:
    """The share of scored mutants detected, and how many scored."""
    detected = sum(record["status"] in DETECTED for record in records)
    scored = detected + sum(record["status"] in UNDETECTED for record in records)
    return (round(detected / scored, 4) if scored else None), scored


def score_mutants(records: list[dict], threshold: float, unmutated: list[str]) -> dict:
    """Score over detected and undetected mutants. A run whose built-in mutants score nothing while files stay
    unmutated is untested, and hand-written mutants never lift built-in ones that fail the threshold on their own."""
    score, scored = _rate(records)
    own, own_scored = _rate([record for record in records if record.get("origin") != HAND_WRITTEN])
    if unmutated and not own_scored:
        outcome = "untested"
    elif scored >= MIN_SCORED:
        failing = (score is not None and score < threshold) or (
            own_scored >= MIN_SCORED and own is not None and own < threshold)
        outcome = "failed" if failing else "passed"
    else:
        outcome = "unscored"
    counts = Counter(record["status"] for record in records)
    return {"counts": dict(sorted(counts.items())), "score": score, "outcome": outcome}


def score_packages(packages: list[dict], records: list[dict], unmutated: list[str], threshold: float) -> dict:
    """Score each package independently as well as together. Good results cannot mask an untested package."""
    overall = score_mutants(records, threshold, unmutated)
    summaries = []
    for row in packages:
        files = set(row["files"])
        missed = sorted(files.intersection(unmutated))
        mutants = [item for item in records if item["path"] in files]
        summary = score_mutants(mutants, threshold, missed)
        if row["language"] == "typescript":
            # NoCoverage counts against the score, but a file with only these rows never exercised its mutants.
            uncovered = {item["path"] for item in mutants if item["status"] == "no_coverage"}
            exercised = {item["path"] for item in mutants if item["status"] in (*DETECTED, "survived")
                         and item.get("origin") != HAND_WRITTEN}
            summary["uncovered"] = sorted(uncovered - exercised)
            if missed or summary["uncovered"]:
                summary["outcome"] = "untested"
        summaries.append({**{key: row[key] for key in ("package", "language", "files", "tool")},
                          **summary, "unmutated": missed})
    outcomes = {row["outcome"] for row in summaries}
    if "untested" in outcomes:
        overall["outcome"] = "untested"
    elif "failed" in outcomes:
        overall["outcome"] = "failed"
    return {**overall, "packages": summaries}


def surviving(records: list[dict]) -> list[dict]:
    return [{**{key: record[key] for key in ("path", "line", "description")},
             **({"status": "no_coverage"} if record["status"] == "no_coverage" else {}),
             **({"origin": record["origin"]} if record.get("origin") else {})}
            for record in records if record["status"] in UNDETECTED][:SURVIVOR_LIMIT]


def gate_failure(receipt: dict) -> SealError:
    score, threshold = receipt["score"], receipt["threshold"]
    hand = any(record.get("origin") == HAND_WRITTEN for record in receipt["mutants"])
    if receipt.get("tool") in AUTOMATIC:
        if receipt["outcome"] == "untested":
            return SealError("mutation-untested", "Some changed files have no scored mutants or no test coverage. "
                             "Check unmutated and uncovered files in each package.", packages=receipt["packages"],
                             unmutated=receipt["unmutated"])
        return SealError("mutation-score-low", f"The combined or a package score is below the sealed threshold {threshold}.",
                         packages=receipt["packages"], score=score, threshold=threshold,
                         survivors=surviving(receipt["mutants"]))
    if receipt["outcome"] == "untested":
        return SealError("mutation-untested", f"No {'built-in ' if hand else ''}mutant was scored and {PRODUCT} could not mutate "
                         "some changed files (another language, or syntax this Python cannot parse); "
                         + ("wrong versions cannot stand in for those, so remove them and pass a mutation tool's report "
                            "with --report." if hand else "pass a mutation tool's report with --report."),
                         unmutated=receipt["unmutated"])
    message = f"Mutation score {score} is below the sealed threshold {threshold}."
    if hand and score is not None and score >= threshold:  # the built-in mutants failed on their own
        own, scored = _rate([record for record in receipt["mutants"] if record.get("origin") != HAND_WRITTEN])
        message = (f"Built-in mutants alone score {own} over {scored} mutants, below the sealed threshold {threshold}; "
                   f"hand-written mutants, which bring the score to {score}, cannot lift them.")
    return SealError("mutation-score-low", message, score=score, threshold=threshold,
                     survivors=surviving(receipt["mutants"]))
