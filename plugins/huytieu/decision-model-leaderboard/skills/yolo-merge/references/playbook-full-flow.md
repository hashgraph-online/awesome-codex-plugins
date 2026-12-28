# Full flow playbook

Use it when the change set has a frontend part and a backend, contract or data part, in one pull request or across several. Run the backend playbook and the frontend playbook, then the checks in this file, which cover the seam between them and the journey through both.

## 1. Assemble the stack

List every pull request in the set as repo, number, head commit and merge state. Order them by dependency: data, then backend, then contract and clients, then frontend. Note which are merged already, and which are drafts.

## 2. Check the seam first

A failing journey should never be the first sign of a contract mismatch.

- Compare the backend's response schema with what the frontend reads: generated client types compile against the new schema, and every field the frontend reads exists, with the same name, type and nullability.
- When two backends share data (a writer and a reader of the same column or message), compare both sides field by field.
- Record each mismatch with the field name and both file locations.

## 3. Pick the environment

Pick the cheapest one that runs the whole stack under review, and say which one in the plan:

| Situation | Environment |
|---|---|
| Preview deployments exist for every changed repo | Point the frontend preview at the backend preview |
| Only the frontend has a preview | Frontend preview against staging, plus the frontend playbook's mocked states for the new backend fields |
| Everything builds locally | Local build, and a tunnel when a hosted runner must reach it (ask first) |
| Nothing deploys | Frontend with mocks shaped exactly like the new contract, backend side by side, and the journey marked not tested |

Before any test, verify the environment: health endpoints answer, the build info shows the expected commits, flags are set, seed data exists and sign-in works. If any check fails, report "environment not ready" and stop. Do not report those failures as test failures.

## 4. Version skew

Ship order is rarely atomic. Run a short smoke journey in each cell you can build:

| Frontend | Backend | What it shows |
|---|---|---|
| old | old | the baseline |
| new | old | what users see if the frontend ships first |
| old | new | what users see if the backend ships first, and what installed clients see |
| new | new | the release |

A cell that breaks sets the merge and deploy order, and the flag that must gate it.

## 5. Journeys

- Pick journeys from the diff: changed routes, handlers, components and flags, mapped to user journeys through route names, page titles, test ids and API paths. Add the nearest existing end-to-end test for each.
- Seed data per run: a tenant, users per role, and records at the sizes the journey needs. Keep each run's data apart so parallel runs do not collide.
- Drive the core path with a scripted run (Playwright or your test runner CLI) and explore variants around it with an agent.
- After each write in the screen, read the record back through the API or the database and compare. Check side effects the diff touches: audit log, events, emails, cache.
- Every step keeps a screenshot, the URL, console errors and failed requests.

## 6. Find the layer

When a journey fails, rerun once, then locate the layer before you file anything:

1. Replay the failing request alone against the backend. A wrong response is a backend defect.
2. Render the page with that exact response mocked. A wrong render is a frontend defect.
3. Run the same step on the base environment. A failure there is pre-existing.

## 7. Report

Add to the QE panel:

- the stack and its merge and deploy order
- the seam verdict (fields matched, mismatches)
- the skew matrix with a result per cell
- the journeys run, each with its video
- a gap list: journeys not run and why, such as no seed data, a third-party service, or an installed client
