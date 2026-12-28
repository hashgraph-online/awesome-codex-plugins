---
name: twin-only
description: Supply missing service data or mocks when existing tests cannot run. Connect an existing Harbor task to Genesis Twin and preserve the app, inputs and verifier. 已有测试缺少外部服务或模拟数据时，保留原用例和判定标准。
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
   report the blocker and preserve the user's environment choice. For an
   EDD-compatible Harbor task with its service definitions, bindings and seeds
   in place, pack a temporary copy. `edd` means `node <absolute path of this skill>/scripts/run.mjs`.

   ```sh
   edd cloud pack --mode eval --task <TASK_DIR> --twin-sidecar --repo <PROJECT>
   ```

   Use `--mode check` for an environment check alone. The CLI can derive the
   loopback hosts from the frozen services. Supply `--request <HOSTS.json>`
   for reviewed addresses such as `{"services":{"slack":"127.0.0.2"}}`.
   A root Dockerfile with one stage, `WORKDIR /app` and one exec-form
   `ENTRYPOINT` or `CMD` can launch a recorder-backed CLI receiving one JSON
   request per line. Review the launch command and instructions first. For
   another protocol or an existing adapter supply `--kit DIR` and, for Eval,
   `--agent module:Class`. Never guess an ambiguous launch.

   Review `adaptations`. The temporary copy isolates service evidence and
   prepares only explicitly named flat application ledger files. It preserves
   nonempty `journey_case.input_bindings` and omits empty bindings on the wire.
   Keep the original task, seeds, checks and verifier unchanged.
6. Show the upload scope and `input_sha256`. After explicit approval, use
   `edd cloud submit --repo <PROJECT> --state <state> --approve-sha256 <input_sha256>`
   once. Recover a known job with `cloud resume --state <state>`. Report the
   original verifier results separately from infrastructure completion. Flag
   truncated evidence and avoid inferring missing counts.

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
