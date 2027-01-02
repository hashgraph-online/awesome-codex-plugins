# Harbor: live dependencies

Read this for a package whose program needs the network or a value from the
machine.

## Network

A package is sealed when nothing in it can reach the outside during a trial.
The CLI reads that from the package's files:

- **No stand-ins:** every service has `network_mode: none` (`eval new`'s
  skeleton). `main` still needs a build or an `environment/Dockerfile`.
- **Stand-ins:** every service joins only networks declared
  `internal: true`; declare `default` internal (`eval plan` does).

Seal in the compose file and keep `network_mode` in `task.toml` at
`public`: `no-network` and `allowlist` there start an egress sidecar that
takes stand-ins off `main`'s network. Not sealed: any other `network_mode`,
a non-internal or external network, a Dockerfile alone with `public`,
`allowlist`, an unreadable file, `include` or `extends`, a verifier with an
environment of its own, a stand-in that reaches the outside.

Live dependencies are declared in `checks.json` (full tier). Network access
requires a separately authorized environment. A calling service such as
`main` with no network settings joins the default network. If that network
is non-internal, the service can reach any host the machine can.
Tell the user which packages `eval review` lists under `open_network`.
Do not rely on `allowlist` or tell the user it limits anything. Say in
`Task.md` how the package is isolated.
Builds happen before sealing applies.

## Live browser pages

For a site the user has already authorized for read-only browsing, the
project can add this field to `.genesis/edd/harness/harness.json`.

```json
{"live_browser":{"library":{"origin":"https://books.example","access":{"via":"test_account","side_effects":"none"}}}}
```

Use `test_account` or `real_service`. Set `desktop: true` on the journey.
For `human browser library`, add this item to the covering stage's `needs`.

```json
{"service":"library","interface":"browser","origin":"https://books.example","route":"GET /books"}
```

For a saved design, use the exact HTTPS origin in the launch contract or
approved project configuration. A proposal without a matching binding
remains pending. Resolve it before package creation. Keep the path in
`route`. Omit the live page from `services` and `lookups`. A simulated API
with the same ID still needs its own binding without `origin` and an entry
in `services`. Its ledger cannot prove browser navigation.

`eval new` records the live dependency. This grants no access and verifies
neither login nor reachability. Generated Compose stays sealed. A browser
running directly in that container cannot reach a live page
(`live_browser_unreachable`). A project that needs direct access requires
a separately authorized environment. The origin alone does not restrict
network traffic.

### Private browser on InstaBox

Use this option only if the runner operator has enabled the site for this
owner and the project's browser adapter already supports the screen
protocol. The kit declares both fields in `harness.json`.

```json
{
  "browser_transport": "genesis-screen-v1",
  "live_browser": {
    "library": {"origin":"https://books.example","access":{"via":"test_account","side_effects":"none"}}
  }
}
```

Keep `desktop: true` and the same page need shown above. All live pages in
the selected case must share one canonical HTTPS DNS origin. Use a dedicated
read-only test account. Omit credentials and browser state. The sealed
package cannot request host variables.

The adapter sends JSON to `POST http://127.0.0.1:19091/v1/action` inside
`main`. The supported actions are `{"action":"observe"}`,
`{"action":"scroll","dy":400}` and `{"action":"click","x":120,"y":80}`.
Each returns a PNG of the approved viewport. Scroll by up to 1200 pixels
in either direction. Click within the viewport. The private browser starts
at the origin. The candidate must navigate to the required page. A route
declaration cannot open it or convert an existing browser driver.
The runner records the private browser directly. That video is the only
`desktop_recording` for the attempt.

`hosted: "requires_session"` means the declaration fits. Follow
[private browser authorization](../../run-eval/references/runs.md#private-browser-authorization)
before running. Report incompatible adapters or unavailable sites as gaps.

Check the adapter's allowed origins, temporary profile and session before
promising a live run. Verify each required starting condition in the
authorized environment. A synthetic seed cannot make a live result exist.
For follow-up events on an item the agent must discover, match the observed
item. If the adapter needs a fixed ID that the environment cannot guarantee,
report the unresolved prerequisite. Never supply the expected choice to the
candidate or infer that a login page means zero results.

## Host variables

A value from the machine enters only as a host variable that `task.toml`
declares and the user allows per command. Never write a value into the
package, the kit or the project.

```toml
# task.toml
[environment.env]
MODEL_API_KEY = "${MODEL_API_KEY:-}"
```

```yaml
# environment/docker-compose.yaml
services:
  main:
    environment:
      MODEL_API_KEY: ${MODEL_API_KEY:-}
```

- Use the name the program reads in production, and give a default (empty
  where nothing fits). Then `eval check` needs no key and no consent.
- Harbor reads `${NAME}` and `${NAME:-default}` as the whole value only.
  Write a literal dollar as `$$`.
- Every variable the compose file or `environment/.env` names counts as
  declared too, except `GENESIS_EDD_REPO`, `GENESIS_EDD_HARNESS`, `HOME` and
  the names Harbor sets. Name a variable in the compose file only under the
  service that needs it; anything in that service can read it.
- `--allow-env NAME[,NAME]` on `eval check` or `run start` passes the named
  ones, `--yes` all declared ones, and `--without-env NAME[,NAME]` on
  `run start` runs without them. Only with the user's consent, given again
  for each command; suggested commands never carry them.
- The result records `host_env`: names allowed, declared, withheld and
  `without`, never values. A program that prints its key leaves it in the
  logs.

| Refusal | Owner | Cause |
| --- | --- | --- |
| `host_env_withheld` | user | a variable without a default, or one Compose requires (`${NAME:?}`, a secret), not allowed; or give it a default |
| `host_env_unset` | user | allowed, but not set on the machine and without a default |
| `host_env_unread` | agent | `${NAME-word}`, which Harbor does not read |
| `host_env_unparsed` | agent | a `task.toml` that is no TOML and holds a `$` |
| `host_env_in_use` | user | a variable Harbor or Docker runs with (`PATH`, `DOCKER_*`, proxies, `SSH_AUTH_SOCK`) that the machine holds |
| `live_env_withheld` | user | `run start` would run a live dependency without a credential its `access` names: the user allows it or names it with `--without-env`; such a run is never a pass |

The CLI starts Harbor in a folder of its own, so a `.env.local` in the
project passes nothing, and leaves out `COMPOSE_ENV_FILES` unless allowed.

## A logged-in browser state

This section applies only to a separately authorized environment that
supports host variables. Never mount a profile for the private InstaBox browser.

A program that drives a site through a logged-in browser takes its login as
a state file the user writes outside the project. Never log in for the user,
and never put the file in an image, the package, the kit or Git. Name its
path with a host variable that has a default, mount it read-only, and record
the name in `access.browser_state`:

```yaml
services:
  main:
    volumes:
      - ${BROWSER_STATE_FILE:-/dev/null}:/run/browser-state.json:ro
```

An expired state, a login wall or a CAPTCHA is no failure of the code: the
check is `blocked:` and counts as `unknown`; the fix is in the access.
