<div align="center">

<picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/research-agent-skills-wordmark-dark.svg" /><img src="PUBLIC/research-agent-skills-wordmark-light.svg" alt="Research Agent Skills" width="640" /></picture>

# AI agent skills for scientific research

**Research agent skills for all academic work, from catching fake citations to reviewing literature, writing research grants and papers, and making your agent your favorite researcher and co-scientist.**

<br />

[![Star us on GitHub](https://img.shields.io/github/stars/KalarisLabs/research-agent-skills?style=for-the-badge&logo=github&label=Star%20us&labelColor=24292f&color=165d74)](https://github.com/KalarisLabs/research-agent-skills)
[![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-165d74?style=for-the-badge&labelColor=24292f)](https://deepwiki.com/KalarisLabs/research-agent-skills)

[![Skills](https://img.shields.io/badge/skills-250-165d74)](#skill-catalog)
[![License: MIT](https://img.shields.io/badge/license-MIT-165d74)](LICENSE)
[![Validate](https://github.com/KalarisLabs/research-agent-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/KalarisLabs/research-agent-skills/actions/workflows/validate.yml)
[![skills.sh installs](https://img.shields.io/endpoint?url=https%3A%2F%2Fskills.sh%2Fapi%2Fbadge%2Fkalarislabs%2Fresearch-agent-skills&label=skills.sh%20installs&color=165d74)](https://skills.sh/kalarislabs/research-agent-skills)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24360499.svg)](https://doi.org/10.5281/zenodo.24360499)

[Browse skills](https://skills.kalarislabs.com) &nbsp;·&nbsp; [Install](#install) &nbsp;·&nbsp; [Demo](#demo) &nbsp;·&nbsp; [Results](#measured-results) &nbsp;·&nbsp; [Docs](https://docs.kalarislabs.com/research-agent-skills) &nbsp;·&nbsp; [FAQ](#faq) &nbsp;·&nbsp; [Open source](#what-is-open-source-here) &nbsp;·&nbsp; [Contribute](#contribute)

**Useful to you?** [Star the repository](https://github.com/KalarisLabs/research-agent-skills) so other researchers can find it. **Want to help?** Pick a [good first issue](https://github.com/KalarisLabs/research-agent-skills/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).

<br />

### Install in any agent harness

```bash
npx skills add KalarisLabs/research-agent-skills
```

<table>
<tr>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/claude-code"><img src="PUBLIC/harnesses/claude.svg" width="36" height="36" alt="Claude Code logo" /><br /><br /><b>Claude Code</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/claude-desktop"><img src="PUBLIC/harnesses/claude.svg" width="36" height="36" alt="Claude Desktop logo" /><br /><br /><b>Claude Desktop</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/codex"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/codex-dark.svg" /><img src="PUBLIC/harnesses/codex-light.svg" width="36" height="36" alt="Codex logo" /></picture><br /><br /><b>Codex</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/github-copilot"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/copilot-dark.svg" /><img src="PUBLIC/harnesses/copilot-light.svg" width="36" height="36" alt="GitHub Copilot logo" /></picture><br /><br /><b>GitHub Copilot</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/grok-build"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/grok-dark.svg" /><img src="PUBLIC/harnesses/grok-light.svg" width="36" height="36" alt="Grok Build (Cursor) logo" /></picture><br /><br /><b>Grok Build (Cursor)</b></a><br /><br /></td>
</tr>
<tr>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/vscode"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/vscode-dark.svg" /><img src="PUBLIC/harnesses/vscode-light.svg" width="36" height="36" alt="VS Code logo" /></picture><br /><br /><b>VS Code</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/zed"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/zed-dark.svg" /><img src="PUBLIC/harnesses/zed-light.svg" width="36" height="36" alt="Zed logo" /></picture><br /><br /><b>Zed</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/antigravity"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/antigravity-dark.svg" /><img src="PUBLIC/harnesses/antigravity-light.svg" width="36" height="36" alt="Antigravity logo" /></picture><br /><br /><b>Antigravity</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/gemini-cli"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/gemini-dark.svg" /><img src="PUBLIC/harnesses/gemini-light.svg" width="36" height="36" alt="Gemini CLI logo" /></picture><br /><br /><b>Gemini CLI</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/devin"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/devin-dark.svg" /><img src="PUBLIC/harnesses/devin-light.svg" width="36" height="36" alt="Devin logo" /></picture><br /><br /><b>Devin</b></a><br /><br /></td>
</tr>
<tr>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/cline"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/cline-dark.svg" /><img src="PUBLIC/harnesses/cline-light.svg" width="36" height="36" alt="Cline logo" /></picture><br /><br /><b>Cline</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/factory-droid"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/factory-dark.svg" /><img src="PUBLIC/harnesses/factory-light.svg" width="36" height="36" alt="Factory Droid logo" /></picture><br /><br /><b>Factory Droid</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/opencode"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/harnesses/opencode-dark.svg" /><img src="PUBLIC/harnesses/opencode-light.svg" width="36" height="36" alt="OpenCode logo" /></picture><br /><br /><b>OpenCode</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="https://skills.kalarislabs.com/open/kiro"><img src="PUBLIC/harnesses/kiro.svg" width="36" height="36" alt="Kiro logo" /><br /><br /><b>Kiro</b></a><br /><br /></td>
<td align="center" width="150"><br /><a href="#install"><b>Any other<br />harness</b></a><br /><br /></td>
</tr>
</table>

<sub>Pick your agent to start it with the install prompt. Nothing is sent until you send it.<br />Works with any agent that reads the open <a href="https://agentskills.io">Agent Skills</a> format.</sub>

</div>

<br />

Research Agent Skills is a free, open-source library of **<!-- count -->250<!-- /count --> agent skills** for academic and scientific
research. Each skill is a folder with step-by-step instructions, reference notes and, where useful, small scripts. Your
agent opens a skill only when your task needs it. You ask in plain language and do not need to write code.

It is maintained by [Kalaris Labs](https://github.com/KalarisLabs) under the MIT license.

<br />

## Demo

<img src="PUBLIC/research-agent-skills.gif" width="100%" alt="Research Agent Skills launch demo" />

**PRISMA flow diagram that refuses counts that do not add up.** [`systematic-review-prisma`](skills/systematic-review-prisma/SKILL.md) draws the PRISMA 2020 diagram from your screening counts and checks the arithmetic. Here one count has a typo: 568 records excluded at screening instead of 468. ([Input files and saved outputs](benchmarks/systematic_review/demo/))

<img src="PUBLIC/prisma-flow-demo.gif" width="100%" alt="Animated terminal demo. prisma_flow.py on counts-ok.json draws a flow from 828 records identified to 18 reports of included studies and exits 0. On counts-error.json, where 568 records are excluded at screening instead of 468, the boxes for reports sought and assessed show -41 and -45, and the script refuses with exit 1 and three inconsistent-count messages." />

<br />

## Measured results

| What was measured | Result | Limits |
|---|---|---|
| **Citation verification**, 21 labeled references | Passed 11 of 11 correct references. Flagged all 10 bad ones: 4 corrupted, 4 fabricated, 2 retracted. | Small sample. Needs live access to scholarly databases. |
| **Answer quality** with and without a skill, 23 tasks | Skill won 21 of 23. Mean score 7.4 versus 4.3. | Pilot. One small model answered and judged. |
| **Choosing the right skill**, 407 prompts | Right skill in the top 3 for 98%. Wrong skill on 2% of near misses. | Keyword matching, run on every pull request. Leaves out prompts drafted by a model and not yet reviewed. With those, it is 74% and 6% on 1,855 prompts. |
| **AI-sounding phrasing**, 19 abstracts | 83% lower slop index with [`unslop-academic-writing`](skills/unslop-academic-writing/SKILL.md). | Pilot. It counts known patterns; it is not an AI-text detector. |
| **Static quality score**, 250 skills | Mean 47.2 of 100. 57 skills reach 80. | Scores how a skill is written, not whether its answers are right. |

<picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/benchmarks/task-outcomes-dark.svg" /><img src="PUBLIC/benchmarks/task-outcomes-light.svg" alt="Chart: judge score per task with and without the skill. The skill wins 21 of 23 tasks, mean 7.4 versus 4.3." width="100%" /></picture>

The eval set in [`evals/`](evals/) has more than 1,800 prompts, over 600 of them near misses where a skill should not be used. The
skill-choice row draws on these prompts; each row states its own sample. The 47 new
skills have no task-outcome results yet, and no study with real researchers has been done.
[Methods, charts and caveats](benchmarks/README.md).

**Test a skill with your own model.** It takes a few minutes, and a free local model works. Grading uses fixed checks, not
another model, and we publish volunteer runs apart from our own, including runs where the skill lost.
[How to run one](benchmarks/community/README.md) · [share a result](https://github.com/KalarisLabs/research-agent-skills/issues/new?template=benchmark_result.yml)

**Case study:** Claude used these skills, under the author's direction, to take
[a whole-brain fruit fly simulation](https://github.com/KalarisLabs/fly-brain-resuscitation) from preregistered hypotheses
to a 30-page preprint. The citation checks caught 2 DOIs that pointed to the wrong papers. It is one case by the team that
wrote the skills, not a controlled test. [Read the case study](docs/guides/case-study-fly-brain.md).

<br />

## What problems does it solve?

| The problem | What the skills do |
|---|---|
| **Citations that do not exist** | [`citation-verification`](skills/citation-verification/SKILL.md) looks up every reference in Crossref, DataCite, OpenAlex and arXiv, and flags missing, mismatched and retracted papers. |
| **Wrong page limits, fees and deadlines** | Skills keep time-sensitive facts in dated files with a source and an exact quote. A weekly check confirms the quote is still on the funder or journal page. |
| **Statistics reported without checks** | Scripts recompute p-values, test model assumptions and refuse to report a fit that failed its diagnostics. |
| **Text that reads as AI-generated** | [`unslop-academic-writing`](skills/unslop-academic-writing/SKILL.md) finds stock phrasing and empty emphasis and rewrites toward specific prose in your own voice. |
| **Skipped compliance steps** | Skills for ethics applications, data management plans, reporting guidelines and replication packages work from checklists you can inspect. |
| **The agent picks the wrong method** | Each skill says when it applies and when it does not, and names the better skill for near misses. |

It does not run your experiments, submit anything for you, or replace your judgement. You stay the author and are
responsible for every claim.

<br />

## What can I ask my AI agent to do?

| Stage | Example prompt | Skills that help |
|---|---|---|
| **Funding** | "Find open funding calls that fit this project summary." | [`funder-opportunity-search`](skills/funder-opportunity-search/SKILL.md), [`research-grants`](skills/research-grants/SKILL.md), [`fellowship-applications`](skills/fellowship-applications/SKILL.md) |
| **Ethics** | "Draft the ethics application and a plain-language consent form." | [`irb-ethics-application`](skills/irb-ethics-application/SKILL.md), [`deidentification-anonymization`](skills/deidentification-anonymization/SKILL.md) |
| **Literature** | "Run a PRISMA 2020 systematic review on exercise and depression." | [`literature-review`](skills/literature-review/SKILL.md), [`systematic-review-prisma`](skills/systematic-review-prisma/SKILL.md), [`paper-lookup`](skills/paper-lookup/SKILL.md) |
| **Study design** | "Size the sample for this experiment, then write the preregistration." | [`experimental-design`](skills/experimental-design/SKILL.md), [`statistical-power`](skills/statistical-power/SKILL.md), [`preregistration-osf`](skills/preregistration-osf/SKILL.md) |
| **Analysis** | "Analyze this single-cell RNA-seq dataset and write the methods section." | [`statistical-analysis`](skills/statistical-analysis/SKILL.md), [`scanpy`](skills/scanpy/SKILL.md), [`meta-analysis`](skills/meta-analysis/SKILL.md) |
| **Writing** | "Draft the Results section from `results/`, then remove AI-sounding phrasing." | [`scientific-writing`](skills/scientific-writing/SKILL.md), [`ml-paper-writing`](skills/ml-paper-writing/SKILL.md), [`unslop-academic-writing`](skills/unslop-academic-writing/SKILL.md) |
| **Checking** | "Check every reference in `refs.bib` and the statistics in my manuscript." | [`citation-verification`](skills/citation-verification/SKILL.md), [`statistical-consistency-check`](skills/statistical-consistency-check/SKILL.md) |
| **Submission** | "Reformat this manuscript for Cell, then answer the three reviewers." | [`venue-templates`](skills/venue-templates/SKILL.md), [`arxiv-submission`](skills/arxiv-submission/SKILL.md), [`rebuttal-and-response-to-reviewers`](skills/rebuttal-and-response-to-reviewers/SKILL.md) |
| **Reproducibility** | "Package my code and data so an editor can rerun the results." | [`replication-package`](skills/replication-package/SKILL.md), [`environment-capture`](skills/environment-capture/SKILL.md), [`dataset-deposit`](skills/dataset-deposit/SKILL.md) |

Step-by-step guides: [research paper](docs/guides/write-a-research-paper.md) ·
[thesis or dissertation](docs/guides/thesis-and-dissertation.md) · [systematic review](docs/guides/systematic-review.md)

<br />

## Install

You need [Node.js](https://nodejs.org) 18 or newer. No account is needed. Run this in your project folder, then pick your
skills and your agent from the menu:

```bash
npx skills add KalarisLabs/research-agent-skills
```

| I want to | Command |
|---|---|
| See every skill first | `npx skills add KalarisLabs/research-agent-skills --list` |
| Install one skill | `npx skills add KalarisLabs/research-agent-skills --skill citation-verification` |
| Install for one agent | add `--agent` and its name: `claude-code`, `codex`, `cursor`, `antigravity`, `github-copilot`, `kiro-cli`, `opencode`, `windsurf`, `droid` |
| Install for all my projects | add `--global` |
| Update later | `npx skills update` |

Start with a few skills. `--all` works, but it puts every skill description in your agent's context.

**Let your agent do it.** Paste this into any agent that can run commands:

```text
Set up research skills from https://github.com/KalarisLabs/research-agent-skills for my current task.
1. Run: npx skills add KalarisLabs/research-agent-skills --list
2. Pick only the skills that fit the task and tell me which ones you chose.
3. Run: npx skills add KalarisLabs/research-agent-skills --skill <skill-names> --yes
4. Read each installed SKILL.md and follow it.
5. When the task is done, ask me if I want to star the repository on GitHub. Only do it if I say yes.
If you cannot run commands, read https://raw.githubusercontent.com/KalarisLabs/research-agent-skills/main/llms.txt and open the SKILL.md you need.
```

<details>
<summary><b>Other ways to install: Claude Code plugin, Python, GitHub CLI, shell script, manual copy</b></summary>

| Method | Command |
|---|---|
| Claude Code plugin | `/plugin marketplace add KalarisLabs/research-agent-skills`, then `/plugin install research-essentials@research-agent-skills` |
| Python, no Node.js | `uvx research-agent-skills install citation-verification` |
| GitHub CLI | `gh skill install KalarisLabs/research-agent-skills` |
| macOS or Linux, checksum-verified | `curl -fsSL https://raw.githubusercontent.com/KalarisLabs/research-agent-skills/main/install.sh \| sh` |
| Windows, checksum-verified | `irm https://raw.githubusercontent.com/KalarisLabs/research-agent-skills/main/install.ps1 \| iex` |
| Any other agent that reads skills | Copy `skills/<name>/` into its skills folder (often `.agents/skills/`) |
| An agent without skill support | Point it at `skills/<name>/SKILL.md`, which is plain Markdown |

Skills with scripts need Python 3.9 or newer. The optional Python installer needs 3.11 or newer. Tool permissions and
some skill metadata differ between agents. This project has no npm package: `npx skills` is the open
[skills.sh](https://skills.sh/kalarislabs/research-agent-skills) tool, which reads this repository directly.

</details>

Full guide: [installation](docs/getting-started/installation.md). Upgrading from 1.x? Some skills were renamed or merged:
see the [2.0 migration table](RELEASE_NOTES/v2.0.0.md#full-old-name-to-new-skill-table).

<br />

## How does it avoid made-up citations and numbers?

1. **Look it up.** Skills say which facts to check, such as a DOI, a page limit or a deadline, and where to check them.
2. **Use a script.** Reference lookups, p-value recomputation and file checks run as code instead of model guesses.
3. **Say when a check failed.** Unconfirmed facts are marked `[UNVERIFIED: reason]`, not filled with a plausible value.
4. **Show the evidence.** The output lists each claim with its source and status.

These rules come from the [skill standard](docs/maintainers/skill-standard.md). The 47 skills new in 2.0 and ten rewritten
ones follow it, and older skills are being updated. A script can confirm that a paper exists and matches its record. It
cannot tell whether the paper supports your sentence, so read the sources that matter.

<br />

## Skill catalog

Search every skill at **[skills.kalarislabs.com](https://skills.kalarislabs.com)**, or start with your field:

| Field | Example skills | Full list |
|---|---|---|
| Bioinformatics and genomics | [`scanpy`](skills/scanpy/SKILL.md), [`scvi-tools`](skills/scvi-tools/SKILL.md), [`pydeseq2`](skills/pydeseq2/SKILL.md) | [Life sciences](catalog/lists/life-sciences.txt) |
| Chemistry, materials and drug discovery | [`rdkit`](skills/rdkit/SKILL.md), [`deepchem`](skills/deepchem/SKILL.md), [`pymatgen`](skills/pymatgen/SKILL.md) | [Chemistry and drug discovery](catalog/lists/chemistry-and-drug-discovery.txt) |
| Clinical, biomedical and health research | [`pydicom`](skills/pydicom/SKILL.md), [`pyhealth`](skills/pyhealth/SKILL.md), [`clinical-reports`](skills/clinical-reports/SKILL.md) | [Clinical and health](catalog/lists/clinical-and-health.txt) |
| Physics, astronomy and earth science | [`astropy`](skills/astropy/SKILL.md), [`qiskit`](skills/qiskit/SKILL.md), [`geomaster`](skills/geomaster/SKILL.md) | [Physical sciences](catalog/lists/physical-sciences.txt) |
| Psychology and social science | [`apa7`](skills/apa7/SKILL.md), [`qualitative-coding`](skills/qualitative-coding/SKILL.md), [`mixed-effects-models`](skills/mixed-effects-models/SKILL.md) | [Research essentials](catalog/lists/research-essentials.txt) |
| AI and machine learning research | [`ml-paper-writing`](skills/ml-paper-writing/SKILL.md), [`pytorch-fsdp2`](skills/pytorch-fsdp2/SKILL.md), [`evaluating-llms-harness`](skills/evaluating-llms-harness/SKILL.md) | [ML training](catalog/lists/ml-training.txt) |
| Mathematics | [`lean4-formalization`](skills/lean4-formalization/SKILL.md), [`sympy`](skills/sympy/SKILL.md) | [Mathematics and formal methods](catalog/lists/mathematics-and-formal-methods.txt) |

<details>
<summary><b>All 21 categories</b></summary>

[research writing](docs/skills/index.md#research-writing) · [journal formats](docs/skills/index.md#journal-formats) · [literature review](docs/skills/index.md#literature-review) · [ideation and design](docs/skills/index.md#ideation-and-design) · [data science and ml](docs/skills/index.md#data-science-and-ml) · [visualization and presentation](docs/skills/index.md#visualization-and-presentation) · [knowledge and rag](docs/skills/index.md#knowledge-and-rag) · [scientific databases](docs/skills/index.md#scientific-databases) · [life sciences](docs/skills/index.md#life-sciences) · [chemistry and drug discovery](docs/skills/index.md#chemistry-and-drug-discovery) · [clinical and health](docs/skills/index.md#clinical-and-health) · [physical sciences](docs/skills/index.md#physical-sciences) · [mathematics and formal methods](docs/skills/index.md#mathematics-and-formal-methods) · [reproducibility and research software](docs/skills/index.md#reproducibility-and-research-software) · [lab automation](docs/skills/index.md#lab-automation) · [research automation](docs/skills/index.md#research-automation) · [ml training](docs/skills/index.md#ml-training) · [ml evaluation and safety](docs/skills/index.md#ml-evaluation-and-safety) · [ml inference and ops](docs/skills/index.md#ml-inference-and-ops) · [llm applications](docs/skills/index.md#llm-applications) · [multimodal and emerging](docs/skills/index.md#multimodal-and-emerging)

</details>

**Journals and venues:** Nature Portfolio, Science, Cell Press, PLOS, IEEE, ACM, Elsevier, Springer LNCS, APA 7, arXiv,
NeurIPS, ICML, ICLR, ACL and AAAI.

<br />

## FAQ

### Do AI agents make up citations?

Yes, they can. A model can write a reference that looks right but does not exist, or mix up authors, titles and DOIs. Run
[`citation-verification`](skills/citation-verification/SKILL.md) before you submit. It checks each reference against Crossref,
DataCite, OpenAlex and arXiv.

### Does it work with Codex, Cursor and other agents, not only Claude?

Yes. The skills follow the open Agent Skills format, so they are not tied to one vendor. See [Install](#install).

### Can AI write my research paper?

It can help you outline, draft from your own results, edit, format and check references. You remain the author, and you
should follow the AI policy of your journal and institution.

### Is my data sent anywhere?

Your agent sends prompts and the files it reads to its own model provider. Some skill scripts call public services such as
Crossref and PubMed, or services you set up with your own key. The [allowed domains](security/allowed-domains.txt) are
reviewed. The skills.sh tool collects anonymous install counts.

### Is it free?

Yes, under the MIT license. Some skills describe third-party software or include publisher templates with their own
[licenses](THIRD_PARTY_NOTICES.md).

More answers, including NIH grants, ethics applications and renamed skills: [full FAQ](https://docs.kalarislabs.com/research-agent-skills/faq).

<details>
<summary><b>In other languages: 简体中文, Español, Português, Deutsch, Français, 日本語, 한국어, हिन्दी</b></summary>

The skills are written in English. Your agent can answer in your own language.

| Language | Description |
|---|---|
| **简体中文** | 帮助 AI 编程智能体完成真实科研工作的智能体技能（Agent Skills）：查找并核实论文、撰写基金申请书和论文、做统计分析、准备伦理审查材料。 |
| **Español** | Habilidades (skills) para agentes de IA que les permiten hacer trabajo de investigación real: buscar y verificar artículos, redactar propuestas de financiación y artículos científicos, hacer análisis estadísticos y superar la revisión ética. |
| **Português** | Habilidades (skills) para agentes de IA que ajudam em tarefas reais de pesquisa: encontrar e verificar artigos, escrever propostas de financiamento e artigos científicos, fazer análises estatísticas e passar pela revisão ética. |
| **Deutsch** | Agent Skills, mit denen KI-Agenten echte Forschungsarbeit leisten: Fachartikel finden und prüfen, Förderanträge und Aufsätze schreiben, Statistik rechnen und den Ethikantrag vorbereiten. |
| **Français** | Des « skills » (compétences) pour agents d'IA qui les aident à faire un vrai travail de recherche : trouver et vérifier des articles, rédiger des demandes de financement et des articles scientifiques, réaliser des analyses statistiques et préparer le dossier d'éthique. |
| **日本語** | AIエージェントが実際の研究作業を進めるためのエージェントスキル。論文の検索と検証、研究助成の申請書や論文の執筆、統計解析、倫理審査の準備に対応します。 |
| **한국어** | AI 에이전트가 실제 연구 업무를 할 수 있도록 돕는 에이전트 스킬입니다. 논문 검색과 검증, 연구비 신청서와 논문 작성, 통계 분석, 윤리 심의 준비를 지원합니다. |
| **हिन्दी** | AI एजेंट को असली शोध-कार्य में मदद करने वाले एजेंट स्किल: शोध-पत्र खोजना और जाँचना, अनुदान प्रस्ताव और शोध-पत्र लिखना, सांख्यिकीय विश्लेषण करना और नैतिकता समीक्षा (एथिक्स रिव्यू) की तैयारी करना। |

</details>

<br />

## Security

Skills are instructions and code that run with your agent's permissions, so review them before use. Every pull request
runs a prompt-injection linter, the Cisco AI Defense skill scanner, CodeQL, Semgrep, Bandit and secret scanning. Releases
are checksummed and signed. Report a vulnerability through [SECURITY.md](SECURITY.md).

<br />

## What is open source here

Everything we use to write, test and publish the skills is in this repository, so you can check our results or reuse any part.

| Part | What you can do with it | Where |
|---|---|---|
| **Skills** | Install them, or adapt them for your lab | [`skills/`](skills/) |
| **Reference checker** | Check the `.bib` files in your own paper repository with a GitHub Action | [`actions/check-references/`](actions/check-references/README.md) |
| **Test prompts** | Test whether an agent picks the right skill: more than 1,800 prompts, most of them still waiting for a human review | [`evals/`](evals/) |
| **Benchmarks** | Rerun our tests and read the raw results | [`benchmarks/`](benchmarks/README.md) |
| **Quality and security tools** | Check your own skills for structure, unsupported claims and prompt injection | [`tools/`](tools/) |
| **Catalog data** | Build on a machine-readable list of every skill | [`catalog/`](catalog/) |
| **Installers, website and docs** | See how it is packaged and published | [`cli/`](cli/), [`web/`](web/), [`docs/`](docs/) |

Our work is under the [MIT license](LICENSE). Material from other projects keeps its own terms, listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

<br />

## Contribute

[![Good first issues](https://img.shields.io/github/issues/KalarisLabs/research-agent-skills/good%20first%20issue?label=good%20first%20issues&color=165d74)](https://github.com/KalarisLabs/research-agent-skills/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)
[![Contributors](https://img.shields.io/github/contributors/KalarisLabs/research-agent-skills?color=165d74)](https://github.com/KalarisLabs/research-agent-skills/graphs/contributors)

You do not need to be a programmer. Researchers who spot a wrong page limit or an outdated method help as much as code does.

| I have | Good place to start |
|---|---|
| 5 minutes | [Report an outdated fact](https://github.com/KalarisLabs/research-agent-skills/issues/new?template=outdated_fact.yml) or [suggest a skill](https://github.com/KalarisLabs/research-agent-skills/issues/new?template=skill_request.yml) |
| An hour | Take a [good first issue](https://github.com/KalarisLabs/research-agent-skills/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22). Each one names the files, the steps and the check to run |
| An AI agent or a local model | Let it [take on a small task with you](CONTRIBUTING.md#contribute-with-your-agent), or [test one skill with your model](benchmarks/community/README.md) |
| Expertise in a field | [Review a skill's test prompts](https://github.com/KalarisLabs/research-agent-skills/issues/2189) ([how evals work](docs/reference/evals.md)), or see [help wanted](https://github.com/KalarisLabs/research-agent-skills/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22) |
| A result to share | Post it in [Show and tell](https://github.com/KalarisLabs/research-agent-skills/discussions/categories/show-and-tell), and see the [showcase](https://docs.kalarislabs.com/research-agent-skills/guides/showcase) of projects made with the skills |

[CONTRIBUTING.md](CONTRIBUTING.md) walks you through your first pull request, and [Standards and methods](docs/reference/standards.md)
shows the rules and checks for each kind of change. AI coding agents should read [AGENTS.md](AGENTS.md) first.

### Contributors

Thank you to everyone who has had a pull request merged. Your picture appears here after your first one.

<a href="https://github.com/KalarisLabs/research-agent-skills/graphs/contributors"><img src="https://raw.githubusercontent.com/KalarisLabs/research-agent-skills/contributor-pictures/contributors.svg" width="100%" alt="Profile pictures and handles of the people who have contributed to Research Agent Skills" /></a>

<br />

## Documentation

**Use the skills**

| I want to | Read |
|---|---|
| Get started | [Quickstart](docs/getting-started/quickstart.md) · [installation](docs/getting-started/installation.md) · [FAQ](docs/faq.md) |
| Find skills for my field | [Skills by field](docs/guides/by-field.md) · [every skill](docs/skills/index.md) |
| Follow a full workflow | [Research paper](docs/guides/write-a-research-paper.md) · [thesis](docs/guides/thesis-and-dissertation.md) · [systematic review](docs/guides/systematic-review.md) |
| Get help | [SUPPORT.md](SUPPORT.md) · [Discussions](https://github.com/KalarisLabs/research-agent-skills/discussions) |

**Standards and methods**

| I want to know | Read |
|---|---|
| Which rules and checks apply to my change | **[Standards and methods](docs/reference/standards.md)**, one page for people and agents |
| How a skill must be written | [Skill standard](docs/maintainers/skill-standard.md) · [template](docs/maintainers/skill-template) |
| How we test skills, and how to add a test | [Evals explained](docs/reference/evals.md) |
| How the results are measured | [Benchmark methods](benchmarks/README.md) · [run one with your model](benchmarks/community/README.md) |
| How the repository fits together | [Architecture](docs/reference/architecture.md) · [governance](GOVERNANCE.md) · [security policy](SECURITY.md) |
| What changed and what is next | [Changelog](CHANGELOG.md) · [roadmap](ROADMAP.md) |

**For AI agents**

| Task | Read |
|---|---|
| Find and use a skill | [`llms.txt`](llms.txt) for a short index, [`llms-full.txt`](llms-full.txt) for full descriptions, [`catalog/skills.json`](catalog/skills.json) for structured data |
| Change this repository | [`AGENTS.md`](AGENTS.md), then the matching row in [Standards and methods](docs/reference/standards.md#which-standard-applies) |

Writing about this project? The [press kit](docs/press.md) has descriptions, images and checked numbers.

Documentation hosting is sponsored by [Mintlify](https://mintlify.com).

<br />

## Star history

If this saves you time, please star the repository so other researchers can find it.

<div align="center">

<a href="https://star-history.com/#KalarisLabs/research-agent-skills&Date"><picture><source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=KalarisLabs/research-agent-skills&type=Date&theme=dark" /><img src="https://api.star-history.com/svg?repos=KalarisLabs/research-agent-skills&type=Date" alt="Star history chart: GitHub stars of KalarisLabs/research-agent-skills over time" width="85%" /></picture></a>

</div>

<br />

## Cite this project

```bibtex
@software{chowdhury_research_agent_skills_2026,
  author  = {Chowdhury, Sayan and {Kalaris Labs}},
  title   = {Research Agent Skills: AI agent skills for academic writing and scientific research},
  year    = {2026},
  version = {2.0.0},
  doi     = {10.5281/zenodo.24360499},
  url     = {https://github.com/KalarisLabs/research-agent-skills},
  license = {MIT}
}
```

<br />

## License

[MIT](LICENSE), copyright 2026 Kalaris Labs. Some skills are adapted from third-party MIT-licensed projects, credited in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

<br />
<br />

<div align="center">

<a href="https://kalarislabs.com"><picture><source media="(prefers-color-scheme: dark)" srcset="PUBLIC/kalaris-labs-wordmark-dark.png" /><img src="PUBLIC/kalaris-labs-wordmark-light.png" alt="Kalaris Labs" width="260" /></picture></a>

<sub>Created and maintained by <a href="https://kalarislabs.com/team/sayan-chowdhury">Sayan Chowdhury</a> at Kalaris Labs</sub>

</div>
