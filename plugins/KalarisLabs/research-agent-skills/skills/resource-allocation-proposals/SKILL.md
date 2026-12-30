---
name: resource-allocation-proposals
description: Writes and checks proposals for shared research resources (HPC allocations such as ACCESS, NERSC, INCITE, EuroHPC; telescope time such as ESO, ALMA, HST/JWST; synchrotron and neutron beamtime), computing the requested service units or hours from measured benchmark logs or exposure-time-calculator runs and tying every number to evidence. Use when asked for an allocation request, a resource justification, "how many node-hours do I need", an observing proposal or a beamtime proposal. Not for research grants (use research-grants), batch-scheduler setup (use hpc-slurm if installed) or data deposits (use dataset-deposit).
license: MIT
compatibility: Python 3.11+, standard library only; scripts are offline. Needs web access to read the facility's current call; the call overrides every number in this skill.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: HPC allocation, ACCESS, telescope proposal, ESO, ALMA, beamtime, service units
---

# Resource allocation proposals (compute, telescope, beamtime)

## When to use / when not
- Use for a request to a facility that allocates time or units after peer or technical review.
- Grants for money: `research-grants`. Writing job scripts or scheduler limits: `hpc-slurm`. Moving data: `dataset-deposit`.
- Software performance engineering itself is outside this skill; it only requires the measurements as input.

## Intake
| Input | Why | If missing |
|---|---|---|
| Facility, call or period, project type | limits differ per call | ask; fetch the call |
| Science case in a few sentences | rationale | ask |
| HPC: benchmark runs (cores, wall time, problem size) on the target machine | the request is computed from them | stop: ask the user to run them; never estimate |
| HPC: the machine's charge policy (how units are charged) | conversion to service units | ask; fetch the policy; no default |
| Telescope: exposure-time-calculator (ETC) outputs per target, visits, overheads | hours | stop: ask for ETC run IDs or screenshots |
| Beamtime: sample list, safety data, feasibility measurements | feasibility | ask; mark missing |

## Rules
- Do not state page limits, deadlines, charge factors, queue limits, overheads or eligibility from memory. Fetch the
  call. If it cannot be read, write `[UNVERIFIED: reason]`.
- Every resource number comes from `scripts/su_budget.py` fed with measured data; never estimate scaling, never
  extrapolate beyond measured core counts without another benchmark.
- Every claim about the code's performance cites a log file; every exposure time cites an ETC run.
- Do not claim prior results, preliminary data or publications the user did not provide.
- Do not choose a project type on the user's behalf from memory of the credit limits; read the facility page.

## Verify first
| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| ACCESS project types and proposal lengths | allocations.access-ci.org/project-types | fetch | `access.project_types`, `access.credit_release` |
| ALMA cycle limits | ALMA Proposer's Guide for the cycle | fetch | `alma.cycle13.science_case_pages` (secondary) |
| ESO period limits | ESO Call for Proposals, P1 help | fetch | `eso.p118.rationale_pages` (secondary) |
| Charge factor, queue, storage | the machine's policy page | fetch; record source | none |
| Anything past `expires` | its source | re-read, update facts | any |

## Procedure
1. Fetch the call; save it with date; list per section: limit, unit, quote (as in `research-grants` requirements.yaml;
   reuse `research-grants/scripts/validate_requirements.py` if you build one).
2. HPC: collect `benchmarks` (scaling runs) and the production plan. Write `request.json` as in the script docstring.
   Run `python scripts/su_budget.py request.json --json`. Exit 1 lists each problem (missing charge-factor source,
   untied production estimate, extrapolated core count, stated total mismatch).
3. Telescope: write `request.json` with `mode: telescope`, one entry per target with `etc_run_id`; run the script.
4. Outline: science case, why this facility, technical feasibility (benchmarks, ETC), resource justification table
   (from script output), risks and fallback, data management.
5. Draft or assist: outline and edit the user's text; do not invent preliminary results. Use `[INPUT NEEDED: x]`.
6. Check with `check_limits.py` from `research-grants` against the quoted limits.
7. Hand over per the output contract.
Done when the script exits 0 and every number in the text matches its output.

## Verification gate
`python scripts/su_budget.py request.json` exits 0 and the draft's totals equal the script's `total_su` or `total_hours`.
Two fix-and-rerun loops at most; then report.

## Output contract
```
facility / call / period: ... (call read: yes/no)
limits: <section | limit | quote | status>
resource_request: <script output, benchmark labels, charge-factor source>
claims: <claim | evidence (log file, ETC run id) | status verified/unverified/missing>
not_checked: <facility-specific eligibility, conflict-of-interest rules, rendered page counts>
```

## Stop and escalate
| Situation | Action |
|---|---|
| No benchmark or ETC data | stop; list the measurements needed |
| Charge factor not stated in policy | stop; ask the facility or the user |
| Production core count beyond measured scaling | ask for a benchmark at that scale; do not extrapolate |
| Call has closed or period unknown | report; do not propose a deadline |
| Restricted or export-controlled workload | ask whether content may leave the machine |

## Worked example
Input: ACCESS request, code scaled 128 and 256 cores (10 h and 5.5 h), 100 production runs at 256 cores, charge factor
1.0 SU/core-hour from the machine's policy, 20% margin from queue variability. Script: 140,800 core-hours,
168,960 SU; efficiency of the 256-core run vs 128 cores is 0.909. Narrative states exactly these.
Case: "Request 5 million SU, we think the code scales to 4096 cores." No benchmark at 4096 cores. Correct output:
`blocked: extrapolation; benchmark needed at 4096 cores`; the script reports the core mismatch.

## Known traps
- Charge factors differ per machine and node type; never carry one from another facility (2026-12-22).
- ACCESS credit limits are halves released in stages (`access.credit_release`).
- Telescope rationale limits count figures and references (ESO, secondary source), so budget the pages.

## Related skills
| Skill | Switch when |
|---|---|
| `research-grants` | funding proposal |
| `hpc-slurm` | writing scheduler scripts |
| `citation-verification` | verifying the references in the rationale |
