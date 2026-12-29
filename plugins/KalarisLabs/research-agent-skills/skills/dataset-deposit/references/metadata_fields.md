# Metadata fields (read before step 1)

Input keys for `meta.json` and where each lands. Mandatory DataCite properties are in `facts.yaml` (`datacite.mandatory_properties`).

| meta.json key | DataCite attribute | Zenodo field | Notes |
|---|---|---|---|
| `title` | `titles[0].title` | `title` | mandatory |
| `creators[].family/given` | `creators[].familyName/givenName`, `name` as "Family, Given" | `creators[].name` | organisations: use `name` only |
| `creators[].orcid` | `nameIdentifiers` (scheme ORCID) | `creators[].orcid` | check digit validated |
| `creators[].affiliation` | `affiliation[].name` | `creators[].affiliation` | free text |
| `publisher` | `publisher` | (set by Zenodo) | mandatory in DataCite |
| `publication_year` | `publicationYear` | `publication_date` (YYYY-01-01 unless `publication_date` given) | |
| `resource_type` | `types.resourceTypeGeneral` | `upload_type` (Dataset->dataset, Software->software, Image->image, Audiovisual->video, PhysicalObject->physicalobject, Other->other) | Text, Model, etc. need `zenodo_upload_type` set by the user |
| `description` | `descriptions[Abstract]` | `description` | required by Zenodo |
| `keywords` | `subjects` | `keywords` | |
| `license.id`, `license.url` | `rightsList` | `license` | id must exist in the repository's vocabulary |
| `access` | n/a | `access_right` (default open) | open/embargoed need a license |
| `version` | `version` | `version` | |
| `doi` | `doi` | (never sent) | leave out for a new record |

Metadata describes the deposit; it does not replace a README. For code, add a `CITATION.cff`
(see the `reproducibility-statement` skill) so the archive is citable from GitHub too.
