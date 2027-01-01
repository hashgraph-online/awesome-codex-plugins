# Headless / CI authentication

Use `BKT_TOKEN` + `BKT_HOST` to run `bkt` in containers and CI pipelines without a prior `bkt auth login` or `bkt context create` step.

## Quick start

Choose one example per job. Configure the CI secret store to inject the matching token as `BKT_TOKEN` for the trusted step only. Keep the token out of scripts, logs and chat.

```bash
# Data Center — token-only bearer auth (default when no username is set)
export BKT_HOST=https://bitbucket.example.com
export BKT_PROJECT=MYPROJ   # optional default project
export BKT_REPO=my-service  # optional default repo
bkt pr list
```

```bash
# Bitbucket Cloud user API token — basic auth; username is required
export BKT_HOST=https://bitbucket.org
export BKT_USERNAME=me@example.com
export BKT_WORKSPACE=my-workspace
export BKT_REPO=my-repo
bkt pr list
```

```bash
# Bitbucket Cloud repository/project/workspace access token — bearer auth
export BKT_HOST=https://bitbucket.org
export BKT_WORKSPACE=my-workspace
export BKT_REPO=my-repo
export BKT_AUTH_METHOD=bearer
unset BKT_USERNAME
bkt pr list
```

## Auth method rules

| Scenario | Resolved auth method |
|---|---|
| DC, no `BKT_USERNAME`, no `BKT_AUTH_METHOD` | `bearer` (default) |
| DC, `BKT_USERNAME` set, no `BKT_AUTH_METHOD` | `basic` |
| DC, `BKT_AUTH_METHOD=bearer` | `bearer` |
| DC, `BKT_AUTH_METHOD=basic` + no `BKT_USERNAME` | **error** — set `BKT_USERNAME` |
| Cloud, no `BKT_AUTH_METHOD` | `basic` (default); `BKT_USERNAME` is required |
| Cloud, `BKT_AUTH_METHOD=basic` | `BKT_USERNAME` is required |
| Cloud, `BKT_AUTH_METHOD=bearer` | bearer; `BKT_USERNAME` is not required |

## Environment variables

| Variable | Description |
|---|---|
| `BKT_TOKEN` | Authentication token. Bypasses keyring. |
| `BKT_HOST` | Bitbucket server URL. Required with `BKT_TOKEN` for config-free use. |
| `BKT_USERNAME` | Username for basic auth. Required for Cloud basic auth; optional for DC and Cloud bearer auth. |
| `BKT_AUTH_METHOD` | Auth method: `basic` or `bearer`. DC defaults to `bearer` when no username is set; Cloud defaults to `basic`. Use `bearer` for Cloud repository, project, or workspace access tokens. |
| `BKT_PROJECT` | Default Data Center project key. |
| `BKT_WORKSPACE` | Default Bitbucket Cloud workspace. |
| `BKT_REPO` | Default repository slug. |
| `BKT_CONFIG_DIR` | Config directory override. |
| `BKT_ALLOW_INSECURE_STORE` | Allow file-based credential storage. |
| `BKT_KEYRING_TIMEOUT` | Keyring operation timeout (e.g. `2m`). |
| `BKT_KEYRING_COLLECTION` | Secret Service collection name override (Linux). Set to the provider's default collection to reuse an already-unlocked wallet. |
| `BKT_OAUTH_CLIENT_ID` | Your own Bitbucket Cloud OAuth consumer key for `--web` login, instead of bkt's built-in consumer. Set together with `BKT_OAUTH_CLIENT_SECRET`. |
| `BKT_OAUTH_CLIENT_SECRET` | Secret of the consumer in `BKT_OAUTH_CLIENT_ID`. |
| `BKT_EXTRA_HEADERS` | Headers added to every request, one `Name: value` per line, for a proxy in front of the server that wants its own cookie or token. Sent only to the `BKT_HOST` server, so `BKT_HOST` is required. `Host` and `Authorization` are unsupported. |

## Saved-host behaviour

When `BKT_HOST` matches a host already in `config.yml` in the bkt config directory, the saved entry is used as the base (preserving fields like `username` and `auth_method`). `BKT_TOKEN` always overrides the stored token. `BKT_USERNAME` and `BKT_AUTH_METHOD`, when set, override the saved values.

When `BKT_HOST` is set, `BKT_TOKEN` is used for that host only: the pair wins over an active context that points at another host, and `bkt` refuses to send the token to a different host named with `--context` or `--host`. Without `BKT_HOST`, `BKT_TOKEN` is used only for configured hosts and Bitbucket Cloud; a host that only a git remote, a repository URL, or `--host` names does not receive it.

Cloud resource access tokens are not associated with a user. Commands that
require authenticated-user identity, such as cross-repository
`bkt pr list --mine`, still require user API-token or OAuth credentials.

## Bitbucket Pipelines example

Configure `BKT_TOKEN` as a secured pipeline variable before running this step.

```yaml
# bitbucket-pipelines.yml
pipelines:
  default:
    - step:
        script:
          - export BKT_HOST=https://bitbucket.example.com
          - export BKT_PROJECT=MYPROJ
          - export BKT_REPO=my-service
          - bkt pr list
```
