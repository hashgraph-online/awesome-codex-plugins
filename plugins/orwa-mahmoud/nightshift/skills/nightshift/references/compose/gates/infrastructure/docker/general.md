# Docker — a Dockerfile or a Compose file

## Detect

A `Dockerfile` or `Dockerfile.*`, or `compose.yaml`, `compose.yml`, `docker-compose.yaml`, or `docker-compose.yml`, per top-level package directory.

Match: stack

## Item gate

`docker compose config` when a Compose file is present, run from that directory. Add `hadolint` on each Dockerfile when hadolint is already installed.

## Site inspection

—

## Notes

`docker compose config` needs Docker Compose v2 and does not start containers. hadolint lints a Dockerfile; skip it when the binary is not installed. A Dockerfile with no Compose file and no hadolint has no item-gate command until the owner names one.
