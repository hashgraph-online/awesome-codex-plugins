---
name: loom-source-spec
description: >
  Use when the user asks to connect an API or an MCP server to Loom as a
  document source, or to draft or fix a read mapping. Drafts the mapping from
  the API reference the user gives, then runs `loom-source-sync spec-check`
  until it passes. Writes no credential: a secret stays in a file the operator
  mounts.
disable-model-invocation: true
argument-hint: <the API reference, a URL or a file>
---

# loom-source-spec — a source spec from an API reference

A read mapping is a JSON file that tells Loom's source worker which call lists a
source's documents, which call fetches one, and what shows that one was removed.
You draft it from the reference; the worker runs it. You call no upstream and
send no request.

## 1. The reference

- Ask for the API reference: a URL the user names, or text they paste. Read
  only that; do not search for another.
- For an MCP server, also ask for its `tools/list` answer: a mapping pins each
  tool by the digest of its definition.
- A token, key or password the user pastes is never repeated, written or sent.
  Tell them it belongs in a file the operator mounts.

## 2. The calls

- Pick the transport: the tools of one MCP server, or HTTP requests to one
  `https` origin.
- Map read calls only: a listing of the scope, a fetch of one document, and the
  answer that shows a removal. Refuse any call that creates, changes or deletes.
  A `POST` is mapped only when the reference says it reads, and a GraphQL body
  holds queries only.
- Map only a tool the server marks `readOnlyHint: true`.
- No call names a credential: no `Authorization`, cookie or key header, query
  value or argument. The worker, or the account host, adds it.

## 3. `mapping.json`

Read `reference.md` beside this file before the first draft: the keys, the
JSON path subset, the complexity budget and an example. Write
`"version": 2`, and map:

- `fetch`: the call, with `{"$value": "document_id"}` where the id goes, and
  `result`. For a JSON result, `id_path` and `text_path`, then `title_path`,
  `link_path`, `modified_path`, `created_path`, `author_path` and `media_type`
  where the reference documents them.
- `list`: the call, `items_path`, `id_path` and its paging: a cursor
  (`{"$value": "cursor"}` and `next_cursor_path`) or `pagination`. `complete` is
  true only when a listing read to its last page names every document;
  `changed_since` only when the call takes a time (`{"$value": "since"}`), and it
  needs `modified_path`.
- `removed`: `listing` for a complete listing, `fetch_not_found` with the
  matcher of the documented not-found answer, else `none`. A `tombstone` only
  when the reference documents a removed marker.
- `fetch.follow_ups` for data a second call returns, each one hop from the fetch
  or the listing.
- The `access_*_path` keys only when the reference documents who may read each
  document.
- `link_origins` and `limits`.

Leave out what the reference does not document. Never guess a path, and never
invent a `definition_sha256`: compute it as `reference.md` says, or ask for the
`tools/list` answer.

## 4. No profile, unless the user names its reader

A mapping of tool calls runs beside an account host, whose connection adds the
credential to each call, and needs no profile. A worker run as a service runs a
mapping through a profile that holds it whole at `mapping`: reader `http_mapped`
for HTTP requests, or `mcp_mapped` with the protocol server's `path` at the
origin. Write `profile.json` only when the user names a reader their worker
runs: its `reader`, the upstream `origin` (`https://host[:port]`) and that
reader's own keys. A reader that
sends a credential names it only by an absolute path,
`"credential_file": "/run/secrets/<name>"`. Write the path, never the secret.

## 5. Check

```bash
loom-source-sync spec-check mapping.json
```

Add `--profile profile.json` when you wrote a profile.

- `ok <digest>  <file>` for each file: the checks pass.
- Otherwise the command exits 1 and each line is
  `<file>: <JSON path>: <reason> (<code>)`:
  - `missing`: add the field from the reference. When the reference does not
    say, ask the user.
  - `invalid`: correct the key at the path. `Extra inputs are not permitted` is
    a key the format does not have.
  - `credential_inline`: remove the value and name a file instead. The line
    never shows the value; do not show it either.
  - `budget:<rule>` or `too_large`: the complexity budget in `reference.md`.
  - any finding at `$.reader`: their worker runs no such reader. Tell the user,
    and do not run another round.
- Fix and run it again, three rounds at most; then list the paths that still
  fail and stop.
- `command not found`: the user installs the `loom-source-worker` package, which
  provides `loom-source-sync`. An error that calls `spec-check` unknown: their
  worker is older than the command, and they upgrade it.

Then run `loom-source-sync qualify --offline --mapping mapping.json`. Exit 0
means this worker runs the mapping. `a mapping with an HTTP request is qualified
through its profile` (exit 2) is no fault of the draft: a host sends tool calls
only, and a service qualifies it through its profile. Tell the user.

## 6. Next steps

Tell the user, and run none of these yourself: each uses the credential, which
stays with the person.

1. Record fixtures from the upstream where its credential lives, claim the
   spec's capability words in a `conformance` block, and qualify it on them with
   `loom-source-sync qualify --offline` ("Recording fixtures" in
   `docs/architecture/source-mapping.md`).
2. Beside an account host: put `mapping.json` in the job's mappings directory
   and assign the source with the digest the `ok` line printed
   (`docs/guides/document-worker-beside-a-host.md`).
3. Only with a profile for a reader their worker runs: mount `profile.json`,
   and the secret file if it names one, and assign the source with the digest
   the profile's `ok` line printed
   (`docs/guides/document-worker-as-a-service.md`).
