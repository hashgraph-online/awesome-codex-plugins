# Build identity, affected runs and the selection check

Read this when a run reports a build identity that does not decide, when
you use `run start --affected`, or when a run reports a selection miss.
A full run does not need it: every package runs there.

## Build identity

Before a run that executes anything starts, the CLI builds the image of every
package the run could run, those it then leaves out included (`docker build
-q`, each distinct build twice), and reads the host files each package's
environment hands its containers through bind mounts, configs, secrets and
env files. Together they are the package's **build identity**: two runs of a
package with the same build identity ran the same images over the same
files. It is recorded beside the results and is never part of what counts as
the same code, which stays the whole repository's.

- `build_digest` gives one digest per package, or `null` when a build gave no
  image or not the same image twice, the package builds nothing, or its
  environment takes nothing from the project. A failed build is no error of
  the run: the package gets the reason `build_failed`, and Harbor reports
  its own build failure when the package runs. Every build that gives an
  image is made a second time, which Docker answers from its cache; a build
  that then gives another image cannot tell one code from another, and its
  package gets the reason `build_varies` and always runs
  ("The records of a build identity" below says which builds do that and
  what avoids it). An environment that takes nothing
  from the project, with no build that copies a file of the project into
  its image and no bind mount, config or secret of the project outside
  `.genesis/`, has no build identity that follows the code: its package
  gets the reason `no_project_input` and always runs. A build from the
  project root whose Dockerfile copies nothing is such a build, and an env
  file is no mount here.
- `identity` gives, per package, `decides` and `reasons`. `decides` is true
  when the identity may be used to conclude that a change cannot reach the
  package. It is false when something outside the images and the mounted
  files can change what the package does, or when they could not be read:
  `reasons` names each such fact with a code, listed under
  "The records of a build identity" below. `run.json` keeps the images and files
  themselves under `build_identity`.
- `usage.identity_seconds` is the time the builds took; `usage.minutes`
  includes it, so a loop's budget counts it.

Even an identity that decides rests on a premise the CLI cannot check,
`adapter_only_starts_program`: the adapter runs on the host, and what it
reads there is in no image.

## A run of the affected packages only

`run start --affected` judges every package the run would otherwise run, once
the images are built. A package is **not affected** when its build identity
decides and an earlier run of this Spec export is its reference: a run that
completed without the code or a package changing while it ran, that ran the
same package with the same agent, model and Harbor version under the same
build digest, and in which every gating check of the package got a pass or a
fail in every attempt. The latest such run counts; a full or a partial run, a
base record, a head run or a trial can be one, a lost or an interrupted run
cannot. Every other package is affected and runs.

The result of such a run has:

- `summary`: `ran <k> of <n> packages; <m> not run; this is not a pass`.
  `<n>` counts every package of the change and `<m>` every one that did not
  run, whatever kept it from running (`skipped` lists them all).
- `affected`: the packages that ran, each with its `reasons`: the reason
  codes of an identity that does not decide, or, for one that decides,
  `build_changed` or `no_reference`. `build_changed` says that an earlier run
  would be the package's reference but for its build digest, as after an
  edit to a file its image copies; the entry then names the latest such run
  and the digest the package had there (`earlier_build`: `run_id`,
  `build_digest`). `no_reference` says that no earlier run ran the package
  this way with complete results, under any build. They run in
  this order: those with a gating check that failed at the baseline, then
  those with a recorded failure in any run of this export, then the rest.
  A `build_changed` entry with `same_code: true` is of a package whose
  earlier run ran the very code this run is of. The code is what Git sees
  of the application, and the build identity covers more: whatever an
  image copies and every host file a container is handed. The result then
  warns once, naming those packages and what is another for each, as the
  two runs list it under `build_identity`: an image, by its service, or a
  host file, by its path. An image that is another on the same code comes
  from something Git does not see in what the image copies (a file Git
  ignores, a file under `.genesis` or `openspec` that `.dockerignore` does
  not leave out, an empty folder, permission bits Git does not record),
  from the `.git` folder, which an image that copies the whole project
  holds unless `.dockerignore` leaves it out and which every commit,
  `git add` or refresh of Git's index changes, from Docker's images or
  build cache having been removed, or from a build that follows something
  besides its files, such as a base image named by a tag. A host file that
  is another with the same images is such a file itself, a local settings
  or data file that Git ignores for one. The package counts as affected
  until a run holds complete results under its new identity, which a full
  run gives every package.
