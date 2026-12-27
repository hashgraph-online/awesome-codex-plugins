---
name: twin-only
description: Add Genesis Twin mock-service bindings to an existing Harbor task without replacing its verifier, Spec, or development workflow.
---

# Genesis Twin Only

Use this skill when a project already has a Harbor task or eval package and only needs Genesis Twin mock-service help.

This is an incremental flow. Do not create or rewrite requirements, a verifier, `task.toml`, application code, or an EDD implementation loop. The only managed artifact is `genesis-twin.json` beside the existing Harbor `task.toml`.

## Workflow

1. Inspect the existing task:

   `node <EDD_ROOT>/bin/genesis-edd-twin.js inspect --repo <PROJECT> --task <TASK_DIR>`

2. Prepare a request JSON with only the services the existing task needs. Each row may contain non-secret environment mappings and JSON seed data:

   `{"services":[{"id":"slack","environment":{"SLACK_BASE_URL":"http://slack"},"seed":{"channels":[]}}]}`

3. Preview the binding without writing:

   `node <EDD_ROOT>/bin/genesis-edd.js twin configure --repo <PROJECT> --task <TASK_DIR> --request <REQUEST.json>`

4. After the user accepts the bindings, repeat with `--write` to save the sidecar.
5. This path prepares a Cloud/InstaBox pack; do not run Harbor or Docker locally
   to exercise its mock services. If Cloud packing or submission is blocked,
   report that blocker rather than falling back to a local run. For a Harbor task
   already prepared with the EDD-compatible service definitions, seed files and
   application bindings, create a JSON request mapping each service to its
   configured loopback address, for example `{"services":{"slack":"127.0.0.2"}}`.
   Use `edd cloud pack --mode check --task <TASK_DIR> --kit <KIT_DIR> --request <HOSTS.json> --twin-sidecar --repo <PROJECT>`.
   `edd` is `node <absolute path of this skill>/scripts/run.mjs`. Pack reads the
   existing bindings and seed files. Configure the application's environment in
   the Harbor task before packing. Twin-only packing stages a temporary task
   copy before checking portable helper files and seeds. It carries declared
   `journey_case.input_bindings` from `tests/checks.json` into the Cloud job.
   It does not rewrite the Harbor task. Submit only with the user's approval of
   the resulting archive digest; review that digest as the identity of the
   staged archive.

## Trust boundaries

Genesis Twin Cloud is the authority for official service metadata and pinned bindings. Cached metadata is design-only. A custom kit remains custom and must never be reported as an official Twin service. GitLab is Cloud-only. If the shared Catalog resolver or hosted transport is not present yet, report the explicit blocked code; do not reconstruct their schemas here and do not silently fall back.

Preserve every existing Harbor artifact. If `genesis-twin.json` already exists and is custom-owned or differs for a configured service, stop instead of overwriting it.

When a result's `must_show` has `map_tool`, tell the user its `message` and that the first use may install Genesis Map.

If `service_unavailable` lists missing services, show the entire missing and
available set together. Check spelling and catalog scope before concluding that
support is absent. Preserve the Harbor task, verifier and existing sidecar.
Offer official coverage or, only if the user accepts project mocks, a separate
contract-tested custom stand-in. Never silently connect to the real service,
relabel a project mock as official, or drop any checks to get a runnable task.
