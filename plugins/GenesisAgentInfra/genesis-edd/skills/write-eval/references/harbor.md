# Harbor, as these packages use it

Harbor runs one package as one trial in local Docker. The CLI starts every
trial: `eval check` for proofs, and `run start` for trials, baselines and
loop runs, each recorded. What follows was checked with Harbor 0.27.0. For
anything else, `harbor run --help` on this machine is the contract.

This file covers the standard case: a sealed package with stand-ins. A
package with a live dependency also needs [harbor-live.md](harbor-live.md),
and [harbor-images.md](harbor-images.md) says how images are built and what
makes a build differ on the same code.

## What happens in a trial

1. Harbor builds and starts the environment: `environment/Dockerfile`, or
   `environment/docker-compose.yaml` with a service named `main`.
2. It calls the agent: `setup`, then `run` with the text of `instruction.md`.
3. After the agent returns, it uploads `tests/` to `/tests` in `main` and runs
   `/tests/test.sh` there. Nothing under `tests/` exists in the container
   before that, so the agent cannot read it.
4. It reads `/logs/verifier/reward.json`. Everything the verifier writes under
   `/logs/verifier/` is kept with the trial.
5. It stops and removes the containers. The CLI hands Harbor a Compose file
   of its own after the package's, which sets `stop_grace_period: 0s` on
   `main` and on every other service the package's compose file declares.
   A container is then killed as soon as it is told to stop, where Docker
   would otherwise wait ten seconds for a process that ignores the signal. A
   service that needs time to shut down sets its own `stop_grace_period` in
   the package's compose file, and keeps it.

A package with steps repeats steps 2 and 3 for each step that `task.toml`
declares. The agent runs with that step's `instruction.md`, then Harbor lays
the step's `tests/` over `tests/` and runs that step's `test.sh`. Harbor
keeps what each step's verifier wrote under `steps/<step>/verifier/` of the
trial. EDD reads each check only from the step its `at` names, and compares
each step's reward with the gating checks at that step.

The verifier runs in `main`, so it sees what the agent left there and reaches
the other services by name. Harbor runs its own commands with `bash`, so use
a base image that has it.

## The environment

Two variables are set for every trial, and Harbor passes them to Compose:

| Variable | Is |
| --- | --- |
| `GENESIS_EDD_REPO` | the project root, or the rebuilt start code for a run `--at-start` |
| `GENESIS_EDD_HARNESS` | the project kit, `.genesis/edd/harness` |

A package must be identical before and after a change, or two runs cannot be
compared. So the application is never copied into a package. Build the image
from the project as it is when the trial starts, and take shared files from
the kit:

```yaml
# environment/docker-compose.yaml
services:
  main:
    build:
      context: ${GENESIS_EDD_REPO}
      dockerfile: .genesis/edd/harness/environment/Dockerfile
    environment:
      NOTIFY_API_URL: http://api:8080
    depends_on:
      api:
        condition: service_healthy
  api:
    image: python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
    configs:
      - source: simulator
        target: /opt/simulator.py
    command: ["python", "/opt/simulator.py", "503"]
    healthcheck:
      test: ["CMD", "python", "-c", "from urllib.request import urlopen; urlopen('http://localhost:8080/health').close()"]
      interval: 1s
      retries: 20

configs:
  simulator:
    file: ${GENESIS_EDD_HARNESS}/environment/simulator.py
networks:
  default:
    internal: true
```