- `not_run`: the packages left out as not affected, each with `reason`
  `not_affected`, its `reference` (the run that holds its results),
  `same_code` (whether that run ran the code this run is of: `true`,
  `false`, or `null` when that cannot be told), its `build_digest`, the
  `premise`, and `earlier`: every recorded result of the package under that
  build identity, with the same agent and model, failures first. They are
  also in `skipped`. A package listed here is in no result, count or
  comparison of this run.
- `scope` `partial`, `selection` `affected`, and `unverified_by` naming
  `partial`: the verdict is `fail` or `unverified`, never `pass`.

When nothing would run or everything would, the command runs no package and
writes no record, so nothing counts toward a budget: `execution_status` is
`not_run` and `outcome` is `nothing_affected` (with `not_run`, and a
`summary` that names the reference runs and says whether they ran this code
and whether a full run of the loop the command was given in, the only kind
that loop can accept, is among them)
or `all_affected` (with `affected`, and as the suggestion the same run
without `--affected`, which keeps `--trial` and `--at-start`; its `why` says
when that run cannot pass: a trial never does, nor does a full run beside a
package that cannot run yet). A package that declares a live dependency has
`live_dependency` among its reasons in every such run: what the dependency
answers is part of no build, so no earlier result stands for a new run of
it. When every affected package has that reason the `summary` says so; for
a change whose packages all call a model, `--affected` therefore always
answers `all_affected`, and `--case` is what runs fewer packages. `changed_during_build: true` there
means the code or the packages changed while the images were built: run the
command again. The cost approval a model-calling run needs before any
confirmation is asked for the packages that run, and for none when nothing
runs.

Tell the user which packages ran and which did not. A package in `not_run`
got no result from this run: what its reference shows is the result of the
code that run executed, which is this code only where `same_code` is `true`.
A change the images do not hold, such as one the adapter reads on the host,
is not seen by the build identity at all, so a full run stays the only run
that can pass.

## Selection check

Every full run that completed without the code or a package changing checks
the choice `--affected` would have made for it, against the runs before it.
The result and `run.json` give `selection_check`: `judged` lists the packages
that would have been left out, and `misses` those among them whose gating
results are not the ones their reference had, each with its `reference` and,
per check, `before`, `after`, `before_counts` and `after_counts`. A miss is a
result that changed although the build identity did not; the run warns about
it. It changes no verdict, tier or acceptance. Inside a loop, a miss of a
full head run or of a full trial is shown to the user before they accept
(`must_show.selection_misses`), and `--affected` is refused in that loop
from then on (`affected_miss`). The run index keeps a miss, so it goes on
counting when the record of its run is lost.

## The records of a build identity

Before a run that executes anything gets its folder, the CLI builds every
image the packages it could run declare, with `docker build -q -f DOCKERFILE
CONTEXT` (an inline Dockerfile on stdin), from the code the run executes:
the project, or the start code rebuilt for `--at-start`. Each distinct build
is made twice. Docker answers the second from its cache when the build is
repeatable; when the second does not give the image of the first, the image
ID says nothing of the code, and the package has the reason `build_varies`.
A build that gives no image is made once. Each call may take the run's
`--timeout`, and `usage.identity_seconds` counts all of them. The CLI sets
`BUILDX_NO_DEFAULT_ATTESTATIONS=1` for these builds: BuildKit otherwise adds
a provenance record that holds the time of the build, and the same files
would give another image ID every time. The classic builder ignores the
variable, and Harbor's own builds are not changed. Nothing is tagged,
listed or removed. A build that gives no image ID is no error of the run. A
run that executes no package, such as an unavailable baseline, builds
nothing.

