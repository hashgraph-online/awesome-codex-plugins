# Legal frames for de-identification

Re-check every quoted rule at the URL in `facts.yaml` before relying on it. This file is a working map,
not legal advice; the institution's privacy officer, DPO or IRB decides.

## Decision table (pick one row)

| Situation | Frame | What you can claim | What you must do |
|---|---|---|---|
| US covered entity / business associate, PHI, want a rule-based release | HIPAA Safe Harbor, 45 CFR 164.514(b)(2) | "De-identified under Safe Harbor" | Remove all 18 identifier types (table below) for the individual and relatives, employers, household members; and have no actual knowledge that the rest could identify someone |
| US PHI, Safe Harbor would destroy needed variables (dates, ZIP) | Expert Determination, 164.514(b)(1) | Nothing until the expert signs | A qualified expert applies statistical methods, finds the risk "very small" for the anticipated recipient, and documents methods and results. Prepare `kanon_check.py` tables for the expert |
| EU/UK personal data, you keep a key or consistent codes | GDPR pseudonymisation, Art. 4(5) | "Pseudonymised personal data" | Key kept separately with technical and organisational measures; GDPR still applies (Recital 26) |
| EU/UK, user wants to claim data are anonymous | Recital 26 test | Only what the controller/DPO concludes | All means reasonably likely to be used, by anyone, considering cost, time and technology. Escalate; never claim it from a script run |
| No regulated health data, no GDPR (e.g. ethics-board condition only) | Board/consent conditions | "Identifiers removed as agreed with <board>" | Follow the consent wording and the board's conditions |

Note on the relative approach: the CJEU judgment in C-413/23 P (EDPS v SRB, 4 September 2025) held that
whether pseudonymised data are personal data can depend on the recipient's realistic means of
re-identification, while the sender's information duties still apply. Treat this as a reason to escalate to
the DPO, not as permission to call data anonymous. See `facts.yaml` key `cjeu.c_413_23_p`.

## HIPAA Safe Harbor identifiers, 45 CFR 164.514(b)(2)(i)(A)-(R)

| Ref | Identifier (regulation wording, shortened) | `redact_text.py` entity | Left to the human |
|---|---|---|---|
| A | Names | PERSON (roster `--names`; Presidio NER) | Nicknames, names in other scripts |
| B | Geographic subdivisions smaller than a State, incl. street, city, county, precinct, ZIP; first 3 ZIP digits allowed only if that 3-digit area has more than 20,000 people, otherwise 000 | ZIP (after state/"zip" only), LOCATION (Presidio), CUSTOM_TERM (`--terms`) | Streets, towns not in lists, landmarks |
| C | All elements of dates (except year) directly related to the individual; ages over 89 and date elements indicating such age (may aggregate to 90 or older) | DATE, AGE_OVER_89 (`--keep-year` keeps year) | Relative dates ("the week after Easter"), years that reveal age over 89 |
| D | Telephone numbers | PHONE | Spoken-out numbers ("five five five ...") |
| E | Fax numbers | PHONE | same |
| F | Email addresses | EMAIL | Obfuscated emails ("name at domain") |
| G | Social security numbers | SSN | Non-US national IDs: use Presidio recognisers or `--terms` |
| H | Medical record numbers | ID_NUMBER (labelled, or 7+ digits) | Short unlabelled numbers |
| I | Health plan beneficiary numbers | ID_NUMBER (labelled) | Unlabelled |
| J | Account numbers | ID_NUMBER (labelled) | Unlabelled |
| K | Certificate/license numbers | ID_NUMBER (labelled) | Unlabelled |
| L | Vehicle identifiers and serial numbers, incl. license plates | ID_NUMBER (labelled "plate", "VIN", "serial") | Plates without a label |
| M | Device identifiers and serial numbers | ID_NUMBER (labelled "device", "serial") | Unlabelled |
| N | Web URLs | URL | Bare domains without www/http |
| O | IP address numbers | IP_ADDRESS | Shortened IPv6 forms |
| P | Biometric identifiers, incl. finger and voice prints | none | Audio recordings are voice prints: never release raw audio as de-identified |
| Q | Full face photographs and comparable images | none | Images, video |
| R | Any other unique identifying number, characteristic, or code (except a re-identification code meeting 164.514(c)) | ID_NUMBER (7+ digits) | Unique characteristics: rare job, unusual event, distinctive history |

Safe Harbor also requires (b)(2)(ii): no actual knowledge that the remaining information could identify
the individual. The manual read in Procedure step 5 is how you support that.

Re-identification codes (164.514(c)): a code is allowed if it is not derived from information about the
individual and the mechanism is not disclosed. Tags from `redact_text.py` are sequential and not derived
from the person's data; the `--key` file is the mechanism and must not be disclosed.

## GDPR transparency link

If consent or information sheets promised a specific de-identification ("we will remove names and places"),
the release must match that promise. Check the participant information sheet before choosing a frame.
