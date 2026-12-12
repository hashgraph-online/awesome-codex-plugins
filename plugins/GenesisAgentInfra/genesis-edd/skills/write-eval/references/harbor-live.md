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

To reach a live dependency, declare it `live` in `checks.json` (full tier)
and open the package yourself: give the calling service, usually `main`, no
network settings so it joins a default network that is not internal. It can
then reach any host the machine can; `eval review` names it in
`open_network`, and you tell the user. Do not rely on `allowlist` or tell the
user it limits anything. Say in `Task.md` how the package is isolated.
Builds happen before sealing applies.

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