`build_identity` in `run.json` has one entry per package:

| Field | Meaning |
| --- | --- |
| `digest` | The build digest: over the image IDs, the images named by digest and the mounted files. `null` exactly when `reasons` holds `build_failed`, `build_varies`, `no_build` or `no_project_input`: a build gave no image or not the same image twice, the package builds nothing, or its environment takes nothing from the project. `build_digest` repeats it by package. |
| `images` | One entry per build: `service`, `dockerfile` and `context` as paths, `inline` (the digest of an inline Dockerfile, taken of the text Compose hands the builder: its variables filled in, `$$` a dollar sign), `image` (the image ID, or `null` with `failed` saying why), and `varies: true` when a second build gave another image: `image` is then the first one. An image ID is what `docker build -q` printed and serves for comparison only: with BuildKit on a containerd image store Docker may hold no image under it, and `docker image inspect` then answers `No such image`. An image a service names by digest and does not build is listed with `pinned: true`; so is one mounted as a volume, and the image `task.toml` names for `main` (`docker_image`). `main` has a build of `environment/Dockerfile` unless `task.toml` names an image for it or the package's Compose file takes its build away (`build: !reset`): Harbor then runs the image named and does not build the Dockerfile. A service that names the image another service of the file builds runs that build, and is not listed again. |
| `files` | One entry per host path the environment hands a container: `kind` (`volume`, `config`, `secret` or `env_file`), `service`, `path`, `count` (its files) and `digest` (the content and the permission bits of every file, and every folder, an empty one too: what a mount shows a container). A path that was not read has `not_read` with the reason code. |
| `decides` | Whether the identity may be used to conclude that a change cannot reach the package: true only when `reasons` is empty. |
| `reasons` | The reason codes below that apply. |
| `premise` | `adapter_only_starts_program`: what any such conclusion rests on. The adapter runs on the host, and what it reads there is in no image. |

Paths are relative, with `package/`, `kit/` or `project/` in front; a record
never holds an absolute path, and a path outside all three is not named. A
path reached through a symbolic link is named by the folder the link leads
to.

