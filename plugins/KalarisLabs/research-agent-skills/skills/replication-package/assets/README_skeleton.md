# Replication package for "<paper title>"

Structure follows the Social Science Data Editors template README (https://social-science-data-editors.github.io/template_README/).
Fill every `<...>`. Delete nothing; write "Not applicable: <reason>" for a section that does not apply.

## Overview
<2-4 sentences: what the package reproduces, how long it takes, which paper tables and figures it covers.>

## Data Availability and Provenance Statements
- [ ] The authors confirm they have legitimate access to, and permission to use, all data used. (Journals may require their own wording: copy it from the journal's data-editor page.)
- Rights and license for data: <license or access conditions>

### Details on each data source
| Data source | Files in package | Provided? | Access route / registration / cost | Citation (DOI/URL) |
|---|---|---|---|---|
| <name> | `data/<file>` | Yes / No / Extract | <how to obtain> | <citation> |

For each file: format, data dictionary location (file or URL), and, when not provided, how to obtain it.

## Dataset list
| Data file | Source | Notes | Provided |
|---|---|---|---|
| `data/<file>` | <source name> | <e.g. cleaned extract> | Yes / No |

## Computational requirements
### Software Requirements
- <software> <version used> (and lowest version expected to work, if known)
- Packages: pinned in `<renv.lock | uv.lock | requirements.txt>`; installed by `<script>`

### Controlled Randomness
- Seed set in `<file:line>` to `<value>`; <or: no randomness>

### Memory, Runtime, Storage Requirements
| Item | Value | Source |
|---|---|---|
| Wall-clock time to reproduce | <e.g. 3 hours> | measured <date> on the machine below |
| Storage | <GB> | `du -sh` |
| Memory | <GB> | peak, from `sacct`/`/usr/bin/time -v` |

Machine: see `env/environment.md` (captured with `environment-capture`).

## Description of programs/code
- `code/main.<ext>` runs all steps in order.
- `code/<step>.<ext>`: <what it does>
- License for code: <license in LICENSE>

## Instructions to Replicators
1. <Install software; restore pinned packages: command>
2. <Place restricted data at `data/...` (if applicable)>
3. Run `<single master command>` from the package root.
No manual steps: <or list each unavoidable manual step>.

## List of tables and programs
| Figure/Table in paper | Program | Output file |
|---|---|---|
| Table 1 | `code/<program>` | `output/<file>` |

## References
<Cite every dataset and software package (with versions) as the journal requires.>

## Acknowledgements
<Optional: README adapted from the Social Science Data Editors template README.>
