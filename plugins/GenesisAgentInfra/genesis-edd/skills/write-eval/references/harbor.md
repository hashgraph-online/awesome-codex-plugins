# Harbor, as these packages use it

Harbor runs trials on the selected backend: local Docker or hosted InstaBox.
Only local execution needs Harbor and Docker on this machine. The CLI starts every
trial: `eval check` for proofs, `run start` for trials, baselines and loop
runs. Checked with Harbor 0.27.0; for local execution, `harbor run --help` on this machine is the
contract. A live dependency also needs [harbor-live.md](harbor-live.md);
an image question, [harbor-images.md](harbor-images.md).

## What happens in a trial

1. Harbor builds and starts `environment/docker-compose.yaml` (a service
   named `main`) or `environment/Dockerfile`.
2. It calls the agent: `setup`, then `run` with `instruction.md`.
3. It uploads `tests/` to `/tests` in `main` and runs `/tests/test.sh`
   there; the agent never sees `tests/`.
4. It reads `/logs/verifier/reward.json` and keeps `/logs/verifier/`.
5. It removes the containers. The CLI sets `stop_grace_period: 0s` on every
   service unless the package's compose file sets its own.

With steps, 2 and 3 repeat per step, and each step's verifier output is kept
under `steps/<step>/verifier/`.

Harbor runs its commands with `bash`, so `main`'s base image needs it. Take a
base image the machine already has (`docker image ls --digests`) and pin it
by digest.

## The environment

`eval plan` writes the compose file for stand-ins. For a file you write or
edit yourself:

- Build `main` from `${GENESIS_EDD_REPO}` with
  `dockerfile: .genesis/edd/harness/environment/Dockerfile`, and take shared
  files from `${GENESIS_EDD_HARNESS}` as configs. Never copy the application
  into a package, and never set `GENESIS_EDD_REPO`, `GENESIS_EDD_HARNESS` or
  `HOME` in `task.toml`.
- Add one line, `.genesis`, to the project's `.dockerignore` (create the file
  with only that line), before `spec new` when packages build from the
  project root, and in a `<Dockerfile>.dockerignore` beside a Dockerfile that
  has one. No later `!` line may take a path under it back. Any other
  exclusion is the user's call; tell them that `COPY .` without a `.git`
  line gives a new image on every commit (`build_changed`).
- Give each stand-in a healthcheck, and `main` `depends_on` it with
  `condition: service_healthy`.
- Name every image a service does not build by digest
  (`name:tag@sha256:...`), or the package always runs again
  (`image_unpinned`).
- Keep everything inside the package's Compose project: no host ports,
  `container_name`, fixed image, volume or network names, host or external
  networks, or writable host mounts. Otherwise the package runs alone.
- Keep evidence where the program cannot change it: in the stand-in, on a
  volume `main` mounts read-only, or in a root-only directory written by the
  recorder.
- Seal it: `networks: default: internal: true` with stand-ins,
  `network_mode: none` on `main` without.

`eval validate` reports `expected_results_exposed` for a build context,
mount, config or secret holding the project root, a folder above it,
`.genesis/edd` or a `checks.json`; the Docker socket; a COPY of
`.genesis/edd` or `verifier/`; a path through a variable it cannot resolve;
an `include` or `extends` it does not read; and text naming `checks.json`,
`../tests` or `../solution`.

## Network

