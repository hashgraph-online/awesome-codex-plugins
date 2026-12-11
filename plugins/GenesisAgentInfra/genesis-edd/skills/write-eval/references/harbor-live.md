# Harbor: live dependencies

This part of [harbor.md](harbor.md) is for a package whose program needs the
network or a value from the machine: a model or another service it calls
`live`. A sealed package with stand-ins needs none of it beyond the first
paragraph of "Network".

## Network

A package is sealed when neither the program nor a stand-in can reach the
outside during the trial. Every package must be sealed or declare a `live`
dependency, in both tiers, and the light tier needs every package sealed.
The CLI decides from the package's files, as Harbor 0.27.0 uses them. Harbor
merges the package's compose file after its own and keeps the network
settings written there. A package is sealed in one of two ways:

- **No stand-in services:** every service, usually `main` alone, has
  `network_mode: none`. `eval new` writes this for a new package:

  ```yaml
  # environment/docker-compose.yaml
  services:
    main:
      network_mode: none
  ```

  `main` still needs its image: an `environment/Dockerfile` beside it, or a
  `build` as in the example of [The environment](harbor.md#the-environment).
- **Stand-in services:** every service joins only networks declared
  `internal: true`. A service without `networks` is on `default`, so declare
  `default` internal, as the example of
  [The environment](harbor.md#the-environment) does. Services reach each other
  by name, and nothing reaches the outside.

With a compose file, seal the package there and keep `network_mode` in
`task.toml` at `public`. `no-network` and `allowlist` in `task.toml` make
Harbor start an egress sidecar. That moves every service without network
settings of its own into the sidecar's network, so `main` no longer reaches a
stand-in by name. `no-network` with such stand-ins counts as sealed, with a
warning, and its runs usually end in an execution error. A package with only
a Dockerfile and `no-network` counts as sealed through that sidecar. The
sidecar needs kernel support and has not been checked on a real Harbor yet,
so prefer sealing in the compose file.

These are not sealed:

- a service whose `network_mode` is anything but `none`, such as `host`,
  `bridge` or `service:…`;
- a service on a network that is not internal, or on an external one;
- a package with only a Dockerfile and `public`, the default of earlier
  versions;
- `allowlist`;
- a file that cannot be read or parsed, a `task.toml` that is no TOML
  among them;
- an `include`, or a service that `extends` another;
- a verifier with an environment of its own (`environment_mode` other than
  `"shared"`, or a `[verifier.environment]` table, in `task.toml` or in a
  step's): its containers are made from `tests/`, which is not read.

A stand-in that reaches the outside unseals the package too, because it
could pass requests on for `main`.

A program can reach a live dependency only from a package that is not
sealed, and declaring the dependency opens nothing: the CLI derives no
network setting from `checks.json`. Declare the dependency `live` there; the
change then takes the full tier. Then open the package yourself: keep
`network_mode` in `task.toml` at `public`, and in the compose file give the
service that calls the dependency, usually `main`, no network settings, so
that it joins the default network, which reaches the outside. A package
that declares `live` and still seals `main`, as the template's
`network_mode: none` does, stays sealed: its program cannot reach the
dependency, and nothing below names it.

A package opened that way is on a public network. During a trial its
program can reach any host the machine can reach, not only the dependency
it declares, and Genesis EDD neither limits nor records the hosts a run
calls. `eval review` says so to the user: the run plan under `must_show`
names every package whose files read as not sealed in `open_network`, with
what the CLI read that leaves each open, which is also in `tier.reasons`.
The open part may be another service than `main`, or something the CLI
could not read, so the message says that the package can reach any host and
claims nothing of `main` it did not read. Say it to the user in your own
words before they confirm.

`allowlist` with `allowed_hosts` in `task.toml` is Harbor's way to narrow
that, through the same egress sidecar as `no-network`. It has not been
checked on a real Harbor with these packages, so do not rely on it and do
not tell the user that it limits a package. The CLI counts a package with
`allowlist` as not sealed, checks nothing of the list, and names the package
in `open_network.allowlist`. The address of a model API is often known only
from a variable on the user's machine, which is not yours to read to fill
such a list.

Say in `Task.md` how the package is isolated. Sealing governs the trial
only: images are pulled and built before it applies, so a build can still
download dependencies.

## Host variables

A package takes a value from the machine, such as the key and the address
of a model its program calls, only as a host variable: its `task.toml`
declares the name, and the user allows it for each command that should pass
it. No value is ever written into the package, the kit or the project.

```toml
# task.toml
[environment.env]
MODEL_API_KEY = "${MODEL_API_KEY:-}"
MODEL_API_URL = "${MODEL_API_URL:-}"
```

```yaml
# environment/docker-compose.yaml
services:
  main:
    build:
      context: ${GENESIS_EDD_REPO}
      dockerfile: .genesis/edd/harness/environment/Dockerfile
    environment:
      MODEL_API_KEY: ${MODEL_API_KEY:-}
      MODEL_API_URL: ${MODEL_API_URL:-}
```

- **Declare each variable in an env table of `task.toml`**, under the name
  the program reads in production. Harbor resolves a value there only when
  the template is the whole of it, and reads `${NAME}` and
  `${NAME:-default}` only. It takes Compose's `${NAME-word}` for a variable
  named `NAME-word`, which the CLI refuses whatever is allowed
  (`host_env_unread`).
- **What counts as declared.** The CLI reads `task.toml` as TOML, as Harbor
  does, and takes for declared exactly what Harbor resolves from the host:
  a whole-value template in `[environment.env]`, in `[verifier.env]`, in the
  env table of a verifier's own environment, or in those of a step, and
  each template in a header of an MCP server under `[environment]`. A name
  in a comment, or in a table Harbor does not hand the evaluated agent,
  such as `[solution.env]`, declares nothing: it is neither withheld nor
  recorded, and no run is refused for it. Neither does a name inside a
  longer text of `[verifier.env]`, which Harbor hands the verifier's
  command as it stands. A `task.toml` that cannot be read as TOML and holds
  a `$` is refused before anything starts (`host_env_unparsed`), since
  what it asks for is not known.
- **A longer text in `[environment.env]` is filled by Compose.** Harbor
  writes every value of that table, and of the env table of a verifier's
  own environment, into a Compose file of its own as it stands, and
  Compose fills the variables it finds there. So `"Bearer ${NAME}"`
  declares `NAME` although Harbor resolves nothing in it, and so does a
  name in the default of a whole-value template (`"${A:-$NAME}"`), which
  Compose fills when `A` is left out. Both are recorded under `task.toml`.
  Write a dollar sign that is meant as text as `$$`.
- **What the compose file names counts too.** Harbor runs Compose with its
  own environment, and Compose fills from it every variable the package's
  `environment/docker-compose.yaml` names, whatever `task.toml` declares.
  So the CLI takes each of those names for declared by the package as well:
  `$NAME`, `${NAME}` and its forms, also inside the braces of another
  variable; a name alone in a service's `environment` (`- NAME`, or
  `NAME:` with no value) or among its build `args`; a config or a secret
  filled from the environment; and the values and bare names of an env
  file a service reads. A name in a YAML comment and one after `$$` name
  nothing. Not among them are `GENESIS_EDD_REPO`, `GENESIS_EDD_HARNESS`,
  `HOME`, the names Harbor and Compose set themselves (`CONTEXT_DIR`,
  `MAIN_IMAGE_NAME`, `COMPOSE_PROJECT_NAME`, and `CPUS`, `MEMORY` and
  `PREBUILT_IMAGE_NAME` when `task.toml` gives them), and a name
  `task.toml` gives Compose a value for under `[environment.env]`: Harbor
  hands Compose that value over the host's, so the two files above declare
  `MODEL_API_KEY` once, in `task.toml`. A name the compose file alone
  declares is withheld and recorded like any other. Left out, it reads as
  unset to Compose: `${NAME:-default}` takes the default, a plain
  `${NAME}` is empty, a name alone is not set in the container, and
  nothing is refused.
- **The other files Compose fills count the same way.** The `.env` of
  `environment/`: Compose reads it for the variables the host does not
  hold, and fills its values from the host, so `TOKEN=${NAME}` there
  declares `NAME`. An env file whose path names a host variable is read as
  Compose reads it when that variable is left out, with the path's
  default. The compose files the package's own takes in with `include` or
  `extends`, a file of the kit among them, are read too, and recorded
  under the file that takes them in; a path the CLI cannot resolve is not
  followed, so write none that rests on a host variable without a
  default. A verifier with an environment of its own is built by a Compose
  call of its own: from `tests/` (a step's `tests/` for a step) when that
  folder holds a `Dockerfile` or a `docker-compose.yaml`, else from
  `environment/`, and with the environment table of that verifier. The
  `docker-compose.yaml` and `.env` of that folder count, and a name
  `[environment.env]` gives a value for is a host variable to that call
  unless the verifier's own table gives it too.
- **What Compose stops for is refused first.** Compose stops when a
  variable named as `${NAME:?message}` is not set or is empty, when one
  named as `${NAME?message}` is not set, and when one that fills a secret
  or a config a service mounts is not set. The CLI refuses such a run
  before anything starts, as it does for a `task.toml` variable without a
  default: `host_env_withheld` when the user did not allow the variable,
  `host_env_unset` when they did and the machine does not hold it, or
  holds it empty under `${NAME:?message}`. It reads the forms as Compose
  takes them: one inside a branch Compose does not reach, such as
  `${FEATURE:+${KEY:?message}}` with `FEATURE` left out, stops nothing,
  and a name the `.env` of the folder gives a value is set by it.
- **A variable Harbor and Docker run with themselves.** A variable that is
  not allowed is left out of Harbor's whole environment, the one it starts
  Docker and Compose with. Without `PATH` it finds neither, and without
  `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_CONFIG`, `DOCKER_CERT_PATH`,
  `DOCKER_TLS_VERIFY`, `SSH_AUTH_SOCK` or a proxy variable (`HTTP_PROXY`,
  `HTTPS_PROXY`, `NO_PROXY`, `ALL_PROXY`, in either case) they would not
  run as they do for the rest of the command. So a package that declares
  one of these that the machine holds is refused until the user allows it
  (`host_env_in_use`), and never run with it passed unasked. A compose file
  that sets a container's `PATH` from `${PATH}` asks for the machine's:
  set a container's `PATH` in its image. Two more behave in their own way.
  Genesis gives Harbor a `PYTHONPATH` with the modules a run loads and,
  after them, the entries the command was given; with `PYTHONPATH` left
  out, those entries are left out and a file that names it reads the
  modules alone. And Compose sets `PWD` to the package's `environment/`
  folder when it is left out, so a file that names it reads that folder.
- **Name it under `environment` of the service that needs it.** Harbor
  hands Compose the value it resolved, so `${MODEL_API_KEY:-}` in the
  compose file takes it. Whatever runs in that service can read it, the
  program under test included.
- **Give it a default**, an empty one where nothing else fits. A variable
  the user did not allow is left out of Harbor's environment and takes its
  default, and the proof or the run goes on. `eval check` then needs no key
  and no consent: a fixture and the probe run in the program's place, and
  neither calls the dependency. Declared as `${NAME}`, with no default,
  Harbor could not resolve a variable that is left out, so `eval check` and
  `run start` refuse before anything starts (`host_env_withheld`, which
  names the variables and their packages): the user allows it, or the
  package gives it a default. Give the default before the checks are
  confirmed. Inside a loop it changes a package the loop holds fixed and
  ends the loop, so there the refusal is the user's and the way on is
  their allowance. The default lets `eval check` go on without the key. Its
  result names each package with a live dependency in
  `live_not_contacted`: the check ran the fixtures, not the program, so the
  program did not call the dependency, and whether the credentials reach
  it shows only in a run. A run without the key is refused (below).
- **The user allows it, command by command.** `--allow-env NAME[,NAME]` on
  `run start` or `eval check` passes the variables named, and `--yes` every
  declared one. `--without-env NAME[,NAME]` on `run start` says the user
  chose to run without the variables named. It is refused with `--yes`, and
  for a name `--allow-env` gives too. The allowance is not kept: the
  baseline, each run of a loop and each trial that should call the
  dependency is given it again. A command the CLI suggests never carries
  any of the three. Its `host_env` names the variables the packages
  declare, and you add only what the user allowed.
- **A run that would leave the key out is refused.** `run start` refuses a
  run in which a package with a live dependency would go without a
  credential it needs (`live_env_withheld`, the user's, which names the
  variables and their packages). Nothing is built, recorded or counted.
  When every live dependency of the package has `access`, its credentials
  are the names in `access.credentials` and `access.browser_state`;
  otherwise they are every host variable the package declares. One is
  missing when the user did not allow it, when the package does not
  declare it (`undeclared`), or when `access` names it and it is allowed
  but empty or not set on the machine (`unset`). The user allows the
  variable, or says to run without it with `--without-env`, which the run
  records under `host_env.without`. Such a run warns with the package and
  the names and keeps them as `live_withheld`. In a head run or a trial, a
  check of that package that fails is recorded as blocked, not as a failure
  of the code. It is never a pass, and `loop accept` refuses it. A run plan that rests on such a baseline
  repeats it (`run_plan.live_withheld`). Without `access`, the CLI cannot
  tell which variable the dependency needs. Ask the user before the first
  run that needs the key, not after it.
- **What is recorded.** The run's `run.json` and the result of `eval check`
  give `host_env`: `mode`, the declared variables the user allowed
  (`names`), those `declared` and those `withheld`, for a run `without`,
  the variables the user chose to run without, when there are any, and
  `declared_in`,
  which says for each declared name where the package names it, as paths
  from its folder: `task.toml`, `environment/docker-compose.yaml`,
  `environment/.env`, and the `docker-compose.yaml` or `.env` of the
  `tests/` folder a verifier of its own is built from. `names` says what was
  allowed, not what the machine held: an allowed variable that is not set
  takes its default and is still listed. The CLI records names and no
  value. What the program prints is kept with the trial, so a program that
  prints its key leaves it in the run's logs.
- **A variable the machine does not hold.** One the user allowed that is
  not set in the shell the command runs in takes its default too. Without
  a default Harbor would stop before any trial, so `eval check` and
  `run start` refuse before anything starts (`host_env_unset`, the user's,
  which names the variables and their packages): nothing is recorded or
  counted, and the user sets the variable.
- **Declare in `task.toml` what the program needs from the host.** A name
  only the compose file takes from the host is withheld and recorded too,
  but `task.toml` is where a reader looks for what a package asks of the
  machine, and where Harbor resolves the value once for every container.
  Keep a name out of the compose file unless a service needs it.

Harbor would ask before a run whose packages declare host variables. The CLI
tells it not to, since every variable the user did not allow is already
left out. Harbor also loads a `.env.local` from the folder it is started in,
so the CLI starts every Harbor call in a folder it made for that call, among
the change's records or in a temporary folder, and never where the command
was given: a `.env.local` in the project root, or in any folder the CLI is
called from, passes nothing. Compose in turn takes variables from the files
`COMPOSE_ENV_FILES` names, in place of the `.env` of the package's folder,
so the CLI starts Harbor without that variable unless the user allows it by
name (`--allow-env COMPOSE_ENV_FILES`): a file of the machine's hands a
package nothing unasked.


## A logged-in browser state

A program that drives a site through a logged-in browser, such as one that
uses Playwright, takes its login as a state file (`storageState`). The user
logs in and writes that file themselves, outside the project. Never log in
for the user, and never put the file in the image, the package, the kit or
Git. Name its path with a host variable that has a default, and mount it
read-only into the service that needs it:

```yaml
# environment/docker-compose.yaml
services:
  main:
    volumes:
      - ${BROWSER_STATE_FILE:-/dev/null}:/run/browser-state.json:ro
```

Declare the variable in `task.toml` like any other, and record its name in
`access.browser_state` ([environment.md](environment.md#how-a-live-dependency-is-reached)).
A run then needs the user's allowance for it, as for a key. The CLI does
not read the state file, so the package's build identity does not cover it.

A state file expires, and a site may show a login wall or a CAPTCHA to a
script. Neither is a failure of the code. The verifier marks such a check
blocked: its evidence starts with `blocked:` and the cause. A blocked check
counts as `unknown`, whatever result it carries, and the fix is in the
access, not the code.
