# Higher-Education Regional Presets

Single source of truth for regional academic conventions selected via
`course.region_preset` in `course_passport.yaml` (`US` | `CN` | `EU-UK` | `custom`).
Default when omitted: `US` (preserving backward compatibility with v1.0 passports).

> **Defaults, not mandates.** Any institution or department can differ from its national
> norm. Selecting a preset sets sensible starting constants; overriding any single rule
> via `course.institution_constraints` or `workload_audit.constants_used` always wins.

## Preset Parameter Matrix

| Dimension | `US` (default) | `CN` (中国高校) | `EU-UK` (欧洲/英国高校) |
|-----------|----------------|-----------------|------------------------|
| **Credit / workload system** | Carnegie (`carnegie`): 1 contact hr ≈ 2.0 out-of-class hrs/wk | 学时制 (`xue_shi`): 1 学分 ≈ 16–18 学时 (理论/实验拆分); out-of-class default 1.5× contact hrs (adjustable 1.0–2.0×) | ECTS (`ects`): 1 ECTS = 25–30 total student hours across the term |
| **Single-assessment cap (Gate C2)** | `40%` | `70%` (accommodates standard 教务处 30/70 or 40/60 平时+期末 splits) | `80%` (100% *Modulprüfung* / UK final exam permitted when declared in `institution_constraints`) |
| **Grading scale conventions** | Letter A–F / 4.0 GPA (or specs/mastery/contract) | 百分制 (60 分及格线; 优秀率上限 per 教务处) or 五级制 (优/良/中/及格/不及格) | UK honours bands (70%+ First, 60–69 2:1, 50–59 2:2, 40 pass) or German 1.0–5.0 / ECTS A–F |
| **Typical session blocks** | 50 min / 75 min / 150–180 min | 45 min (1节) / 90 min (两节连堂) / 135 min (三节连堂) | 45–50 min / 90 min (*Doppelstunde*) / 120 min |
| **Typical term lengths** | 15–16 wks (semester) / 10 wks (quarter) | 16–18 wks (常规学期) / 8 wks (小学期/短学期) | 12–15 wks / 8 wks (Oxbridge / modular blocks) |
| **Midcourse feedback window** | Proportional: ~30%–45% of `course.weeks` (W5–W7 in 16-wk term; W3–W4 in 8-wk term) | Same proportional rule (期中教学检查窗口) | Same proportional rule |
| **Reading / writing rates** | EN dense technical ~100 wpm (Rice range 67–500 wpm); writing 0.5–5 h/page | 中文教材/专业文献 ~250–400 字/分 (精读 ~200 字/分); 中文写作 ~400–800 字/小时 (含查资料与修改) | EN/EU academic reading ~100–200 wpm; writing 0.5–5 h/page |
| **Spoken rate (video/audio)** | EN ~120–150 wpm | 中文 ~180–240 字/分 | EN ~120–150 wpm |
| **Slide line density (R4)** | ≤4 lines, ≤8 words/line | ≤4 lines, ≤12–16 汉字/行 | ≤4 lines, ≤8 words/line |
| **Caption line limit** | ≤2 lines, ≤42 chars/line | ≤2 lines, ≤16–20 汉字/行 (matches `ts/bilingual-courseware/references/emi_conventions.md`) | ≤2 lines, ≤42 chars/line |
| **Student channels & LMS** | Email, Canvas, Moodle, Blackboard, Gradescope, PrairieLearn | 微信/QQ 课程群公告, 雨课堂 (Rain Classroom), 超星学习通, 中国大学 MOOC, PTA, 头歌 (EduCoder), Moodle | Moodle, Canvas, Blackboard, Gradescope, PrairieLearn, ILIAS |
| **Accreditation & quality frameworks** | ABET, AACSB, regional institutional review | 工程教育专业认证 (2024 版 · 11 条毕业要求), 本科教育教学审核评估, 一流本科课程, 高校教师教学创新大赛成果报告 | ESG (European Standards and Guidelines), EUR-ACE, UK QAA, Advance HE |
| **Evaluation bias & response caveat (§11)** | Voluntary low-response-rate selection bias + gender/ethnicity bias | 评教后查成绩 (high response rate, ~85–99%, but high mechanical clicking / straight-lining & leniency/grade-expectation bias) | Voluntary or mixed response rates; small-module noise + documented identity biases |

## Special Rules Activated by Preset

### `CN` — 教务处目标动词合规嵌套写法 (Gate B1)
Many Chinese university syllabus templates require headings or stems starting with
"掌握…" or "了解…". A bare outcome like `"掌握数据结构"` remains unmeasurable and
triggers Gate B1 (`WARN`). However, a **compliant nested phrasing** that pairs the
institutional prefix with an observable Bloom verb — e.g.:
- `"掌握常见数据结构原理，能够针对给定问题分析时空复杂度并实现核心操作"`
- `"了解机器学习基本范式，能够解释过拟合机理并诊断模型误差来源"`

passes Gate B1 automatically because the observable operative verb (`分析`/`实现`/`解释`/`诊断`)
makes assessment criteria explicit while honoring institutional form templates.

### `EU-UK` — High-Weight Capstone Exams (Gate C2)
Where national or university regulations mandate a 70–80% final exam or a 100%
*Modulprüfung*, set `course.region_preset: "EU-UK"` (cap raised to 80%) and, if 100%
single-exam, declare `"Modulprüfung"` or `"100% final exam"` in
`course.institution_constraints` so Gate C2 annotates rather than repeatedly flagging
an institutional mandate.

### `custom`
Use when teaching in a dual-degree, international branch campus, or non-standard
professional program. Explicitly specify `workload_audit.constants_used` and any
weight/policy constraints in `course.institution_constraints`.
