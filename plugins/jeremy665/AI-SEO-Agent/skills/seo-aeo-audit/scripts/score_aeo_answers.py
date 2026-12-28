#!/usr/bin/env python3
"""Score AI search (AEO) answers for mentions, own-site citations, recommendations,
position, share of voice, and buyer-words vs category-words visibility gaps.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.parse
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

PROMPT_LINE_RE = re.compile(
    r"^\s*[-*]\s+`?([A-Za-z0-9_-]+)`?\s*(?:\[([^\]]+)\])?\s+(.+?)\s*$"
)
MD_LINK_RE = re.compile(r"\[[^\]]*\]\((https?://[^\s)]+)\)")
RAW_URL_RE = re.compile(r"https?://[^\s<>()\[\]\"']+")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?\n])\s+")


def normalize_host(raw: str) -> str:
    cleaned = raw.strip().lower()
    if not cleaned:
        return ""
    if "://" in cleaned:
        host = urllib.parse.urlsplit(cleaned).hostname or ""
    else:
        host = cleaned.split("/", 1)[0].split(":", 1)[0]
    return host.removeprefix("www.")


def parse_prompts_md(path: Path) -> dict[str, dict[str, str]]:
    """Parse seo-audit/prompts.md into {id: {id, phrasing, intent, section, text}}."""
    prompts: dict[str, dict[str, str]] = {}
    if not path.exists():
        return prompts

    section = "discovery"
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        heading = raw_line.strip()
        if heading.startswith("## "):
            low = heading.lower()
            section = "branded" if "brand" in low else "discovery"
            continue
        m = PROMPT_LINE_RE.match(raw_line)
        if not m:
            continue
        pid, tags_raw, text = m.group(1), (m.group(2) or ""), m.group(3)
        tags = [t.strip().lower() for t in re.split(r"[|,]", tags_raw) if t.strip()]
        phrasing = "category-words"
        intent = "general"
        for t in tags:
            if t in ("buyer-words", "buyer", "problem-words"):
                phrasing = "buyer-words"
            elif t in ("category-words", "category"):
                phrasing = "category-words"
            elif t == "branded":
                section = "branded"
                phrasing = "branded"
            else:
                intent = t
        if pid.lower().startswith("b"):
            section = "branded"
            phrasing = "branded"
        prompts[pid] = {
            "id": pid,
            "section": section,
            "phrasing": phrasing,
            "intent": intent,
            "text": text,
        }
    return prompts


def load_brand_entities(brand_cfg: dict[str, Any]) -> tuple[str, dict[str, dict[str, Any]], list[dict[str, Any]]]:
    primary_name = str(brand_cfg.get("brand") or "").strip()
    if not primary_name:
        raise ValueError("brand.json must include a non-empty 'brand' field")

    entities: dict[str, dict[str, Any]] = {
        primary_name: {
            "name": primary_name,
            "is_target": True,
            "domain": normalize_host(str(brand_cfg.get("domain") or "")),
            "names": [primary_name] + [str(a).strip() for a in brand_cfg.get("aliases", []) if str(a).strip()],
        }
    }

    raw_comps = brand_cfg.get("competitors") or {}
    if isinstance(raw_comps, dict):
        for cname, spec in raw_comps.items():
            cname_s = str(cname).strip()
            if not cname_s:
                continue
            if isinstance(spec, str):
                dom = normalize_host(spec)
                aliases: list[str] = []
            elif isinstance(spec, dict):
                dom = normalize_host(str(spec.get("domain") or ""))
                aliases = [str(a).strip() for a in spec.get("aliases", []) if str(a).strip()]
            else:
                dom = ""
                aliases = []
            entities[cname_s] = {
                "name": cname_s,
                "is_target": False,
                "domain": dom,
                "names": [cname_s] + aliases,
            }

    not_confused: list[dict[str, Any]] = []
    for item in brand_cfg.get("not_confused_with") or []:
        if isinstance(item, dict):
            not_confused.append(
                {
                    "domain": normalize_host(str(item.get("domain") or "")),
                    "terms": [str(t).strip().lower() for t in item.get("terms", []) if str(t).strip()],
                }
            )

    return primary_name, entities, not_confused


def extract_urls_and_domains(text: str) -> tuple[list[str], list[str]]:
    found: list[str] = []
    seen: set[str] = set()
    for regex in (MD_LINK_RE, RAW_URL_RE):
        for m in regex.finditer(text):
            u = m.group(1) if regex is MD_LINK_RE else m.group(0)
            u = u.rstrip(".,;:!?)]")
            if u not in seen:
                seen.add(u)
                found.append(u)
    domains = sorted({normalize_host(u) for u in found if normalize_host(u)})
    return found, domains


def _find_first_mention_offset(
    text: str,
    names: list[str],
    domain: str,
    exclusions: list[dict[str, Any]],
) -> int | None:
    """Find character offset of first valid mention, skipping excluded homonym sentences."""
    patterns: list[re.Pattern[str]] = []
    for n in names:
        if n:
            patterns.append(re.compile(rf"(?<![A-Za-z0-9]){re.escape(n)}(?![A-Za-z0-9])", re.IGNORECASE))
    if domain:
        patterns.append(re.compile(rf"(?<![A-Za-z0-9]){re.escape(domain)}(?![A-Za-z0-9])", re.IGNORECASE))

    if not patterns:
        return None

    # Split into sentence spans so homonym exclusions apply cleanly per sentence
    pos = 0
    best: int | None = None
    for part in SENTENCE_SPLIT_RE.split(text):
        idx = text.find(part, pos)
        if idx < 0:
            idx = pos
        pos = idx + len(part)
        low_part = part.lower()

        excluded = False
        for ex in exclusions:
            if ex["domain"] and ex["domain"] in low_part:
                excluded = True
                break
            if any(
                re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", low_part)
                for term in ex["terms"]
            ):
                excluded = True
                break
        if excluded:
            continue

        for pat in patterns:
            m = pat.search(part)
            if m:
                abs_pos = idx + m.start()
                if best is None or abs_pos < best:
                    best = abs_pos

    return best


def _assert_safe_path(path: Path, root: Path) -> None:
    """Reject symlinks and paths escaping root."""
    if root.is_symlink():
        raise ValueError(f"Refusing to operate on symbolic link root: {root}")
    root_resolved = root.resolve()
    # Check each component between root and path (and path itself) for symlinks
    cur = path
    while True:
        if cur.is_symlink():
            raise ValueError(f"Refusing to follow symbolic link: {cur}")
        if cur == root or cur.parent == cur:
            break
        cur = cur.parent
    resolved = path.resolve()
    try:
        resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError(f"Path escapes audit directory: {path}") from exc


def score_directory(
    audit_dir: Path,
    *,
    answers_dir: Path | None = None,
) -> tuple[dict[str, Any], Path]:
    if audit_dir.is_symlink():
        raise ValueError(f"Refusing to follow symbolic link audit directory: {audit_dir}")
    brand_path = audit_dir / "brand.json"
    _assert_safe_path(brand_path, audit_dir)
    if not brand_path.exists():
        raise FileNotFoundError(f"Missing {brand_path}")
    brand_cfg = json.loads(brand_path.read_text(encoding="utf-8"))
    primary_name, entities, not_confused = load_brand_entities(brand_cfg)

    prompts_path = audit_dir / "prompts.md"
    _assert_safe_path(prompts_path, audit_dir)
    prompts = parse_prompts_md(prompts_path)
    ans_root = answers_dir if answers_dir is not None else (audit_dir / "answers")
    if ans_root.is_symlink():
        raise ValueError(f"Refusing to follow symbolic link answers directory: {ans_root}")
    if answers_dir is None:
        _assert_safe_path(ans_root, audit_dir)
    if not ans_root.exists():
        raise FileNotFoundError(f"Missing answers directory: {ans_root}")

    if answers_dir is None or ans_root.resolve() == (audit_dir / "answers").resolve():
        out_path = audit_dir / "results.json"
    else:
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "-", ans_root.name).strip(".-") or "answers"
        out_path = audit_dir / f"results-{safe_name}.json"
    _assert_safe_path(out_path, audit_dir)

    # Load existing curated recommendations and loss reasons if re-running
    prev_records: dict[str, dict[str, Any]] = {}
    if out_path.exists():
        try:
            prev_data = json.loads(out_path.read_text(encoding="utf-8"))
            for row in prev_data.get("answers", []):
                key = f"{row.get('engine')}::{row.get('prompt_id')}"
                prev_records[key] = row
        except Exception:
            pass

    target_domain = entities[primary_name]["domain"]
    tracked_domains = {e["domain"] for e in entities.values() if e["domain"]}

    answer_rows: list[dict[str, Any]] = []
    for engine_dir in sorted(p for p in ans_root.iterdir() if p.is_dir()):
        _assert_safe_path(engine_dir, ans_root)
        engine = engine_dir.name
        for ans_file in sorted(engine_dir.glob("*.md")):
            _assert_safe_path(ans_file, ans_root)
            pid = ans_file.stem
            text = ans_file.read_text(encoding="utf-8")
            urls, domains = extract_urls_and_domains(text)

            mention_offsets: list[tuple[int, str]] = []
            for ename, einfo in entities.items():
                exclusions = not_confused if einfo["is_target"] else []
                off = _find_first_mention_offset(text, einfo["names"], einfo["domain"], exclusions)
                if off is not None:
                    mention_offsets.append((off, ename))
            mention_offsets.sort(key=lambda pair: pair[0])
            mentions_ordered = [name for _, name in mention_offsets]

            own_site_cited = bool(
                target_domain
                and any(d == target_domain or d.endswith("." + target_domain) for d in domains)
            )

            pmeta = prompts.get(
                pid,
                {
                    "id": pid,
                    "section": "branded" if pid.lower().startswith("b") else "discovery",
                    "phrasing": "branded" if pid.lower().startswith("b") else "category-words",
                    "intent": "general",
                    "text": "",
                },
            )

            prev = prev_records.get(f"{engine}::{pid}", {})
            recommended = prev.get("recommended") if isinstance(prev.get("recommended"), list) else None
            loss_reason = prev.get("loss_reason")

            answer_rows.append(
                {
                    "engine": engine,
                    "prompt_id": pid,
                    "section": pmeta["section"],
                    "phrasing": pmeta["phrasing"],
                    "intent": pmeta["intent"],
                    "prompt_text": pmeta["text"],
                    "mentions": mentions_ordered,
                    "target_mentioned": primary_name in mentions_ordered,
                    "own_site_cited": own_site_cited,
                    "cited_domains": domains,
                    "cited_urls_count": len(urls),
                    "recommended": recommended,
                    "loss_reason": loss_reason,
                }
            )

    discovery_rows = [r for r in answer_rows if r["section"] != "branded"]
    branded_rows = [r for r in answer_rows if r["section"] == "branded"]

    def summarize_slice(rows: list[dict[str, Any]]) -> dict[str, Any]:
        total = len(rows)
        if total == 0:
            return {"total": 0}
        mentioned = sum(1 for r in rows if r["target_mentioned"])
        cited = sum(1 for r in rows if r["own_site_cited"])
        curated = [r for r in rows if isinstance(r["recommended"], list)]
        rec_summary: dict[str, Any] = {
            "curated_answers": len(curated),
        }
        if curated:
            brand_stats: dict[str, dict[str, Any]] = {}
            all_names = list(entities.keys())
            for r in curated:
                for b in r["recommended"]:
                    if b not in all_names:
                        all_names.append(b)
            total_rec_slots = sum(len(r["recommended"]) for r in curated)
            for b in all_names:
                positions = [r["recommended"].index(b) + 1 for r in curated if b in r["recommended"]]
                cnt = len(positions)
                firsts = sum(1 for pos in positions if pos == 1)
                brand_stats[b] = {
                    "recommended_count": cnt,
                    "recommended_rate": round(cnt / len(curated), 3),
                    "first_place_count": firsts,
                    "avg_position": round(sum(positions) / cnt, 2) if cnt else None,
                    "share_of_voice": round(cnt / total_rec_slots, 3) if total_rec_slots else 0.0,
                }
            rec_summary["brands"] = brand_stats
            rec_summary["up_for_grabs"] = [
                f"{r['engine']}:{r['prompt_id']}" for r in curated if len(r["recommended"]) == 0
            ]
        return {
            "total": total,
            "target_mentioned": mentioned,
            "target_mention_rate": round(mentioned / total, 3),
            "own_site_cited": cited,
            "own_site_citation_rate": round(cited / total, 3),
            "recommendations": rec_summary,
        }

    by_engine: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_phrasing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_intent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    cited_domain_freq: Counter[str] = Counter()
    untracked_domain_freq: Counter[str] = Counter()
    loss_reasons: Counter[str] = Counter()

    for r in discovery_rows:
        by_engine[r["engine"]].append(r)
        by_phrasing[r["phrasing"]].append(r)
        by_intent[r["intent"]].append(r)
        for d in r["cited_domains"]:
            cited_domain_freq[d] += 1
            if d not in tracked_domains:
                untracked_domain_freq[d] += 1
        if r.get("loss_reason"):
            loss_reasons[str(r["loss_reason"])] += 1

    # Detect untracked recommended brands appearing in >= 2 curated answers
    untracked_rec: Counter[str] = Counter()
    for r in discovery_rows:
        if isinstance(r["recommended"], list):
            for b in r["recommended"]:
                if b not in entities:
                    untracked_rec[b] += 1

    result = {
        "brand": primary_name,
        "domain": target_domain,
        "answers_dir": str(ans_root),
        "discovery_summary": summarize_slice(discovery_rows),
        "branded_answers_count": len(branded_rows),
        "by_engine": {k: summarize_slice(v) for k, v in sorted(by_engine.items())},
        "by_phrasing": {k: summarize_slice(v) for k, v in sorted(by_phrasing.items())},
        "by_intent": {k: summarize_slice(v) for k, v in sorted(by_intent.items())},
        "loss_reasons": dict(loss_reasons),
        "top_cited_domains": cited_domain_freq.most_common(25),
        "untracked_cited_domains_2plus": [
            [d, c] for d, c in untracked_domain_freq.most_common(20) if c >= 2
        ],
        "untracked_recommended_brands_2plus": [
            [b, c] for b, c in untracked_rec.most_common(20) if c >= 2
        ],
        "answers_with_no_tracked_brand": [
            f"{r['engine']}:{r['prompt_id']}" for r in discovery_rows if not r["mentions"]
        ],
        "answers": answer_rows,
    }

    _assert_safe_path(out_path, audit_dir)
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result, out_path


def print_scoreboard(result: dict[str, Any], out_path: Path) -> None:
    ds = result["discovery_summary"]
    total = ds.get("total", 0)
    print(f"AEO Scoreboard for {result['brand']} ({result['domain']}) -> {out_path}")
    if total == 0:
        print("No discovery answers found yet.")
        return
    print(
        f"Discovery answers: {total} | Mentioned: {ds['target_mentioned']}/{total} "
        f"({ds['target_mention_rate']*100:.1f}%) | Own site cited: "
        f"{ds['own_site_cited']}/{total} ({ds['own_site_citation_rate']*100:.1f}%)"
    )
    print("\nPhrasing gap (buyer-words vs category-words):")
    for ph, stats in result["by_phrasing"].items():
        print(
            f"  - {ph}: mentioned {stats['target_mentioned']}/{stats['total']} "
            f"({stats['target_mention_rate']*100:.1f}%), cited {stats['own_site_cited']}/{stats['total']}"
        )
    recs = ds.get("recommendations", {})
    if recs.get("brands"):
        print(f"\nCurated recommendations ({recs['curated_answers']} answers):")
        for b, st in sorted(
            recs["brands"].items(),
            key=lambda kv: (-kv[1]["recommended_count"], kv[1]["avg_position"] or 99),
        ):
            print(
                f"  - {b}: rec {st['recommended_count']}/{recs['curated_answers']} "
                f"({st['recommended_rate']*100:.1f}%), #1={st['first_place_count']}, "
                f"avg_pos={st['avg_position']}, SoV={st['share_of_voice']*100:.1f}%"
            )
    else:
        print("\nNext step: fill each answer's 'recommended' array in results.json, then re-run this script.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Score AEO answers for mentions, citations, and recommendations")
    ap.add_argument("audit_dir", help="Path to local seo-audit/ folder")
    ap.add_argument("--answers", help="Optional alternate answers folder for multi-sample or rerun scoring")
    args = ap.parse_args(argv)

    audit_path = Path(args.audit_dir)
    answers_path = Path(args.answers) if args.answers else None
    result, out_path = score_directory(audit_path, answers_dir=answers_path)
    print_scoreboard(result, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
