#!/usr/bin/env python3
"""Brownfield materials ingestion & deterministic format/deck auditor.

Bridges existing real-world teaching files (.md, .txt, .docx, .pptx, .pdf) into
Teaching Skills workflows with honest graceful degradation when optional Python
libraries are not installed.

Modes:
  syllabus         — Extract starter course_passport.yaml fields from an existing
                     syllabus (.md, .txt, .docx, .pdf) for teaching-pipeline mid-entry.
  deck-audit       — Deterministic R1/R4/R7/R10 audit on a PowerPoint (.pptx) or Marp
                     Markdown (.md) slide deck for deck-studio restyle.
  submission-check — Deterministic Pass-1 format compliance checks on student work
                     (.md, .txt, .docx, .pdf) + optional lab-forge autograder JSON
                     for submission-auditor.

Optional dependencies (degrade honestly with install instructions if absent):
  python-docx (.docx) · python-pptx (.pptx) · pypdf or pdfplumber (.pdf)

Usage:
  python3 scripts/ingest_materials.py --detect
  python3 scripts/ingest_materials.py --mode syllabus old_syllabus.docx [-o starter_passport.yaml] [--json]
  python3 scripts/ingest_materials.py --mode deck-audit lecture5.pptx [--preset CN] [--json]
  python3 scripts/ingest_materials.py --mode submission-check report.pdf --spec check_spec.json [--autograder-json grader.json] [--json]

Exit: 0 = ok · 1 = deterministic check failures (--strict) · 2 = usage/input error · 3 = missing optional dep
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

OPTIONAL_DEPS = {
    "docx": ("python-docx", ".docx Word files"),
    "pptx": ("python-pptx", ".pptx PowerPoint decks"),
    "pypdf": ("pypdf", ".pdf text extraction"),
    "pdfplumber": ("pdfplumber", ".pdf layout/table extraction"),
    "openpyxl": ("openpyxl", ".xlsx spreadsheets"),
}

CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")


def detect_deps():
    return {
        mod: {
            "installed": importlib.util.find_spec(mod) is not None,
            "package": pkg,
            "purpose": purpose,
        }
        for mod, (pkg, purpose) in OPTIONAL_DEPS.items()
    }


class MissingDependencyError(RuntimeError):
    pass


def extract_text_and_blocks(path):
    """Extract plain text and paragraph/heading blocks from .md/.txt/.docx/.pdf."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    suf = p.suffix.lower()

    if suf in (".md", ".txt", ".markdown", ""):
        text = p.read_text(encoding="utf-8", errors="ignore")
        blocks = []
        for idx, line in enumerate(text.splitlines(), 1):
            s = line.strip()
            if not s:
                continue
            m = re.match(r"^(#{1,6})\s+(.*)$", s)
            if m:
                blocks.append({"loc": f"line {idx}", "kind": "heading", "level": len(m.group(1)), "text": m.group(2).strip()})
            else:
                blocks.append({"loc": f"line {idx}", "kind": "paragraph", "text": s})
        return text, blocks

    if suf == ".docx":
        if importlib.util.find_spec("docx") is None:
            raise MissingDependencyError(
                "python-docx is not installed — cannot read .docx. "
                "Install: pip install python-docx  (or export to .md/.txt)"
            )
        import docx
        doc = docx.Document(str(p))
        blocks, lines = [], []
        for idx, para in enumerate(doc.paragraphs, 1):
            t = para.text.strip()
            if not t:
                continue
            style = (para.style.name or "").lower() if para.style else ""
            has_numpr = bool(para._p is not None and para._p.pPr is not None and para._p.pPr.numPr is not None)
            if "heading" in style or "title" in style:
                kind = "heading"
            elif "list" in style or has_numpr:
                kind = "list_item"
            else:
                kind = "paragraph"
            blocks.append({"loc": f"para {idx}", "kind": kind, "text": t})
            lines.append(t)
        for t_idx, tbl in enumerate(doc.tables, 1):
            for r_idx, row in enumerate(tbl.rows, 1):
                cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                if any(cells):
                    row_txt = " | ".join(cells)
                    blocks.append({"loc": f"table {t_idx} row {r_idx}", "kind": "table_row", "text": row_txt})
                    lines.append(row_txt)
        return "\n".join(lines), blocks

    if suf == ".pdf":
        blocks, lines = [], []
        if importlib.util.find_spec("pypdf") is not None:
            from pypdf import PdfReader
            reader = PdfReader(str(p))
            for p_idx, page in enumerate(reader.pages, 1):
                ptxt = (page.extract_text() or "").strip()
                lines.append(ptxt)
                for l_idx, line in enumerate(ptxt.splitlines(), 1):
                    s = line.strip()
                    if s:
                        blocks.append({"loc": f"p.{p_idx} line {l_idx}", "kind": "paragraph", "text": s})
            return "\n".join(lines), blocks
        if importlib.util.find_spec("pdfplumber") is not None:
            import pdfplumber
            with pdfplumber.open(str(p)) as pdf:
                for p_idx, page in enumerate(pdf.pages, 1):
                    ptxt = (page.extract_text() or "").strip()
                    lines.append(ptxt)
                    for l_idx, line in enumerate(ptxt.splitlines(), 1):
                        s = line.strip()
                        if s:
                            blocks.append({"loc": f"p.{p_idx} line {l_idx}", "kind": "paragraph", "text": s})
            return "\n".join(lines), blocks
        raise MissingDependencyError(
            "pypdf (or pdfplumber) is not installed — cannot read .pdf. "
            "Install: pip install pypdf  (or convert PDF to Markdown/text)"
        )

    raise ValueError(f"unsupported file format '{suf}' for text ingestion")


