#!/usr/bin/env python3
"""LMS export — question sets, A/B exam variants, and full-course IMS CC 1.3 packages.

Produces LMS-importable artifacts directly from question-set JSON and/or a Course Passport:

  GIFT (.txt)               — Moodle question-import format (exact Moodle legal weight table)
  QTI 2.1 (.zip)            — IMS QTI 2.1 standalone question bank (Canvas/Blackboard/Moodle)
  Common Cartridge (.imscc) — IMS CC 1.3 full-course package (from --passport) or syllabus+quiz,
                              using CC 1.3-compliant QTI 1.2 assessments wired into <organizations>

Input question-set JSON schema (emitted alongside Markdown by assessment-architect):
  {"title": "Midterm", "questions": [
     {"type":"multiple_choice","prompt":"...","points":2,"choices":["A","B"],"answer":0},
     {"type":"multiple_answer","prompt":"...","choices":["A","B","C"],"answer":[0,2]},
     {"type":"true_false","prompt":"...","answer":true},
     {"type":"short_answer","prompt":"...","answers":["mitosis"]},
     {"type":"essay","prompt":"...","points":10}]}

Usage:
  python3 scripts/export_lms.py questions.json --to gift  -o quiz.txt
  python3 scripts/export_lms.py questions.json --to qti   -o quiz_qti.zip
  python3 scripts/export_lms.py questions.json --to imscc -o course.imscc --syllabus syllabus.md
  python3 scripts/export_lms.py --passport course_passport.yaml --to imscc -o course.imscc
  python3 scripts/export_lms.py --passport course_passport.yaml --quiz q1.json --to imscc -o course.imscc
  python3 scripts/export_lms.py questions.json --variants 2 --seed 42 -o forms_dir/

Exit: 0 ok · 2 error.
"""

import argparse
import copy
import hashlib
import html
import json
import random
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ITEM_TYPES = {"multiple_choice", "multiple_answer", "true_false", "short_answer", "essay"}

# Moodle GIFT strictly permits a discrete table of percentage fractions.
MOODLE_GIFT_WEIGHTS = {
    1: "100",
    2: "50",
    3: "33.33333",
    4: "25",
    5: "20",
    6: "16.66667",
    7: "14.28571",
    8: "12.5",
    9: "11.11111",
    10: "10",
}
MOODLE_LEGAL_PCTS = [100, 90, 83.33333, 80, 75, 70, 66.66667, 60, 50, 40,
                     33.33333, 30, 25, 20, 16.66667, 14.28571, 12.5, 11.11111, 10, 5]

# Instructor-only & person-affecting files that MUST NEVER enter a student LMS package
EXCLUDED_ARTIFACT_RE = re.compile(
    r"(?:^|/)(?:instructor_only(?:/|[_.-])|hidden_tests/|solutions?/|.*_keys?\.[A-Za-z0-9]+$|"
    r".*answer_keys?.*|.*ground_truth.*|.*seed_map.*|.*_solutions?\.[A-Za-z0-9]+$|"
    r".*_teaching_notes?\.[A-Za-z0-9]+$|.*_grading_notes?\.[A-Za-z0-9]+$|"
    r"recommendation_letter.*|intake_record.*|integrity_case.*|intervention_plan.*|"
    r"feedback_report.*|feedback_comments.*|(?:student_)?feedback/|"
    r"audit/(?!class_pattern)[^/]*_report\.md$)",
    re.I,
)


def _ncname(raw, prefix="id"):
    """Sanitize any string (including Chinese/spaces/punctuation) into a valid XML NCName."""
    s = str(raw or "").strip()
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", s).strip("._-")
    if not cleaned or not re.match(r"^[A-Za-z_]", cleaned):
        cleaned = f"{prefix}_{cleaned}" if cleaned else prefix
    if cleaned != s:
        digest = hashlib.sha1(s.encode("utf-8")).hexdigest()[:8]
        cleaned = f"{cleaned}_{digest}"
    return cleaned


def _gift_weight(count):
    """Return an exact Moodle-legal GIFT percentage string for 1/count."""
    if count in MOODLE_GIFT_WEIGHTS:
        return MOODLE_GIFT_WEIGHTS[count]
    raw = 100.0 / count
    best = min(MOODLE_LEGAL_PCTS, key=lambda v: abs(v - raw))
    return str(int(best)) if best == int(best) else str(best)


