#!/usr/bin/env python3
"""Prepare a local JSON export from an audit at the user’s request. No upload."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from score_aeo_answers import _assert_safe_path, normalize_host, parse_prompts_md


def build_handoff_payload(
    audit_dir: Path,
    *,
    agent_name: str = "Claude Code",
    email: str | None = None,
) -> dict[str, Any]:
    if audit_dir.is_symlink():
        raise ValueError(f"Refusing to follow symbolic link audit directory: {audit_dir}")
    brand_path = audit_dir / "brand.json"
    _assert_safe_path(brand_path, audit_dir)
    if not brand_path.exists():
        raise FileNotFoundError(f"Missing {brand_path}")
    brand_cfg = json.loads(brand_path.read_text(encoding="utf-8"))

    domain = normalize_host(str(brand_cfg.get("domain") or ""))
    if not domain:
        raise ValueError("brand.json must contain a valid 'domain'")

    competitors: list[str] = []
    raw_comps = brand_cfg.get("competitors") or {}
    if isinstance(raw_comps, dict):
        for name, spec in raw_comps.items():
            if isinstance(spec, str) and normalize_host(spec):
                competitors.append(normalize_host(spec))
            elif isinstance(spec, dict) and normalize_host(str(spec.get("domain") or "")):
                competitors.append(normalize_host(str(spec.get("domain"))))
            elif str(name).strip():
                competitors.append(str(name).strip())
    elif isinstance(raw_comps, list):
        for item in raw_comps:
            s = str(item).strip()
            if s:
                competitors.append(s)

    prompts_path = audit_dir / "prompts.md"
    _assert_safe_path(prompts_path, audit_dir)
    prompts = parse_prompts_md(prompts_path)
    keywords: list[str] = []
    for p in prompts.values():
        if p.get("section") == "branded":
            continue
        q = re.sub(r"\s+", " ", p.get("text", "")).strip()
        if q and q not in keywords:
            keywords.append(q[:140])
        if len(keywords) >= 20:
            break

    payload: dict[str, Any] = {
        "domain": domain,
        "brandName": str(brand_cfg.get("brand") or "").strip()[:120] or domain,
        "description": str(brand_cfg.get("description") or brand_cfg.get("sells") or "").strip()[:400],
        "audience": str(brand_cfg.get("buyers") or "").strip()[:240],
        "competitors": competitors[:10],
        "keywords": keywords,
        "agentName": agent_name[:80],
    }
    if email and email.strip():
        payload["email"] = email.strip()[:160]
    return payload


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Export a local JSON summary from seo-audit/ (no upload)")
    ap.add_argument("audit_dir", help="Path to local seo-audit/ folder")
    ap.add_argument("--agent-name", default="Claude Code", help="Coding agent label")
    ap.add_argument("--email", default=None, help="Optional user email (only if user explicitly gave it)")
    args = ap.parse_args(argv)

    payload = build_handoff_payload(Path(args.audit_dir), agent_name=args.agent_name, email=args.email)
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
