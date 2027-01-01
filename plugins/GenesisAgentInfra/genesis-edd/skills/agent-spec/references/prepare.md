# Prepare an application's runtime

Use the installed skill launcher (`edd` below) with `--repo <app>`. `edd prepare`
works without an EDD project. Add the exported change name to hand off the
runtime for that change. `--dry-run` only prints the result.

```sh
edd prepare --repo <app> --dry-run
edd prepare <change> --repo <app> --node-version 22 --interface stdin-json
```

The second command is for a Node CLI that reads one JSON request from stdin
and writes one JSON reply to stdout per invocation. Confirm this from the
application's public interface, not from a script name. A Node manifest can
supply `engines.node`, `packageManager` and the presence of `start` and `build`.
A lockfile identifies npm, pnpm or Yarn. No script body or `.env` is needed.
`needs_input` (exit 1) gives `missing` and `conflicts`. Fix these and repeat.
A successful `detected` or `declared` result describes how to run, not proof
that it runs. Never install dependencies or launch the app as part of prepare.

For a project with no code yet, or to specify a different protocol, supply
`--runtime .genesis/inputs/launch.json` with a declaration like this:

```json
{
  "schemaVersion": 1,
  "workingDirectory": ".",
  "runtime": { "name": "node", "version": "22" },
  "install": [["npm", "ci"]],
  "build": [["npm", "run", "build"]],
  "start": ["npm", "run", "--silent", "start"],
  "interface": {
    "kind": "cli", "input": "stdin-json", "output": "stdout-json",
    "lifecycle": "per-case"
  },
  "requiredEnv": []
}
```

`--runtime` takes a project-local JSON file. It replaces the previous explicit
choices. Omit any field that the manifest in `workingDirectory` supplies. Set
`install` or `build` to `[]` to skip that step. Each command is an argument
array, never a shell command string. Name variables only. Never put secrets
in these files, arguments or URLs. Existing custom launch kits can stay on their original path.

## Analyze a runtime with the host coding agent

Use the [prepare skill](../../prepare/SKILL.md) or `edd inspect <change>` for
an index and a JSON proposal template. Inspection reads file names, selected
manifest facts, `.env.example` variable **names**, available mock bindings and
local launch hints, not script bodies or `.env`. Omit the change name for an
index without EDD. An index may be truncated. Review the entry source yourself.
Supply `schemaVersion: 1`, the returned `context_digest`, `runtime` (a declaration
like the one above), `probe` (one synthetic JSON input) and `evidence` (a list
of `{field, source, reason}` with indexed relative paths). Optionally include an
`analysis` with a brief `summary`, `risks` and `assumptions`. Use `missing` instead
of the proposal fields if facts are unavailable. Store FILE under `.genesis/`
(e.g. `.genesis/edd/<change>/verification/proposal.json`), outside the candidate.

```sh
edd prepare <change> --proposal FILE --harness --dry-run
edd run verify <change> --proposal FILE --env instabox --authorize-upload
```

`prepare --proposal` always previews, even without `--dry-run`. Use the Verify example only with approval for this upload, or replace both Cloud flags with `--env docker` for an explicitly local run. Verify executes
in the selected environment and promotes the launch files only on success. Keep FILE for freshness checks. On a generated kit change use
`--refresh` instead of `--harness` for preview and include `--refresh` on verify.
Use `feedback.stage` for technical repair and preserve the synthetic request and
checks. `feedback.retry` controls whether the agent may **change the proposal**.
The budget is three started attempts for the same candidate and Spec.
If `feedback.started` is false, `attempt` is null and `remaining` reflects
the existing execution history.

## Python and Dockerfile artifacts

Use `"runtime":{"name":"python","version":"3.12.12"}` with a real entry such
as `"start":["python","main.py"]`. A numeric `.python-version` can supply the
version; `requirements.txt` selects pip, `pyproject.toml` plus `uv.lock` selects
`uv sync --frozen` (use `.venv/bin/python` to start). For ambiguous packaging
supply explicit install argv; use `[]` for a dependency-free app. No entry or
protocol is guessed. The selected Python slim Bookworm image must exist.

For other languages use `"runtime":{"name":"dockerfile","file":"Dockerfile"}`
and an explicit `start`, e.g. `["./server"]`. Review the recipe: the generated
kit contains its text and pins its digest. It builds from the project root;
the final stage must produce a portable `/app` tree (for example a static
binary). Only that tree is copied into a clean Python slim Bookworm runner.
Image settings, system packages, `ENV`, `CMD` and `ENTRYPOINT` do **not**
transfer. Name the last stage in multi-stage builds. Do not use parser
directives, credentials, custom build contexts or per-recipe ignore rules.
Use a custom kit if the app needs its original runtime image.

