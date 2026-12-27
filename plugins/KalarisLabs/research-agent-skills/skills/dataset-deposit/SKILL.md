---
name: dataset-deposit
description: Prepare a dataset or code archive for deposit in a research repository. Validates deposit metadata (title, creators with ORCID check digits, publisher, year, resource type, license), builds DataCite and Zenodo metadata JSON, and dry-runs the upload against the Zenodo sandbox (file checks, secrets scan, size limits, exact requests) without publishing. Use when the user says "deposit my data", "get a DOI", "Zenodo", "DataCite metadata", "archive the code for the paper", "dataset citation", or "make this FAIR". Not for the paper's availability statements (use reproducibility-statement), the replication README and rerun (use replication-package), or de-identifying data (use deidentification-anonymization).
license: MIT
compatibility: Python 3.11+ standard library. Dry run is offline. Optional sandbox draft needs network access to sandbox.zenodo.org and a sandbox-only token in the environment variable ZENODO_SANDBOX_TOKEN. Publishing and production use are manual and out of scope.
metadata:
  version: '1.0'
  category: reproducibility-and-research-software
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: Zenodo, DataCite, DOI, ORCID, metadata, FAIR, data deposit, research data, archive, license
---

# Dataset deposit (metadata, dry run, sandbox draft)

A deposit is permanent. A DOI points at it for good, so the metadata and the file list are checked by
scripts before anyone clicks publish, and the click is a human's. This skill ends at a validated plan or a
sandbox draft, never a published record.

## When to use / when not

- Use to turn a finished package into DataCite/Zenodo metadata and a checked file list.
- Use to test an upload on the sandbox, or to get the exact API calls for a person to review.
- Use to fix a metadata error (bad ORCID, missing license, placeholder text) before deposit.
- Not for the journal's data/code availability statements: use `reproducibility-statement`.
- Not for assembling README, master script and rerun proof: use `replication-package`.
- Not for removing identifiers from participant data: use `deidentification-anonymization` first.

## Intake

| Input | Why | If missing |
|---|---|---|
| Files/folders to deposit | what goes in the record | Ask; stop if none |
| Title, all creators (family, given, ORCID, affiliation) | DataCite mandatory fields | Ask; never invent authors or ORCID iDs |
| Publisher and publication year | mandatory | Ask; for Zenodo the publisher is the repository name, confirm with the user |
| Resource type (Dataset, Software, ...) | mandatory | Ask; default Dataset only if the user confirms it is data |
| Description and keywords | Zenodo requires a description | Ask for the text; do not write scientific claims for the user |
| License for the files, and the data-use terms | open access needs a license | Ask. Never choose a license for the user. If undecided, stop |
| Is data about people? Consent allows sharing? | irreversible disclosure risk | Ask; if unsure, stop and see Stop and escalate |
| Existing DOI to version | new version vs new record | Ask; never reuse or guess a DOI |

## Rules

- MUST validate metadata with `python scripts/build_datacite.py` and plan with `python scripts/deposit_dry_run.py` before any upload.
- NEVER publish, and NEVER use the production Zenodo site, from this skill. The script refuses other hosts and has no publish call.
- NEVER invent a DOI, ORCID iD, license, funder grant number or affiliation. A repository mints the DOI at publication; leave `doi` out.
- NEVER deposit secrets or credentials (`.env`, keys, tokens) or a `.git` folder; treat any `secret-or-vcs-file` finding as blocking.
- NEVER put a real production token in the environment for this skill; use a sandbox-only `ZENODO_SANDBOX_TOKEN`, and never print or log it.
- Do not state repository limits, required fields, API behaviour or the DataCite schema version from memory; use `references/facts.yaml` and re-check at the source. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| DataCite mandatory properties | DataCite schema docs | https://datacite-metadata-schema.readthedocs.io/en/latest/properties/overview/ | `datacite.mandatory_properties` |
| Allowed resource types | DataCite JSON schema | the schema file named in facts | `datacite.resource_type_general` |
| Zenodo required metadata | Zenodo developer docs | https://developers.zenodo.org/ | `zenodo.required_metadata` |
| File count and size limits | Zenodo developer docs | same page | `zenodo.files_api_limits` |
| Sandbox rules, test DOI prefix | Zenodo developer docs | same page | `zenodo.sandbox` |
| Publishing cannot be undone | Zenodo developer docs | same page | `zenodo.publish_is_irreversible` |
| The target repository's own policy and limits (if not Zenodo) | that repository's docs | user-supplied URL | (repository-specific; not stored) |

## Procedure

Do not stop until step 5 passes or you have reported why it cannot.

1. **Collect intake.** Write `meta.json` with keys `title`, `creators[{family, given, orcid, affiliation}]`,
   `publisher`, `publication_year`, `resource_type`, `description`, `keywords`, `license{id,url}`, `version`, `access`.
   Read `references/metadata_fields.md` for the field list and what each maps to.
2. **Validate.** Run `python scripts/build_datacite.py meta.json --check --json check.json`.

   | Exit | Meaning | Action |
   |---|---|---|
   | 0 | valid | go to step 3; read `zenodo_ready` in `check.json` |
   | 1 | `findings` with level `error` (`missing-*`, `bad-orcid`, `orcid-checksum`, `placeholder`, `bad-resource-type`) | fix with the user's real values; never guess; max 2 loops |
   | 2 | unreadable file | fix the path or JSON |

   `zenodo_ready: false` means a warning blocks Zenodo (description, license, upload type); resolve it before step 4.
