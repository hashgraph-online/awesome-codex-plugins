# Building the environment

Build the smallest resettable world the journey needs. Keep the program's
code and interfaces as production has them; replace the service or data
behind an interface. Implement only the operations, records and errors the
journey uses, and no service the Spec does not need. The Genesis Map copy
(`openspec/changes/<change>/business-map.json`) and the handoff's `impact`
show what the journey touches.

## Stand-in services

Each outside HTTP service the program calls is a stand-in run by the shipped
`standin.py`.

**Prepared services.** When `runtime.services` lists mocks, use the pinned
configs, image and variable names from [prepare](../../agent-spec/references/prepare.md#select-local-mock-services).
`eval plan` renders the selected services, including startup-only dependencies.
Keep their Compose file and provider code intact. The generated seed file
contains the initial collections and any supported scheduled events.
Never change routes, headers or protocols in a seed. Return missing capabilities
to the coordinator. A local probe uses the same providers without these seeds.
PostgreSQL, Redis, a fixed chat stub and named host inputs use
[`runtime.dependencies`](../../agent-spec/references/prepare.md#declare-other-runtime-dependencies),
not stand-in configurations or service ledgers. Do not create seeds for them.

#### Scheduled Slack replies

In a local Docker journey with a recorder and Slack, the world author can add
human replies to a thread created during the run. Use `parts/world.json`.

```json
{
  "seed": {"slack": {"channels": [{"id":"C1"}], "users": [{"id":"U1"}], "messages": []}},
  "events": {"slack": [
    {"type":"thread_reply", "parentRecord":1, "afterRecord":1,
     "channel":"C1", "user":"U1", "text":"approved", "ts":"1800000000.000001"}
  ]}
}
```

Use an active human user and a seeded channel. Set `ts` to the logical time of
the reply, in increasing `seconds.microseconds` order. Order events by
`1 <= parentRecord <= afterRecord < number of calls`. The recorder releases the
reply after `afterRecord` completes, even if the client never reads the thread.
The mock takes the parent timestamp from the sole successful top-level
`chat.postMessage` in that channel during `parentRecord`. A missing, deleted
or ambiguous parent receives no reply. `behavior.json` records the outcome
under `external_events.slack`. Check the actual thread read separately in the
request ledger. External replies never count as application requests.
These events are available only with the local recorder and Slack mock.

**Legacy and custom kits without prepared services:**

- Config: `.genesis/edd/harness/standins/<svc>.json`, exactly one per real
  service; the file name is the Compose service name. `eval plan` copies it
  from the shipped library when the library has the service. The format
  (collections, routes, actions, `when`, `sequence`, `headers`) is in the
  docstring of [assets/standin.py](../assets/standin.py). Reuse a config;
  add the routes and collections the journey needs; never rewrite or remove
  what is there. What differs between scenarios goes in a package's seed.
- A service `kit_missing` names: write its config as the library's are.
  Route paths and methods follow the service's public protocol, under the
  base URL the launch contract's variable gives (say which in a top-level
  `"note"`); 2 or 3 sample items per collection show the real fields; and
  `operations` give each common write and read as a recipe
  ([checks.md](checks.md#recipes)) whose `rule` accepts every form the
  protocol allows. Before `eval plan` again, start it with `standin.py` and
  send each operation's `request`.
- The program reaches it at `<SVC>_URL` (`http://<svc>:8080`) with
  `<SVC>_TOKEN` (`genesis-test-<svc>`); have the config's `headers` require
  that token. When the launch contract names the variables, set `url_env`
  and `token_env` in the config to those names.
- `standin_image` in the kit's `harness.json`: a local image with `python3`,
  named by digest, from `docker image ls --digests`. An image that is not
  local is pulled first, which can take many minutes.
- Seed data for one package: `environment/standins/<svc>.json`, same format,
  merged after the kit config. `eval sync` writes it from the workers'
  parts.
- `eval plan` writes the compose file. Evidence lands on a volume `main`
  reads only: `/evidence/services/<svc>.jsonl` (one record per request),
  `<svc>.initial.json` and `<svc>.state.json` (collections at start and
  now), and `/evidence/replies/NNNN.json` (the program's replies, written by
  `record.py`).

A stand-in answers as the real service would:

- by the request: another query, filter or date range gets other data;
- with the real service's failures in their real form, such as an error
  status, an empty page, a login wall or a rate limit;
- with raw data only, never the work a line is about: when a line says the
  program finds or chooses something, the stand-in serves what it searches;
- storing what the real service stores: a create or update route's
  `complete` fills an item from a related one, such as a select option set
  by id or by name, or a property addressed by its id (the docstring of
  `standin.py`).

A service that is not HTTP, such as a database or a queue, needs a Compose
service of its own: add it to the compose file `eval plan` wrote and delete
its first line, `# written by eval plan`, so `eval plan` keeps the file.
[harbor.md](harbor.md#the-environment) gives the rules for such a file.

## Service library

`eval plan` copies the shipped configs in
[assets/standins/](../assets/standins/) into the kit. Each follows the
service's public API (paths, methods, request and answer shapes, id forms),
requires the test token in every form the official SDKs send it, and holds
sample items with the real fields. Its `note` says what `url_env` stands for;
fields named `genesis_*` are the stand-in's own.

| Service | `url_env` stands for | Variables | Operations |
| --- | --- | --- | --- |
| slack | `https://slack.com/api` | `SLACK_URL`, `SLACK_BOT_TOKEN` | post_message, reply_in_thread, send_dm, post_ephemeral, schedule_message, update_message, delete_message, add_reaction, set_topic; read_history, read_thread, list_channels, get_user |
| notion | `https://api.notion.com` | `NOTION_URL`, `NOTION_TOKEN` | set_option, set_property, set_date, set_text, add_tag, create_page, archive_page, append_blocks, add_comment; query_database, get_page, read_blocks, search |
| github | `https://api.github.com` | `GITHUB_API_URL`, `GITHUB_TOKEN` | create_issue, comment, close_issue, add_label, remove_label, assign, create_pull_request, review_pull_request, request_reviewers, merge_pull_request, commit_file; list_issues, get_issue, read_comments, list_pulls, get_pull, search_issues, read_file |
| gmail | `https://gmail.googleapis.com` | `GMAIL_URL`, `GMAIL_TOKEN` | send_email, reply_in_thread, create_draft, send_draft, add_label, remove_label, trash; list_messages, get_message, get_thread |
| x | `https://api.x.com` | `X_URL`, `X_TOKEN` | post, reply, quote, delete_post, like, repost, follow, send_dm; search_recent, read_mentions, read_dms, get_user |
| reddit | `https://oauth.reddit.com` and its token endpoint | `REDDIT_URL`, `REDDIT_TOKEN` | submit_post, comment, send_message, edit, delete, vote, mark_read; read_subreddit, read_inbox |
| linkedin | `https://api.linkedin.com` | `LINKEDIN_URL`, `LINKEDIN_TOKEN` | create_post, delete_post, comment, react, send_message; get_profile, list_posts |
| web | the site's root | `WEB_URL` (no token) | fetch_page, submit_form; fetch_any |

The variables are defaults: when the launch contract names others, change
`url_env` and `token_env` in the kit copy. Operations are recipes
([checks.md](checks.md#recipes)); reads come after the semicolon and serve
`happened` and `order`. A recipe's `rule` states the effect and accepts every
form the protocol allows: a JSON or a form body, an id with or without
dashes, a channel by id or by name, owner and repository in any case. In a
`request`, `body` is sent as JSON, `form` form-encoded and `query` as the
query string, and `{"$base64url": "text"}` becomes that text in base64url
(Gmail's `raw`). Placeholders are filled in keys too
(`body.properties.{property}.select`).

Forms no recipe covers, so a line that needs one gets a hand-written rule
or a note in `Task.md`: GitHub GraphQL (the gh CLI) and labels or
assignees set by PATCHing the issue; a Gmail draft sent with drafts.send
(send_draft, not send_email); a Notion property addressed by its property
id; X requests signed with OAuth 1.0a; the text of a LinkedIn ugcPosts post;
a Slack token passed in the body. A program that fetches several sites by
absolute URL needs one web stand-in per site.

## Read-only Web Replay

Use this when the requirement permits a frozen source and the application can use the supplied `WEB_REPLAY_URL`. A live site, login, final purchase, changing search results or server-side mutation needs its own supported binding. Never switch a live requirement to replay after a failed visit. If the required site is hardcoded or the action depends on JavaScript, report the missing capability. Do not author replacement pages, rewrite the candidate, or claim authenticated access.

### Find an existing snapshot first

The local cache defaults to `~/.cache/genesis-edd/web-replay`. Each entry is immutable and named by its SHA-256. Pass `--cache DIR` to use a separate directory. Use the exact approved origin and digest and inspect all required paths. Use an authenticated Genesis Cloud session for an operator-approved shared snapshot. The private registry does not receive the case, arbitrary URLs or personal snapshots. A local hit makes no network call.

```sh
edd replay find --origin https://docs.example --path /help --path '/guide?topic=storage'
edd replay fetch --origin https://docs.example --digest "$DIGEST"
edd replay inspect --origin https://docs.example --digest "$DIGEST" --path /help --path '/guide?topic=storage'
```

Repeat `--path` for every required page. Each result must contain all exact targets in a single snapshot. Never combine partial captures or silently pick a newer digest for a frozen case. Omit the paths to list snapshots for that origin.

Check the first navigation before authoring the case. If the snapshot has no `/`, opening the base URL alone returns 404. Verify that the adapter knows the public starting path, or supply the starting path in the caller's normal input when the task allows it. If neither is possible, report the missing entry point. Never insert a redirect, the destination the agent must discover or the expected result.

### Capture once when authorized

For approved public HTML only, give each exact path. The local client performs anonymous HTTPS GETs without redirects or subresource fetching. Keep account pages, nonpublic data, access URLs and signed parameters out. The operator must have permission to store and use the content. The checks for sensitive data are incomplete. Review the source and generated copy before sharing or committing it. Capture never publishes anything.

```sh
edd replay capture --approved --origin https://docs.example --path /help --path '/guide?topic=storage'
```

For an already authorized local export, use `edd replay capture --approved --input pages.json`. Its input is a JSON object with `origin` and a `pages` array of `{"path":"/help","html":"…"}` objects. Choose one lowercase HTTPS DNS origin without a port. The result includes `digest`, `origin` and `paths`. A capture holds up to 64 pages and 384 KiB of sanitized content. Only supported semantic elements, text and links among captured pages survive. Scripts, style sheets, images, forms and uncaptured destinations do not run. Rendering and visibility may change. Inspect the recorded page before relying on it. Every page carries a visible Web Replay label. Never use a replay as proof of production layout or interaction fidelity.

### Bind the reviewed version

In the raw shared case, list `web-replay` in `services`, set `desktop` to true, and set `web_replay` to `{"origin":"https://docs.example","digest":"<64 lowercase hex characters>"}`. Use a stage need like `{"service":"web-replay","interface":"browser","route":"GET /guide"}` without a live origin. Include each query-specific request in `lookups`, for example `{"service":"web-replay","method":"GET","target":"/guide?topic=storage","record":1}`. Bind unqueried paths too. Missing pages fail closed. Query order, encoding and trailing slashes matter.

Save the design and check it with `edd eval environment NAME` using the same cache. This still asks for a backend. The optional `--origin` and `--replay` arguments can only confirm the saved pin. After `eval new` and `eval plan`, create the initial world using the same approved digest.

```sh
edd replay prepare --origin https://docs.example --digest "$DIGEST" --world .genesis/edd/NAME/evals/journey/parts/world.json
edd eval lint-part NAME --part world
```

Use `--base FILE` for a separate starting world containing other services. The output must be a new file. Keep the pin and pages together. Sync and validate as usual. The package contains the data for offline checks and isolated serving in Docker or the VM. No registry access is required at run time. Validation rechecks the package against the journey pin and shipped service definition. Replacing a page requires reviewing a new digest.

For each required page, include a successful `effect` in a gating check on every passing branch. Use the stage's `record`, the exact path and the complete query in `where.target`. The request and response must both fall within that invocation.

```json
{"type":"effect","service":"web-replay","record":1,"method":"GET","path":"/guide","where":{"target":"/guide?topic=storage"}}
```

HTML cannot satisfy a structured `read` rule. Check the selected item and business outcome independently. HTTP 200 establishes that the request succeeded. A lookup only tests availability. Keep the continuous recording for any human browser check.


## Each dependency: live, frozen or simulated

Record each in `dependencies` in `checks.json`; `eval plan` writes the
stand-ins into `PROJECT.md`. The user sees them before confirming.

| Mode | Use when | In the package |
| --- | --- | --- |
| `simulated` | the journey writes, fails, checks permissions or time, or state must reset | a stand-in on the internal network |
| `frozen` | content must be identical every run: a corpus, search results, a repository revision | data baked into the image or served by a stand-in |
| `live` | read-only, safe, hard to reproduce, and the result depends on it, such as a model call | `access`, host variables with defaults, an open network ([harbor-live.md](harbor-live.md)) |

An eval never writes to production. A live dependency takes the change to
the full tier. When the kit's `harness.json` names a model, declare it `live`
in every package that calls it.

## How a live dependency is reached

Ask the user before the first `eval check`, and record the answer in
`access`:

```json
{ "name": "chat-api", "mode": "live",
  "access": { "via": "test_account", "credentials": ["CHAT_API_TOKEN"], "browser_state": null,
              "side_effects": "posts to one channel of a test workspace, deleted after each run", "terms": null } }
```

- `via`: `real_service` or `test_account` (prefer it) for `live`;
  `recorded` or `stand_in` for `frozen`; `stand_in` for `simulated`.
- `credentials`: the host variables that carry its keys. Declare each in
  `task.toml` as `NAME = "${NAME:-}"`
  ([harbor-live.md](harbor-live.md#host-variables)).
- `browser_state`: the host variable holding the path of a logged-in browser
  state file, or `null`
  ([harbor-live.md](harbor-live.md#a-logged-in-browser-state)).
- `side_effects`: what a run may change there; `none` for read-only.
- `terms`: what the service's terms say of automated access, when that is a
  risk. Tell the user and offer the official API or a stand-in.

Write `access` before `eval check`: it changes the package's digests. A step
that needs a person (a two-factor code, an email link, a CAPTCHA) cannot
happen in a run; replace it with a stand-in and say so in `Task.md`.

## Sealed unless live

A package is sealed when nothing in it reaches the outside during a trial:
`network_mode: none` without stand-ins, an internal network with them
([harbor-live.md](harbor-live.md#network)). A package that can reach the
network must declare a `live` dependency (`network_undeclared`), and can
then reach any host; tell the user.

- A stand-in may replace a model when the journey tests the code around it;
  the dependency is then `simulated`, and the user hears that the model's
  answers are not tested.
- When the result depends on the model's reply, a prompt or the model
  configuration, the model is `live`. A prompt change is never tested with a
  scripted model.
- Say in `PROJECT.md` when the program has an offline fallback branch.
- Replace time, random numbers and concurrency with fixed stand-ins where
  the journey depends on them.

## Keep hidden evidence hidden

The program sees state only through its normal interface; the verifier reads
`/evidence` through a path the program cannot write. Nothing under `tests/`,
`solution/` or `.genesis/edd`, and no expected result, reaches the program's
image or workspace (`expected_results_exposed`). Each run starts from a fresh
container and the same seeded state.

The approach to environments and verifiers here is adapted from the
MIT-licensed `langchain-eval-engineering` skill,
https://github.com/langchain-ai/langchain-skills.

## Recording the candidate display

For an authorized [private browser on InstaBox](harbor-live.md#private-browser-on-instabox),
the runner records that browser directly. The following X11 setup applies
to programs that use their own display.

A shared case with `"desktop": true` captures the actual Linux X11 display in one continuous MP4 around the evaluated agent's run. The generated Compose supplies `DISPLAY=:99`. A project-owned Compose file must supply a local DISPLAY. Prepare the kit image once with Xvfb, ffmpeg (X11 input and libx264), ffprobe and the browser the public launch contract uses. Use a headed browser on that display. The recorder attaches to an existing display or starts Xvfb before the adapter's setup. It never navigates, clicks, calls a service or draws a view for the candidate.

Put the reachable source in the simulated world; name a needed stand-in explicitly in the case's `services` when the Spec marks the result human. Preserve the actual links and business identity from discovery to the destination. Use the application's real interface when required. A rendered log, an unrelated website or a fixture recording cannot prove that the candidate acted on the source. `run start --result` returns each completed capture as `trials[].desktop_recording`. If the actual program uses APIs without interacting with the browser, report that finding alongside the service receipts. Fixture proofs and timing runs for package authoring do not record a candidate.

When the adapter sends each nonempty instruction line verbatim as one invocation’s stdin, declare `"stdin_mode": "lines"` in harness.json. Generated fixtures then use those exact inputs and invocation order. Reply and read selectors must identify actual invocations by number or stdin. For an adapter that transforms its inputs, use its own public contract.

A get/list route can return related records from the same service. On a books route, `"related":{"collection":"authors","from":"author_id","key":"id"}` lets an envelope use `"authors":"{related}"`. Set `when` on the route if the client must request expansion. The read verifier checks the primary collection separately from expanded records. A list can project each returned item with `each` and `{item.field}`.

## Missing HTTP service

Distinguish catalog access failure from an absent service or unsupported
operation. Report affected stages and outcomes. Never replace a pinned provider,
use a live endpoint or omit a check. For a project HTTP mock, reuse an existing
verified config first. Otherwise derive only from the application's documented
API, not the expected eval answers. For simple collection routes, exercise the
contract locally without any network access:

`python3 -I -B <write-eval>/scripts/check-standin.py contract.json --out crm.json`

```json
{"service":"crm","collections":{"contacts":[{"id":"c1"}]},
 "routes":[{"method":"GET","path":"/contacts/{id}","action":"get","collection":"contacts"}],
 "probes":[{"route":1,"path":"/contacts/c1","status":200,"response":{"id":"c1"}}]}
```

Use synthetic data. Include a positive example per route and negative cases,
including reads after writes when relevant. The new file is a draft, not an
installed service. Verify each required behavior before copying it into a custom
kit. Label it a project stand-in in the report. Re-run stage preflight. Cloud
supports eligible mixed kits, not custom-only services. A mock is not a fallback
when official coverage was required.