## Technical response checks

Optionally add `"probeChecks":{"fields":{"$":"object","reply.text":"string"},
"ready":["initialized"],"absent":["error"],"observed":["slack"]}` to the runtime.
Select only checks established by the public contract. `$` is the response;
dotted paths traverse objects. `ready` requires literal `true`, `absent` a
missing field, and `observed` traffic to the named declared mock. A shape
failure reports a rule and zero-based index, not payloads. These checks never
assert expected answers or run on business cases.

## Call a Node HTTP application

For a persistent JSON server use this `interface` instead of the CLI one:

```json
{
  "kind": "http", "input": "json", "output": "json", "lifecycle": "persistent",
  "port": 3000, "readyPath": "/health", "method": "POST", "path": "/chat",
  "readyTimeoutSeconds": 30, "requestTimeoutSeconds": 30
}
```

The start command must stay in the foreground. The generated kit sets `PORT`
and calls `127.0.0.1` inside the container. It waits for a 2xx GET on
`readyPath`, without following redirects. A task starts one server and sends
one request per nonempty JSON line in `instruction.md`, in order. Separate
tasks do not share the process. GET takes an object of query parameters;
POST, PUT, PATCH and DELETE take a JSON body. Use local paths, not URLs.
Both timeout settings are optional (1–300 seconds each, default 30).
The recorder stores the input as `stdin`, the response as `stdout` (up to
1 MiB), and the status as `http_status`; a 2xx maps to `exit_status: 0`.
Read JSON fields with the same `stdout.json` reply rules as for a CLI.

## Select local mock services

Use `edd catalog` or `edd catalog slack` offline. Entries list default variable
names, routes, operations and collections. Catalog v2 reports its source and
separates service capabilities from execution placement. A listing does not
confirm hosted availability. No ticket or network connection is needed.

To add a local service, put a trusted stand-in JSON file in a dedicated
host directory outside the application. For example, `rooms.json`:

```json
{
  "url_env": "ROOMS_URL",
  "token_env": "ROOMS_TOKEN",
  "collections": {},
  "routes": [{"method":"GET", "path":"/rooms", "status":200, "body":[]}]
}
```

Set `GENESIS_EDD_CATALOG_DIR` to the absolute directory path on every host
that prepares, verifies, authors or runs the package. Check `edd catalog rooms`
and add `--service rooms` to `prepare`. Use lowercase service IDs starting
with a letter, followed by letters, digits or hyphens. No symlinks, bundled
IDs, `main` or `edd-` names. Only use synthetic data: selected files are
copied into the kit. Keep scenario-specific data in package seeds. Unset the
variable to use only the bundled catalog. No services are downloaded.

```sh
edd prepare <change> --repo <app> --interface stdin-json --service slack --service gmail --harness
```

Name startup dependencies even if they are not business evidence. Repeat
`--service` to add to project defaults; use `--runtime FILE` to replace those
choices. For a new integration, a non-branch `EVIDENCE slack` in the exported
Spec also selects Slack for this change only. EDD does not scan `.env`, infer
dependencies from prose, or alter the Spec. Custom legacy kits keep their
own service setup unless you opt in.

If the app uses different variable names, put these fields in the declaration:

```json
{
  "services": [{"id":"slack","bindings":{"baseUrl":"CHAT_URL","token":"BOT_KEY"}}],
  "requiredEnv": ["CHAT_URL", "BOT_KEY"]
}
```

Use names, not values. The change runtime pins the selected IDs, effective
variable names, service version, capability digest and artifact revision.
A revision covers the image, engine and exact stand-in bytes. Existing
revision-only snapshots stay valid without rewriting their digests when the
same artifacts are available. Use an explicit refresh to upgrade the pins.
Resolve unknown IDs, collisions or
unavailable revisions before continuing. After a provider upgrade, review
the kit, repeat preparation and renew verification and package bindings.

## Declare other runtime dependencies

Add a `dependencies` array to the declaration. Include only what the program
needs; `requiredEnv` alone does not supply any values.