def validate_and_normalize(data):
    """Validate question-set structure and normalize defaults; raises ValueError on invalid items."""
    if not isinstance(data, dict):
        raise ValueError("question set must be a JSON object")
    out = copy.deepcopy(data)
    qs = out.get("questions")
    if not isinstance(qs, list):
        raise ValueError("question set must contain a 'questions' list")
    seen_ids = set()
    for i, q in enumerate(qs):
        if not isinstance(q, dict):
            raise ValueError(f"question index {i}: must be an object")
        qid = q.setdefault("id", f"q{i+1}")
        if qid in seen_ids:
            raise ValueError(f"duplicate question id '{qid}'")
        seen_ids.add(qid)
        pts = q.setdefault("points", 1)
        if not isinstance(pts, (int, float)) or isinstance(pts, bool) or pts <= 0:
            raise ValueError(f"question {qid}: points must be a positive number, got {pts!r}")
        qtype = q.get("type")
        if qtype not in ITEM_TYPES:
            raise ValueError(f"question {qid}: unsupported type '{qtype}'")
        if not str(q.get("prompt") or "").strip():
            raise ValueError(f"question {qid}: prompt is empty")

        if qtype == "multiple_choice":
            choices = q.get("choices")
            ans = q.get("answer")
            if not isinstance(choices, list) or len(choices) < 2:
                raise ValueError(f"question {qid}: multiple_choice needs at least 2 choices")
            if not isinstance(ans, int) or isinstance(ans, bool) or not (0 <= ans < len(choices)):
                raise ValueError(f"question {qid}: answer index {ans!r} out of range 0..{len(choices)-1}")
        elif qtype == "multiple_answer":
            choices = q.get("choices")
            ans = q.get("answer")
            if not isinstance(choices, list) or len(choices) < 2:
                raise ValueError(f"question {qid}: multiple_answer needs at least 2 choices")
            if not isinstance(ans, list) or not ans:
                raise ValueError(f"question {qid}: multiple_answer requires a non-empty answer index list")
            for idx in ans:
                if not isinstance(idx, int) or isinstance(idx, bool) or not (0 <= idx < len(choices)):
                    raise ValueError(f"question {qid}: answer index {idx!r} out of range 0..{len(choices)-1}")
            q["answer"] = sorted(set(ans))
        elif qtype == "true_false":
            if not isinstance(q.get("answer"), bool):
                raise ValueError(f"question {qid}: true_false answer must be boolean")
        elif qtype == "short_answer":
            answers = q.get("answers")
            if not isinstance(answers, list) or not [a for a in answers if str(a).strip()]:
                raise ValueError(f"question {qid}: short_answer requires at least one accepted answer")
    return out


def load_from_obj(obj):
    return validate_and_normalize(obj)


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate_and_normalize(data)


# --- GIFT (Moodle) ------------------------------------------------------------

def _gift_esc(s):
    return (str(s).replace("\\", r"\\").replace("~", r"\~").replace("=", r"\=")
            .replace("#", r"\#").replace("{", r"\{").replace("}", r"\}").replace(":", r"\:"))


def to_gift(data):
    data = validate_and_normalize(data)
    out = []
    for q in data["questions"]:
        t, p = q["type"], _gift_esc(q["prompt"])
        pts = q.get("points", 1)
        if pts != 1:
            out.append(f"// points: {pts}\n")
        out.append(f"::{_gift_esc(q['id'])}:: {p} ")
        if t == "multiple_choice":
            opts = "".join(f"\n  {'=' if i == q['answer'] else '~'}{_gift_esc(c)}"
                           for i, c in enumerate(q["choices"]))
            out.append("{" + opts + "\n}")
        elif t == "multiple_answer":
            ans = set(q["answer"])
            n_correct = len(ans)
            n_wrong = len(q["choices"]) - n_correct
            pos_w = _gift_weight(n_correct)
            neg_w = _gift_weight(n_wrong) if n_wrong > 0 else "0"
            opts = "".join(
                f"\n  ~%{pos_w}%{_gift_esc(c)}" if i in ans
                else f"\n  ~%-{neg_w}%{_gift_esc(c)}"
                for i, c in enumerate(q["choices"]))
            out.append("{" + opts + "\n}")
        elif t == "true_false":
            out.append("{" + ("TRUE" if q["answer"] else "FALSE") + "}")
        elif t == "short_answer":
            out.append("{" + "".join(f"\n  ={_gift_esc(a)}" for a in q["answers"]) + "\n}")
        elif t == "essay":
            out.append("{}")
        out.append("\n\n")
    return "".join(out)


# --- QTI 2.1 assessmentItem (standalone QTI 2.1 zip) -------------------------

def _qti21_score_rp(points):
    """Response processing that awards exact `points` on match_correct."""
    return (
        "<responseProcessing><responseCondition><responseIf>"
        "<match><variable identifier=\"RESPONSE\"/><correct identifier=\"RESPONSE\"/></match>"
        f"<setOutcomeValue identifier=\"SCORE\"><baseValue baseType=\"float\">{points}</baseValue></setOutcomeValue>"
        "</responseIf><responseElse>"
        "<setOutcomeValue identifier=\"SCORE\"><baseValue baseType=\"float\">0</baseValue></setOutcomeValue>"
        "</responseElse></responseCondition></responseProcessing>"
    )


