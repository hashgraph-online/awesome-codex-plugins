"""Gate G4: recompute a proposal budget from its line items and compare with the stated totals.

The script does arithmetic only. It never supplies a rate. Every rate (escalation, fringe,
indirect/F&A, salary cap, module size, direct-cost cap) must come from the user's input with a
`source` (rate agreement, budget office, call text). A rate without a source fails the check.

Input (YAML or JSON), see assets/budget.example.yaml:
    currency, years, items[], optional escalation{rate, applies_to, source},
    indirect{rate, base: MTDC|TDC|salaries|none, exclude_categories[], subaward_base_cap, source},
    salary_cap{amount, source}, caps{direct_per_year, source}, modular{module, source},
    stated{direct[], indirect[], total}
Personnel items: base_salary, months (number or per-year list), fringe_rate + fringe_source.
Other items: amounts (per-year list) or amount + every_year: true.

Usage:
    python scripts/budget_check.py budget.yaml
    python scripts/budget_check.py budget.yaml --json --tolerance 1

Exit codes: 0 = arithmetic consistent and within declared caps, 1 = mismatch, cap exceeded or
unsourced rate, 2 = usage or input error.
"""

from __future__ import annotations

import argparse

from _common import EXIT_FAIL, EXIT_OK, emit, load_data, setup_console, usage_error

BASES = {"MTDC", "TDC", "salaries", "none"}


def per_year(value, years: int, name: str) -> list[float]:
    if isinstance(value, list):
        if len(value) != years:
            usage_error(f"{name}: list has {len(value)} entries, budget has {years} years")
        return [float(v or 0) for v in value]
    return [float(value or 0)] * years


def _need_source(obj: dict | None, label: str, problems: list[str]) -> None:
    if obj and obj.get("rate", obj.get("amount", obj.get("module", obj.get("direct_per_year")))) not in (None, 0) \
            and not str(obj.get("source", "")).strip():
        problems.append(f"{label} has no source: give the rate agreement, policy or call text it comes from")