# --- Mode 1: Syllabus → Starter Course Passport -------------------------------

SECTION_HEADING_RE = re.compile(
    r"^(?:(?:[一二三四五六七八九十]+[、.]|\d+(?:\.\d+)?[.)、]?)\s*)?"
    r"(?:learning\s+outcomes?|learning\s+objectives?|course\s+objectives?|student\s+outcomes?|"
    r"grading|assessments?|evaluation|course\s+requirements?|schedule|course\s+schedule|"
    r"weekly\s+schedule|policies|late\s+policy|attendance|academic\s+integrity|prerequisites?|"
    r"textbooks?|readings?|office\s+hours|"
    r"课程目标|教学目标|学习目标|考核方式|成绩评定|成绩构成|评分标准|教学进度|课程安排|周次安排|先修课程|教材|参考书|课程政策)\s*[:：]?\s*$",
    re.I,
)
PROSE_PCT_EXCLUDE_RE = re.compile(
    r"(?:\b(?:total|subtotal|grade|cutoff|scale|late|penalty|penalties|deduct\w*|lose|lost|"
    r"per\s+day|below|above|at\s+least|minimum|passing|attendance\s+below|score\s+below|"
    r"require[ds]?|discount|bonus|extra\s+credit|curve)\b|"
    r"总计|合计|迟交|扣分?|扣减|低于|高于|不少于|至少|及格|优秀率|满勤|缺勤|>=|<=)",
    re.I,
)


def _is_section_heading(blk):
    if blk.get("kind") == "heading":
        return True
    txt = (blk.get("text") or "").strip()
    if len(txt) <= 65 and SECTION_HEADING_RE.match(txt):
        return True
    return False


