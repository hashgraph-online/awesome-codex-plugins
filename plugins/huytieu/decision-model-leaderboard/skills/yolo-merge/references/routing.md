# Routing

Route the change before you plan. The route picks the playbook, and the playbook picks the scenarios and the runner.

## Gather the change set

One feature often spans several pull requests. Before you classify, collect the whole set:

- Pull requests that name the same issue key, branch prefix or tracking issue.
- Links in the pull request body or its thread ("base off", "depends on", "stacked on").
- A shared contract: a changed OpenAPI file, DTO, entity column or message schema that another repository reads.

Test the set as one change. A front end tested against the old back end proves nothing about the release.

## Classify each file by rules first

Rules are fast and never wrong about what they cover. Use them before any model call. Drop generated, vendored and lock files first (`*.lock`, `dist/`, snapshots, files marked `linguist-generated`). A repo can override the table in `.yolo-merge/routes.yml`.

| Lane | Path and content rules |
|---|---|
| frontend | `*.tsx`, `*.jsx`, `*.vue`, `*.svelte`, `*.css`, `*.scss`, `*.html` templates, i18n files, `frontend/`, `webapp*/`, `ui/`, `components/`, `pages/` |
| backend | `*.java`, `*.kt`, `*.go`, `*.py`, `*.rs`, `*.cs` server code, `services/`, `src/main/`, controllers, services, repositories |
| contract | `openapi.*`, `*.proto`, `*.graphql`, generated API clients, DTOs and response models, event or message schemas |
| data | migrations (`liquibase`, `flyway`, `alembic`, `db/migrate`, `*.sql`), entity and model classes with column changes |
| config | feature flags, `application.*`, environment files, Helm, Terraform, CI |
| test only | files under `test/`, `tests/`, `__tests__/`, `*.test.*`, `*.spec.*` |
| docs only | `*.md`, `docs/` |

A file can carry two lanes, such as a typed API client in the front end (frontend and contract).

## Answer typed questions only for what rules cannot settle

For each unclear file, read the hunk and answer these questions yourself, as typed answers, the same way you answer the reviewer questions. Nothing leaves this machine. The GitHub check uses the path rules alone.

1. Does this hunk change what a user sees or does on a screen? (yes, no)
2. Does it change a request, response, stored field or message that another service or client reads? (yes, no)
3. Does it change data that already exists, such as a column, a default or a migration? (yes, no)
4. Is it behavior-neutral: rename, formatting, logging, comments, tests only? (yes, no)

Record the result as typed output: `{route, confidence, reasons, seam_files, needs_human}`.

- If you cannot answer, or your confidence is under 0.7, take the wider lane: treat the file as both frontend and backend.
- If the rules and your answers disagree, take the wider route. A wrong full flow costs minutes. A wrong frontend-only route misses the bug.
- Cache the answer by the hash of the file list, so a new push with the same files reuses it.
- Log every route with its rule hits, typed answers and the tester's later "right or wrong". That log tunes the rules.

## Check the reach of a backend-only change

Search the frontend code and the other repositories for each changed route path, field and event name. A hit makes the change full flow. Record a miss as evidence in the plan.

## Pick the route

| Lanes in the change set | Route |
|---|---|
| frontend only, no contract | Frontend playbook |
| backend, contract or data only, no frontend | Backend playbook |
| frontend plus any of backend, contract or data | Full flow playbook, which runs both playbooks and adds the seam checks |
| test only | Run the new tests, prove each can fail, check what they claim to cover |
| docs only, or behavior-neutral by every answer | No test run. Say so in the panel, with the reason |
| config | Backend playbook for the services the config reaches, plus a check of every default and flag state |

Risk modifiers do not change the route. Size, files touched, and sensitive areas (auth, payments, permissions, migrations) change the depth inside it. The verdict from risk scoring sets that depth. A frontend-only change with a high risk score gets the full state matrix; a low one gets the changed states only.

Print the route and its reason in the plan, one line per pull request, so a reviewer can correct it before anything runs.
