# Choosing quasi-identifiers and generalisations for kanon_check.py

A quasi-identifier (QI) is an attribute that is not unique by itself but that an adversary could know from
another source (voter roll, social media, employer records) and combine. k-anonymity (Sweeney, 2002,
doi:10.1142/S0218488502001648) asks that every combination of QI values is shared by at least k records.
Distinct l-diversity (Machanavajjhala et al., 2007, doi:10.1145/1217299.1217302) adds that each such group
holds at least l different values of each sensitive attribute, so membership alone does not reveal it.

## Usual QIs (decide with the data owner)

| Domain | Typical QIs | Usually sensitive |
|---|---|---|
| Clinical | age or birth year, sex, ZIP/postcode area, admission year, ethnicity | diagnosis, procedure, medication |
| Survey | age band, gender, region, occupation, education, household size | attitudes, health, income |
| Education | school, grade, gender, ethnicity, special-needs status | test scores, disciplinary records |
| Workplace | department, job title, tenure band, site | performance, complaints |

## Generalisation ladder (apply the lowest step that passes)

| Attribute | Step 1 | Step 2 | Step 3 |
|---|---|---|---|
| Age | 5-year bands | 10-year bands | top-code (e.g. 90+) and bottom-code |
| Date | month-year | year | remove |
| Postcode/ZIP | district / ZIP3 (check population rule in legal-frames.md) | region | remove |
| Occupation | major group of the national classification | sector | remove |
| Counts (household size, children) | cap at a value | binary | remove |

## Reading the output

- `min_class_size` < k: generalise the QIs in the smallest classes or suppress those records; rerun.
- `unique_records` > 0: each unique record is singled out by the listed QIs.
- `max_prosecutor_risk` = 1 / smallest class: the worst case if an adversary knows someone is in the data.
- `average_risk` = classes / records.
- `l_min_distinct[col]` = 1: some group shares one sensitive value; anyone known to be in that group has it
  disclosed.

The threshold (k, l) comes from the data-sharing agreement, repository policy or the expert; it is not set
by this skill. Results describe only the listed QIs; say so in the report.