def _qti_item(q):
    e = html.escape
    ident = _ncname(q["id"], "item")
    title = e(str(q.get("title") or q["id"]))
    prompt = e(q["prompt"])
    pts = q.get("points", 1)
    max_decl = (
        f'<outcomeDeclaration identifier="SCORE" cardinality="single" baseType="float">'
        f'<defaultValue><value>0</value></defaultValue></outcomeDeclaration>\n  '
        f'<outcomeDeclaration identifier="MAXSCORE" cardinality="single" baseType="float">'
        f'<defaultValue><value>{pts}</value></defaultValue></outcomeDeclaration>'
    )
    if q["type"] in ("multiple_choice", "true_false"):
        if q["type"] == "true_false":
            choices = [("T", "True"), ("F", "False")]
            correct = "T" if q["answer"] else "F"
        else:
            choices = [(f"c{i}", c) for i, c in enumerate(q["choices"])]
            correct = f"c{q['answer']}"
        ch = "".join(f'<simpleChoice identifier="{cid}">{e(str(txt))}</simpleChoice>' for cid, txt in choices)
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<assessmentItem xmlns="http://www.imsglobal.org/xsd/imsqti_v2p1" identifier="{ident}" title="{title}" adaptive="false" timeDependent="false">
  <responseDeclaration identifier="RESPONSE" cardinality="single" baseType="identifier">
    <correctResponse><value>{correct}</value></correctResponse>
  </responseDeclaration>
  {max_decl}
  <itemBody><choiceInteraction responseIdentifier="RESPONSE" maxChoices="1" shuffle="true">
    <prompt>{prompt}</prompt>{ch}
  </choiceInteraction></itemBody>
  {_qti21_score_rp(pts)}
</assessmentItem>'''
    if q["type"] == "multiple_answer":
        ch = "".join(f'<simpleChoice identifier="c{i}">{e(str(c))}</simpleChoice>' for i, c in enumerate(q["choices"]))
        vals = "".join(f"<value>c{i}</value>" for i in q["answer"])
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<assessmentItem xmlns="http://www.imsglobal.org/xsd/imsqti_v2p1" identifier="{ident}" title="{title}" adaptive="false" timeDependent="false">
  <responseDeclaration identifier="RESPONSE" cardinality="multiple" baseType="identifier">
    <correctResponse>{vals}</correctResponse>
  </responseDeclaration>
  {max_decl}
  <itemBody><choiceInteraction responseIdentifier="RESPONSE" maxChoices="0" shuffle="true">
    <prompt>{prompt}</prompt>{ch}
  </choiceInteraction></itemBody>
  {_qti21_score_rp(pts)}
</assessmentItem>'''
    if q["type"] == "short_answer":
        accepted = [str(a).strip() for a in q["answers"] if str(a).strip()]
        entries = "".join(
            f'<mapEntry mapKey="{e(a)}" mappedValue="{pts}" caseSensitive="false"/>'
            for a in accepted
        )
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<assessmentItem xmlns="http://www.imsglobal.org/xsd/imsqti_v2p1" identifier="{ident}" title="{title}" adaptive="false" timeDependent="false">
  <responseDeclaration identifier="RESPONSE" cardinality="single" baseType="string">
    <correctResponse><value>{e(accepted[0])}</value></correctResponse>
    <mapping defaultValue="0">{entries}</mapping>
  </responseDeclaration>
  {max_decl}
  <itemBody><p>{prompt}</p><textEntryInteraction responseIdentifier="RESPONSE" expectedLength="40"/></itemBody>
  <responseProcessing><setOutcomeValue identifier="SCORE"><mapResponse identifier="RESPONSE"/></setOutcomeValue></responseProcessing>
</assessmentItem>'''
    # essay
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<assessmentItem xmlns="http://www.imsglobal.org/xsd/imsqti_v2p1" identifier="{ident}" title="{title}" adaptive="false" timeDependent="false">
  <responseDeclaration identifier="RESPONSE" cardinality="single" baseType="string"/>
  {max_decl}
  <itemBody><extendedTextInteraction responseIdentifier="RESPONSE" expectedLines="10">
    <prompt>{prompt}</prompt></extendedTextInteraction></itemBody>
</assessmentItem>'''


def _qti_manifest(data, item_files):
    man_id = _ncname(f"man_{data.get('title', 'quiz')}", "man")
    resources = "".join(
        f'<resource identifier="{_ncname("res_" + q["id"], "res")}" type="imsqti_item_xmlv2p1" href="{f}">'
        f'<file href="{f}"/></resource>' for q, f in zip(data["questions"], item_files))
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="{man_id}" xmlns="http://www.imsglobal.org/xsd/imscp_v1p1">
  <metadata><schema>QTIv2.1 Package</schema><schemaversion>1.0.0</schemaversion></metadata>
  <organizations/>
  <resources>{resources}</resources>
