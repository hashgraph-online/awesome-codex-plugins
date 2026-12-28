# Which guideline, and how to get the official checklist

Read at step 1 of the procedure. Item wording is copyrighted by its publishers: never paste it into
output. Tell the user to download the official checklist (publisher page or EQUATOR Network
https://www.equator-network.org/) and keep it next to the manuscript.

| Study type | Guideline (key for the script) | Notes |
|---|---|---|
| Randomised trial report | CONSORT 2025 (`consort2025`) | Replaces CONSORT 2010; extensions (cluster, non-inferiority, harms) exist: ask |
| Randomised trial protocol | SPIRIT 2025 (`spirit2025`) | Replaces SPIRIT 2013 |
| Cohort, case-control, cross-sectional | STROBE (`strobe`) | Pick the design-specific checklist |
| Systematic review / meta-analysis | PRISMA 2020 (`prisma2020`) | Also the abstract checklist and flow diagram; protocol is PRISMA-P (not scripted) |
| Animal in vivo experiments | ARRIVE 2.0 (`arrive2`) | Essential 10 is the minimum |
| Prediction model with regression or ML | TRIPOD+AI (`tripod-ai`) | Replaces TRIPOD 2015 |
| Diagnostic accuracy | STARD 2015 (`stard2015`) | AI-centred diagnostic studies: check whether STARD-AI is final before using it |
| Case report | CARE (`care`) | Needs patient consent statement |
| Qualitative interviews / focus groups | COREQ (`coreq`) | |
| Qualitative research, any method | SRQR (`srqr`) | |

If two apply (for example a trial with a prediction model), run both and report separately.
If none fits, say so; do not stretch a guideline to fit.

Getting the item IDs: copy the official checklist text into `official_checklist.txt` so each item starts a
line with its ID (`1a.`, `12`, ...). `checklist_map.py init` extracts IDs only. If the top-level count
differs from the verified count the script exits 1: you have the wrong checklist version or a bad paste.