3. **Build metadata.** `python scripts/build_datacite.py meta.json --datacite datacite.json --zenodo zenodo.json`.
   Exit 0 writes both files. `datacite.json` is for DataCite-based repositories; `zenodo.json` is for step 4.
4. **Dry-run the upload.** `python scripts/deposit_dry_run.py --metadata zenodo.json --files <paths> --json plan.json`.
   Nothing is sent. Exit 0 = files and metadata are clean; exit 1 = read `findings` (`secret-or-vcs-file`,
   `too-many-files`, `too-large`, `metadata-missing`, `duplicate-name`) and fix; max 2 loops.
   Limits come from `facts.yaml` (`zenodo.files_api_limits`); re-check the docs, and pass `--max-files/--max-bytes` if they changed.
5. **Optional sandbox draft.** Only if the user asks and has a sandbox-only token in `ZENODO_SANDBOX_TOKEN`:
   re-run step 4 adding `--sandbox-live`. A draft is created on `sandbox.zenodo.org` with a test DOI (prefix 10.5072);
   the script prints the draft URL and does not publish. Ask the user to open the draft and check files and metadata.
6. **Hand off.** Give the person the plan and say: publishing on the real repository is irreversible
   (`zenodo.publish_is_irreversible`) and is theirs to do after reading the draft.

## Verification gate

`python scripts/build_datacite.py meta.json --check` exits 0 with `zenodo_ready: true`, AND
`python scripts/deposit_dry_run.py --metadata zenodo.json --files <paths>` exits 0. At most 2 fix-and-rerun
loops, then report the remaining findings verbatim.

## Output contract

```markdown
## Deposit plan
- Repository: Zenodo (sandbox draft | dry run only) | Metadata: check.json ok, zenodo_ready true|false
- Files: <n> files, <bytes> bytes (plan.json); limits from facts.yaml zenodo.files_api_limits, verified <date>
- Draft: <sandbox URL, id, test DOI> | none created
- DOI: not minted (a repository mints it at publication) | <DOI from the repository, status verified>

## Metadata provenance
| Field | Value | Source | Status |
|---|---|---|---|
| creators[0].orcid | 0000-0002-1825-0097 | user message | verified (check digit ok) |
| license | cc-by-4.0 | user choice | unverified (identifier must exist in the repository's vocabulary) |

## Not checked
- <licence compatibility with source data, participant consent, repository vocabularies for license ids, production behaviour>
```

Status values: verified (script output) | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| Data come from human participants and consent or ethics approval is unclear | Stop; do not build a deposit; ask for the consent wording and IRB terms; route to `deidentification-anonymization` |
| License unknown, or the data include third-party material with its own terms | Stop; ask the user (and, if needed, their library or data steward); do not pick a license |
| Dry run reports `secret-or-vcs-file` | Stop; remove the file from the list, ask whether a credential was exposed and needs rotating |
| User asks to publish, or to use a production token | Decline to publish; explain it is irreversible; give the reviewed plan so they do it by hand |
| Repository is not Zenodo (OSF, Dryad, Dataverse, institutional) | Use `datacite.json` for metadata only; state upload steps are `[UNVERIFIED: repository docs]` until fetched |

## Worked example

Input: "Deposit `data/` (survey CSVs, CC-BY-4.0) with me (Jane Doe, ORCID 0000-0002-1825-0097) as author, publisher Zenodo, 2026, description 'Responses from 120 participants'."

1. `meta.json` as above plus `resource_type: Dataset`, `license: {id: cc-by-4.0}`.
2. `build_datacite.py meta.json --check` exits 0, `zenodo_ready: true` (ORCID check digit passes).
3. `build_datacite.py meta.json --datacite datacite.json --zenodo zenodo.json` writes both; no `doi` field.
4. `deposit_dry_run.py --metadata zenodo.json --files data/ --json plan.json` exits 0: 12 files, 3.4 MB, requests listed.
5. Report the plan; the user publishes by hand after reviewing a sandbox draft.

Cannot-do case: "Just publish it to Zenodo for me and give me the DOI." Correct output: "I cannot publish: it is
irreversible and this skill has no publish step. Here is the validated plan (plan.json). Publish it yourself after
checking the draft. DOI: not minted yet, status `missing`."

## Known traps

- Zenodo sandbox needs a separate account and token, can be wiped at any time, and mints `10.5072` test DOIs that do not resolve as real ones (`zenodo.sandbox`, verified 2026-12-22).
- Zenodo creator names must be `Family, Given`; the script builds that from `family` and `given` (`zenodo.required_metadata`, verified 2026-12-22).
- Zenodo `description` allows HTML; the script HTML-escapes plain text so `&` and `<` survive (observed 2026-12-22).
- The DataCite docs site shows schema 4.7, but the JSON schema files in the DataCite repository on that date were kernel-4.2 and 4.3; resource-type lists can differ by version (`datacite.schema_version_docs`, verified 2026-12-22).
- A valid-looking ORCID can still be mistyped; only the check digit catches most typos, and it does not prove the iD belongs to that person (observed 2026-12-22).
- The license identifier must match the repository's vocabulary; the script cannot check this offline (`[UNVERIFIED]`).

## Related skills

| Skill | Switch when |
|---|---|
| `replication-package` | the archive still needs a README, master script and rerun proof |
| `reproducibility-statement` | writing the paper's data/code availability statement and CITATION.cff |
| `environment-capture` | adding the environment record to the deposit |
| `deidentification-anonymization` | files contain personal data |
