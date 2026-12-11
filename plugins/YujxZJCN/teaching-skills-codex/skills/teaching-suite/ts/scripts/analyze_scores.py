#!/usr/bin/env python3
"""Local privacy-preserving deterministic statistics for Teaching Skills.

Computes exact, reproducible statistics locally so raw student spreadsheets never need
to enter an LLM context and numbers are never mental-math'd by a model. Automatically
strips PII columns (name, email, student_id, 姓名, 学号, etc.) and replaces row
identities with ephemeral pseudonyms (S001, S002, ...) before any computation.

Supported modes:
  item    — Post-exam item difficulty (p), 27% discrimination (D), corrected item-total r,
            distractor frequencies (with --key), and Cronbach's alpha / KR-20.
  grades  — Final-grade distribution, shape diagnostics, and what-if cutoff counts
            (US A–F and CN 百分制/优秀率; aggregates only).
  cohort  — Pre-test / diagnostic readiness aggregates, heterogeneity shape, response-rate
            caveat, and optional pseudonymous grouping (--group heterogeneous|homogeneous).
  ta      — Cross-TA grading consistency (pseudonymized TA-A/TA-B per-criterion stats,
            spread flags, double-grade agreement; never a TA league table).
  evals   — Student evaluation scalar distributions (counts per point, median, IQR,
            straight-lining rate, mandatory Pedagogy Foundations §11 caveat).

Dependencies: Python 3 stdlib only for CSV/JSON; optional openpyxl for .xlsx (degrades honestly).

Usage:
  python3 scripts/analyze_scores.py --mode item scores.csv [--key key.json] [--json]
  python3 scripts/analyze_scores.py --mode grades grades.csv [--passport course_passport.yaml] [--preset CN]
  python3 scripts/analyze_scores.py --mode cohort diag.csv [--enrolled 90] [--group heterogeneous --group-size 4]
  python3 scripts/analyze_scores.py --mode ta ta_scores.csv [--grader-col grader]
  python3 scripts/analyze_scores.py --mode evals evals.csv [--preset CN]

Exit: 0 ok · 2 error.
"""

import argparse
import csv
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

PII_COL_RE = re.compile(
    r"^(?:name|full[_\s-]?name|first[_\s-]?name|last[_\s-]?name|student(?:[_\s-]?(?:name|id|email|mail|no|num|number))?|"
    r"email|e-mail|mail|campus[_\s-]?(?:id|email)|sis[_\s-]?(?:user|login)[_\s-]?id|integration[_\s-]?id|"
    r"sid|uid|netid|user[_\s-]?id|username|login[_\s-]?id|login|id|phone|mobile|"
    r"姓名|名字|学生|学生姓名|学号|学生学号|考号|准考证号|邮箱|电子邮箱|电子邮件|"
    r"手机号|电话|联系电话|联系方式|微信号|微信|qq号?|身份证号?)(?:\s*[（(][^）)]*[）)])?$",
    re.I,
)