- Add `.genesis` to the project's `.dockerignore`. Without it, a build from
  the project root puts every package's expected results into the image.
  Add only that line, and create the file with just that line when there is
  none. The line keeps `.genesis` out only while no later line that starts
  with `!` takes a path under it back in, however that path is written
  (`!app/../.genesis/edd` is one), and a Dockerfile with an ignore
  file of its own (`<Dockerfile name>.dockerignore` beside it, which
  BuildKit reads in place of the project's) needs the line there too:
  `eval validate` reports either as `expected_results_exposed`, and
  likewise a build from the project root whose Dockerfile it cannot find
  because the path names a variable it does not resolve. Other
  exclusions change every Docker build of the project, so they are the
  user's call. Tell the user of one of them: a Dockerfile that copies the
  whole project root (`COPY . ...`) also copies `.git` unless
  `.dockerignore` leaves it out, and every commit, `git add` or refresh of
  Git's index then gives the image another ID while the code is the same,
  so `run start --affected` runs the package again (`build_changed`). A
  `.git` line avoids that, and adding it is the user's decision. The file
  decides what enters the image, so it counts as application code. When
  the packages build from the project root, add the `.genesis` line before
  `spec new`. Added later, it makes the baseline run on other code than
  `spec new` recorded, and `eval review` lists that for the user
  (`code_changed_before_baseline`). Tell the user before the baseline.
- Reach the project only through `${GENESIS_EDD_REPO}`. A baseline on the
  rebuilt start code points that variable at the rebuilt code. A path of your
  own into the project would read the working directory instead, and
  `run start --at-start` refuses it (`working_tree_read`). Do not set
  `GENESIS_EDD_REPO`, `GENESIS_EDD_HARNESS` or `HOME` under
  `[environment.env]` in `task.toml`: Harbor hands Compose that value in
  place of the one the CLI passes, so a path that names the variable is one
  the CLI cannot resolve, which `eval validate` reports for a build context
  or a mount.
- Give each stand-in a healthcheck, and let `main` wait for
  `service_healthy`.
- Name the image of a stand-in that is not built by digest
  (`name:tag@sha256:...`), as `api` above: an image named by tag alone keeps
  the package's build identity from deciding (`image_unpinned`, see
  [Images](harbor-images.md)), and `run start --affected` then always runs the
  package.
- Keep everything inside the package's own Compose project. Packages run at
  the same time, each in a project of its own, and a package runs alone when
  its compose file publishes host ports, sets `container_name`, gives
  `main` or a service it builds a fixed image name, uses the host's network
  or that of a container named outside the package, gives a volume or a
  network a fixed name or takes an external one, or mounts a host path
  writable. Services reach each other by name without any of these.
