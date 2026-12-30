# Backend playbook

Use it when the route is backend: server code, a contract, data or config changes, and no screen changes. The goal is to prove that every caller still works and that old data and old clients survive the new build.

## 1. List what changed in public

Derive the list from the diff itself: routes and handlers, request and response fields, DTOs, entity columns, events and messages, config keys, feature flags, exported functions, error codes and statuses.

## 2. Find every caller

Union three searches, because each misses what the others catch:

1. Symbol references: the language server's "find references", or a code index such as SCIP or Sourcegraph.
2. Text search with `rg` across every repo you can read, for the route path, field name, event name and config key. Text search finds URLs, JSON keys, reflection and generated clients.
3. Structural search with ast-grep for call shapes.

Search other repositories in the organization with your code host's code search, for example `gh search code --owner <org> "<symbol>"`. Check generated API clients in front ends, mobile apps, SDKs, scheduled jobs, analytics exports and other services that read the same table.

For each caller, record the repo, the file, how it uses the item (reads, writes, requires) and how it deploys (with this service, later, or never, such as an installed desktop app or a customer script).

## 3. Diff the contract

Run the tool for the schema the repo has: `oasdiff breaking` for OpenAPI, `buf breaking` for Protobuf, `graphql-inspector diff` for GraphQL, the schema registry's compatibility check for events. With no schema, compare the base and head responses of the same request.

Breaking by hand when no tool applies:

- removing or renaming a field, changing its type, or making an optional field required
- tightening validation, or changing an error code, a status, a default, ordering or page size
- adding an enum value that an old client maps to an error instead of a default
- changing auth scope, or adding a required header

## 4. Probe serialization

Send each changed endpoint an old payload from a test fixture or a previous release, an unknown extra field, a missing optional field, null and absent for each new field, and a new enum value. Check what an old client sees from the new response: Jackson `FAIL_ON_UNKNOWN_PROPERTIES`, Kotlin non-null fields, Pydantic `extra=forbid`, TypeScript clients that switch on an enum.

## 5. Check the data

For each migration:

- New columns are nullable or have a default, so existing rows stay valid.
- Lock level and table size: a large table needs an online change (concurrent index, `gh-ost`, `pgroll`, or the database's online option).
- The rollback block exists and runs: apply, roll back, apply again on a throwaway database (Testcontainers).
- Expand and contract: add, dual-write, backfill, switch reads, then drop in a later release. A drop or rename in the same release as the code that stops using it is a risk.
- When two repositories touch the same table or entity, compare names, types, lengths and nullability on both sides.

Run squawk or the equivalent linter on SQL migrations when it fits the database.

## 6. Run old and new side by side

When the build can run locally, start base and head on the same seeded data, send the same requests, and diff status, headers and body. Use two base instances to learn the noise (timestamps, ids), the way Diffy does. Any difference outside the coverage map is a finding.

## 7. Flags, failures and order

- Flag off must behave like the base. Flag on must behave like the spec. Check the default and the kill switch.
- Dependencies that fail: time out the model call, the queue, the downstream service. The change must degrade the way its spec says.
- Deploy order: write down what happens if this service ships before or after each consumer, and which order is safe.

## 8. Tests that touch the change

Run the tests that reach the changed code (related-test selection or the module's tests). Then judge their strength: mutate the changed lines (PIT, Stryker, mutmut) and report surviving mutants as weak spots in the tests. They are never product defects. Check negative paths: unauthorized, wrong tenant id on any new id-taking route, oversized body, duplicate concurrent request.

## Output

A caller table (change, caller, use, breaks an old client?, proof), the contract verdict, the migration verdict, and the side-by-side diff, each with its command and saved output.