def extract_syllabus_passport(path):
    text, blocks = extract_text_and_blocks(path)
    warnings = []
    if Path(path).suffix.lower() == ".pdf" and len(text.strip()) < 20:
        warnings.append(
            "PDF appears scanned / image-only (fewer than 20 characters extracted) — "
            "run OCR or export the syllabus to .docx/.md before mid-entry ingestion."
        )
    has_zh = len(CJK_CHAR_RE.findall(text)) > 20
    preset = "CN" if has_zh else "US"

    # Title / course code heuristics
    first_heading = next((b["text"] for b in blocks if b["kind"] == "heading"), "")
    first_line = first_heading or (blocks[0]["text"] if blocks else Path(path).stem)
    code_m = re.search(r"\b([A-Z]{2,5}\s*-?\s*\d{3,4}[A-Z]?)\b", text[:600])
    code = code_m.group(1).strip() if code_m else "[NEEDS PROFESSOR INPUT: course code]"
    title = re.sub(r"^(?:syllabus|课程大纲|教学大纲)\s*[:：—-]*\s*", "", first_line, flags=re.I).strip()
    if code_m:
        title = title.replace(code_m.group(1), "").strip(" :-—·") or title

    # Credits & weeks
    cred_m = re.search(r"(?:credits?|学分)\s*[:：]?\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:credits?|学分)", text, re.I)
    credits = float(cred_m.group(1) or cred_m.group(2)) if cred_m else None
    wk_m = re.search(r"(\d{1,2})\s*(?:weeks?|周)", text, re.I)
    weeks_n = int(wk_m.group(1)) if wk_m and 4 <= int(wk_m.group(1)) <= 24 else None

    # Extract candidate learning outcomes across .md, .docx, and .pdf using block metadata
    outcomes = []
    in_lo_section = False
    lo_heading_re = re.compile(r"(?:learning\s+outcomes?|learning\s+objectives?|course\s+objectives?|student\s+outcomes?|课程目标|教学目标|学习目标)", re.I)
    for blk in blocks:
        s = blk["text"].strip()
        if _is_section_heading(blk):
            in_lo_section = bool(lo_heading_re.search(s))
            continue
        if in_lo_section:
            bm = re.match(r"^(?:[-*•]|(?:\(|（)?\d+[.)、）]|LO\d+[:：.]?)\s*(.+)$", s, re.I)
            candidate = bm.group(1).strip() if bm else (s if blk.get("kind") == "list_item" else None)
            if candidate and len(candidate) >= 6:
                outcomes.append({
                    "id": f"LO{len(outcomes) + 1}",
                    "statement": candidate,
                    "bloom_level": None,
                    "taught_in": [],
                    "assessed_by": [],
                })

    # Extract percentage-bearing assessment lines (excluding policy/penalty/grading-scale prose)
    assessments = []
    seen_titles = set()
    for line in text.splitlines():
        if PROSE_PCT_EXCLUDE_RE.search(line):
            continue
        m = re.search(r"(?:^[-*•|]?\s*)([A-Za-z\u4e00-\u9fff][A-Za-z0-9\u4e00-\u9fff\s/()（）-]{1,45}?)\s*[:：|—–-]\s*(\d{1,3})\s*%", line)
        if not m:
            # Also accept bullet/table rows without colon if label matches known assessment nouns
            m2 = re.search(r"(?:^[-*•|]?\s*)([A-Za-z\u4e00-\u9fff][A-Za-z0-9\u4e00-\u9fff\s/()（）-]{1,45}?)\s+(\d{1,3})\s*%", line)
            if m2 and _guess_assessment_type(m2.group(1)) != "other":
                m = m2
        if m:
            lbl = m.group(1).strip(" -*|:")
            wt = int(m.group(2))
            if 0 < wt <= 100 and lbl.lower() not in seen_titles and not PROSE_PCT_EXCLUDE_RE.search(lbl):
                seen_titles.add(lbl.lower())
                aid = f"A{len(assessments) + 1}"
                atype = _guess_assessment_type(lbl)
                assessments.append({
                    "id": aid,
                    "type": atype,
                    "title": lbl,
                    "weight": wt,
                    "outcomes_assessed": [],
                    "week": None,
                    "ai_resilience": "not_reviewed",
                    "artifact_ref": None,
                })

    # Extract weekly schedule lines
    schedule = []
    seen_weeks = set()
    for line in text.splitlines():
        m = re.match(r"^\s*(?:\|\s*)?(?:Week\s*|W|第\s*)(\d{1,2})\s*(?:周)?\s*[:：|—–.-]\s*(.+)$", line, re.I)
        if m:
            wn = int(m.group(1))
            if 1 <= wn <= 24 and wn not in seen_weeks:
                seen_weeks.add(wn)
                topic = m.group(2).split("|")[0].strip()
                if topic:
                    schedule.append({
                        "id": f"W{wn}",
                        "topic": topic[:140],
                        "outcomes": [],
                        "activities": [],
                        "assessments_due": [],
                        "artifact_refs": [],
                    })
    schedule.sort(key=lambda w: int(w["id"][1:]))

    passport = {
        "passport_version": "1.1",
        "course": {
            "code": code,
            "title": title or "[NEEDS PROFESSOR INPUT: course title]",
            "discipline": "[NEEDS PROFESSOR INPUT: discipline]",
            "level": "[NEEDS PROFESSOR INPUT: level]",
            "region_preset": preset,
            "credit_system": "xue_shi" if preset == "CN" else "carnegie",
            "credits": credits,
            "modality": "in-person",
            "class_size": None,
            "contact_hours_per_week": None,
            "weeks": weeks_n or (len(schedule) if schedule else None),
            "language_of_instruction": "简体中文" if has_zh else "English",
            "prerequisites": [],
            "institution_constraints": [],
        },
        "term_calendar": {
            "start_date": None,
            "end_date": None,
            "holidays": [],
            "exam_weeks": [],
            "add_drop_deadline": "[NEEDS PROFESSOR INPUT: registrar add/drop deadline]",
            "withdrawal_deadline": "[NEEDS PROFESSOR INPUT: registrar withdrawal deadline]",
        },
        "learner_profile": {
            "prior_knowledge": "[NEEDS PROFESSOR INPUT: student background]",
            "motivation_context": "[NEEDS PROFESSOR INPUT: required vs elective]",
            "known_difficulties": [],
            "accessibility_needs": "unknown",
            "cohort_evidence": [],
        },
        "learning_outcomes": outcomes,
        "assessment_plan": assessments,
        "schedule": schedule,
        "policies": {
            "grading_model": "weighted",
            "grading_scheme": "[NEEDS PROFESSOR INPUT: verify extracted weights against syllabus]",
            "late_policy": "[NEEDS PROFESSOR INPUT: copy/confirm late policy]",
            "ai_use_policy": "[NEEDS PROFESSOR INPUT: declare per-assignment AI tiers]",
            "integrity_policy": "[NEEDS PROFESSOR INPUT: institutional integrity policy link]",
            "attendance_policy": "[NEEDS PROFESSOR INPUT: confirm attendance policy]",
        },
        "workload_audit": {
            "estimated_hours_per_week": None,
            "credit_hour_target": None,
            "status": "not_audited",
            "constants_used": "",
        },
        "gates": {
            "alignment_gate": {"status": "not_run", "last_run": None, "round": 0, "findings": []},
            "quality_gate": {"status": "not_run", "last_run": None, "round": 0, "findings": []},
        },
        "artifacts": [
            {
                "path": str(Path(path).name),
                "type": "syllabus",
                "produced_by": "imported (scripts/ingest_materials.py)",
                "stage": 1,
                "confirmed_by_professor": False,
            }
        ],
        "iteration_evidence": [],
        "iteration_history": [],
    }
    return {
        "mode": "syllabus",
        "source": str(path),
        "detected_preset": preset,
        "extracted_counts": {
            "learning_outcomes": len(outcomes),
            "assessments": len(assessments),
            "weight_sum": sum(a["weight"] for a in assessments),
            "schedule_weeks": len(schedule),
        },
        "passport_candidate": passport,
        "warnings": warnings,
        "note": "Review and confirm every extracted field before running check_passport.py / Gate 1.5; learning_outcomes must be confirmed with the professor.",
    }


