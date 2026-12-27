# Exam Production, STEM Verification & Regional Formatting Guide

Reference for `exam_builder_agent` and `answer_key_agent` covering: (1) A/B parallel form
generation, (2) anti-hallucination independent verification for STEM and non-STEM exams,
and (3) regional exam-paper print conventions (`US` / `CN` / `EU-UK`).

## 1. Machine-readable Question JSON & Parallel A/B Forms

Whenever building an exam or quiz containing objective or structured items, emit a
companion `assessments/<id>_questions.json` matching `ts/assessment-architect/references/lms_export_format.md`.

- **LMS quiz import:**
  - Moodle GIFT: `python3 ts/scripts/export_lms.py assessments/<id>_questions.json --to gift -o assessments/<id>.txt`
  - QTI 2.1 bank: `python3 ts/scripts/export_lms.py assessments/<id>_questions.json --to qti -o assessments/<id>_qti.zip`
  - Full-course IMS CC 1.3 (QTI 1.2): `python3 ts/scripts/export_lms.py --passport course_passport.yaml --quiz assessments/<id>_questions.json --to imscc -o course.imscc`
- **Same-source A/B shuffled exam forms + synchronized answer keys:**
  ```bash
  python3 ts/scripts/export_lms.py assessments/<id>_questions.json --variants 2 --seed 42 -o assessments/<id>_forms/
  ```
  Generates `form_A.json`, `form_B.json`, and `instructor_only_answer_keys.md` (mapping
  every shuffled question position back to its source ID and correct choice letter).
  Never place `instructor_only_answer_keys.md` inside any student-facing folder or LMS upload.

## 2. True Independent Verification (Eliminating Single-Context Blind-Solve Hallucination)

Asking the same model context that just drafted an exam to "pretend you haven't seen the
answers and solve it cold" is unreliable — the intended answers are still in context.

1. **Isolated Subagent Dispatch (preferred when host supports subagents):**
   - Dispatch `answer_key_agent` as a **fresh, isolated subagent** receiving ONLY the
     student-facing exam file (`assessments/<id>_<slug>.md`) — never the blueprint intent
     notes, writer scratchpad, or intended answer key.
   - Compare the subagent's worked answers against the writer's intended key afterward;
     every mismatch is surfaced as a discrepancy finding at the checkpoint.
2. **Executable STEM Verification (mandatory for math, physics, CS, statistics, chemistry, economics):**
   - For any item with numerical calculation, symbolic derivation, matrix algebra, code
     trace, or statistical test, **execute a short Python script** (using `math`, `fractions`,
     `statistics`, `numpy`, or `sympy` when available) to compute the exact result and verify
     distractors are genuinely distinct from the true answer.
   - Record the verification command and computed value in `assessments/<id>_key.md`.
   - If code execution is unavailable in the session, mark every computed value explicitly
     with `[VERIFY: compute independently — no Python runtime executed]`.

## 3. Chinese University Standard A3/B4 Exam Paper Layout (`region_preset: CN`)

When `course.region_preset` is `CN` and the professor needs a printable paper exam matching
standard 教务处 archival requirements:

- **Paper size & folding**: A3 landscape two-column (or B4 landscape two-column), double-sided
  (正反面排版), ready for central folding/stapling.
- **Left-margin sealing line (装订密封线)**: printed on the left edge of odd pages containing
  `学院 / 专业 / 班级 / 学号 / 姓名` fields + `……装……订……线……内……请……勿……答……题……` notice.
- **Header metadata box**: Academic year & term (`20XX—20XX 学年第 X 学期`), course name & code,
  exam form (`A卷` / `B卷`), closed/open book (`闭卷` / `开卷`), duration (`120 分钟`), total score (`100 分`).
- **Score summary grid (题号得分栏)** at the top of page 1:

  ```markdown
  | 题号 | 一 | 二 | 三 | 四 | 五 | 总分 | 核分人 |
  |------|---|---|---|---|---|------|--------|
  | 满分 | 20 | 20 | 30 | 20 | 10 | 100 | |
  | 得分 | | | | | | | |
  ```

- **Per-section grading header**: `[得分 | 评卷人]` mini-box beside each major section heading
  (`一、单项选择题（本大题共10小题，每小题2分，共20分）`).
- **Companion archival deliverables**: render via `ts/scripts/render_document.py` (`--to docx`
  with the university's official `.docx` exam template via `--reference-doc`, or `--to pdf`
  with automatic CJK font detection) alongside separate `A卷参考答案及评分标准` (stored in
  `instructor_only/`).