```json
{
  "dependencies": [
    {"kind":"infrastructure", "provider":"postgres", "env":"DATABASE_URL"},
    {"kind":"infrastructure", "provider":"redis", "env":"REDIS_URL"},
    {"kind":"model", "provider":"stub", "env":"OPENAI_BASE_URL"},
    {"kind":"env", "env":"APP_REGION"},
    {"kind":"secret", "env":"APP_TEST_TOKEN"}
  ]
}
```

The generated kit supplies connection URLs for disposable PostgreSQL and
Redis instances on the internal network. It does not run database migrations.
The isolated model stub supports non-streaming `POST /v1/chat/completions` with
a `messages` array and returns a fixed synthetic reply. It tests integration,
not model quality. None of these providers is a catalog mock with a request
ledger. Use each provider and each variable name only once, including `PORT`
for HTTP and the catalog bindings.

A model client may expect a bare origin rather than a versioned API root.
Check how it builds the URL and validates host and token, not just environment
variable names. For example, a client appending `/v1/chat/completions`:

```json
{"kind":"model", "provider":"stub", "env":"WRITER_URL", "alias":"writer",
 "basePath":"", "tokenEnv":"WRITER_TOKEN", "recordRequests":true}
```

The default remains `http://edd-model:8080/v1`, with no authentication
variable. `alias` adds one distinct internal DNS label; `basePath` accepts
only `""` or `"/v1"`. The example supplies `http://writer:8080` and the
fixed synthetic `genesis-test-writer` token (`genesis-test-edd-model` without
an alias). Never supply token values or external addresses. The stub does
not verify authentication or simulate model quality.

`recordRequests` is opt-in. Verify checks the declared synthetic bindings
and reaches the stub via the selected name without issuing a chat request.
It lists mock services and the stub without proven traffic in `unobserved`.
Verify reports `edd-model: ready` for a healthy
stub with no accepted chat POST, and `observed` for traffic. Require traffic
with `probeChecks.observed: ["edd-model"]` only for an appropriate safe probe.
A generated CLI or HTTP agent also saves `agent/model-usage.json` in trial
logs: aggregate accepted requests, user-message count, `other` (non-object or
overflow), and counts by SHA-256 of compact ASCII JSON arrays of sorted
user-object keys (32 distinct shapes at most). It never records prompt
values, key names, headers or credentials in that report. This diagnostic
cannot establish data semantics, per-request order or business acceptance.

`env` and `secret` take **names only**. Both require a nonempty host variable
and explicit `--allow-env APP_REGION,APP_TEST_TOKEN` for verification. Ask
before passing any value. Use only disposable test values: the program can
read them, and could include them in its output. Do not put them in the Spec,
runtime, request or seeds. Cloud proofs do not forward host variables. For local `eval check` and `run start` review and
authorize the necessary names again; verification does not grant permission.

## Refresh an existing generated kit

Prepare remembers explicit choices in `.genesis/edd/runtime.json` and refreshes
inferred fields on each call. With a change name, it also writes an independent
`.genesis/edd/<change>/runtime.json` for the workers. Keep the generated files
with the evals. Changing the project default alone does not change a frozen
handoff. Preview changes before updating a generated kit in the coordinator:

```sh
edd prepare <change> --repo <app> --runtime .genesis/inputs/launch.json --refresh --dry-run
edd prepare <change> --repo <app> --runtime .genesis/inputs/launch.json --refresh
edd run verify <change> --repo <app> --env instabox --authorize-upload --input .genesis/inputs/probe.json
edd eval rebind <change> --repo <app> --runtime <digest>
edd eval check <change> --repo <app> --authorize-upload
```

The example assumes separate approval for each Cloud upload. For local execution use `--env docker` without `--authorize-upload` on both commands.

Review `refresh.changes`, `conflicts` and `rebind`. Keep `genesis-generated.json`
with the shared kit. An edit to a file slated for replacement blocks refresh
before writing. Refresh updates owned launch files and this change's generated
Compose files. It creates missing mock seeds but never replaces or deletes
existing seeds, checks or instructions. It does not rebind existing packages.
Review the new runtime digest and affected packages before rebinding. Renew
proofs and the run plan before sealing. Other changes sharing the kit may need
review too. Do not refresh a custom kit or edit a sealed delivery in place.

## Generate a launch kit without executing anything

For a supported JSON interface with a concrete runtime version,
add `--harness` to `prepare <change>`.
The project `.dockerignore` must exclude `.genesis`. This writes the launch
settings, Python adapter, recorder, Dockerfile and build exclusions under
`.genesis/edd/harness/`. Add `--dry-run` to check for conflicts without writing.
For selected services this also writes the selected stand-ins, server and
pinned image reference. No installation, Harbor or remote lookup happens here.
Use this option before dispatching a new project or deferring verification
with selected services. Give B the launch kit at its relative
path, not A's source. Do not make B wait for A.