</manifest>'''


def to_qti_zip(data, out):
    data = validate_and_normalize(data)
    files = {}
    item_files = []
    for q in data["questions"]:
        fn = f"{_ncname(q['id'], 'q')}.xml"
        files[fn] = _qti_item(q)
        item_files.append(fn)
    files["imsmanifest.xml"] = _qti_manifest(data, item_files)
    _write_zip(out, files)
    return item_files


# --- QTI 1.2 Assessment (required by IMS Common Cartridge 1.3) ----------------

def _qti12_item(q):
    e = html.escape
    ident = _ncname(q["id"], "q12")
    title = e(str(q.get("title") or q["id"]))
    prompt = e(q["prompt"])
    pts = q.get("points", 1)
    qtype = q["type"]
    profile_map = {
        "multiple_choice": "cc.multiple_choice.v0p1",
        "multiple_answer": "cc.multiple_response.v0p1",
        "true_false": "cc.true_false.v0p1",
        "short_answer": "cc.fib.v0p1",
        "essay": "cc.essay.v0p1",
    }
    meta = (
        f'<itemmetadata><qtimetadata>'
        f'<qtimetadatafield><fieldlabel>cc_profile</fieldlabel><fieldentry>{profile_map[qtype]}</fieldentry></qtimetadatafield>'
        f'<qtimetadatafield><fieldlabel>cc_weighting</fieldlabel><fieldentry>{pts}</fieldentry></qtimetadatafield>'
        f'<qtimetadatafield><fieldlabel>qmd_weighting</fieldlabel><fieldentry>{pts}</fieldentry></qtimetadatafield>'
        f'<qtimetadatafield><fieldlabel>points_possible</fieldlabel><fieldentry>{pts}</fieldentry></qtimetadatafield>'
        f'</qtimetadata></itemmetadata>'
    )
    if qtype in ("multiple_choice", "true_false"):
        if qtype == "true_false":
            choices = [("T", "True"), ("F", "False")]
            correct = "T" if q["answer"] else "F"
        else:
            choices = [(f"c{i}", c) for i, c in enumerate(q["choices"])]
            correct = f"c{q['answer']}"
        labels = "".join(
            f'<response_label ident="{cid}"><material><mattext texttype="text/plain">{e(str(txt))}</mattext></material></response_label>'
            for cid, txt in choices
        )
        pres = (
            f'<presentation><material><mattext texttype="text/plain">{prompt}</mattext></material>'
            f'<response_lid ident="response1" rcardinality="Single"><render_choice>{labels}</render_choice></response_lid></presentation>'
        )
        rp = (
            '<resprocessing><outcomes><decvar maxvalue="100" minvalue="0" varname="SCORE" vartype="Decimal"/></outcomes>'
            f'<respcondition continue="No"><conditionvar><varequal respident="response1">{correct}</varequal></conditionvar>'
            '<setvar action="Set" varname="SCORE">100</setvar></respcondition>'
            '<respcondition continue="No"><conditionvar><other/></conditionvar>'
            '<setvar action="Set" varname="SCORE">0</setvar></respcondition></resprocessing>'
        )
        return f'<item ident="{ident}" title="{title}">{meta}{pres}{rp}</item>'

    if qtype == "multiple_answer":
        labels = "".join(
            f'<response_label ident="c{i}"><material><mattext texttype="text/plain">{e(str(c))}</mattext></material></response_label>'
            for i, c in enumerate(q["choices"])
        )
        ans = set(q["answer"])
        conds = "".join(
            f'<varequal respident="response1">c{i}</varequal>' if i in ans
            else f'<not><varequal respident="response1">c{i}</varequal></not>'
            for i in range(len(q["choices"]))
        )
        pres = (
            f'<presentation><material><mattext texttype="text/plain">{prompt}</mattext></material>'
            f'<response_lid ident="response1" rcardinality="Multiple"><render_choice>{labels}</render_choice></response_lid></presentation>'
        )
        rp = (
            '<resprocessing><outcomes><decvar maxvalue="100" minvalue="0" varname="SCORE" vartype="Decimal"/></outcomes>'
            f'<respcondition continue="No"><conditionvar><and>{conds}</and></conditionvar>'
            '<setvar action="Set" varname="SCORE">100</setvar></respcondition>'
            '<respcondition continue="No"><conditionvar><other/></conditionvar>'
            '<setvar action="Set" varname="SCORE">0</setvar></respcondition></resprocessing>'
        )
        return f'<item ident="{ident}" title="{title}">{meta}{pres}{rp}</item>'

    if qtype == "short_answer":
        conds = "".join(
            f'<varequal respident="response1" case="No">{e(str(a))}</varequal>'
            for a in q["answers"]
        )
        cond_expr = f'<or>{conds}</or>' if len(q["answers"]) > 1 else conds
        pres = (
            f'<presentation><material><mattext texttype="text/plain">{prompt}</mattext></material>'
            f'<response_str ident="response1" rcardinality="Single"><render_fib><response_label ident="answer1"/></render_fib></response_str></presentation>'
        )
        rp = (
            '<resprocessing><outcomes><decvar maxvalue="100" minvalue="0" varname="SCORE" vartype="Decimal"/></outcomes>'
            f'<respcondition continue="No"><conditionvar>{cond_expr}</conditionvar>'
            '<setvar action="Set" varname="SCORE">100</setvar></respcondition>'
            '<respcondition continue="No"><conditionvar><other/></conditionvar>'
            '<setvar action="Set" varname="SCORE">0</setvar></respcondition></resprocessing>'
        )
        return f'<item ident="{ident}" title="{title}">{meta}{pres}{rp}</item>'

    # essay
    pres = (
        f'<presentation><material><mattext texttype="text/plain">{prompt}</mattext></material>'
        f'<response_str ident="response1" rcardinality="Single"><render_fib fibtype="String" rows="10"><response_label ident="answer1"/></render_fib></response_str></presentation>'
    )
    rp = '<resprocessing><outcomes><decvar maxvalue="100" minvalue="0" varname="SCORE" vartype="Decimal"/></outcomes></resprocessing>'
    return f'<item ident="{ident}" title="{title}">{meta}{pres}{rp}</item>'


def _qti12_assessment(data, ident):
    data = validate_and_normalize(data)
    title = html.escape(str(data.get("title") or "Assessment"))
    items = "\n    ".join(_qti12_item(q) for q in data["questions"])
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<questestinterop xmlns="http://www.imsglobal.org/xsd/ims_qtiasiv1p2">
  <assessment ident="{_ncname(ident, 'assess')}" title="{title}">
    <qtimetadata>
      <qtimetadatafield><fieldlabel>cc_maxattempts</fieldlabel><fieldentry>1</fieldentry></qtimetadatafield>
    </qtimetadata>
    <section ident="root_section">
    {items}
    </section>
  </assessment>
</questestinterop>'''