Every package is sealed or declares a `live` dependency; the light tier
needs all sealed ([harbor-live.md](harbor-live.md#network)).

## Host variables

A value from the machine, such as a model key, enters only as a host
variable the user allows per command
([harbor-live.md](harbor-live.md#host-variables)).

## The adapter

The program enters through a Harbor agent: a class in the kit named in
`harness.json` as `module:Class` (a package's own `harness.json` may name
another, recorded at confirmation). The kit is on Harbor's import path.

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
        for line in instruction.splitlines():
            if not line.strip():
                continue
            command = shlex.join(["python3", "/opt/record.py", "--evidence", "/evidence/replies", "--", "python", "-m", "app", *shlex.split(line)])
            result = await environment.exec(command=command, cwd="/app", user="root")
            self.logs_dir.mkdir(parents=True, exist_ok=True)
            with open(self.logs_dir / "program.log", "a") as log:
                log.write(f"exit={result.return_code}\n{result.stdout or ''}{result.stderr or ''}")
            # 125 to 127: the recorder could not start the program. Any other
            # status, a crash included, is a result of the code.
            if result.return_code in (125, 126, 127):
                raise RuntimeError(f"the program did not start: {result.stderr or result.stdout}")
```

- `environment.exec(command, cwd=None, env=None, timeout_sec=None, user=None)`
  returns `return_code`, `stdout`, `stderr`. `self.logs_dir` is kept as
  `agent/`; the program can write `/logs/agent`, so it is never evidence.
- Start each command of `instruction.md` once, the scenario's own last. GIVEN
  state the program keeps itself is set up by its own commands, one line
  each; data behind an interface is seed data.
- The recorder ([assets/record.py](../assets/record.py)) keeps each reply
  where the program cannot reach it. Copy it to the kit's `environment/` and
  give it to `main` as a config at `/opt/record.py`. It runs the program as
  an unprivileged user and exits 125 to 127 when it could not; keep `main`'s
  user root (no `USER`, no `[agent] user`). `--stdin FILE` passes a
  root-only file as standard input and records it.
- Say in the module's docstring how it reads `instruction.md`: the worker
  briefs quote it. When a line has a fixed form, give `harness.json`
  `"instruction_line"`, a regular expression every non-empty line matches
  (for one JSON object per line, `^\{.*\}$`); `eval sync` then refuses a
  part whose instruction does not.
- Raise only when the program could not start. A crash on the scenario's
  input is a result: a baseline that ends in an execution error is no
  baseline. Tell normal from broken by exit status, not by stream.
- Pass `env=` to `exec` when the launch contract names other variables than
  `<SVC>_URL` and `<SVC>_TOKEN`. The adapter never decides an answer or acts
  for the program.
- An adapter module that imports a model SDK or an HTTP client takes the
  change to the full tier.
- When the program calls a model, set on `context` what it reports for this
  run: `n_input_tokens`, `n_cache_tokens`, `n_output_tokens`, `cost_usd`.
  Leave unknown ones unset.
- If a single-step adapter cannot see token counters, its verifier can retain
  attempt-wide counters at `observed.usage` in `verifier/behavior.json`.
  Use one numeric pair, either `prompt_tokens` and `completion_tokens` or
  `input_tokens` and `output_tokens`. If only one response of a longer
  interaction is known, omit these counters. Never copy keys or response
  bodies to report usage. These diagnostic figures are read only on a
  model run without adapter token counters. See
  [usage](../../run-eval/references/run-records.md#usage).
- MCP servers in `[[environment.mcp_servers]]` reach only Harbor's built-in
  agents; an adapter reads that configuration itself.
- `eval check` never runs the adapter, so editing it keeps proofs; it first
  runs in a trial or baseline.

## Images

Each trial builds `main` from the project as it is.
[harbor-images.md](harbor-images.md) covers build identity.

## Where Harbor comes from

The CLI runs `harbor` from `PATH`, or the JSON array in
`GENESIS_EDD_HARBOR`, for example
`GENESIS_EDD_HARBOR='["uvx","--from","harbor==0.27.0","harbor"]'`. Harbor
does not start in the caller's folder: a command that finds Harbor from its
working directory needs an absolute path
(`uv run --project /path/to/project harbor`), or the CLI reports
`harbor_missing`.

## Reading a trial

Logs are under `runs/<run>/<case>/logs/harbor/<trial>/` for a run and
`checks/<case>/<fixture>/logs/harbor/<trial>/` for a proof (`_probe` for the
probe), kept for a proof only when it failed or with `--keep-logs`.
`agent/` holds what the adapter saved, `verifier/` the verifier's output,
and `trial.log` and `result.json` Harbor's account. "Skipping image OS
validation" and a note that an adapter declares no options model are
harmless.
