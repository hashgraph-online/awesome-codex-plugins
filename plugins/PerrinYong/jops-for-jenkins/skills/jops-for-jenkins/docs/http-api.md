# Jenkins HTTP API

English | [简体中文](http-api.zh-CN.md)

Read this when calling HTTP directly or implementing a new capability.

## Connection route

Go's default HTTP transport reads `HTTP_PROXY`, `HTTPS_PROXY` and `NO_PROXY`. For a private controller timeout or 502, first check the process route offline.

```sh
jops connection inspect --url http://jenkins.internal.example:8080
```

Prefer an exact `NO_PROXY` entry. For an authorized direct request, use `--no-proxy`. The `--no-proxy` flag applies to this `jops` process only. Respect organizational network controls. Inspection sends no requests and omits proxy URL userinfo.

## Authentication and CSRF

- [Jenkins authentication](authentication.md) defines credential sources and defaults. Prefer API tokens. Compatible password authentication is still supported.
- `jops` sends preemptive Basic Auth using a username and authentication secret. Jenkins often returns `403` directly without a `401` challenge.
- Modern Jenkins exempts token requests from CSRF crumbs. Avoid fetching a crumb before every POST.
- Only a `403` explicitly stating `No valid crumb was included in the request` permits fetching `/crumbIssuer/api/json`, retaining the cookie and retrying once. Never blindly replay writes rejected with other `403` responses.
- Report `3xx`, HTML login pages and external IdP URLs as authentication or proxy issues. Do not follow the browser flow.

## Stable endpoints

```text
GET  /api/json
GET  /whoAmI/api/json
GET  /computer/api/json
GET  /queue/api/json
GET  /job/<folder>/job/<name>/api/json
POST /job/<folder>/job/<name>/build
POST /job/<folder>/job/<name>/buildWithParameters
GET  /queue/item/<id>/api/json
GET  /job/<path>/<number>/api/json
GET  /job/<path>/<number>/logText/progressiveText?start=<offset>
GET  /job/<path>/<number>/testReport/api/json
GET  /job/<path>/config.xml
```

Encode each folder level as `/job/<segment>` and URL-encode individual segments separately. Narrow JSON with `tree` and increase `depth` only as needed.

## Build state machine

After triggering, follow the queue item in `Location`. Poll until `executable.number`, cancellation or an explicit timeout. Then poll the build until `building=false` and read `result`. Network timeouts leave the build result unknown. Rule out duplicate submission using queue and build evidence before retrying.

Use `X-Text-Size` as the next offset only after consuming the entire progressive log response. Client truncation can leave unread bytes before the server end. In that case `jops run log` keeps `next=start`, marks truncation and reports `serverEnd` for positioning only. Diagnostics use a bounded tail. Initial kilobytes alone may omit the failure. On queue 404 correlate by builds[].queueId for the job. Report unknown if missing. Never guess from lastBuild.

## Sources

- https://www.jenkins.io/doc/book/using/remote-access-api/
- https://www.jenkins.io/doc/book/system-administration/authenticating-scripted-clients/
- https://www.jenkins.io/doc/book/security/csrf-protection/