| Reason | When |
| --- | --- |
| `build_failed` | A build of the package gave no image ID: Docker or the build failed, it passed the timeout, its context is remote, or a path of it, or a variable in its inline Dockerfile, could not be resolved. |
| `build_varies` | A build of the package gave one image and, made again at once, another or none: the same files do not give the same image, so an image ID says nothing of the code. The classic builder does this for an inline Dockerfile, and for a Dockerfile outside its build context, when the context has a `.dockerignore` and the Dockerfile copies the whole context (`COPY .`): a Dockerfile inside its context, a `.dockerignore` that lists `.dockerignore` itself, or BuildKit gives the same image every time. |
| `no_build` | The package builds no image. |
| `no_project_input` | The environment takes nothing from the project: no build copies a file of the project into its image, and no bind mount, config or secret is a path of it. The project is the folder `GENESIS_EDD_REPO` names, its root included, without its `.genesis/` folder: the package's own folder, the kit and anything else under `.genesis/` do not count, and neither does a remote build context or a path that cannot be resolved. A build counts when its context lies in the project and its Dockerfile copies from it (`COPY`, `ADD`, or a bind mount of `RUN`) a path that exists and lies in the project: a build from the project root whose Dockerfile copies nothing, or only files under `.genesis/`, takes nothing, and a source named by a variable is not counted. An env file does not count either: it gives a container values and no file. Where a path lies is told from where its files are, symbolic links followed: a folder of the project that is a link to the kit or to a folder outside the project holds nothing of it. Such an environment is made of the same things whatever the code is, so its build identity cannot follow the code. The builds are still made and listed under `images`. |
| `compose_unreadable` | The package's `environment/docker-compose.yaml` cannot be read or parsed, or is no mapping. It is the only Compose file of a package: Harbor hands Compose no other file of the package or of the kit, so another YAML file under either `environment/` folder is read as a Compose file only where the package's own file brings it in with `include` or `extends`, which have their own reasons. |
| `compose_include`, `compose_extends` | The Compose file uses `include`, or a service uses `extends`: what they bring in is not read. |
| `compose_profiles` | A service of the Compose file sets `profiles`: it runs or not by what the host says (`COMPOSE_PROFILES`, `COMPOSE_ENV_FILES`, a `.env` file), which is not read. Its builds are made and listed all the same. |
| `compose_variable` | The Compose file names a host variable: as `$NAME` or `${NAME}` anywhere, also inside the braces of another variable, or by name alone in a service's `environment` (`- NAME`, or `NAME:` with no value). The same for an env file a service reads, whose values Compose fills from the host, and for a build context, a Dockerfile path, an inline Dockerfile or a mounted path with a variable that cannot be resolved. No host variables are `GENESIS_EDD_REPO`, `GENESIS_EDD_HARNESS` and `HOME`, and the two names Harbor itself sets for every Compose call: `CONTEXT_DIR` (the package's `environment/` folder) and `MAIN_IMAGE_NAME`. `CPUS` and `MEMORY` are Harbor's only when `task.toml` gives `[environment]` `cpus`, or `memory_mb` or `memory` above zero, and `PREBUILT_IMAGE_NAME` only when it names an image for `main`; otherwise Compose takes them from the host. So it does for the names of Harbor's log folders (`ENV_VERIFIER_LOGS_PATH`, `HOST_VERIFIER_LOGS_PATH`, `ENV_AGENT_LOGS_PATH`, `HOST_AGENT_LOGS_PATH`, `ENV_ARTIFACTS_PATH`, `HOST_ARTIFACTS_PATH`), which Harbor sets only for a trial that is given a host mount, and no run of this CLI asks for one. A name `task.toml` itself gives Compose a value for (the `env` table of `[environment]`) replaces the host's and the one Genesis sets: `GENESIS_EDD_REPO`, `GENESIS_EDD_HARNESS` or `HOME` named there is no longer the folder the CLI passes, so it counts as a host variable, a path that names it (`~` for `HOME`) is not resolved, and a build from it is not made. A path is resolved as Compose resolves it, for `GENESIS_EDD_REPO`, `GENESIS_EDD_HARNESS`, `HOME` and `CONTEXT_DIR` only: `${NAME}`, `$NAME`, `${NAME:-word}`, `${NAME-word}`, `${NAME:?word}` and `${NAME?word}` give the value, `${NAME:+word}` and `${NAME+word}` give the word. A path with any other variable, another form or a literal dollar sign is not resolved, and nothing is guessed. |
| `build_options` | A build sets anything besides `context`, `dockerfile` and `dockerfile_inline`, such as `args`, `target`, `additional_contexts`, `secrets` or `ssh`. |
| `image_unpinned` | A service runs an image it does not build, and the image is not named by digest (`@sha256:`): an `image` without a `build` that no other service of the file builds under that name, the image `task.toml` names for `main` (`docker_image`), the image `main` names once its build is taken away (`build: !reset`), or an image mounted as a volume (`type: image`). Also a service that builds its image, or runs one another service of the file builds, and sets a `pull_policy` that has Compose ask the registry for it whatever is there (`always`, `daily`, `weekly`, `every_<duration>`, `refresh`; not `build`, `never`, `missing` or `if_not_present`): where the registry holds an image under that name, the containers run it and not the build. Also when `task.toml` cannot be read as TOML, or names for `main` something that is no text: what `main` runs is then not known, and `environment/Dockerfile` is not taken to be built. `task.toml` is read as TOML reads it, in every spelling of a key, a table or a string, so a description or a note that only mentions `docker_image` names no image. |
| `verifier_environment` | The verifier has an environment of its own: `task.toml`, for the task or for a step, or the `task.toml` of a step's folder, sets the verifier's `environment_mode` to anything but `"shared"` or gives it an `environment` (a `[verifier.environment]` table, in any spelling). Harbor then runs the verifier in containers made from `tests/`, which is not read. Such a package does not count as sealed either, and neither does one whose `task.toml` cannot be read as TOML. A text that only mentions `environment_mode`, such as the task's description, says nothing here. |
| `mount_outside` | A bind mount, config, secret or env file is outside the project, the kit and the package, by where its files are, symbolic links followed; a named volume is bound to a host path or is `external`; or a service takes the volumes of a container the file does not declare (`volumes_from: container:...`). |
| `docker_socket` | The Docker socket is mounted, or a service sets `use_api_socket`, which mounts it. |
| `mount_unreadable` | A mounted path is missing or cannot be read, holds a symbolic link or anything else that is no regular file, or holds more than 5,000 files. |
| `host_env` | `task.toml` names a host variable as `${NAME}` in an env table, written under its own header (`[verifier.env]`), inline (`env = { ... }`) or with dotted keys (`env.NAME = ...`). |
| `not_sealed` | The package is not sealed from the network. |
| `live_dependency` | The package declares a live dependency. |
| `code_test` | The package has a check of kind `code_test`. |

