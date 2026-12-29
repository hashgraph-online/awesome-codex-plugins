# Read mapping version 2: what a draft uses

The whole format is `docs/architecture/source-mapping.md` in the Loom
repository. This page holds what a draft needs, and the format admits no other
key.

## The file

| Key            | Value                                                                                                                       |
| -------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `version`      | `2`                                                                                                                         |
| `link_origins` | The `https://host[:port]` origins a document's link may have                                                                |
| `limits`       | `max_result_bytes` (at most 16,000,000), `max_text_bytes` (at most 4,000,000), `max_pages_per_turn` (at most 256)           |
| `fetch`        | The call that reads one document                                                                                            |
| `list`         | The call that lists the scope; without it the source is the items its registration selects                                 |
| `removed`      | `{"mode": "listing"}` (needs `"complete": true`), `{"mode": "fetch_not_found", "not_found": <matcher>}` or `{"mode": "none"}` |
| `denied`       | The matcher of the answer that says the connection may not read the document                                               |
| `error_states` | Answers that end a turn: `{"matcher", "state"}`, `state` one of `needs_reconnect`, `rate_limited`, `upstream_disabled`      |
| `pacing`       | The upstream's documented rate: `requests_per_second`, `concurrency`                                                        |

A matcher is `{"is_error": <bool>, "text_prefix": "<the start of the answer's one text block>"}`.

## A call

- A tool: `tool`, `definition_sha256` and `arguments`, a JSON object template.
- An HTTP request: `method` (`GET`, `HEAD` or `POST`), `path` (a list of
  segments, each fixed text or a placeholder), `query`, `headers` and, for a
  `POST`, `body` with `"read_post": true`; a GraphQL query adds
  `"graphql": true`. `result` is `json` or `text`, by default `text` for a
  `text` call and `json` otherwise. No header names a credential.
- In `fetch` and `list` the request is the `http` member beside the other keys;
  in a follow-up or a level, `call` is the tool or the request itself.
- A placeholder is an object alone where a value goes: `{"$value": "document_id"}`
  or `"scope"` in a fetch; `"cursor"`, `"since"`, `"scope"`, `"offset"`,
  `"page"` or `"page_size"` in a listing; `"parent"` in a level; `"document_id"`
  or `"scope"` in a follow-up, which may also name a value of the fetch or the
  listing: `{"$from": {"call": "fetch", "path": "$.id"}}`. A placeholder with no
  value drops its key. No other template syntax: no `{{`,
  `${`, `#{` or `<%`.
- `result`: `structured` (a tool's structured content, or a JSON body),
  `json_text` (one text block that is JSON) or `text` (the document itself, in
  a fetch only).

## Paths

A path is `$` and up to 16 segments, each `.name`, `['name']`, `[n]` or `[*]`:
no filter, `..`, slice or union. `[*]` reads a list of strings, and only
`tags_path` and the `access_emails_path`, `access_groups_path` and
`access_domains_path` lists hold it.

## `fetch`

`id_path` and `text_path` (a JSON result names both; the id must equal the one
requested), `title_path`, `link_path`, `revision_path`, `modified_path`,
`created_path`, `author_path`, `date_format` (`iso8601`, `epoch_s` or
`epoch_ms`), `media_type` (`text/plain`, `text/markdown` or `text/html`),
`tags_path`, `access_emails_path`, `access_groups_path`, `access_domains_path`,
`access_anyone_path`, `link_template` (one `{id}`), `truncated_marker`,
`follow_ups` (each `{"name", "call", "result"}`, read by the fetch's paths as
`$.follow_ups.<name>`) and `tombstone` (`{"path", "equals": [...]}`). A `text`
result names no path and may carry `text_frame` and `title_regex`.

## `list`

`items_path` (`$` when the result is the list), `id_path`, `revision_path`,
`modified_path`, `title_path`, `link_path`, `created_path`, `author_path`,
`next_cursor_path`, `complete`, `changed_since`, `pagination`, `levels`,
`tombstone`, `expired_cursor` (a matcher) and `lag_s`.

- A cursor: `{"$value": "cursor"}` in the call and `next_cursor_path`.
- `pagination`: `{"style": "cursor" | "offset" | "page_number" | "link_header" | "next_url", "page_size": 100}`;
  `offset` and `page_number` name their placeholder, `next_url` adds
  `next_url_path`. A listing or a level that calls a tool pages by `cursor`,
  `offset` or `page_number` only.
- `"changed_since": true` needs `{"$value": "since"}` and `modified_path`.
- `levels`: up to two, each listing the items of the `parent` the level above
  listed.

## The complexity budget

| Rule              | Refuses                                                                                                   |
| ----------------- | --------------------------------------------------------------------------------------------------------- |
| `size`            | A file over 65,536 bytes                                                                                  |
| `version`         | A version 1 file that holds a key, a JSON path or a placeholder of version 2                              |
| `expressions`     | A path outside the subset, `[*]` in a path that reads one value, template syntax, a placeholder the call may not name |
| `read_only`       | A `POST` without `read_post`, a GraphQL `mutation` or `subscription`                                      |
| `pinned_tools`    | A tool without `definition_sha256`                                                                        |
| `follow_up_count` | More than 16 follow-ups                                                                                   |
| `follow_up_hops`  | A `$from` that names a call other than `fetch` or `listing`                                               |
| `listing_levels`  | More than two `levels`                                                                                    |

## Tool digests

`definition_sha256` is the SHA-256 of a tool's `name`, `inputSchema`,
`outputSchema` and `readOnlyHint`, as `tools/list` advertises them. Run this
with the Python the worker is installed in, on a file that holds the answer's
`tools` list:

```bash
python - tools.json <<'PY'
import json, sys
from loom_source_worker.mapping import definition_digest
from loom_source_worker.sync_types import ToolDefinition

for tool in json.load(open(sys.argv[1])):
    hint = tool.get("annotations", {}).get("readOnlyHint") is True
    definition = ToolDefinition(tool["name"], tool["inputSchema"], tool.get("outputSchema"), hint)
    print(tool["name"], definition_digest(definition))
PY
```

## Example

An HTTP API whose `GET /v1/pages` lists pages a cursor at a time, or those
changed since a time, and whose `GET /v1/pages/{id}` reads one as Markdown:

```json
{
  "version": 2,
  "link_origins": ["https://pages.example.com"],
  "limits": { "max_result_bytes": 2000000, "max_text_bytes": 1000000, "max_pages_per_turn": 20 },
  "fetch": {
    "http": { "path": ["v1", "pages", { "$value": "document_id" }] },
    "result": "structured",
    "id_path": "$.id",
    "title_path": "$.title",
    "text_path": "$.body_markdown",
    "link_path": "$.url",
    "modified_path": "$.updated_at",
    "created_path": "$.created_at",
    "author_path": "$.author.email",
    "media_type": "text/markdown"
  },
  "list": {
    "http": {
      "path": ["v1", "pages"],
      "query": { "cursor": { "$value": "cursor" }, "updated_since": { "$value": "since" } }
    },
    "result": "structured",
    "items_path": "$.data",
    "id_path": "$.id",
    "modified_path": "$.updated_at",
    "next_cursor_path": "$.next_cursor",
    "complete": true,
    "changed_since": true
  },
  "removed": { "mode": "listing" }
}
```
