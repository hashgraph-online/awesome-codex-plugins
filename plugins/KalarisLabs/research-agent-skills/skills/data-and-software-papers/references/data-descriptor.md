# Data descriptor (Scientific Data style): section contracts

Read `facts.yaml` first (`sdata.*`). For other data journals, open their author guide; no
rules for them are stored here.

| Section | Must contain | Evidence source | Never |
|---|---|---|---|
| Abstract | What the data are, how made, reuse potential; recommended at most 170 words | draft last | findings, references, URLs |
| Background & Summary | Motivation, context, prior uses of the data (cited), reuse value; 700 words max, no subheadings | user, sources opened | novelty or impact claims |
| Methods | Design, acquisition, processing, in enough detail to repeat; input data identified exactly (version, DOI, query terms) | user's protocols, scripts | analysis or results; "plausible" protocol details |
| Data Records | Repository, DOI/accession, every file or folder with format, variable definitions | `inventory.csv` from `inventory_from_repo.py` | file names typed by hand; summary statistics |
| Data Overview (optional) | One paragraph and 1-2 figures or tables | computed by a script the user supplies | extended analysis |
| Technical Validation | The checks that show quality: replicates, QC metrics, comparisons, error rates | user-supplied outputs only | invented metrics or thresholds |
| Usage Notes (optional) | Software suitable for reuse, processing tips, access controls and how to apply | user | conclusions, selling points, case studies |
| Data Availability | Repeat of the repository, DOI, accession numbers | Data Records | new content |
| Code Availability | Where custom code is, versions, parameters; or an explicit "no custom code" statement | repo, user | omit it |

Rules specific to descriptors: the dataset must be deposited and have a persistent identifier
before drafting. Counts of records or participants in prose must match a script output
(`inventory_from_repo.py` for files; the user's script for rows). Consent, licence and
privacy statements come from the user's documents; if they are absent, stop and ask.