The reasons describe the package as it is in that run.

A package without a build digest has no reference, so `--affected` always
runs it, with the reasons of its identity. The selection check never judges
it, and no failure of it is listed under `same_build_failures`.

A build digest covers what was read and nothing else. When the reasons of a
package hold `compose_unreadable`, `compose_include`, `compose_extends`,
`compose_profiles`, `compose_variable`, `build_options`, `image_unpinned`,
`verifier_environment`, `mount_outside`, `docker_socket` or
`mount_unreadable`, a part of what its containers are
made of was not read, and two runs with the same digest need not have run
the same images and mounted files. No failure of such a package is listed
under `same_build_failures` either. With any other reason, such as
`live_dependency` or `not_sealed`, the digest still names all the images
and mounted files, and its failures on the same build are listed.

**Reference.** A package's reference is the latest earlier run of the same
Spec export that completed without the code or a package changing during it,
ran this package (the same `run_digest`, else `task_digest`) with the same
agent, model and Harbor version, recorded the same non-null build digest for
it, and holds a `pass` or a `fail` for every gating check of it in every
attempt. Full and partial runs, base records, head runs and trials qualify; a
lost or an interrupted run never does.

**`--affected`.** A package is not affected when its identity decides and it
has a reference. The run leaves it out with a `skipped` entry: `case`,
`reason` `not_affected`, `reference` (the run id), `same_code` (whether the
reference ran the code this run is of, by the whole repository's identity:
`true`, `false`, or `null` when that cannot be told), `build_digest`,
`premise`, and `earlier`, every result the records hold for the package
under that build digest with the same agent and model (`run_id`, `attempt`,
`check`, `result`, and `lost: true` for one counted from a lost run),
failures first. Every other package runs, in this order: those with a gating
check that failed at the baseline, those with a recorded failure in a run of
this export, then the rest. When no package is affected, or every one the
run would run is, no run is made and nothing is written to `runs/` or its
index.

The result lists each package that runs under `affected`, with `case` and
`reasons`: the reason codes of an identity that does not decide, or, for one
that decides, one of the two below. The summary of a run that would run
every package (`all_affected`) names the same reasons.

| Reason | When |
| --- | --- |
| `build_changed` | An earlier run would be the package's reference but for the build digest: it meets every other condition of the reference rule and recorded another, non-null build digest for the package. What the containers are made of changed, as after an edit to a file an image copies. The entry names the latest such run and the digest the package had there: `earlier_build` with `run_id` and `build_digest`. |
| `no_reference` | No earlier run meets the reference rule for the package under any build digest: none ran it this way, with this agent, model and Harbor version, or none holds a result of every gating check in every attempt. |