def _guess_assessment_type(label):
    low = label.lower()
    if any(k in low for k in ("exam", "midterm", "final", "考试", "期中", "期末")):
        return "exam"
    if any(k in low for k in ("quiz", "测验", "小测")):
        return "quiz"
    if any(k in low for k in ("project", "大作业", "项目", "课程设计")):
        return "project"
    if any(k in low for k in ("lab", "实验")):
        return "lab"
    if any(k in low for k in ("paper", "essay", "论文", "报告")):
        return "paper"
    if any(k in low for k in ("present", "汇报", "答辩", "展示")):
        return "presentation"
    if any(k in low for k in ("participat", "attend", "考勤", "平时", "课堂")):
        return "participation"
    if any(k in low for k in ("homework", "problem set", "作业", "习题")):
        return "homework"
    return "other"


# --- Mode 2: Slide Deck Audit (PPTX + Marp MD) --------------------------------

def _rel_luminance(rgb):
    r, g, b = [c / 255.0 for c in rgb]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(rgb1, rgb2):
    l1, l2 = _rel_luminance(rgb1), _rel_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _line_too_dense(line, preset="US"):
    clean = re.sub(r"^\s*[-*•\d.)]+\s*", "", line).strip()
    if not clean:
        return False
    cjk_n = len(CJK_CHAR_RE.findall(clean))
    if cjk_n >= 4 or preset == "CN":
        return len(clean) > 16 if cjk_n >= 4 else len(clean.split()) > 10
    return len(clean.split()) > 10  # allow minor tolerance over ~8-word target