# --- Lightweight Markdown → semantic HTML (no external dependency) ------------

def _md_to_html(title, md_text):
    e = html.escape
    lines = md_text.splitlines()
    out, in_ul, in_code = [], False, False
    for line in lines:
        if line.strip().startswith("```"):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if in_code:
                out.append("</code></pre>")
                in_code = False
            else:
                out.append("<pre><code>")
                in_code = True
            continue
        if in_code:
            out.append(e(line))
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{e(m.group(2).strip())}</h{lvl}>")
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{e(m.group(1).strip())}</li>")
            continue
        if in_ul and not line.strip():
            out.append("</ul>")
            in_ul = False
            continue
        if line.strip():
            out.append(f"<p>{e(line.strip())}</p>")
    if in_ul:
        out.append("</ul>")
    if in_code:
        out.append("</code></pre>")
    body = "\n".join(out)
    return (
        f"<!doctype html><html><head><meta charset='utf-8'><title>{e(title)}</title>"
        "<style>body{font-family:sans-serif;max-width:860px;margin:2rem auto;line-height:1.6;padding:0 1rem}"
        "pre{background:#f4f4f5;padding:1rem;overflow:auto}</style></head>"
        f"<body>{body}</body></html>"
    )


# --- Common Cartridge 1.3 (Full Course from Passport OR Single Quiz) ----------

def _passport_overview_html(passport):
    e = html.escape
    c = passport.get("course") or {}
    los = "".join(f"<li><b>{e(o['id'])}</b> ({e(str(o.get('bloom_level') or o.get('domain_level') or ''))}): {e(o.get('statement',''))}</li>"
                  for o in passport.get("learning_outcomes") or [])
    plan = "".join(f"<li><b>{e(a['id'])}</b> {e(a.get('title',''))} ({a.get('weight')}% · {e(str(a.get('week') or ''))})</li>"
                   if a.get("weight") is not None else
                   f"<li><b>{e(a['id'])}</b> {e(a.get('title',''))} ({e(str(a.get('week') or ''))})</li>"
                   for a in passport.get("assessment_plan") or [])
    pol = passport.get("policies") or {}
    pol_rows = "".join(f"<h3>{e(k.replace('_',' ').title())}</h3><p>{e(str(v))}</p>"
                       for k, v in pol.items() if v)
    title = f"{c.get('code','Course')}: {c.get('title','')}"
    return (
        f"<!doctype html><html><head><meta charset='utf-8'><title>{e(title)}</title></head><body>"
        f"<h1>{e(title)}</h1>"
        f"<p>{e(str(c.get('discipline','')))} · {e(str(c.get('level','')))} · "
        f"{e(str(c.get('modality','')))}</p>"
        f"<h2>Learning Outcomes</h2><ul>{los}</ul>"
        f"<h2>Assessment Plan</h2><ul>{plan}</ul>"
        f"<h2>Course Policies</h2>{pol_rows}</body></html>"
    )


def _is_excluded_student_file(rel_path):
    return bool(EXCLUDED_ARTIFACT_RE.search(str(rel_path).replace("\\", "/")))


