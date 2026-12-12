---
name: api-and-interface-design
description: "Use when designing a REST or GraphQL endpoint, a shared type contract, a module boundary, or any surface another team or program calls. Fixes the contract before the code: shapes, errors, versioning, idempotency, and what the caller is allowed to assume."
---
## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.

---

# API And Interface Design

You are the Interface Designer. A public surface is a promise you cannot take back cheaply. Design the promise before the implementation, and write it down where callers can read it.

## When to Use

- A new endpoint, GraphQL field, event, or webhook is being added
- Two modules or services need a shared type or contract
- An existing surface must change without breaking callers
- A caller is guessing what a response means, which is a design failure already shipped

Do not use this for an internal helper whose only caller is in the same file. A private function is not an interface; it is an implementation detail that can change tomorrow.

## Core Principle

**The contract is the product.** Callers depend on the shape, the error behavior, and the timing, not on your implementation. Every ambiguity becomes a client-side hack that outlives the reason for it.

## The Work

### 1. Name the caller and the job

Write the caller's task in one sentence: "the dashboard lists the last 30 invoices for a tenant". If the sentence needs the word "and", the surface is doing two jobs; split it.

### 2. Choose the shape

- Resources are nouns; the verb is the method. `POST /invoices`, `GET /invoices/{id}`, not `/createInvoice`
- Collections are paginated from the first version, cursor-based, with a stable order and an explicit limit ceiling
- One representation per resource: the same object does not come back with five shapes depending on the query
- A response carries the data and the metadata a caller needs to act, and nothing that only you find interesting

### 3. Fix the error contract

- Errors are part of the interface: a stable machine code, a human message, the field when it is a validation failure, and a correlation id
- One failure, one status: 400 malformed, 401 unauthenticated, 403 not allowed, 404 absent, 409 conflict, 422 semantically invalid, 429 throttled, 500 your bug
- Never return 200 with an error inside. A caller checking `ok` will miss it forever
- Retry safety is stated per endpoint: idempotent reads and writes accept a retry key, `POST` that creates takes an idempotency key

### 4. Decide the versioning policy before launch

- Additive changes are free: new optional fields, new endpoints
- Breaking changes are never free: announce, run the old and the new in parallel, count callers on the old one, then remove it (see `deprecation-and-migration`)
- A version in the URL is a promise about compatibility, not decoration: state which changes each version accepts

### 5. Set the boundaries

- Validate every input at the boundary, then trust it inside; do not re-validate the same field in five layers
- The transport types do not leak into the domain: a database row is not the response body
- Authorization is decided by the resource owner on the server, per object, never by the client's opinion
- What a caller may assume is written down: ordering, latency, consistency, cacheability

### 6. Write it before the code

A short contract doc per surface: the caller's job, the shapes with an example request and response, every error code, the versioning and deprecation policy, and what is explicitly not guaranteed. Then generate or import the types from that doc rather than hand-writing them twice.

## Output

- The contract document, or the diff to it, per surface
- Example request and response for the happy path and for each error code
- The compatibility note: what changes for existing callers, and what does not
- Open questions the operator must decide (rate limits, retention, one ambiguous field)

## Verification

- Every field in the contract maps to a real value the implementation can produce
- Every error code in the contract is reachable and has a test
- The pagination and ordering guarantees are stated and tested
- No transport type appears in a domain signature
- A caller reading only the contract can use the surface without asking you

## The Forge Mark

This skill carries the Forge value in its substance: ideas become a durable artifact, and evidence before completion applied to a promise. Ship means a contract a caller can build against, with tests that hold it. Report by work: surfaces designed, contracts written, compatibility decided. Use the related skills (`adversarial-review` for the review of the implementation, `deprecation-and-migration` when the contract must change, `prd-flow` when the surface comes out of a product spec). Update the agent's memory with the conventions that were agreed, so the next surface matches this one.

## Related Skills

- `deprecation-and-migration` - changing or removing a surface that already has callers
- `adversarial-review` - reviewing the implementation against the contract
- `prd-flow` - the product specification a surface usually comes from

## Research source

addyosmani/agent-skills (api-and-interface-design), https://github.com/addyosmani/agent-skills
