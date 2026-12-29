"""Exemption/review-path screener: asks nothing, reads a small YAML-free key=value answers file and prints the
candidate 45 CFR 46.104(d) exempt categories and the reasons that rule them out. It NEVER grants exemption:
institutions decide who may determine exemption, and the IRB/HRPP office makes the call.

Usage:
  python screen_path.py answers.txt [--json]

answers.txt lines (yes/no): adults_only, interviews_surveys_or_tests, identifiable, sensitive_disclosure_risk,
deception, benign_intervention, secondary_existing_data, publicly_available, prisoners, minors, fda_regulated,
physical_procedure, collects_biospecimens, broad_consent_used.

Exit codes: 0 screened, 2 usage/input error.
"""

from __future__ import annotations

import argparse
import json
import sys

KEYS = ["adults_only", "interviews_surveys_or_tests", "identifiable", "sensitive_disclosure_risk", "deception",
        "benign_intervention", "secondary_existing_data", "publicly_available", "prisoners", "minors",
        "fda_regulated", "physical_procedure", "collects_biospecimens", "broad_consent_used"]


def load(path: str) -> dict[str, bool]:
    ans: dict[str, bool] = {}
    for n, raw in enumerate(open(path, encoding="utf-8-sig"), 1):
        line = raw.split("#")[0].strip()
        if not line:
            continue
        if "=" not in line:
            raise ValueError(f"line {n}: expected key=yes|no")
        k, v = (x.strip().lower() for x in line.split("=", 1))
        if k not in KEYS or v not in ("yes", "no"):
            raise ValueError(f"line {n}: unknown key or value ({k}={v})")
        ans[k] = v == "yes"
    missing = [k for k in KEYS if k not in ans]
    if missing:
        raise ValueError("missing answers: " + ", ".join(missing))
    return ans


def screen(a: dict[str, bool]) -> dict:
    out, blockers = [], []
    if a["fda_regulated"]:
        blockers.append("FDA-regulated: 21 CFR 50/56 apply; 46.104 exemptions do not settle FDA coverage. Ask the HRPP office")
    if a["physical_procedure"] or a["collects_biospecimens"]:
        blockers.append("physical procedures or biospecimens: none of the interview/survey exemptions fit; expect expedited or full-board review")
    if a["prisoners"]:
        blockers.append("prisoners are a Subpart C population: IRB review needed, do not self-classify")
    if a["minors"] and (a["interviews_surveys_or_tests"] or a["benign_intervention"]):
        blockers.append("minors (subpart D): 46.104(b)(3) allows (d)(2)(i)-(ii) only for educational tests or observation of public behavior without investigator participation; interviews and surveys are not exemptible; (d)(2)(iii) and (d)(3) do not apply")
    if not blockers:
        if a["interviews_surveys_or_tests"] and not a["deception"]:
            if not a["identifiable"]:
                out.append("46.104(d)(2)(i): not readily identifiable")
            elif not a["sensitive_disclosure_risk"]:
                out.append("46.104(d)(2)(ii): disclosure would not reasonably risk liability or damage to standing")
            else:
                out.append("46.104(d)(2)(iii): identifiable and sensitive: possible only with limited IRB review")
        if a["benign_intervention"] and a["adults_only"]:
            out.append("46.104(d)(3): benign behavioural intervention, adults, prospective agreement (deception needs prospective authorisation)")
        if a["secondary_existing_data"]:
            if a["publicly_available"]:
                out.append("46.104(d)(4)(i): publicly available identifiable data")
            elif not a["identifiable"]:
                out.append("46.104(d)(4)(ii): non-identifiable secondary data, no contact, no re-identification")
            elif a["broad_consent_used"]:
                out.append("46.104(d)(8): secondary use under broad consent, needs limited IRB review determinations")
    path = "candidate exempt category (determination by institution required)" if out else "not exempt on these answers: plan for expedited or full-board review"
    return {"candidate_exempt_categories": out, "blockers": blockers, "likely_path": path,
            "caveat": "screening aid only; the institution decides exemption and review level"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("answers")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = screen(load(a.answers))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(res["likely_path"])
        for x in res["candidate_exempt_categories"] + res["blockers"]:
            print("-", x)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
