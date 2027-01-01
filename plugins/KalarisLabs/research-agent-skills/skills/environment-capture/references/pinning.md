# Pinning cheatsheet (read before editing lockfiles or Dockerfiles)

Only `uv.lock`, `uv run --locked`, `pylock.toml` and Docker digest pinning were verified on 2026-12-22 (see `facts.yaml`).
Every other command below is [UNVERIFIED]: check the tool's own docs before running it.

| Ecosystem | Spec file | Lock artefact | Create / refresh | Verify |
|---|---|---|---|---|
| Python (uv) | `pyproject.toml` | `uv.lock` | `uv lock` | `uv run --locked <cmd>` |
| Python (pip) | `requirements.txt` | the file itself, every line `pkg==x.y.z` | `uv pip compile` or `pip freeze` | `check_lockfiles.py` |
| Python (standard) | `pyproject.toml` | `pylock.toml` (PEP 751) | tool-specific | `check_lockfiles.py` |
| conda | `environment.yml` | `conda-lock.yml` | `conda-lock` | `check_lockfiles.py` |
| R | `DESCRIPTION` / scripts | `renv.lock` | `renv::snapshot()` | `renv_lock_check.py` in `r-tidyverse-analysis` |
| Docker | `Dockerfile` | `FROM image:tag@sha256:<digest>` | `docker buildx imagetools inspect <image:tag>` to read the digest | `check_lockfiles.py` |
| Nix | `flake.nix` | `flake.lock` | `nix flake lock` | `check_lockfiles.py` |

Rules of thumb

- Commit lockfiles. A lockfile not in git does not exist for the reader.
- A lock pins packages, not the OS, drivers, CUDA, or the interpreter build. Those go in `environment.json`.
- Never edit a lockfile by hand to silence a finding; regenerate it.
- GPU numerical results can differ across driver and CUDA versions even with identical packages; record both.
