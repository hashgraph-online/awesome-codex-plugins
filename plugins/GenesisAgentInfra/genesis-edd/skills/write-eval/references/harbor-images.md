# Harbor: images

Read this when a run reports `build_varies`, `no_project_input`,
`image_unpinned` or another reason a build identity does not decide, or when
`run start --affected` runs more packages than you expect.

## Images

Each trial builds `main` from the project as it is, so a code change reaches
the next run without a rebuild flag. Before a run the CLI builds each
package's images twice (`docker build -q`, without BuildKit's provenance
record) and records their IDs, with the host files the environment mounts,
as the package's build identity. A package whose identity does not decide
always runs:

- `build_varies`: the two builds gave different images, for example an inline
  Dockerfile or one outside its build context with the classic builder;
- `no_project_input`: the build copies and mounts nothing of the project, so
  build `main` from `${GENESIS_EDD_REPO}` with a Dockerfile that copies the
  code;
- an image not named by digest, `include`, `extends`, `profiles`, build
  options beyond `context`, `dockerfile` and `dockerfile_inline`, a host
  variable in the compose file, a mount outside the project, kit and package,
  a `pull_policy` such as `always`, a verifier with an environment of its own,
  or `docker_image` in `task.toml` without a digest.

The run-eval module's `references/build-identity.md` lists every reason.

The CLI's images are untagged. A Docker prune or `docker rmi` removes the
layers the next build reuses; the rebuilt image gets a new ID, and
`run start --affected` counts the packages as affected (`build_changed`)
until a full run. Docker reads `.dockerignore`, never `.gitignore`: keep a
file Git ignores but an image copies, such as a test cache, out in
`.dockerignore`.
