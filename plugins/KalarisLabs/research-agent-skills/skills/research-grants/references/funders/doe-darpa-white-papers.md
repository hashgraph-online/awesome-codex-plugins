# DOE, ARPA-E, DARPA and other mission-agency white papers / BAAs

Read before step 3 when the target is a mission agency (DOE Office of Science, ARPA-E, EERE, DARPA, ONR, AFOSR,
ARO, NASA ROSES, DoD). No limit is stored in `facts.yaml` for these: every number comes from the specific call. If you
cannot fetch the call, every limit is `status: unverified` and the draft carries `[UNVERIFIED]`.

## Fetch
The funding opportunity announcement (DOE: Grants.gov, PAMS/eXCHANGE or the programme page; ARPA-E: the ARPA-E
eXCHANGE announcement; DARPA/DoD: the BAA on SAM.gov, the programme BAA, plus Proposers Day slides if published).
Save each with date and hash. Read: eligibility, cost share, page limits per volume, evaluation criteria and weights,
submission portal, deadlines for abstract/white paper and full proposal, data management plan requirement, export or
foreign-participation restrictions.

## Staged process
| Stage | Typical artifact | Gate |
|---|---|---|
| Abstract / white paper / concept paper / LOI | short technical summary; the call may encourage or require it, and a negative response may be non-binding | `validate_requirements.py` then `check_limits.py` |
| Full proposal | Volume I technical and management; Volume II cost (names vary) | `check_sections.py` for required headings, `budget_check.py` |

## DARPA style (Heilmeier questions)
Answer plainly, each tied to user-supplied facts: what are you trying to do; how is it done today and what are the
limits; what is new and why will it succeed; who cares; risks; cost; mid-term and final exams (metrics). Map the
programme's metrics table into `criteria:` and give each metric a measurable target and a test method. Do not invent
metrics or baselines; use `[INPUT NEEDED: baseline]`.

## DOE and ARPA-E notes
Technology readiness level (TRL) claims must be backed by data the user supplies. Cost-share percentages and
allowable costs are call-specific: quote them. ARPA-E concept papers are screened against the announcement's
criteria; copy those into `criteria:` with quotes.

## Traps
- Restricted or export-controlled technical detail does not belong in a cloud model prompt; ask the user whether the
  content is cleared for sharing with your provider, and stop if not.
- Do not state past funding rates or "priority areas"; read the current announcement.
