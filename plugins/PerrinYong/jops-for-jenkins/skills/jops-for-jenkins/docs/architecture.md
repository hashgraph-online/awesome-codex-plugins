# Architecture

English | [简体中文](architecture.zh-CN.md)

**JOps for Jenkins** provides Jenkins engineering and operations tools for AI agents and engineers. Agents use project conventions to design pipelines and maintain build scripts. JOps handles repeatable operations and collects evidence. Jenkins owns scheduling and plugin execution.

JOps uses the Go standard library for networking and local state. It works with Jenkinsfile, JCasC, the official CLI and existing deployment tools. The toolkit embeds no language model and runs no background monitor.

## Design principles

Measure a complete agent task. Protect correctness, authorization, reproducibility and maintainability first. Then reduce human intervention, tool calls, requests, waiting and model tokens. Go straight to known jobs and builds. Fetch just enough evidence for the next decision, support deeper queries and disclose missing, partial or truncated results.

For each capability, identify the steps it replaces, the decision or error it eliminates and how to verify the benefit. Compare jk on overlapping tasks. Keep existing simple solutions. General dashboards, persistent monitoring and exhaustive resource administration are out of scope.

The agent decides whether and how to use JOps based on the user's goal, project constraints and available evidence. The Skill explains capabilities, trade-offs and acceptance criteria. Example requests illustrate the reasoning and can be phrased in any language. The CLI handles deterministic protocols, filtering, correlation and verification. Projects own delivery requirements. Approximate matches aid discovery only. Preserve exact targets, approval, drift checks, recovery and read-back verification when shortening workflows.

## One system, four components

- Root `SKILL.md` routes installation, configuration, orchestration, execution and repair to the relevant tools and guides.
- `docs/` holds the authoritative guidance. README provides navigation.
- `tools/jops/` contains one deterministic tool runnable from source. Its `cli` package handles I/O and `jenkins` handles protocols and maintenance state.
- `examples/` supplies input templates. `tests/` holds contracts and evidence. Neither forms a separate distributable skill.

`job render` translates a Jenkinsfile into sandboxed inline job XML. `job render-scm` produces constrained single-branch GitSCM Pipeline XML. Both leave Groovy compilation, SCM providers and job DSLs to existing tools. `connection inspect` computes Go HTTP proxy selection offline. Use `run watch` only when waiting for a particular run.

## Boundaries

- With a username and an API token (or a supported password), the first request sends Basic Auth. Redirects return to the caller. Credentials never follow Location to another origin.
- Endpoints must stay within the Jenkins base path. Reject userinfo, parent segments, backslashes and repeatedly encoded traversal.
- Responses default to 8 MiB maximum. Logs support smaller budgets. Bounded 429/502/503/504 retries apply to reads only. Retry a write once with a fresh cookie and crumb only after an explicit invalid crumb response.
- HTTP errors omit response bodies and login redirect parameters. Headers use an allowlist. Model-visible JSON redacts sensitive fields and known authentication literals.
- Redaction may miss plugin-specific fields and encoded or split secrets. Control exposure at the source with Credentials Binding and safe logging.
- Raw XML exports and recovery snapshots require private files. Keep them off stdout. Protect the parent directory ACL on Windows.
- `--no-proxy` affects only the current transport. Inspection strips proxy userinfo. Prefer `NO_PROXY` for lasting private network configuration.

## Asynchronous builds

Acquire an exclusive ticket file before triggering and save queueId after 201. A network error, invalid Location or failed file write leaves submission uncertain. Never retrigger blindly.

Watch only observes. Each JSONL event identifies controller, job, queueId and build. Sync every checkpoint event. Save watching before polling, resolved before requesting the build, and structured events on interruption or cancellation. Resume from the last complete ticket. On queue 404 search the last 100 builds by queueId. Report unknown if absent. Never guess lastBuild. Reject tickets for another controller.

Log cursors distinguish next from serverEnd. Advance next only on full reads. Keep start after truncation to avoid skipping bytes. Tail probes one byte for the end, then requests the suffix. The client bounds returned bytes but cannot bound server rendering cost. Diagnostic bundles select metadata and source availability without inferring cause.

## Configuration changes

Plans pin original and desired byte SHA values. They store field-level changes and one-way digests. The XML parser preserves unknown plugin fields and ordering, ignoring indentation. It accepts the XML 1.0 character subset with XStream XML 1.1 declarations. DTDs, namespaces and XML 1.1-only control characters remain unsupported.

Apply rereads the input, checks the live SHA, saves a new snapshot, POSTs and GETs again. Structural changes, including Jenkins defaults, produce verification-required. Recover by planning and applying the snapshot after review. Never automatically overwrite concurrent edits. GET and POST cannot provide atomic compare-and-swap.

The SCM renderer accepts a repository URL, Jenkins credential ID, branch spec, Jenkinsfile path and optional recursive submodules for new pipelines. It rejects URL passwords and paths escaping the repository. It neither tests credentials nor creates folders or installs plugins. Export existing jobs and edit minimally to preserve plugin fields.

## Reuse and experimental features

jk provides routine administration and keychain access. JJB XML can feed plan. Native JCasC schema/check is experimental. There is no JCasC transaction, plan or reload engine. Document internal endpoints as plugin-version-specific even when widely used.

The workflow schema covers identity checks, profiles, lookup, build events and evidence. [Distribution](distribution.md) pairs one Skill with the matching CLI. GitHub ships six host binaries in one plugin, local ZIPs include one target, and the OpenAI directory candidate uses an external CLI. The CLI owns authentication and all Jenkins requests.

## Tools for agents

The caller states intent and grants authority. The tool handles repeatable protocol steps. Jenkins executes jobs and keeps run state. Generalize a step only if it can be tested independently of repository names, nodes, artifact formats and release policy.

- Reduce round trips and context. Query known jobs or builds directly. Select fields, bound history and output, and handle repetitive polling locally. Return IDs, links and uncertainties needed for the next action.
- Keep deep access. Supply bounded summaries and full evidence on demand. Preserve unknown job XML fields, Jenkinsfile execution, JCasC and official APIs. Shortcuts share authentication, authorization, redaction, recovery and error handling.
- Check queries, triggers and delivery independently. Live parameters cannot prove a checkout. A success record cannot prove continued availability. Projects decide release eligibility, destinations and tagging.