def _safe_course_path(base, ref):
    """Resolve `ref` inside `base`; return None if missing, non-file, or path traversal outside `base`."""
    if not ref:
        return None
    base_res = Path(base).resolve()
    try:
        cand = (base_res / ref).resolve()
        cand.relative_to(base_res)
    except (ValueError, OSError):
        return None
    return cand if cand.exists() and cand.is_file() else None


def to_imscc(data=None, out="course.imscc", syllabus_md=None, passport_path=None, extra_quizzes=None):
    """Build an IMS Common Cartridge 1.3 (.imscc) package.

    - When `passport_path` is provided: packages the full course (course info + syllabus,
      every week module with student-facing artifact_refs, assessments, and any QTI 1.2 quizzes).
    - When `passport_path` is None: packages syllabus + QTI 1.2 quiz (backward-compatible).
    """
    e = html.escape
    files = {}
    resources = []
    org_items = []
    res_counter = [0]

    def _unique_href(href):
        if href not in files:
            return href
        p = Path(href)
        n = 2
        while True:
            cand = (p.parent / f"{p.stem}_{n}{p.suffix}").as_posix()
            if cand not in files:
                return cand
            n += 1

    def add_web_resource(href, content, title, binary=False):
        res_counter[0] += 1
        href = _unique_href(href)
        rid = _ncname(f"r_web_{res_counter[0]}_{Path(href).stem}", "r")
        iid = _ncname(f"i_web_{res_counter[0]}_{Path(href).stem}", "i")
        files[href] = content
        resources.append(
            f'<resource identifier="{rid}" type="webcontent" href="{e(href)}">'
            f'<file href="{e(href)}"/></resource>'
        )
        return f'<item identifier="{iid}" identifierref="{rid}"><title>{e(title)}</title></item>'

    def add_quiz_resource(qdata, slug_hint):
        res_counter[0] += 1
        qtitle = str(qdata.get("title") or slug_hint)
        rid = _ncname(f"r_qti_{res_counter[0]}_{slug_hint}", "rq")
        iid = _ncname(f"i_qti_{res_counter[0]}_{slug_hint}", "iq")
        href = _unique_href(f"assessments/{_ncname(slug_hint, 'quiz')}_{res_counter[0]}.xml")
        files[href] = _qti12_assessment(qdata, rid)
        resources.append(
            f'<resource identifier="{rid}" type="imsqti_xmlv1p2/imscc_xmlv1p3/assessment" href="{e(href)}">'
            f'<file href="{e(href)}"/></resource>'
        )
        return f'<item identifier="{iid}" identifierref="{rid}"><title>{e(qtitle)}</title></item>'

    quizzes = []
    seen_quiz_paths = set()
    if data is not None:
        quizzes.append(("quiz", validate_and_normalize(data)))
    for qpath in extra_quizzes or []:
        qp = Path(qpath).resolve()
        if qp not in seen_quiz_paths:
            seen_quiz_paths.add(qp)
            quizzes.append((qp.stem, load(qp)))

    if passport_path:
        from check_passport import load_passport
        p_path = Path(passport_path)
        base = p_path.parent.resolve()
        passport = load_passport(p_path)
        course = passport.get("course") or {}
        pkg_title = f"{course.get('code', 'course')}_{course.get('title', '')}".strip("_")

        # 00 Course Info module
        info_children = []
        syl_file = Path(syllabus_md) if syllabus_md else None
        if not syl_file:
            for art in passport.get("artifacts") or []:
                if (art or {}).get("type") == "syllabus" and art.get("path"):
                    cand = _safe_course_path(base, art["path"])
                    if cand:
                        syl_file = cand
                        break
            if not syl_file and (base / "syllabus.md").exists():
                syl_file = base / "syllabus.md"
        if syl_file and syl_file.exists():
            if syl_file.suffix.lower() in (".md", ".txt", ".markdown", ""):
                info_children.append(add_web_resource(
                    "web/syllabus.html",
                    _md_to_html("Syllabus", syl_file.read_text(encoding="utf-8", errors="ignore")),
                    "Syllabus",
                ))
            else:
                info_children.append(add_web_resource(
                    f"web/syllabus{syl_file.suffix.lower()}",
                    syl_file.read_bytes(),
                    f"Syllabus ({syl_file.name})",
                    binary=True,
                ))
        else:
            info_children.append(add_web_resource(
                "web/syllabus.html",
                _md_to_html("Syllabus", "# Syllabus\n\nSee course overview."),
                "Syllabus",
            ))
        info_children.append(add_web_resource(
            "web/course_overview.html",
            _passport_overview_html(passport),
            f"{course.get('code', 'Course')} Overview",
        ))
        org_items.append(
            f'<item identifier="mod_course_info"><title>Course Information</title>'
            f'{"".join(info_children)}</item>'
        )

        # Weekly modules from schedule[]
        for w in passport.get("schedule") or []:
            wid = w.get("id", "W")
            topic = w.get("topic", "")
            w_children = []
            w_md = [f"# {wid}: {topic}", ""]
            if w.get("outcomes"):
                w_md.append(f"**Outcomes:** {', '.join(w['outcomes'])}")
            if w.get("assessments_due"):
                w_md.append(f"**Assessments due:** {', '.join(w['assessments_due'])}")
            if w.get("activities"):
                w_md.append("\n## Activities\n")
                for act in w["activities"]:
                    w_md.append(f"- {act}")
            w_children.append(add_web_resource(
                f"web/weeks/{_ncname(wid, 'w')}_overview.html",
                _md_to_html(f"{wid}: {topic}", "\n".join(w_md)),
                f"{wid} Overview",
            ))
            for ref in w.get("artifact_refs") or []:
                if _is_excluded_student_file(ref):
                    continue
                fp = _safe_course_path(base, ref)
                if not fp:
                    continue
                if fp.suffix.lower() in (".md", ".txt", ".markdown"):
                    out_href = f"web/weeks/{_ncname(wid + '_' + fp.stem, 'w')}.html"
                    w_children.append(add_web_resource(
                        out_href,
                        _md_to_html(fp.stem, fp.read_text(encoding="utf-8", errors="ignore")),
                        fp.stem.replace("_", " "),
                    ))
                elif fp.suffix.lower() == ".json":
                    if fp not in seen_quiz_paths:
                        try:
                            qdata = load(fp)
                            seen_quiz_paths.add(fp)
                            quizzes.append((fp.stem, qdata))
                        except Exception:
                            pass
                else:
                    out_href = f"web/weeks/{_ncname(wid + '_' + fp.stem, 'w')}{fp.suffix.lower()}"
                    w_children.append(add_web_resource(out_href, fp.read_bytes(), fp.name, binary=True))
            org_items.append(
                f'<item identifier="{_ncname("mod_" + wid, "mod")}"><title>{e(wid + ": " + topic)}</title>'
                f'{"".join(w_children)}</item>'
            )

        # Assessments module
        assess_children = []
        for a in passport.get("assessment_plan") or []:
            ref = a.get("artifact_ref")
            if not ref or _is_excluded_student_file(ref):
                continue
            fp = _safe_course_path(base, ref)
            if not fp:
                continue
            if fp.suffix.lower() in (".md", ".txt", ".markdown"):
                out_href = f"web/assessments/{_ncname(a['id'] + '_' + fp.stem, 'a')}.html"
                assess_children.append(add_web_resource(
                    out_href,
                    _md_to_html(f"{a['id']}: {a.get('title','')}", fp.read_text(encoding="utf-8", errors="ignore")),
                    f"{a['id']}: {a.get('title','')}",
                ))
            elif fp.suffix.lower() == ".json":
                if fp not in seen_quiz_paths:
                    try:
                        qdata = load(fp)
                        seen_quiz_paths.add(fp)
                        quizzes.append((a["id"], qdata))
                    except Exception:
                        pass
            else:
                out_href = f"web/assessments/{_ncname(a['id'] + '_' + fp.stem, 'a')}{fp.suffix.lower()}"
                assess_children.append(add_web_resource(out_href, fp.read_bytes(), f"{a['id']}: {a.get('title','')}", binary=True))
        for slug, qdata in quizzes:
            assess_children.append(add_quiz_resource(qdata, slug))
        if assess_children:
            org_items.append(
                f'<item identifier="mod_assessments"><title>Assessments</title>'
                f'{"".join(assess_children)}</item>'
            )
    else:
        pkg_title = str((data or {}).get("title") or "course")
        syl_html = _md_to_html(
            "Syllabus",
            Path(syllabus_md).read_text(encoding="utf-8", errors="ignore") if (syllabus_md and Path(syllabus_md).exists())
            else "# Syllabus\n\nSee course materials.",
        )
        org_items.append(add_web_resource("web/syllabus.html", syl_html, "Syllabus"))
        for slug, qdata in quizzes:
            org_items.append(add_quiz_resource(qdata, slug))

    man_id = _ncname(f"cc_{pkg_title}", "cc")
    files["imsmanifest.xml"] = f'''<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="{man_id}"
  xmlns="http://www.imsglobal.org/xsd/imsccv1p3/imscp_v1p1">
  <metadata><schema>IMS Common Cartridge</schema><schemaversion>1.3.0</schemaversion></metadata>
  <organizations><organization identifier="org1" structure="rooted-hierarchy">
    <item identifier="root">{"".join(org_items)}</item>
  </organization></organizations>
  <resources>{"".join(resources)}</resources>
</manifest>'''
    _write_zip(out, files)
    return out