A `build_changed` entry has `same_code: true` when the run `earlier_build`
names ran the code this run is of, by the whole repository's identity. That
identity is what Git sees of the application. The build identity covers
more: an image holds whatever its build copies, a file Git ignores
included, and its `files` are the host files the containers are handed. So
the build identity can be another while the code is the same. The result
then carries one warning that names every such package and, from the
`build_identity` the two runs recorded, what is another for each: an image
(named by its service) or a host file (named by its path), and whether the
images are the same.

| What is another | What it comes from |
| --- | --- |
| An image | Something Git does not see in what the image copies: a file Git ignores, a file under `.genesis` or `openspec` that `.dockerignore` does not leave out, an empty folder, or permission bits Git does not record. Or the `.git` folder: an image that copies the whole project (`COPY .` from the project root) holds it unless `.dockerignore` leaves it out, and a commit, a `git add` or Git refreshing its index, which the CLI's own reading of the code can cause after a file was touched, changes it while the code stays the same. Or Docker's images or build cache were removed (see below). Or the build follows something besides its files, such as a base image named by a tag; a build that gives another image when it is made twice at once has no digest at all (`build_varies`) and is never listed here. With `--at-start` the images are built from the start code as it is rebuilt from Git, which holds no file Git ignores and no `.git` folder, so an image that copies either is another than the one built in the project. |
| A host file, with the same images | The file itself is something Git does not see, such as a local settings or data folder that `.gitignore` names. No build and no cleanup of Docker is behind it. |

Such a package still runs, and counts as affected until a run holds
complete results under its new identity; a full run sets a new reference
for every package. Neither reason changes which packages run.
`workflow status` reads the records only and builds nothing, so the
`no_reference` in the `blocked_by` of its `--affected` action says only that
no recorded run could be a reference at all.

**Docker cleanup.** With the classic builder, the builds the CLI makes leave
untagged images, which Docker lists as dangling; with BuildKit on a containerd
image store Docker may hold no image under the recorded ID, and the build cache
is what a rebuild starts from. `docker image prune` and `docker system prune`
remove such images, a prune of the build cache removes what a rebuild would
start from, and a `docker rmi` of another image built on the same layers can
take those layers with it. Once the layers a build would reuse are gone, the
next build makes them again, and an image records when it was built: the files
are the same and the image ID is another. A package of that build whose
identity decides then comes out as `build_changed`, with `same_code: true`
where the earlier run ran this code, and `--affected` runs it until a run holds
complete results under the new identity. It is never the other way round: an
image that holds other files never keeps the earlier ID, so a cleanup can make
`--affected` run a package no change reached and never makes it leave one out.
Harbor's own teardown at the end of a trial leaves these images, and so does
`run cleanup`, which removes containers, networks and volumes only.

**Selection check.** `selection_check` is `{ judged, misses }`. `judged`
lists the packages that ran, whose identity decides and that have a reference
among the runs before this one. A check whose attempts do not show the same
results in both runs is a miss: `misses` has one entry per such package, with
`case`, `reference` and `checks`, each `{ check, before, after,
before_counts, after_counts }`, `before` and `after` being the combined
results. The run warns about every miss, and the `finish` line of the run
index repeats a `selection_check` that holds one, so a miss still counts
when the record of its run is lost. `loop status` lists the misses of the
loop's full runs, head runs and trials made in it alike, under
`selection.misses` (each with its `run_id`, `trial: true` for a trial's and
`lost: true` for one read from the index) and, before an acceptance, under
`must_show.selection_misses`; after one, `selection.blocked_by` names
`affected_miss` and `run start --affected` is refused in that loop, after
its acceptance too, until a new loop starts or the user abandons the change.
A miss changes no verdict, tier or acceptance.