def compute(b: dict) -> dict:
    years = int(b.get("years") or 0)
    if years < 1:
        usage_error("years must be a positive integer")
    problems: list[str] = []
    esc = b.get("escalation") or {}
    ind = b.get("indirect") or {"base": "none"}
    _need_source(esc, "escalation", problems)
    _need_source(ind, "indirect (F&A) rate", problems)
    _need_source(b.get("salary_cap"), "salary_cap", problems)
    _need_source(b.get("caps"), "caps", problems)
    _need_source(b.get("modular"), "modular", problems)
    base_kind = str(ind.get("base", "none"))
    if base_kind not in BASES:
        usage_error(f"indirect.base must be one of {sorted(BASES)}")
    if base_kind == "MTDC" and "subaward_base_cap" in ind and not str(ind.get("source", "")).strip():
        problems.append("indirect.subaward_base_cap needs the same source as the rate")
    rate_esc = float(esc.get("rate") or 0)
    applies = set(esc.get("applies_to") or [])
    cap = (b.get("salary_cap") or {}).get("amount")
    excl = set(ind.get("exclude_categories") or [])
    direct = [0.0] * years
    base = [0.0] * years
    salaries = [0.0] * years
    lines = []
    for it in b.get("items") or []:
        cat, name = it.get("category", "other"), it.get("name", "?")
        row = [0.0] * years
        if cat == "personnel":
            if it.get("fringe_rate") and not str(it.get("fringe_source", "")).strip():
                problems.append(f"{name}: fringe_rate has no fringe_source")
            months = per_year(it.get("months", 0), years, f"{name}.months")
            for y in range(years):
                sal = float(it.get("base_salary") or 0) * ((1 + rate_esc) ** y if "personnel" in applies else 1)
                if cap and sal > float(cap):
                    problems.append(f"{name} year {y + 1}: salary {sal:,.0f} above declared cap {float(cap):,.0f}; "
                                    "request at the cap and note it")
                    sal = float(cap)
                if months[y] > 12:
                    problems.append(f"{name} year {y + 1}: {months[y]} person-months exceeds 12")
                s = sal * months[y] / 12
                salaries[y] += s
                row[y] = s * (1 + float(it.get("fringe_rate") or 0))
        else:
            if "amounts" in it:
                row = per_year(it["amounts"], years, name)
            else:
                amt = float(it.get("amount") or 0)
                row = [amt * ((1 + rate_esc) ** y if cat in applies else 1) if (it.get("every_year") or y == 0) else 0.0
                       for y in range(years)]
        sub_cap_left = float(ind.get("subaward_base_cap", 0) or 0) if cat == "subaward" else 0.0
        for y in range(years):
            direct[y] += row[y]
            if base_kind == "TDC":
                base[y] += row[y]
            elif base_kind == "MTDC":
                if cat == "subaward":
                    take = min(row[y], sub_cap_left)
                    sub_cap_left -= take
                    base[y] += take
                elif cat not in excl:
                    base[y] += row[y]
        lines.append({"category": cat, "name": name, "per_year": [round(v, 2) for v in row]})
    if base_kind == "salaries":
        base = salaries[:]
    rate = float(ind.get("rate") or 0) if base_kind != "none" else 0.0
    indirect = [base[y] * rate for y in range(years)]
    total = [direct[y] + indirect[y] for y in range(years)]
    caps = b.get("caps") or {}
    if caps.get("direct_per_year"):
        for y in range(years):
            if direct[y] > float(caps["direct_per_year"]) + 0.005:
                problems.append(f"year {y + 1}: direct {direct[y]:,.2f} exceeds declared cap {caps['direct_per_year']:,}")
    mod = (b.get("modular") or {}).get("module")
    if mod:
        for y in range(years):
            if round(direct[y], 2) % float(mod):
                problems.append(f"year {y + 1}: direct {direct[y]:,.2f} is not a multiple of the module {mod:,}")
    return {"currency": b.get("currency", ""), "years": years, "items": lines,
            "direct": [round(v, 2) for v in direct], "indirect_base": [round(v, 2) for v in base],
            "indirect": [round(v, 2) for v in indirect], "total_per_year": [round(v, 2) for v in total],
            "total": round(sum(total), 2), "problems": problems}


def compare(res: dict, stated: dict, tol: float) -> None:
    for key in ("direct", "indirect"):
        if key in stated:
            vals = per_year(stated[key], res["years"], f"stated.{key}")
            for y, (a, b) in enumerate(zip(vals, res[key])):
                if abs(a - b) > tol:
                    res["problems"].append(f"stated {key} year {y + 1} = {a:,.2f}, recomputed {b:,.2f}")
    if "total" in stated and abs(float(stated["total"]) - res["total"]) > tol:
        res["problems"].append(f"stated total {float(stated['total']):,.2f}, recomputed {res['total']:,.2f}")


def main(argv: list[str] | None = None) -> int:
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("budget", help="budget.yaml or budget.json")
    ap.add_argument("--tolerance", type=float, default=1.0, help="allowed rounding difference (default 1.0)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    b = load_data(args.budget)
    if not isinstance(b, dict) or not b.get("items"):
        usage_error("budget must be a mapping with an items list")
    res = compute(b)
    compare(res, b.get("stated") or {}, args.tolerance)
    res["pass"] = not res["problems"]
    cur = res["currency"]
    lines = [f"year {y + 1}: direct {d:,.2f}  indirect {i:,.2f}  total {t:,.2f} {cur}"
             for y, (d, i, t) in enumerate(zip(res["direct"], res["indirect"], res["total_per_year"]))]
    lines += [f"project total: {res['total']:,.2f} {cur}"] + [f"PROBLEM  {p}" for p in res["problems"]]
    lines.append("PASS" if res["pass"] else "FAIL")
    emit(res, args.json, lines)
    return EXIT_OK if res["pass"] else EXIT_FAIL


if __name__ == "__main__":
    raise SystemExit(main())