- Keep the evidence where the agent cannot change it: in the stand-in
  service, on a volume that `main` mounts read-only, or, for the program's
  reply, in a directory of `main` only root can use, written by a recorder
  (see [The adapter](#the-adapter)).

`eval validate` reports `expected_results_exposed` for any environment file,
the package's or the kit's, that could hand the program, or a stand-in that
could pass it on, what decides its result:

- a build context, an additional build context, a bind mount, a config or a
  secret that holds the project root or a folder above it, or that reaches
  `.genesis/edd` or a `checks.json`. A mount of the project root is never
  filtered by `.dockerignore`.
- the host's Docker socket, mounted or handed over with `use_api_socket`;
- a COPY that takes `.genesis/edd` or the kit's `verifier/` into an image;
- a path given by a variable it cannot resolve;
- an `include` or `extends` whose files it does not read;
- text that names `checks.json`, `../tests` or `../solution`.

## Network

A package is sealed when neither the program nor a stand-in can reach the
outside during the trial. Every package must be sealed or declare a `live`
dependency, in both tiers, and the light tier needs every package sealed.
How the CLI reads sealing, and what a package with a live dependency
declares, is in [harbor-live.md](harbor-live.md#network).

## Host variables

A package takes a value from the machine, such as a model's key, only as a
host variable that the user allows for each command. How to declare one,
and what the CLI passes and refuses, is in
[harbor-live.md](harbor-live.md#host-variables).

## The adapter

The evaluated program enters through a Harbor agent: a built-in one, or a
class in the kit named by `harness.json` as `module:Class`. The kit folder is
on Harbor's import path during a trial. A package's own `harness.json`,
`{"agent": "module:Class"}`, names another adapter for that package alone.
Runs pass it to Harbor for that package, and the confirmation records it.

```python
# .genesis/edd/harness/project_agent.py
import shlex

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext


class ProjectAgent(BaseAgent):
    @staticmethod
    def name() -> str:
        return "project-agent"

    def version(self) -> str:
        return "1"

    async def setup(self, environment: BaseEnvironment) -> None:
        pass

    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        # Start the program the way production does, with this input.
        result = await environment.exec(command=f"python -m app {shlex.quote(instruction)}", cwd="/app", user="nobody")
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        (self.logs_dir / "program.log").write_text(f"exit={result.return_code}\n{result.stdout or ''}{result.stderr or ''}")
        # 126 and 127: the shell could not start the program. Any other
        # status, a crash included, is a result of the code.
        if result.return_code in (126, 127):
            raise RuntimeError(f"the program did not start: {result.stderr or result.stdout}")
```

- `environment.exec(command, cwd=None, env=None, timeout_sec=None, user=None)`
  returns `return_code`, `stdout` and `stderr`.
  `environment.upload_file(source, target)` copies a host file in.
- Keep the program's output: `self.logs_dir` is saved with the trial as
  `agent/`. Harbor 0.27.0 also copies that folder into `main` at
  `/logs/agent` before the verifier runs. The program under test can write
  there, so a verifier never reads `/logs/agent` as evidence. `eval validate`
  warns about a package's `tests/` or the kit's `verifier/` that names it.
- When a line is about the program's reply, the adapter may start the
  program through the kit's recorder, so the reply is kept where the program
  cannot reach it ([verifier.md](verifier.md#when-the-reply-is-the-outcome)).
  Copy [assets/record.py](../assets/record.py) into the kit's
  `environment/` folder and hand it to `main` as a config:

  ```yaml
  # environment/docker-compose.yaml
  services:
    main:
      build:
        context: ${GENESIS_EDD_REPO}
        dockerfile: .genesis/edd/harness/environment/Dockerfile
      network_mode: none
      configs:
        - source: record
          target: /opt/record.py
  configs:
    record:
      file: ${GENESIS_EDD_HARNESS}/environment/record.py
  ```

  The adapter runs it as root, once for each line of `instruction.md`, and
  the recorder runs the program as an unprivileged user. Here the program is
  a command-line tool that keeps its own store, and the scenario is "GIVEN
  the stock holds 5 bolts, WHEN 7 are taken":

  ```text
  add bolt 5
  take bolt 7
  ```

  ```python
  for line in instruction.splitlines():
      if not line.strip():
          continue
      command = shlex.join(["python3", "/opt/record.py", "--", "python", "-m", "stock", *shlex.split(line)])
      result = await environment.exec(command=command, cwd="/app", user="root")
      if result.return_code in (125, 126, 127):
          raise RuntimeError(f"the recorder could not run the program: {result.stderr or result.stdout}")
  ```

  The recorder exits 125 to 127 when it could not run the program, and
  otherwise with the program's own status. `main` needs `python3`. A fixture
  script starts the recorder too, as the agent's user, so keep that user
  root: no `USER` in `main`'s image and no `user` under `[agent]` in
  `task.toml`. The recorder lives in the kit's `environment/`, so the proofs
  rest on it, and an edit to it asks for a new `eval check`.
- The state a scenario starts from, its GIVEN lines, is brought about before
  the scenario's own command. When the state is the program's own, such as a
  store it writes, use the program's own commands, as above: one line of
  `instruction.md` per command, the scenario's command last, each started
  through the same recorder. The adapter still only starts the program and
  writes no state itself. Setup runs on the code under test, so a setup
  command that does not end as the scenario needs means the scenario did not
  happen: the verifier returns `unknown`
  ([verifier.md](verifier.md#when-the-reply-is-the-outcome)). When the state
  is data behind an interface, ship it as seed data in the kit's
  `environment/`. Say in `PROJECT.md` which lines are setup.
- Raise only when the program could not be started at all: the recorder's
  125 to 127, a command the shell cannot find, a container that is gone. The
  run then records an execution error, and no check has a result. A crash of
  the program on the scenario's input is a result of the code. Do not raise
  for it, whatever the exit status or the output: the checks judge what the
  program left, and a line about the reply fails. An adapter that raises on
  a crash leaves a change that fixes the crash without a baseline, since a
  baseline that ends in an execution error is not one.
- Tell normal from broken by the exit status, not by which stream a message
  is on. Docker can deliver the program's stderr inside `stdout` and leave
  `stderr` empty. If you must match a message, search both.
- In a package with steps, Harbor calls `run` once per step, each time with
  that step's instruction. When `run` raises in any step, the whole attempt
  is an execution error, and the attempt names that step.
- `eval check` never runs the adapter. It replaces the adapter with each
  fixture script, with Harbor's nop agent for the probe, and with the nop
  agent on patched code for a code patch fixture. An edit to `harness.json`,
  or to the adapter modules at the kit's root, therefore keeps the proofs.
  The exception is a module that an environment file copies or mounts into a
  container. The adapter first runs in a trial or a baseline. An execution
  error there usually points at the adapter.
- An adapter binds dependencies and passes input and output through. It
  never decides an answer or performs an action for the program.
- The adapter runs on the host, outside the sealed network. An adapter
  module that imports a model SDK or a general HTTP client takes the change
  to the full tier. In a light-tier loop, an attempt of a head run or a
  trial that reports tokens or cost ends the loop (`tier_changed`), and such
  a head run cannot pass. Neither catches an
  adapter that sends requests another way, so keep the adapter to starting
  the program.
- Declare an MCP server under `[[environment.mcp_servers]]` in `task.toml`.
  Harbor registers it only for its built-in agents, so an adapter reads that
  configuration itself.
- Report what the program used when it calls a model. `run` is given the
  trial's `context`. Set on it the figures the program itself gives for this
  run, for example from a line it prints or a file it writes:

  ```python
  # used: what the program reported for this run, as the adapter read it.
  context.n_input_tokens = used["input_tokens"]    # cached tokens included
  context.n_cache_tokens = used.get("cached_tokens")
  context.n_output_tokens = used["output_tokens"]
  context.cost_usd = used.get("cost_usd")          # US dollars
  ```

  Harbor keeps them with the trial, and the CLI reads these four fields and
  no others: for each attempt (`usage`), summed for the package and the run,
  and summed again for a loop. Tokens are shown as input plus output. Set
  only numbers you have: a field left unset is unknown, never 0. The CLI
  prices nothing, so without `cost_usd` a run shows tokens and no cost, and
  a loop's cost cap cannot be enforced for that package. An adapter that
  reports nothing leaves a run with its time alone. Pass the figures
  through as the program gives them; the adapter does not estimate them. In
  a package with steps, set them in each step's `run`, and the CLI adds the
  steps up. The example's adapter sets none: its program calls no model.
- A host variable a package needs, such as a model's key, reaches the
  program through `task.toml` and the compose file, never through the
  adapter ([Host variables](harbor-live.md#host-variables)).

## Images

Each trial builds the `main` image from the project as it is at that moment,
so a code change reaches the next run without a rebuild flag. How the CLI
builds the images to record a build identity, and what makes a build give
another image on the same code, is in [harbor-images.md](harbor-images.md).

## Where Harbor comes from

The CLI runs `harbor` from the `PATH`. When it is not installed there, set
`GENESIS_EDD_HARBOR` to the command as a JSON array, for example
`GENESIS_EDD_HARBOR='["uvx","--from","harbor==0.27.0","harbor"]'`. That needs
no global install. Use Harbor 0.27.0, the version this release is checked
with. Harbor does not start in the folder the CLI was called in. The CLI
makes absolute a relative first word, a later word (or what follows the `=`
of an option) that is written as a path and names a file or a folder from
where the CLI was called, and the relative entries of `PATH` and
`PYTHONPATH`; it leaves every other word as it is. A command that finds
Harbor from its working directory some other way, such as `uv run harbor`
inside a project, has to name that place by an absolute path
(`uv run --project /path/to/project harbor`); otherwise the CLI reports
`harbor_missing` and says so.

## Reading a trial

A trial's logs are under `runs/<run>/<case>/logs/harbor/<trial>/` for a run,
and under `checks/<case>/<fixture>/logs/harbor/<trial>/` for a proof (the
probe's fixture folder is `_probe`). `eval check` keeps a proof's logs only
when the fixture or the probe did not get what it expects, or with
`--keep-logs`; one that did keeps its results beside them. `agent/` holds what the adapter
saved, and `verifier/` holds the verifier's output and anything it copied
there; a package with steps has one per step, under
`steps/<step>/verifier/`. `trial.log` and `result.json`
hold Harbor's own account. Two lines in these logs are harmless: "Skipping
image OS validation", and a note that an adapter declares no options model.
