# Jenkins HTTP API

[English](http-api.md) | 简体中文

仅在需要直接调用 HTTP 或实现新能力时读取。

## 连接路由

Go 的默认 HTTP transport 会读取 `HTTP_PROXY`、`HTTPS_PROXY` 和 `NO_PROXY`。访问私网 Controller 出现 timeout/502 时，先离线检查本进程会选择的路由：

```sh
jops connection inspect --url http://jenkins.internal.example:8080
```

优先为目标配置精确的 `NO_PROXY`；一次性请求可加 `--no-proxy` 强制直连。`--no-proxy` 只影响当前 `jops` 进程，不应被用于绕过组织的网络边界。连接检查不会发出网络请求，代理 URL 的 userinfo 不会进入输出。

## 认证与 CSRF

- [Jenkins 认证](authentication.zh-CN.md) 规定凭据来源。优先使用 API Token，保留兼容的密码入口。
- `jops` 使用 Jenkins username + 通用认证秘密执行 preemptive Basic Auth。Jenkins 通常不会用 `401` 协商认证，而会直接返回 `403`。
- API token 请求在现代 Jenkins 中免 CSRF crumb。不要每次 POST 前固定请求 crumb。
- 只有 `403` 正文明确为 `No valid crumb was included in the request` 时才请求 `/crumbIssuer/api/json`，保存 cookie 并重试一次。其他 `403` 不能被当成 CSRF 错误，禁止盲目重放写入。
- 遇到 `3xx`、HTML 登录页或外部 IdP URL，报告认证/代理问题，不跟随页面流程。

## 稳定接口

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

Folder 中每一级都必须编码为 `/job/<segment>`；单独 URL encode 每个 segment，不要对整个路径一次性编码。使用 `tree` 缩小 JSON 响应，只有确有需要时才增加 `depth`。

## 构建状态机

触发请求成功后读取 `Location` 指向的 queue item。轮询 queue item，直到得到 `executable.number`、被取消，或超过明确 timeout；随后轮询 build，直到 `building=false` 并读取 `result`。网络超时不等于 Jenkins Build 失败，重试触发操作前必须先用 queue/build 证据排除重复提交。

完整消费 Progressive log 响应后才能使用 `X-Text-Size` 作为下一 offset。客户端截断响应时，该头可能指向尚未消费的服务器末尾；不得跳过去。`jops run log` 此时保留原 `next=start` 并标记 truncated，`serverEnd` 仅用于定位。诊断包用有界 tail，不能把“取了前几 KB”误称为“取到了失败原因”。Queue 404 时可按 Job 的 builds[].queueId 恢复关联；找不到时报告未知，不猜 lastBuild。

## 参考资料

- https://www.jenkins.io/doc/book/using/remote-access-api/
- https://www.jenkins.io/doc/book/system-administration/authenticating-scripted-clients/
- https://www.jenkins.io/doc/book/security/csrf-protection/