def audit_deck(path, preset="US"):
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    suf = p.suffix.lower()
    findings = []

    def add(rule, slide_no, detail):
        findings.append({"rule": rule, "slide": slide_no, "detail": detail})

    if suf == ".pptx":
        if importlib.util.find_spec("pptx") is None:
            raise MissingDependencyError(
                "python-pptx is not installed — cannot audit .pptx. "
                "Install: pip install python-pptx"
            )
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE

        def _iter_shapes(shapes):
            for sh in shapes:
                if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
                    yield from _iter_shapes(sh.shapes)
                else:
                    yield sh

        def _audit_text_frame(tf, is_title, s_idx, bg_rgb):
            nonlocal body_lines, dense_lines
            for para in tf.paragraphs:
                txt = para.text.strip()
                if not txt:
                    continue
                if not is_title:
                    body_lines += 1
                    if _line_too_dense(txt, preset):
                        dense_lines += 1
                para_pt = para.font.size.pt if para.font and para.font.size else None
                para_bold = bool(para.font.bold) if para.font and para.font.bold is not None else False
                para_rgb = None
                try:
                    if para.font and para.font.color and para.font.color.type == 1 and para.font.color.rgb:
                        r = para.font.color.rgb
                        para_rgb = (r[0], r[1], r[2])
                except Exception:
                    pass
                runs = [r for r in para.runs if r.text.strip()]
                if not runs:
                    # Paragraph with direct text / paragraph-level font
                    if para_pt is not None and not is_title and para_pt < 24.0:
                        add("R1", s_idx, f"body text at {para_pt:.1f}pt (< 24pt projection floor): '{txt[:35]}'")
                    if para_rgb is not None:
                        cr = contrast_ratio(para_rgb, bg_rgb)
                        is_large = (para_pt is not None) and (para_pt >= 18.0 or (para_bold and para_pt >= 14.0))
                        req = 3.0 if is_large else 4.5
                        if cr < req:
                            add("R7", s_idx, f"contrast {cr}:1 (< {req}:1 WCAG AA) on '{txt[:30]}'")
                    continue
                for run in runs:
                    pt = run.font.size.pt if run.font.size else para_pt
                    bold = bool(run.font.bold) if run.font.bold is not None else para_bold
                    if pt is not None and not is_title and pt < 24.0:
                        add("R1", s_idx, f"body text at {pt:.1f}pt (< 24pt projection floor): '{run.text.strip()[:35]}'")
                    fg = para_rgb
                    try:
                        if run.font.color and run.font.color.type == 1 and run.font.color.rgb:
                            rgb = run.font.color.rgb
                            fg = (rgb[0], rgb[1], rgb[2])
                    except Exception:
                        pass
                    if fg is not None:
                        cr = contrast_ratio(fg, bg_rgb)
                        # WCAG 2.1 AA: >=18pt regular or >=14pt bold is large text (>=3:1), else >=4.5:1
                        is_large = (pt is not None) and (pt >= 18.0 or (bold and pt >= 14.0))
                        req = 3.0 if is_large else 4.5
                        if cr < req:
                            add("R7", s_idx, f"contrast {cr}:1 (< {req}:1 WCAG AA) on '{run.text.strip()[:30]}'")

        prs = Presentation(str(p))
        slide_count = len(prs.slides)
        for s_idx, slide in enumerate(prs.slides, 1):
            bg_rgb = (255, 255, 255)
            try:
                if slide.background.fill.type == 1 and slide.background.fill.fore_color.rgb:
                    rgb = slide.background.fill.fore_color.rgb
                    bg_rgb = (rgb[0], rgb[1], rgb[2])
            except Exception:
                pass

            body_lines = 0
            dense_lines = 0
            for shape in _iter_shapes(slide.shapes):
                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    descr = ""
                    try:
                        descr = shape._element._nvXxPr.cNvPr.attrib.get("descr", "").strip()
                    except Exception:
                        pass
                    is_placeholder_alt = bool(
                        not descr
                        or re.match(r"^(?:.*[/\\])?[\w ._-]+\.(?:png|jpe?g|gif|svg|bmp|webp|tiff?|emf|wmf)$", descr, re.I)
                        or re.match(r"^(?:picture|image|graphic|figure)\s*\d*$", descr, re.I)
                    )
                    if is_placeholder_alt:
                        reason = f"filename-only alt text '{descr}'" if descr else "missing alt-text description"
                        add("R10", s_idx, f"picture '{shape.name}' has {reason}")
                if shape.has_text_frame:
                    is_title = (slide.shapes.title is not None and shape == slide.shapes.title)
                    _audit_text_frame(shape.text_frame, is_title, s_idx, bg_rgb)
                if shape.has_table:
                    for row in shape.table.rows:
                        for cell in row.cells:
                            _audit_text_frame(cell.text_frame, False, s_idx, bg_rgb)
            if body_lines > 4:
                add("R4", s_idx, f"{body_lines} body lines (> 4-line density ceiling)")
            if dense_lines > 0:
                add("R4", s_idx, f"{dense_lines} overly dense bullet/line(s) (exceeds {'16 汉字' if preset == 'CN' else '~8-10 word'} ceiling)")

        return {
            "mode": "deck-audit",
            "source": str(p),
            "format": "pptx",
            "slide_count": slide_count,
            "findings": findings,
            "summary_by_rule": _count_by(findings, "rule"),
        }

    if suf in (".md", ".markdown"):
        text = p.read_text(encoding="utf-8", errors="ignore")
        # Strip leading YAML frontmatter if present
        body = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
        slides = re.split(r"^\s*---\s*$", body, flags=re.M)
        for s_idx, raw_slide in enumerate(slides, 1):
            # Remove HTML comments (Marp directives & speaker notes)
            clean = re.sub(r"<!--.*?-->", "", raw_slide, flags=re.S)
            lines = [ln.strip() for ln in clean.splitlines() if ln.strip()]
            body_lines = [ln for ln in lines if not ln.startswith("#") and not ln.startswith("![")]
            if len(body_lines) > 4:
                add("R4", s_idx, f"{len(body_lines)} body lines (> 4-line density ceiling)")
            dense = sum(1 for ln in body_lines if _line_too_dense(ln, preset))
            if dense:
                add("R4", s_idx, f"{dense} dense line(s) exceeding word/character density ceiling")
            for m in re.finditer(r"!\[(.*?)\]\(([^)]+)\)", clean):
                if not m.group(1).strip():
                    add("R10", s_idx, f"image '{m.group(2)}' is missing alt text")
        return {
            "mode": "deck-audit",
            "source": str(p),
            "format": "markdown",
            "slide_count": len(slides),
            "findings": findings,
            "summary_by_rule": _count_by(findings, "rule"),
        }

    raise ValueError(f"unsupported deck format '{suf}' (use .pptx or .md)")