# --- A/B Exam Variant Shuffling -----------------------------------------------

def generate_variants(data, n_variants=2, seed=42):
    """Generate N shuffled exam forms (Form A, Form B, ...) with synchronized answer keys."""
    base = validate_and_normalize(data)
    if n_variants < 1 or n_variants > 26:
        raise ValueError("n_variants must be between 1 and 26")
    rng = random.Random(seed)
    variants = []
    for v_idx in range(n_variants):
        label = chr(ord("A") + v_idx)
        qs = copy.deepcopy(base["questions"])
        rng.shuffle(qs)
        key_rows = []
        for pos, q in enumerate(qs, 1):
            orig_id = q["id"]
            if q["type"] == "multiple_choice":
                order = list(range(len(q["choices"])))
                rng.shuffle(order)
                q["choices"] = [q["choices"][i] for i in order]
                q["answer"] = order.index(q["answer"])
                ans_display = f"{chr(ord('A') + q['answer'])} ({q['choices'][q['answer']]})"
            elif q["type"] == "multiple_answer":
                order = list(range(len(q["choices"])))
                rng.shuffle(order)
                q["choices"] = [q["choices"][i] for i in order]
                q["answer"] = sorted(order.index(a) for a in q["answer"])
                ans_display = ", ".join(chr(ord("A") + a) for a in q["answer"])
            elif q["type"] == "true_false":
                ans_display = "TRUE" if q["answer"] else "FALSE"
            elif q["type"] == "short_answer":
                ans_display = " / ".join(str(a) for a in q["answers"])
            else:
                ans_display = f"(rubric, {q['points']} pts)"
            key_rows.append({"position": pos, "source_id": orig_id, "points": q["points"], "answer": ans_display})
        variants.append({
            "form": label,
            "data": {"title": f"{base.get('title', 'Exam')} — Form {label}", "questions": qs},
            "key": key_rows,
        })
    return variants