def _read_csv_rows(p):
    """Read CSV with UTF-8-SIG first, falling back cleanly to GB18030/GBK/Latin-1 for CN Windows exports."""
    raw_bytes = p.read_bytes()
    text = None
    for enc in ("utf-8-sig", "gb18030", "gbk", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError(f"unable to decode CSV file {p}")
    import io
    reader = csv.DictReader(io.StringIO(text, newline=""))
    rows = []
    for row in reader:
        cleaned = {k.strip(): v for k, v in row.items() if k is not None and str(k).strip()}
        if any(v is not None and str(v).strip() for v in cleaned.values()):
            rows.append(cleaned)
    return rows


def _read_xlsx_rows(p):
    """Read XLSX with smart header detection (skips leading blank / single-cell title banner rows)."""
    try:
        import openpyxl
    except ImportError as exc:
        raise RuntimeError(
            "openpyxl is required to read .xlsx files. Install with: pip install openpyxl "
            "(or export the spreadsheet to .csv first)."
        ) from exc
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    try:
        ws = wb.active
        all_rows = [list(r) for r in ws.iter_rows(values_only=True)]
    finally:
        wb.close()
    non_empty = [r for r in all_rows if any(v is not None and str(v).strip() for v in r)]
    if not non_empty:
        return []
    # Detect banner/title rows: a row with <=1 non-empty cell followed by a multi-cell header row
    hdr_idx = 0
    for idx in range(min(10, len(non_empty) - 1)):
        filled_cur = sum(1 for v in non_empty[idx] if v is not None and str(v).strip())
        filled_next = sum(1 for v in non_empty[idx + 1] if v is not None and str(v).strip())
        if filled_cur <= 1 and filled_next >= 2:
            hdr_idx = idx + 1
        else:
            break
    header_row = non_empty[hdr_idx]
    headers = [str(h).strip() if (h is not None and str(h).strip()) else f"col_{i}"
               for i, h in enumerate(header_row)]
    out = []
    for vals in non_empty[hdr_idx + 1:]:
        if any(v is not None and str(v).strip() for v in vals):
            out.append(dict(zip(headers, vals)))
    return out


def load_table(path):
    """Load CSV, JSON (list of dicts), or XLSX (if openpyxl installed) and strip PII columns."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    suf = p.suffix.lower()
    raw_rows = []
    if suf == ".csv":
        raw_rows = _read_csv_rows(p)
    elif suf == ".json":
        obj = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(obj, dict) and "rows" in obj:
            raw_rows = obj["rows"]
        elif isinstance(obj, list):
            raw_rows = obj
        else:
            raise ValueError("JSON input must be a list of row objects (or {'rows': [...]})")
    elif suf in (".xlsx", ".xlsm"):
        raw_rows = _read_xlsx_rows(p)
    else:
        raise ValueError(f"unsupported table format '{suf}' (use .csv, .json, or .xlsx)")

    if not raw_rows:
        raise ValueError("input table contains 0 rows")

    # Strip PII columns immediately and assign ephemeral pseudonyms
    all_cols = [c for c in raw_rows[0].keys() if c is not None and str(c).strip()]
    stripped_cols = [c for c in all_cols if PII_COL_RE.match(str(c).strip())]
    kept_cols = [c for c in all_cols if c not in stripped_cols]

    clean_rows = []
    for idx, row in enumerate(raw_rows, 1):
        rec = {"_pseudo_id": f"S{idx:03d}"}
        for c in kept_cols:
            rec[c] = row.get(c)
        clean_rows.append(rec)

    return clean_rows, kept_cols, stripped_cols


def _to_float(val):
    if val is None or isinstance(val, bool):
        return None
    s = str(val).strip()
    if s == "" or s.lower() in ("na", "n/a", "null", "none", "-"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _percentile(sorted_vals, pct):
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def _pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def _skewness(vals):
    n = len(vals)
    if n < 3:
        return 0.0
    m = sum(vals) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / n)
    if sd == 0:
        return 0.0
    return sum(((v - m) / sd) ** 3 for v in vals) / n


def _numeric_cols(rows, cols, exclude=()):
    excl = set(exclude)
    out = []
    for c in cols:
        if c in excl:
            continue
        nums = [_to_float(r.get(c)) for r in rows]
        if sum(1 for v in nums if v is not None) >= max(1, len(rows) // 2):
            out.append(c)
    return out


# --- Mode 1: Item Analysis ----------------------------------------------------

def analyze_items(rows, cols, key_map=None, max_scores=None):
    n = len(rows)
    max_scores = max_scores or {}
    item_cols = [c for c in cols if (key_map and c in key_map) or not key_map]
    if not key_map:
        item_cols = _numeric_cols(rows, cols)
    if not item_cols:
        raise ValueError("no item columns found to analyze")

    # Build numeric score matrix + raw response matrix (for distractor counts)
    scores_matrix = []
    raw_responses = {c: [] for c in item_cols}
    item_max = {}

    for c in item_cols:
        if key_map and c in key_map:
            item_max[c] = float(max_scores.get(c, 1.0))
        else:
            vals = [_to_float(r.get(c)) for r in rows]
            valid = [v for v in vals if v is not None]
            inferred = max(valid) if valid else 1.0
            item_max[c] = float(max_scores.get(c, inferred if inferred > 0 else 1.0))

    for r in rows:
        row_scores = {}
        for c in item_cols:
            raw = str(r.get(c) or "").strip()
            raw_responses[c].append(raw)
            if key_map and c in key_map:
                ans = str(key_map[c]).strip().upper()
                row_scores[c] = item_max[c] if raw.upper() == ans else 0.0
            else:
                v = _to_float(r.get(c))
                row_scores[c] = v if v is not None else 0.0
        scores_matrix.append(row_scores)

    totals = [sum(rs.values()) for rs in scores_matrix]
    ranked = sorted(range(n), key=lambda i: totals[i], reverse=True)
    k27 = max(1, round(n * 0.27))
    upper_idx = set(ranked[:k27])
    lower_idx = set(ranked[-k27:])

    items_out = []
    item_vars = []
    for c in item_cols:
        vals = [scores_matrix[i][c] for i in range(n)]
        mx = item_max[c]
        p = (sum(vals) / (n * mx)) if (n and mx > 0) else 0.0
        p_up = sum(vals[i] for i in upper_idx) / (len(upper_idx) * mx)
        p_lo = sum(vals[i] for i in lower_idx) / (len(lower_idx) * mx)
        disc = p_up - p_lo
        rest_totals = [totals[i] - vals[i] for i in range(n)]
        r_pb = _pearson(vals, rest_totals)
        var = statistics.pvariance(vals) if n > 1 else 0.0
        item_vars.append(var)

        flags = []
        if disc < 0:
            flags.append("check-key-or-inverted-discrimination")
        elif disc < 0.20 and n >= 10:
            flags.append("low-discrimination")
        if p > 0.90:
            flags.append("very-easy")
        elif p < 0.30:
            flags.append("very-hard")

        rec = {
            "item": c,
            "max_score": mx,
            "difficulty_p": round(p, 3),
            "discrimination_D27": round(disc, 3),
            "corrected_item_total_r": round(r_pb, 3) if r_pb is not None else None,
            "flags": flags or ["ok"],
        }
        if key_map and c in key_map:
            counts = Counter(raw_responses[c])
            dist = {}
            for opt, cnt in sorted(counts.items()):
                up_cnt = sum(1 for i in upper_idx if raw_responses[c][i] == opt)
                lo_cnt = sum(1 for i in lower_idx if raw_responses[c][i] == opt)
                dist[opt or "(blank)"] = {
                    "count": cnt,
                    "pct": round(100 * cnt / n, 1),
                    "upper_27": up_cnt,
                    "lower_27": lo_cnt,
                }
            rec["correct_key"] = str(key_map[c])
            rec["distractors"] = dist
        items_out.append(rec)

    # Cronbach's alpha / KR-20
    k = len(item_cols)
    tot_var = statistics.pvariance(totals) if n > 1 else 0.0
    alpha = None
    if k > 1 and tot_var > 0:
        alpha = round((k / (k - 1)) * (1 - sum(item_vars) / tot_var), 3)

    caveats = []
    if n < 30:
        caveats.append(f"Small sample (N={n} < 30): discrimination and reliability estimates are noisy — treat as directional flags, not hard cutoffs.")
    return {
        "mode": "item",
        "n": n,
        "k_items": k,
        "total_summary": {
            "mean": round(statistics.mean(totals), 2),
            "median": round(statistics.median(totals), 2),
            "sd": round(statistics.pstdev(totals), 2) if n > 1 else 0.0,
            "min": round(min(totals), 2),
            "max": round(max(totals), 2),
            "cronbach_alpha_kr20": alpha,
        },
        "items": items_out,
        "caveats": caveats,
    }


# --- Mode 2: Grade Distribution & What-If Cutoffs -----------------------------

def analyze_grades(rows, cols, weights=None, preset="US", custom_cutoffs=None):
    num_cols = _numeric_cols(rows, cols)
    if not num_cols:
        raise ValueError("no numeric score columns found")

    if weights:
        missing_cols = [comp for comp in weights if comp not in cols]
        if missing_cols:
            raise ValueError(
                f"weights reference column(s) not found in table: {', '.join(missing_cols)} "
                f"(available: {', '.join(cols)})"
            )
        w_sum = sum(weights.values())
        if w_sum <= 0:
            raise ValueError("weights sum must be positive")
        finals = []
        for r in rows:
            val = 0.0
            for comp, w in weights.items():
                v = _to_float(r.get(comp))
                if v is not None:
                    val += v * (w / w_sum)
            finals.append(round(val, 2))
        col_used = f"weighted({', '.join(weights.keys())})"
    else:
        col = next((c for c in num_cols if c.lower() in ("total", "final", "score", "grade", "总评", "总分")), num_cols[-1])
        col_used = col
        finals = [v for v in (_to_float(r.get(col)) for r in rows) if v is not None]
        if not finals:
            raise ValueError(f"column '{col}' has no numeric grades")

    sf = sorted(finals)
    nf = len(sf)
    mean_v = statistics.mean(sf)
    med_v = statistics.median(sf)
    sd_v = statistics.pstdev(sf) if nf > 1 else 0.0
    q1 = _percentile(sf, 25)
    q3 = _percentile(sf, 75)
    skew = _skewness(sf)

    # Histogram in 10-pt bands
    bands = Counter()
    for x in sf:
        b = min(90, max(0, int(x // 10) * 10))
        label = "90-100" if b == 90 else f"{b}-{b+9}"
        bands[label] += 1
    hist = {lbl: bands.get(lbl, 0) for lbl in
            ["0-9", "10-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70-79", "80-89", "90-100"]}

    # Shape diagnosis
    shape = "roughly symmetric"
    if skew < -0.7:
        shape = "left-skewed (ceiling cluster / long lower tail)"
    elif skew > 0.7:
        shape = "right-skewed (floor cluster / high tail)"

    def apply_cutoffs(spec):
        counts = {lbl: 0 for lbl, _ in spec}
        counts["below"] = 0
        for x in sf:
            placed = False
            for lbl, cut in spec:
                if x >= cut:
                    counts[lbl] += 1
                    placed = True
                    break
            if not placed:
                counts["below"] += 1
        return {k: {"count": v, "pct": round(100 * v / nf, 1)} for k, v in counts.items()}

    scenarios = {}
    if custom_cutoffs:
        scenarios["custom"] = apply_cutoffs(custom_cutoffs)
    if preset == "CN":
        scenarios["CN_standard_5band"] = apply_cutoffs([("优秀(>=90)", 90), ("良好(80-89)", 80), ("中等(70-79)", 70), ("及格(60-69)", 60)])
        scenarios["CN_strict_A92"] = apply_cutoffs([("优秀(>=92)", 92), ("良好(80-91)", 80), ("中等(70-79)", 70), ("及格(60-69)", 60)])
    else:
        scenarios["US_standard_90_80_70_60"] = apply_cutoffs([("A(>=90)", 90), ("B(80-89)", 80), ("C(70-79)", 70), ("D(60-69)", 60)])
        scenarios["US_plus_minus_A93"] = apply_cutoffs([("A(>=93)", 93), ("A-(90-92)", 90), ("B(80-89)", 80), ("C(70-79)", 70), ("D(60-69)", 60)])

    caveats = ["Aggregates only — final grade cutoffs are solely the professor's decision."]
    if preset == "CN":
        exc_pct = round(100 * sum(1 for x in sf if x >= 90) / nf, 1)
        if exc_pct > 30:
            caveats.append(f"CN preset note: >=90 share is {exc_pct}% (check institutional 优秀率 guidance if applicable).")
    if nf < 20:
        caveats.append(f"Small cohort (N={nf} < 20): shape statistics and curves are unstable; avoid norm-referenced curving.")

    return {
        "mode": "grades",
        "preset": preset,
        "column_used": col_used,
        "n": nf,
        "summary": {
            "mean": round(mean_v, 2),
            "median": round(med_v, 2),
            "sd": round(sd_v, 2),
            "q1": round(q1, 2),
            "q3": round(q3, 2),
            "iqr": round(q3 - q1, 2),
            "min": round(sf[0], 2),
            "max": round(sf[-1], 2),
            "skewness": round(skew, 3),
            "shape": shape,
        },
        "histogram": hist,
        "what_if_cutoffs": scenarios,
        "caveats": caveats,
    }


# --- Mode 3: Cohort Readiness & Pseudonymous Grouping -------------------------

def analyze_cohort(rows, cols, enrolled=None, group_strategy=None, group_size=4):
    n = len(rows)
    num_cols = _numeric_cols(rows, cols)
    if not num_cols:
        raise ValueError("no numeric diagnostic columns found")

    concepts = []
    col_scales = {}
    for c in num_cols:
        vals = [v for v in (_to_float(r.get(c)) for r in rows) if v is not None]
        if not vals:
            continue
        mx = max(vals)
        scale = 1.0 if mx <= 1.0 else (100.0 if mx > 10.0 else mx)
        col_scales[c] = scale if scale > 0 else 1.0
        pcts = [v / col_scales[c] for v in vals]
        mean_pct = round(100 * statistics.mean(pcts), 1)
        low_share = sum(1 for x in pcts if x < 0.4) / len(pcts)
        high_share = sum(1 for x in pcts if x >= 0.8) / len(pcts)
        mid_share = 1.0 - low_share - high_share
        shape = "bimodal (differentiation case)" if (low_share >= 0.25 and high_share >= 0.25 and mid_share <= 0.35) else (
            "high-readiness" if mean_pct >= 75 else ("low-readiness" if mean_pct <= 45 else "mixed")
        )
        concepts.append({
            "concept": c,
            "n_valid": len(vals),
            "mean_pct": mean_pct,
            "low_band_pct": round(100 * low_share, 1),
            "mid_band_pct": round(100 * mid_share, 1),
            "high_band_pct": round(100 * high_share, 1),
            "shape": shape,
        })

    resp_rate = round(100 * n / enrolled, 1) if enrolled and enrolled > 0 else None
    caveats = [
        "Non-respondents are not random; aggregates describe respondents on this date, not the entire enrolled class.",
        "Describes current measured readiness only — never predict individual trajectories or assign permanent ability tracks.",
    ]
    if n < 15:
        caveats.append(f"Small sample (N={n} < 15): heterogeneity shape is tentative.")

    result = {
        "mode": "cohort",
        "n_respondents": n,
        "enrolled": enrolled,
        "response_rate_pct": resp_rate,
        "concepts": concepts,
        "caveats": caveats,
    }

    if group_strategy:
        if group_size < 2:
            raise ValueError("group_size must be >= 2")
        # Compute per-student normalized composite readiness across measured numeric columns
        # (normalized to [0, 1] per column so a 0–100 column never drowns out a 0–5 column).
        scored = []
        for r in rows:
            norm_vals = []
            for c in num_cols:
                v = _to_float(r.get(c))
                if v is not None:
                    norm_vals.append(v / col_scales.get(c, 1.0))
            scored.append((r["_pseudo_id"], sum(norm_vals) / len(norm_vals) if norm_vals else 0.0))
        scored.sort(key=lambda x: x[1], reverse=True)
        n_groups = max(1, math.ceil(len(scored) / group_size))
        groups = [[] for _ in range(n_groups)]
        if group_strategy == "heterogeneous":
            # Snake draft across readiness ranking to maximize within-group spread
            for idx, (pid, _sc) in enumerate(scored):
                band = idx // n_groups
                pos = idx % n_groups
                g_idx = pos if band % 2 == 0 else (n_groups - 1 - pos)
                groups[g_idx].append(pid)
        elif group_strategy == "homogeneous":
            for idx, (pid, _sc) in enumerate(scored):
                groups[min(n_groups - 1, idx // group_size)].append(pid)
        else:
            raise ValueError(f"unsupported group strategy '{group_strategy}' (use heterogeneous or homogeneous)")

        result["grouping"] = {
            "strategy": group_strategy,
            "target_size": group_size,
            "rotation_note": "Groups are temporary snapshots of this diagnostic — rotate by activity/unit and NEVER label publicly by ability.",
            "groups": {f"Group {chr(ord('A') + i) if i < 26 else i + 1}": members for i, members in enumerate(groups)},
        }
    return result


# --- Mode 4: Cross-TA Grading Consistency -------------------------------------

def analyze_ta(rows, cols, grader_col=None, item_id_col=None):
    gcol = grader_col or next((c for c in cols if re.search(r"grader|ta|rater|阅卷|助教", c, re.I)), None)
    if not gcol or gcol not in cols:
        raise ValueError("grader column not found (pass --grader-col <name>)")
    scols = _numeric_cols(rows, cols, exclude=(gcol, item_id_col or ""))
    if not scols:
        raise ValueError("no numeric criterion/score columns found")

    # Pseudonymize graders deterministically in sorted order (no TA league table!)
    raw_graders = sorted({str(r.get(gcol) or "").strip() for r in rows if str(r.get(gcol) or "").strip()})
    grader_alias = {g: f"TA-{chr(ord('A') + i) if i < 26 else i + 1}" for i, g in enumerate(raw_graders)}

    criteria_out = []
    for c in scols:
        by_ta = defaultdict(list)
        all_vals = []
        for r in rows:
            g = str(r.get(gcol) or "").strip()
            v = _to_float(r.get(c))
            if g and v is not None:
                by_ta[grader_alias[g]].append(v)
                all_vals.append(v)
        if not all_vals:
            continue
        overall_sd = statistics.pstdev(all_vals) if len(all_vals) > 1 else 0.0
        scale_span = max(all_vals) - min(all_vals)
        per_ta = {}
        means = []
        for alias, vals in sorted(by_ta.items()):
            svals = sorted(vals)
            m = statistics.mean(svals)
            means.append(m)
            per_ta[alias] = {
                "n": len(svals),
                "mean": round(m, 2),
                "median": round(statistics.median(svals), 2),
                "sd": round(statistics.pstdev(svals), 2) if len(svals) > 1 else 0.0,
                "iqr": round(_percentile(svals, 75) - _percentile(svals, 25), 2),
            }
        spread = round(max(means) - min(means), 2) if len(means) >= 2 else 0.0
        drift_flag = bool(len(means) >= 2 and (
            (overall_sd > 0 and spread > 0.5 * overall_sd) or (scale_span > 0 and spread > 0.1 * scale_span)
        ))
        criteria_out.append({
            "criterion": c,
            "n_total": len(all_vals),
            "max_mean_spread": spread,
            "drift_flag": drift_flag,
            "by_grader_pseudonym": per_ta,
        })

    # Optional double-grading calibration agreement across ALL numeric criteria
    agreement = None
    if item_id_col and item_id_col in cols:
        per_criterion = {}
        tot_exact = tot_within1 = tot_pairs = 0
        for c in scols:
            by_sub = defaultdict(list)
            for r in rows:
                sid = str(r.get(item_id_col) or "").strip()
                v = _to_float(r.get(c))
                if sid and v is not None:
                    by_sub[sid].append(v)
            pe = pw1 = pt = 0
            for vals in by_sub.values():
                if len(vals) >= 2:
                    for i in range(len(vals)):
                        for j in range(i + 1, len(vals)):
                            pt += 1
                            diff = abs(vals[i] - vals[j])
                            if diff == 0:
                                pe += 1
                            if diff <= 1.0:
                                pw1 += 1
            if pt:
                per_criterion[c] = {
                    "pairs_compared": pt,
                    "exact_agreement_pct": round(100 * pe / pt, 1),
                    "within_1_point_pct": round(100 * pw1 / pt, 1),
                }
                tot_exact += pe
                tot_within1 += pw1
                tot_pairs += pt
        if tot_pairs:
            agreement = {
                "criterion": scols[0] if len(per_criterion) == 1 else "all_criteria",
                "pairs_compared": tot_pairs,
                "exact_agreement_pct": round(100 * tot_exact / tot_pairs, 1),
                "within_1_point_pct": round(100 * tot_within1 / tot_pairs, 1),
                "per_criterion": per_criterion,
            }

    return {
        "mode": "ta",
        "n_rows": len(rows),
        "n_graders": len(raw_graders),
        "criteria": criteria_out,
        "double_grade_agreement": agreement,
        "caveats": [
            "Graders are pseudonymized (TA-A, TA-B, ...); this analysis informs rubric calibration, never a TA ranking/league table.",
            "Section assignment differences can cause legitimate mean differences — confirm with double-graded samples before recalibrating.",
        ],
    }


# --- Mode 5: Student Evaluation Scalars ---------------------------------------

def analyze_evals(rows, cols, preset="US"):
    n = len(rows)
    num_cols = _numeric_cols(rows, cols)
    if not num_cols:
        raise ValueError("no numeric evaluation columns found")

    items = []
    for c in num_cols:
        vals = [v for v in (_to_float(r.get(c)) for r in rows) if v is not None]
        if not vals:
            continue
        svals = sorted(vals)
        dist = Counter(int(v) if v.is_integer() else v for v in svals)
        items.append({
            "question": c,
            "n": len(svals),
            "distribution": {str(k): dist[k] for k in sorted(dist)},
            "median": round(statistics.median(svals), 2),
            "iqr": round(_percentile(svals, 75) - _percentile(svals, 25), 2),
            "mean_ordinal_convention": round(statistics.mean(svals), 2),
        })

    # Detect straight-lining / mechanical clicking (identical numeric answer across >=3 Likert items)
    straight_line = 0
    if len(num_cols) >= 3:
        for r in rows:
            vals = [_to_float(r.get(c)) for c in num_cols]
            valid = [v for v in vals if v is not None]
            if len(valid) >= 3 and len(set(valid)) == 1:
                straight_line += 1
    sl_pct = round(100 * straight_line / n, 1) if n else 0.0

    caveats = [
        "Pedagogy Foundations §11 (mandatory): Student evaluations reflect student experience, correlate weakly with learning, and carry documented gender/ethnicity biases (Boring et al., 2016; Uttl et al., 2017).",
        "Likert means are reported only as an ordinal convention alongside full distributions, median, and IQR.",
    ]
    if n < 20:
        caveats.append(f"Small N ({n} < 20): scalar summaries are dominated by noise; read comments thematically and triangulate with artifacts.")
    if preset == "CN" or sl_pct >= 25.0:
        caveats.append(
            f"Straight-lining / mechanical-clicking rate: {sl_pct}% ({straight_line}/{n} identical responses across all items). "
            "In CN 评教后查成绩 systems, high response rates often mask mechanical clicking — prioritize substantive open-ended comments and triangulate."
        )

    return {
        "mode": "evals",
        "preset": preset,
        "n": n,
        "straight_lining_count": straight_line,
        "straight_lining_pct": sl_pct,
        "items": items,
        "caveats": caveats,
    }


def _format_markdown(res, stripped_cols):
    lines = [f"# Deterministic Score Analysis — `{res['mode']}`", ""]
    if stripped_cols:
        lines.append(f"> **Privacy guard:** stripped {len(stripped_cols)} PII column(s) locally before computation ({', '.join(stripped_cols)}). Zero student identifiers processed or emitted.")
        lines.append("")
    if res["mode"] == "item":
        s = res["total_summary"]
        lines.append(f"**N = {res['n']}** · **{res['k_items']} items** · Mean = {s['mean']} · Median = {s['median']} · SD = {s['sd']} · α/KR-20 = {s['cronbach_alpha_kr20']}")
        lines.append("\n| Item | Difficulty (p) | Disc (D27) | Item-Total r | Flags |\n|---|---|---|---|---|")
        for it in res["items"]:
            lines.append(f"| {it['item']} | {it['difficulty_p']} | {it['discrimination_D27']} | {it['corrected_item_total_r']} | {', '.join(it['flags'])} |")
    elif res["mode"] == "grades":
        s = res["summary"]
        lines.append(f"**N = {res['n']}** · Mean = {s['mean']} · Median = {s['median']} · SD = {s['sd']} · IQR = {s['iqr']} · Shape: {s['shape']}")
        for sc_name, bands in res["what_if_cutoffs"].items():
            lines.append(f"\n### What-if: `{sc_name}`\n\n| Band | Count | % |\n|---|---|---|")
            for k, v in bands.items():
                lines.append(f"| {k} | {v['count']} | {v['pct']}% |")
    elif res["mode"] == "cohort":
        rr = f" ({res['response_rate_pct']}% of {res['enrolled']})" if res.get("response_rate_pct") is not None else ""
        lines.append(f"**Respondents:** N = {res['n_respondents']}{rr}")
        lines.append("\n| Concept | Mean % | Low (<40%) | Mid | High (>=80%) | Shape |\n|---|---|---|---|---|---|")
        for c in res["concepts"]:
            lines.append(f"| {c['concept']} | {c['mean_pct']}% | {c['low_band_pct']}% | {c['mid_band_pct']}% | {c['high_band_pct']}% | {c['shape']} |")
        if res.get("grouping"):
            g = res["grouping"]
            lines.append(f"\n### Pseudonymous Grouping (`{g['strategy']}`, target size {g['target_size']})\n")
            for gname, members in g["groups"].items():
                lines.append(f"- **{gname}:** {', '.join(members)}")
            lines.append(f"\n*{g['rotation_note']}*")
    elif res["mode"] == "ta":
        lines.append(f"**Rows:** {res['n_rows']} · **Graders (pseudonymized):** {res['n_graders']}")
        for c in res["criteria"]:
            flag = " ⚠ DRIFT FLAG" if c["drift_flag"] else ""
            lines.append(f"\n### {c['criterion']} (max mean spread: {c['max_mean_spread']}){flag}\n")
            lines.append("| Grader | N | Mean | Median | SD | IQR |\n|---|---|---|---|---|---|")
            for alias, st in c["by_grader_pseudonym"].items():
                lines.append(f"| {alias} | {st['n']} | {st['mean']} | {st['median']} | {st['sd']} | {st['iqr']} |")
    elif res["mode"] == "evals":
        lines.append(f"**N = {res['n']}** · Straight-lining rate: {res['straight_lining_pct']}%")
        lines.append("\n| Question | N | Median | IQR | Mean (ordinal conv.) | Distribution |\n|---|---|---|---|---|---|")
        for it in res["items"]:
            dist_s = ", ".join(f"{k}:{v}" for k, v in it["distribution"].items())
            lines.append(f"| {it['question']} | {it['n']} | {it['median']} | {it['iqr']} | {it['mean_ordinal_convention']} | {dist_s} |")

    if res.get("caveats"):
        lines.append("\n## Caveats\n")
        for cv in res["caveats"]:
            lines.append(f"- {cv}")
    return "\n".join(lines) + "\n"


def _parse_cutoffs(spec_str):
    pairs = []
    for part in spec_str.split(","):
        if ":" not in part:
            raise ValueError(f"invalid cutoff '{part}' (expected LABEL:NUM)")
        lbl, num = part.split(":", 1)
        pairs.append((lbl.strip(), float(num.strip())))
    pairs.sort(key=lambda x: x[1], reverse=True)
    return pairs


def _load_json_arg(val):
    if not val:
        return None
    p = Path(val)
    if p.exists() and p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return json.loads(val)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", help="CSV, JSON, or XLSX table")
    ap.add_argument("--mode", choices=["item", "grades", "cohort", "ta", "evals"], required=True)
    ap.add_argument("--key", default=None, help="JSON map or file path {item_col: correct_answer} for item mode")
    ap.add_argument("--weights", default=None, help="JSON map or file path {component_col: weight} for grades mode")
    ap.add_argument("--passport", default=None, help="course_passport.yaml to auto-read preset/weights")
    ap.add_argument("--preset", choices=["US", "CN", "EU-UK", "custom"], default=None)
    ap.add_argument("--cutoffs", default=None, help="custom cutoffs e.g. 'A:90,B:80,C:70,D:60'")
    ap.add_argument("--enrolled", type=int, default=None, help="total enrolled students (cohort mode)")
    ap.add_argument("--group", choices=["heterogeneous", "homogeneous"], default=None)
    ap.add_argument("--group-size", type=int, default=4)
    ap.add_argument("--grader-col", default=None, help="grader column name (ta mode)")
    ap.add_argument("--item-id-col", default=None, help="submission id column for double-grading agreement (ta mode)")
    ap.add_argument("--json", action="store_true", help="output JSON")
    args = ap.parse_args(argv)

    try:
        rows, cols, stripped = load_table(args.input)
        preset = args.preset or "US"
        weights = _load_json_arg(args.weights)
        if args.passport:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from check_passport import load_passport
            p = load_passport(args.passport)
            if not args.preset and (p.get("course") or {}).get("region_preset"):
                preset = p["course"]["region_preset"]
            if not weights and args.mode == "grades":
                wmap = {a["id"]: a["weight"] for a in (p.get("assessment_plan") or [])
                        if a.get("id") in cols and a.get("weight") is not None}
                if wmap:
                    weights = wmap

        if args.mode == "item":
            key_map = _load_json_arg(args.key)
            res = analyze_items(rows, cols, key_map=key_map)
        elif args.mode == "grades":
            cutoffs = _parse_cutoffs(args.cutoffs) if args.cutoffs else None
            res = analyze_grades(rows, cols, weights=weights, preset=preset, custom_cutoffs=cutoffs)
        elif args.mode == "cohort":
            res = analyze_cohort(rows, cols, enrolled=args.enrolled, group_strategy=args.group, group_size=args.group_size)
        elif args.mode == "ta":
            res = analyze_ta(rows, cols, grader_col=args.grader_col, item_id_col=args.item_id_col)
        else:
            res = analyze_evals(rows, cols, preset=preset)

        res["pii_columns_stripped"] = stripped
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(_format_markdown(res, stripped))
        return 0
    except Exception as ex:
        print(f"error: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