# --- Mode 3: Submission Format Check ------------------------------------------

def check_submission(path, spec=None, autograder_json=None):
    p = Path(path)
    text, blocks = extract_text_and_blocks(p)
    spec = spec or {}
    checks = []

    def emit(cid, status, loc, detail):
        checks.append({"check_id": cid, "kind": "DETERMINISTIC", "status": status, "location": loc, "detail": detail})

    # Word & CJK count
    cjk_count = len(CJK_CHAR_RE.findall(text))
    en_words = len(re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", text))
    effective_len = cjk_count + en_words

    min_w = spec.get("min_words")
    max_w = spec.get("max_words")
    if min_w is not None:
        st = "PASS" if effective_len >= min_w else "FAIL"
        emit("FMT-LEN-MIN", st, "document", f"length {effective_len} (EN words={en_words}, CJK chars={cjk_count}) vs min {min_w}")
    if max_w is not None:
        st = "PASS" if effective_len <= max_w else "FAIL"
        emit("FMT-LEN-MAX", st, "document", f"length {effective_len} (EN words={en_words}, CJK chars={cjk_count}) vs max {max_w}")

    # Filename pattern
    fn_pat = spec.get("filename_pattern")
    if fn_pat:
        st = "PASS" if re.match(fn_pat, p.name) else "FAIL"
        emit("FMT-FILENAME", st, p.name, f"filename '{p.name}' vs pattern '{fn_pat}'")

    # Required sections
    for idx, sec in enumerate(spec.get("required_sections") or [], 1):
        pat = re.compile(sec, re.I)
        hit = next((b for b in blocks if pat.search(b["text"])), None)
        if hit:
            emit(f"FMT-SEC-{idx}", "PASS", hit["loc"], f"found required section matching '{sec}': '{hit['text'][:60]}'")
        else:
            emit(f"FMT-SEC-{idx}", "FAIL", "document", f"missing required section matching '{sec}'")

    # Citations presence
    if spec.get("require_citations"):
        cit_m = re.search(r"(?:\([A-Z][A-Za-z-]+,?\s+\d{4}\)|\[\d+\]|参考文献|References)", text)
        if cit_m:
            emit("FMT-CITATIONS", "PASS", "document", f"citation/reference indicator found: '{cit_m.group(0)}'")
        else:
            emit("FMT-CITATIONS", "FAIL", "document", "no citation markers ([1], (Author, Year)) or References/参考文献 section detected")

    # Captions check
    if spec.get("require_captions"):
        fig_m = re.search(r"(?:Figure\s+\d+|Fig\.\s*\d+|Table\s+\d+|图\s*\d+|表\s*\d+)", text, re.I)
        if fig_m:
            emit("FMT-CAPTIONS", "PASS", "document", f"figure/table caption found: '{fig_m.group(0)}'")
        else:
            emit("FMT-CAPTIONS", "FAIL", "document", "no Figure/Table/图/表 caption pattern detected")

    # Optional lab-forge autograder JSON ingestion
    if autograder_json:
        ag = json.loads(Path(autograder_json).read_text(encoding="utf-8"))
        tests = ag.get("tests") or ag.get("results") or []
        for idx, t in enumerate(tests, 1):
            tname = t.get("name") or f"test_{idx}"
            passed = bool(t.get("passed") or t.get("status") == "PASS")
            pts = f" ({t.get('score', 0)}/{t.get('max_score', '')})" if "score" in t else ""
            emit(f"LAB-AUTO-{idx}", "PASS" if passed else "FAIL",
                 str(t.get("location") or "autograder"),
                 f"lab-forge test '{tname}'{pts}: {t.get('message') or ('passed' if passed else 'failed')}")

    failed = [c for c in checks if c["status"] == "FAIL"]
    return {
        "mode": "submission-check",
        "source": p.name,  # basename only — avoid leaking local full path/PII
        "counts": {"effective_length": effective_len, "en_words": en_words, "cjk_chars": cjk_count},
        "total_checks": len(checks),
        "failed_checks": len(failed),
        "checks": checks,
    }


def _count_by(items, key):
    out = {}
    for it in items:
        k = it[key]
        out[k] = out.get(k, 0) + 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", nargs="?", default=None, help="input file (.md, .txt, .docx, .pptx, .pdf)")
    ap.add_argument("--mode", choices=["syllabus", "deck-audit", "submission-check"], default=None)
    ap.add_argument("--preset", choices=["US", "CN", "EU-UK", "custom"], default="US")
    ap.add_argument("--spec", default=None, help="JSON format-check spec (submission-check mode)")
    ap.add_argument("--autograder-json", default=None, help="lab-forge autograder JSON output to merge")
    ap.add_argument("-o", "--out", default=None, help="output file path (e.g. starter_passport.yaml)")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any deterministic check fails")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--detect", action="store_true", help="report available optional ingestion libraries")
    args = ap.parse_args(argv)

    if args.detect:
        deps = detect_deps()
        if args.json:
            print(json.dumps(deps, indent=2))
        else:
            for mod, info in deps.items():
                status = "installed" if info["installed"] else f"missing (pip install {info['package']})"
                print(f"  {info['package']:12s} ({info['purpose']}): {status}")
        return 0

    if not args.source or not args.mode:
        ap.error("source and --mode are required (or use --detect)")
        return 2

    try:
        if args.mode == "syllabus":
            res = extract_syllabus_passport(args.source)
            if args.out:
                import yaml
                Path(args.out).write_text(
                    yaml.safe_dump(res["passport_candidate"], sort_keys=False, allow_unicode=True),
                    encoding="utf-8",
                )
        elif args.mode == "deck-audit":
            res = audit_deck(args.source, preset=args.preset)
        else:
            spec = json.loads(Path(args.spec).read_text(encoding="utf-8")) if args.spec else {}
            res = check_submission(args.source, spec=spec, autograder_json=args.autograder_json)

        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            if args.mode == "syllabus":
                c = res["extracted_counts"]
                print(f"Extracted starter passport from {res['source']} (preset={res['detected_preset']}): "
                      f"{c['learning_outcomes']} learning outcomes, {c['assessments']} assessments (sum={c['weight_sum']}%), "
                      f"{c['schedule_weeks']} schedule weeks.")
                for w in res.get("warnings") or []:
                    print(f"  [WARN] {w}")
                if args.out:
                    print(f"Written to {args.out}")
            elif args.mode == "deck-audit":
                print(f"Deck audit ({res['format']}, {res['slide_count']} slides): {len(res['findings'])} finding(s)")
                for f in res["findings"]:
                    print(f"  [{f['rule']}] Slide {f['slide']}: {f['detail']}")
            else:
                print(f"Submission check ({res['source']}): {res['total_checks'] - res['failed_checks']}/{res['total_checks']} passed")
                for ch in res["checks"]:
                    print(f"  [{ch['status']}] {ch['check_id']} ({ch['location']}): {ch['detail']}")

        if args.strict:
            if args.mode == "deck-audit" and res["findings"]:
                return 1
            if args.mode == "submission-check" and res["failed_checks"]:
                return 1
        return 0
    except MissingDependencyError as ex:
        print(f"missing optional dependency: {ex}", file=sys.stderr)
        return 3
    except Exception as ex:
        print(f"error: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