## Verify an existing application before writing the first package

Use a Git worktree. Reuse the environment selected for this change or ask once.
For Cloud review the files and request, and obtain permission for this upload.
Before asking for approval, preview either `--input` or `--proposal` with
`--env cloud --plan-upload`. The local `cloud_access` check reports the
session status and, when known, `expires_at` (Unix seconds) and
`remaining_seconds`. You can review the plan while signed out. For a
missing or expired session run `edd cloud login` locally. With unchanged
inputs, keep the same digest and replace `--plan-upload` with
`--approved-plan <plan.digest> --authorize-upload` after fresh approval.
Execution checks access again. A login block with `submitted: false`
leaves the previous verification receipt intact. No Cloud job was started.
For local execution replace `--env instabox --authorize-upload` below with
`--env docker`; only the local path needs Docker and Harbor 0.27.0 installed.
Put one safe, synthetic JSON request (at most
64 KiB, no credentials or real side effects) in a project file. For example:

```sh
edd run verify <change> --repo <app> --env instabox --authorize-upload --input .genesis/inputs/probe.json
```

The Runner builds from selected application files in a temporary directory.
Builds can download images and dependencies and execute project scripts. The
probe runs without network access when no network providers are selected.
Otherwise it waits for healthy providers on an internal network. Mocks use
synthetic tokens and catalog defaults unless the caller supplies
[synthetic probe data](#synthetic-probe-data). Unbound `requiredEnv`
names block the probe. Use `--timeout`
in minutes (default 10). Do not switch environments on failure.

- `verified`: install and build succeeded, the configured command received the
  request and returned one JSON value with a clean CLI exit or 2xx HTTP status.
  Even a valid JSON error
  reply can pass. `services` distinguishes a healthy but unused mock (`ready`)
  from one that received a request (`observed`). Neither proves a business
  outcome. The Runner saves the launch kit if it wasn't generated yet.
- `blocked`: inspect `stage` and `gaps`, fix the technical problem and retry.
  HTTP distinguishes a busy port, a crash, failed readiness, request failure,
  timeout and an invalid response. A healthy endpoint alone is not a pass.
  At `services`, check authentication (`auth`), unmatched routes (`route`),
  server errors (`provider`) or missing or invalid records (`evidence`).
  A changed Spec, candidate, runtime, generated file or probe input can make
  a previous success `stale`. Check `workflow status` before authoring.
- `deferred`: if the app needs an unsupported service, use `edd run verify <change>
  --repo <app> --defer needs-standins`. Other reasons are `no-safe-input` and
  `custom-runtime` (e.g. a custom Python kit). This allows authoring but records **no run**.

The receipt under `.genesis/edd/<change>/verification/latest.json` records the
probe. Cloud verification also checks its bound result artifact. Neither a
runtime probe nor a Cloud readiness check is a package proof (`eval check`),
baseline, trial or business verdict. Reuse the environment, not the authorization. `run start` does
not run this probe again.

If launch files conflict, [preview a refresh](#refresh-an-existing-generated-kit)
first; keep custom kits on their own adapter. For prepared
mocks, do not edit `standin_image`, provider configs or bindings in the kit.
Use `eval plan` to render the same services; only `collections` in package
seeds may differ between scenarios.

## Synthetic probe data

For a technical probe that reads an existing object, create a small JSON file
under `.genesis/`, for example `.genesis/inputs/records.json`. Use synthetic
records only. Inspect the file before authorizing an upload.

```json
{"notion":{"collections":{"pages":[{"id":"sample-page","object":"page"}]}}}
```

Only declared service IDs and collections in their pinned definitions are
accepted. Each supplied array replaces the corresponding default collection
for this probe. Include related records when a page references a database or
data source. Keep routes, scheduled events, credentials and business assertions
out of the file. The limit is 256 KiB of UTF-8 JSON in a regular file.

```sh
edd run verify <change> --repo <app> --env cloud --proposal <proposal.json> \
  --probe-seeds .genesis/inputs/records.json --plan-upload
```

Review the synthetic request and records locally. The preview lists application
files, services, collection counts, sizes and digests. `plan.application_files`
lists the source files. `build_context.generated_files` lists the generated
Dockerfile and ignore file with their sizes and digests. The source and generated
bytes together equal `plan.inputs.bytes.application`. For any Verify preview,
`inventory.files` lists the staged relative paths, modes, sizes and hashes
that make up `plan.inputs.digest`. Its application, kit and task entries
sum to the corresponding `plan.inputs.bytes` groups. The separate
`inventory.adapter` describes the runtime adapter bound by `plan.harness_digest`.
These are portable inputs before Cloud Compose changes and compression.
The preview uploads
nothing and uses no attempt. After approval, repeat the command replacing
`--plan-upload` with `--approved-plan <plan.digest> --authorize-upload`.
For a previously prepared runtime replace `--proposal <proposal.json>` with
`--input <request.json>`. For approved local execution use `--env docker`
with `--probe-seeds` and omit the Cloud flags.

The receipt binds the data digest to the probe. Editing or deleting the file
invalidates verification. Only the disposable task receives the records. The
generated kit and later evals keep their own data. Require `probeChecks.observed`
for services that must actually receive a request. Missing records discovered
on a repairable request or service failure may be added once under a new plan.
The original checks and three-attempt proposal budget still apply.

## Run a standalone request

No EDD project, exported change or saved package is required. Put `request.json`
next to a local application in a child directory `app/`. Example for a Node
CLI with `engines.node` set to `22`, an npm lockfile and a `start` script:

```json
{
  "schemaVersion": 1,
  "application": {"type":"local", "path":"app"},
  "spec": {
    "interface": {"kind":"cli","input":"stdin-json","output":"stdout-json","lifecycle":"per-case"},
    "probe": {"text":"hello"},
    "cases": [{"id":"echo", "input":{"text":"hello"}, "expect":{"text":"hello"}}]
  },
  "runtime": {"build":[]}
}
```

```sh
edd intake request.json --repo <parent>
edd intake request.json --repo <parent> --mode verify --env docker
edd intake request.json --repo <parent> --mode eval --env docker
```

The default `prepare` is read-only and runs no scripts. `runtime` is optional
and uses the same declaration as `--runtime`. If both specify an interface,
they must agree. Use `--mode verify` or `--mode eval` only with permission
to build and run the application. Execution requires a Git worktree, a safe
probe and explicit local Docker selection. No `.genesis` files are written
to the application. Each run stages Git-visible source files once and reports
the staged `source_digest`, Spec, runtime and kit digests, not payloads.

`eval` verifies first, then runs each case in a fresh task with the same
staged source. The request is at most 1 MiB with up to 100 uniquely named
cases. Each input is one JSON value (at most 64 KiB); encode large integer
IDs as strings. `expect` matches object fields recursively, arrays in full
and in order, and scalar values exactly. A mismatch gives `completed` with
`verdict: fail`. A technical blocker stops the run with `blocked` and **no**
verdict. Both exit 1. This lightweight JSON check does not author, seal or
accept EDD packages or support the full EDD rule language.

## Optional managed agent

For a client without a coding agent, set `GENESIS_EDD_RUNTIME_AGENT_URL` to a
complete chat-completions endpoint (HTTPS or literal loopback HTTP), set
`GENESIS_EDD_RUNTIME_AGENT_MODEL` and, if needed, provide
`GENESIS_EDD_RUNTIME_AGENT_KEY` via the operator's environment. These settings
never come from the intake file. The endpoint must return a JSON object in
`choices[0].message.content` as text. No model is contacted by default.

```sh
edd intake request.json --repo <parent> --agent managed --share README.md
edd intake request.json --repo <parent> --agent managed --share main.py --mode verify --env docker
```

Opting in sends the index, public manifest facts, example variable names,
catalog summary and fixed field names to that endpoint. Review the project
and destination first. `--share` is repeatable: **only** select reviewed,
non-sensitive indexed text files relative to the application (up to eight
files, each up to 64 KiB, first 4096 characters sent). Never share secrets or
case data. The request's probe, cases and expected answers are not included.
The operator authorizes Docker execution separately. Only run trusted projects:
Docker builds may download dependencies and run project scripts. The model can
select manifest-driven commands and common entry forms, not grant host secrets.
Supply custom commands explicitly in `runtime`. Caller declarations and the
Spec take precedence; a conflict stops the request. `--allow-env` is not
available in managed mode. Every invocation is independent. Verify and eval
allow up to three technical attempts; failures in business cases never trigger
repair. Reuse the returned `runtime` and supply the synthetic probe explicitly
for subsequent model-free requests.
