# Software paper (JOSS style): section contracts

Read `facts.yaml` first. Limits and required sections come from there. Each section below
says what must go in and where the evidence comes from. Write `[INPUT NEEDED: ...]` for gaps.

| Section | Must contain | Evidence source | Never |
|---|---|---|---|
| Front matter (YAML) | title (software name as plain text), tags, authors with affiliations, date, bibliography file | user; `CITATION.cff` | invent ORCIDs or affiliations |
| Summary | What the software does and for whom, in language a non-specialist can follow | README, user | jargon without a gloss; marketing claims |
| Statement of need | The research problem, target users, relation to other work | user; sources opened | "first", "only", "fastest" without a source |
| State of the field | Comparison with named existing packages and a build-vs-contribute justification | docs/repos of the other packages, opened today | claims about other tools from memory |
| Software design | Trade-offs weighed, architecture chosen, why it matters for the research use | user's design notes, repo layout from `inventory_from_repo.py` | a file-by-file tour; API listing |
| Research impact statement | Realized impact (papers, external use, integrations) or concrete near-term evidence (benchmarks, reproducible materials) | user-supplied DOIs, citation counts you retrieved | future-use promises |
| AI usage disclosure | Tools and versions, where used (code, docs, paper), nature of assistance, statement that humans reviewed and validated outputs and made the design decisions; or an explicit statement that no AI was used | the user, only | text the user did not provide |
| Acknowledgements | Funding and help, as supplied | user | invented grant numbers |
| References | Full venue names, DOIs in the `.bib` | `verify_citations.py` | unverified entries |

Eligibility reminders (from `facts.yaml`): OSI-approved licence, public repository with open
issue tracker, paper and `.bib` in the software repository, no new research results.

Pre-submission repository checklist (user-verified, mark each yes/no/unknown): LICENSE file,
tests that run, installation instructions, usage docs, tagged release, archive DOI for that
release, contribution guide, issue tracker open.