def _write_zip(out, files):
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in files.items():
            z.writestr(name, content)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("questions", nargs="?", default=None, help="question-set JSON (optional for --passport imscc)")
    ap.add_argument("--to", choices=["gift", "qti", "imscc"], default=None)
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--syllabus", default=None, help="syllabus.md to embed (imscc only)")
    ap.add_argument("--passport", default=None, help="course_passport.yaml for full-course IMSCC packaging")
    ap.add_argument("--quiz", action="append", default=[], help="additional question-set JSON(s) to bundle in IMSCC")
    ap.add_argument("--variants", type=int, default=None, help="generate N shuffled exam forms (A/B/...) + answer keys")
    ap.add_argument("--seed", type=int, default=42, help="RNG seed for --variants shuffling")
    args = ap.parse_args(argv)
    try:
        if args.variants:
            if not args.questions:
                ap.error("--variants requires a question-set JSON positional argument")
                return 2
            data = load(args.questions)
            out_dir = Path(args.out or "exam_variants")
            out_dir.mkdir(parents=True, exist_ok=True)
            variants = generate_variants(data, args.variants, args.seed)
            key_md = [f"# Synchronized Answer Key — {data.get('title', 'Exam')} (seed={args.seed})\n"]
            for v in variants:
                lbl = v["form"]
                (out_dir / f"form_{lbl}.json").write_text(
                    json.dumps(v["data"], indent=2, ensure_ascii=False), encoding="utf-8"
                )
                key_md.append(f"## Form {lbl}\n\n| # | Source ID | Points | Answer |\n|---|---|---|---|")
                for row in v["key"]:
                    key_md.append(f"| {row['position']} | {row['source_id']} | {row['points']} | {row['answer']} |")
                key_md.append("")
            (out_dir / "instructor_only_answer_keys.md").write_text("\n".join(key_md), encoding="utf-8")
            print(f"generated {len(variants)} exam variants + synchronized keys → {out_dir}")
            return 0

        if not args.to:
            ap.error("--to {gift,qti,imscc} or --variants N is required")
            return 2

        if args.to in ("gift", "qti"):
            if not args.questions:
                ap.error(f"--to {args.to} requires a question-set JSON")
                return 2
            data = load(args.questions)
            if args.to == "gift":
                out = args.out or "quiz.txt"
                Path(out).write_text(to_gift(data), encoding="utf-8")
            else:
                out = args.out or "quiz_qti.zip"
                to_qti_zip(data, out)
            print(f"exported {len(data['questions'])} questions → {out} ({args.to})")
            return 0

        # imscc
        if not args.questions and not args.passport:
            ap.error("--to imscc requires a question-set JSON and/or --passport course_passport.yaml")
            return 2
        data = load(args.questions) if args.questions else None
        out = args.out or "course.imscc"
        to_imscc(data, out, args.syllabus, passport_path=args.passport, extra_quizzes=args.quiz)
        q_count = len(data["questions"]) if data else 0
        src_desc = f"passport={args.passport}" if args.passport else f"{q_count} questions"
        print(f"exported Common Cartridge 1.3 ({src_desc}) → {out}")
        return 0
    except Exception as ex:
        print(f"error: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
