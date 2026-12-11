# Harbor: images

This part of [harbor.md](harbor.md) is about how the images of a package are
built, and what makes a build give another image on the same code. It
matters when a run reports `build_varies`, `no_project_input` or another
reason a build identity does not decide, or when `run start --affected`
runs more packages than you expect.

## Images

Each trial builds the `main` image from the project as it is at that moment,
so a code change reaches the next run without a rebuild flag. Docker reuses
layers whose inputs did not change.

Before a run starts, the CLI builds each package's images itself (`docker
build -q`, each distinct build twice, to see that it gives the same image)
to read their image IDs, which it records with the host files the
environment mounts as the package's build identity. Harbor's own build then
reuses those layers. A build that gives another image the second time is no
identity (`build_varies`), and its package always runs: with the classic
builder that is an inline Dockerfile, or one outside its build context,
whose context has a `.dockerignore` and is copied whole. The CLI tags and
removes nothing, and builds without BuildKit's default provenance record
(`BUILDX_NO_DEFAULT_ATTESTATIONS=1`), which would give the same files another
image ID on every build. The identity can tell that a change does not reach a
package only when the CLI can read everything the environment is made of,
and only when the environment takes something from the project. An
environment whose builds copy no file of the project and that mounts none
of it outside `.genesis/`, such as a `main` built from the package's own
`environment/Dockerfile` alone, or from the project root with a Dockerfile
that copies nothing, has no build identity that follows the code
(`no_project_input`), so its package always runs. An env file of the
project is no such input, and a folder of the project that is a symbolic
link to a folder outside it holds none. Build `main` from
`${GENESIS_EDD_REPO}` with a Dockerfile that copies the code, as shown under
The environment.

For the build identity the CLI reads one Compose file per package, its own
`environment/docker-compose.yaml`, which is the one Harbor hands Compose: a
Compose file in the kit reaches a package only through `include` or
`extends`, and any other YAML file under either `environment/` folder
counts as data. The leak checks of `eval validate` still read them all.
Build options beyond `context`, `dockerfile` and `dockerfile_inline`, an
image a service does not build and that is not named by digest, `include`,
`extends`, a service with `profiles` or a host variable in the Compose file
or in an env file it reads (other than `GENESIS_EDD_REPO`,
`GENESIS_EDD_HARNESS`, `HOME` and the two names Harbor sets for every
trial, `CONTEXT_DIR` and `MAIN_IMAGE_NAME`; a name with no value in a
service's `environment` is one too, and so is one of the first three that
`task.toml` sets again under `[environment.env]`, which Compose then gets
in place of the folder the CLI passes), and a mount outside the project,
the kit and the package, an `external` volume among them, each keep it from
deciding. So does a `pull_policy` such as `always` on a service that builds
its image or runs one another service builds: the containers may then run
what a registry holds under that name. So
does a verifier with an environment of its own (`environment_mode` other
than `"shared"`, or a `[verifier.environment]` table), whose containers the
CLI does not read. So does an image for `main` that is not named by
digest, where Harbor runs one instead of building `environment/Dockerfile`:
`docker_image` in `task.toml`, or an `image` beside `build: !reset` in the
package's Compose file. A mounted path counts by the content and permission
bits of its files and by its folders. The run-eval module's
`references/build-identity.md` lists every such reason.

The images the CLI builds are untagged, and Harbor's own teardown at the end
of a trial leaves them. With BuildKit on a containerd image store Docker may
hold no image under the ID the CLI records, which `docker image inspect`
then does not find: the ID serves for comparison only. A cleanup of Docker
can remove the images, and with them what the next build would reuse:
`docker image prune`, `docker system prune`, a prune of the build cache, or
a `docker rmi` of another image built on the same layers. The next build
then makes the layers again and gives a new image ID although no file
changed, so `run start --affected` counts the packages as affected
(`build_changed`) until a run holds complete results under the new identity,
which a full run gives every package. It is never the other way round: an
image built from files that changed never has the earlier ID. That holds for
every file a build copies, whatever Git makes of it: Docker reads
`.dockerignore` and never `.gitignore`, so a file Git ignores that an image
copies, such as a cache a test run writes or a local settings file, changes
the image while the code Git sees stays the same. Keep such files out of the
image in `.dockerignore`.

