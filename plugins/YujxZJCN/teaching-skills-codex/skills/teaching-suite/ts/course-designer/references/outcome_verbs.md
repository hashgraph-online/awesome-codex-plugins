# Outcome Verb Guide (Bloom's Revised Taxonomy)

Working tables for `course_architect_agent` and assessment item writers. Levels per
Anderson & Krathwohl (2001).

## Verb tables by level

| Level | Cognitive demand | Strong verbs |
|-------|-----------------|--------------|
| remember | retrieve facts | define, list, recall, identify, state, label, recognize |
| understand | construct meaning | explain, summarize, classify, compare, interpret, paraphrase, illustrate, translate |
| apply | use in new situations | apply, implement, solve, compute, execute, demonstrate, use, operate |
| analyze | decompose & relate | analyze, differentiate, organize, deconstruct, attribute, diagnose, debug, test |
| evaluate | judge against criteria | evaluate, critique, justify, defend, assess, prioritize, recommend, validate |
| create | assemble something new | design, construct, formulate, compose, develop, propose, synthesize, derive |

## Banned operative verbs (not observable)

`know, understand, appreciate, be aware of, be familiar with, learn, grasp, realize,
believe, see, cover` — and "demonstrate an understanding of" (a disguise, not a fix).

## Rewrite patterns

| Weak | Diagnosis | Rewritten |
|------|-----------|-----------|
| "Understand sorting algorithms" | unobservable verb | "Select an appropriate sorting algorithm for a given workload and justify the choice in complexity terms" (evaluate) |
| "Know the major theories of motivation" | recall disguised as outcome | "Compare two motivation theories and apply each to a workplace case" (analyze/apply) |
| "Appreciate the role of statistics in research" | attitude, not capability | "Critique the statistical methods of a published study, identifying threats to validity" (evaluate) |
| "Demonstrate an understanding of supply and demand" | disguise verb | "Predict price and quantity effects of a market shock using supply-demand analysis" (apply) |

## Level-honesty checks

- The verb must match the **actual task demand**, not aspiration. "Evaluate the time
  complexity of an algorithm" is *apply/analyze* if students execute a known method on
  standard cases — "evaluate" in the Bloom sense means judgment against criteria with
  defensible reasoning.
- Conditions sharpen measurability: "...given an unfamiliar dataset", "...without
  references", "...to a non-specialist audience".
- One capability per outcome. "Analyze and present" = two outcomes (or one outcome with
  the presentation as the assessment vehicle, not the capability).

## Chinese verb equivalents (for bilingual / CN syllabi)

- 记忆: 列举、识别、陈述
- 理解: 解释、概括、比较、阐释
- 应用: 运用、应用、求解、演示、实现、编写、计算
- 分析: 分析、区分、诊断、推断、调试
- 评价: 评价、论证、评判、权衡、评估、验证
- 创造: 设计、构建、提出、综合、推导

不可单独用作核心动词: 了解、掌握、熟悉、认识、体会、领会 (不可观测——同英文 banned 表)。

### 中国高校教务处模板合规嵌套写法 (`region_preset: CN`)

若院系/教务处教学大纲模板要求以“掌握……”“了解……”开头，切勿只写裸动词（如“掌握数据结构”，无法指导命题与考核），而应采用**“模板前缀 + 可观测行为动词”**的合规嵌套写法：

| 不可观测（B1 告警） | 合规嵌套写法（既满足教务处模板，又通过 Gate B1） |
|---|---|
| 掌握排序与树等常见数据结构 | 掌握常见数据结构原理，能够针对给定问题**分析**时空复杂度并**实现**核心操作 |
| 了解过拟合与正则化概念 | 了解模型泛化基本理论，能够通过学习曲线**诊断**过拟合问题并**选择**恰当的正则化策略 |
| 熟悉工程伦理规范 | 熟悉工程伦理基本原则，能够结合具体案例**评价**技术方案的社会影响并**论证**改进措施 |
