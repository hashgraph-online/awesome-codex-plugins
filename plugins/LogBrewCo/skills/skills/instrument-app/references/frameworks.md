# Framework setup

The snippets below come from the README of each LogBrew SDK package. Each
package README has the full options, privacy limits, and recovery steps.
Read it before you change defaults. All packages are in
[LogBrewCo/sdk](https://github.com/LogBrewCo/sdk).

Install only the packages that the app needs: the core package for the
runtime, then the framework package. Use the package manager that the app
already uses. `logbrew setup --json` prints the install command for the
detected project in `install_plan.install_command`. The
[SDK guide](https://docs.logbrew.co/guides/sdk-ingestion#package-manager-installs)
shows the install command for each package manager.

Show the person each install command and code change, and wait for a yes
before you apply it.

The Python, Ruby, Go, PHP, and Java clients read `LOGBREW_SERVER_API_KEY`
when the code passes no key. A key passed in code wins. Browser and mobile
clients never read it.

## Packages

| Runtime or framework | Packages | Package README |
| --- | --- | --- |
| Node.js | `@logbrew/sdk`, `@logbrew/node` from npm | [`@logbrew/node`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-node) |
| Express | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/express` from npm, with `express` | [`@logbrew/express`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-express) |
| Fastify | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/fastify` from npm, with `fastify` | [`@logbrew/fastify`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-fastify) |
| Hono | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/hono` from npm, with `hono` 5 or later | [`@logbrew/hono`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-hono) |
| NestJS | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/nestjs` from npm, with `@nestjs/common`, `@nestjs/core`, `@nestjs/platform-express`, `reflect-metadata`, `rxjs` | [`@logbrew/nestjs`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-nestjs) |
| Next.js | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/next` from npm, with `next`, `react`, `react-dom` | [`@logbrew/next`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-next) |
| React | `@logbrew/sdk`, `@logbrew/react` from npm, with `react` | [`@logbrew/react`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-react) |
| Browser | `@logbrew/sdk`, `@logbrew/browser` from npm | [`@logbrew/browser`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-browser) |
| Vue | `@logbrew/sdk`, `@logbrew/vue` from npm | [`@logbrew/vue`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-vue) |
| Nuxt | `@logbrew/nuxt`, `@logbrew/vue`, `@logbrew/browser`, `@logbrew/node`, `@logbrew/sdk` from npm, with Nuxt 4 or later | [`@logbrew/nuxt`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-nuxt) |
| Angular | `@logbrew/sdk`, `@logbrew/angular` from npm | [`@logbrew/angular`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-angular) |
| Svelte and SvelteKit | `@logbrew/sdk`, `@logbrew/browser`, `@logbrew/svelte` from npm | [`@logbrew/svelte`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-svelte) |
| Astro | `@logbrew/astro`, `@logbrew/browser`, `@logbrew/sdk` from npm, with Astro 5 or later. Add `@logbrew/node` for server requests | [`@logbrew/astro`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-astro) |
| React Native | `@logbrew/sdk`, `@logbrew/react-native` from npm | [`@logbrew/react-native`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-react-native) |
| Python | `logbrew-sdk` from PyPI | [`logbrew-sdk`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_py) |
| FastAPI | `logbrew-fastapi` from PyPI | [`logbrew-fastapi`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_fastapi) |
| Django | `logbrew-sdk`, `logbrew-django` from PyPI | [`logbrew-django`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_django) |
| Flask | `logbrew-sdk`, `logbrew-flask` from PyPI | [`logbrew-flask`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_flask) |
| LangChain (Python) | `logbrew-sdk`, `langchain-logbrew` (0.1.1+) from PyPI, with `langchain` 1.0+ | [`langchain-logbrew`](https://github.com/LogBrewCo/sdk/tree/main/python/langchain_logbrew) |
| LlamaIndex (Python) | `logbrew-sdk`, `llama-index-observability-logbrew` (0.1.1+) from PyPI, with `llama-index-core` 0.14+ and `llama-index-workflows` 2.16+ | [`llama-index-observability-logbrew`](https://github.com/LogBrewCo/sdk/tree/main/python/llama_index_observability_logbrew) |
| Go | Go module `github.com/LogBrewCo/sdk/go/logbrew` | [`go/logbrew`](https://github.com/LogBrewCo/sdk/tree/main/go/logbrew) |
| Gin | Go module `github.com/LogBrewCo/sdk/go/logbrew/gin` | [`go/logbrew/gin`](https://github.com/LogBrewCo/sdk/tree/main/go/logbrew/gin) |
| Ruby and Rails | `logbrew-sdk` gem in the Gemfile | [`logbrew-sdk`](https://github.com/LogBrewCo/sdk/tree/main/ruby/logbrew-ruby) |
| PHP, Laravel, Symfony | `logbrew/sdk` from Packagist | [`logbrew/sdk`](https://github.com/LogBrewCo/sdk/tree/main/php/logbrew-php) |
| Rust | `logbrew` crate with the `http` feature (and opt-in `persistence` for durable disk queueing) | [`logbrew`](https://github.com/LogBrewCo/sdk/tree/main/rust/logbrew) |
| Java and Spring | `co.logbrew:logbrew-sdk` from Maven Central | [`logbrew-java`](https://github.com/LogBrewCo/sdk/tree/main/java/logbrew-java) |
| Kotlin and Android | `co.logbrew:logbrew-kotlin` from Maven Central (0.2.4 or later for Android crash and ANR reporting) | [`logbrew-kotlin`](https://github.com/LogBrewCo/sdk/tree/main/kotlin/logbrew-kotlin) |
| .NET | `LogBrew` from NuGet | [`LogBrew`](https://github.com/LogBrewCo/sdk/tree/main/dotnet/logbrew-dotnet) |
| ASP.NET Core | `LogBrew.AspNetCore` from NuGet | [`LogBrew.AspNetCore`](https://github.com/LogBrewCo/sdk/tree/main/dotnet/logbrew-dotnet/src/LogBrew.AspNetCore) |
| Swift and Apple apps | Add `https://github.com/LogBrewCo/sdk.git` with SwiftPM and use the `LogBrew` product | [`logbrew-swift`](https://github.com/LogBrewCo/sdk/tree/main/swift/logbrew-swift) |
| Unity | `co.logbrew.unity` from OpenUPM | [`logbrew-unity`](https://github.com/LogBrewCo/sdk/tree/main/unity/logbrew-unity) |
| C | Source and header client | [`logbrew-c`](https://github.com/LogBrewCo/sdk/tree/main/c/logbrew-c) |
| C++ | CMake `FetchContent`; `logbrew setup --json` prints the block | [`logbrew-cpp`](https://github.com/LogBrewCo/sdk/tree/main/cpp/logbrew-cpp) |

## Express

```js
import express from "express";
import { logbrewMiddleware } from "@logbrew/express";

const app = express();
const logbrewServerApiKey = process.env.LOGBREW_SERVER_API_KEY;

if (logbrewServerApiKey) {
  app.use(logbrewMiddleware({
    serverApiKey: logbrewServerApiKey,
    onCaptureError(error) {
      console.error("LogBrew request capture failed", error);
    }
  }));
}
```

Register the error handler after the routes and before the app's own error
response handler:

```js
import { logbrewErrorHandler } from "@logbrew/express";

if (logbrewServerApiKey) {
  app.use(logbrewErrorHandler({
    serverApiKey: logbrewServerApiKey,
    onCaptureError(error) {
      console.error("LogBrew error capture failed", error);
    }
  }));
}
```

## Hono

```js
import { Hono } from "hono";
import { defineHandler } from "hono/handler";
import { logbrewHonoMiddleware } from "@logbrew/hono";

const app = new Hono();
app.use("*", logbrewHonoMiddleware({ serverApiKey: process.env.LOGBREW_SERVER_API_KEY, captureRequestLogs: true }));
app.get("/orders/:orderId", defineHandler((c) => {
  c.get("logbrew")?.log("order lookup started", { metadata: { stage: "read" } });
  return { ok: true, orderId: c.req.param("orderId") };
}));
```

- Each request creates a span named with the method and the matched route
  template, such as `GET /orders/:orderId`. A valid W3C `traceparent`
  continues the incoming trace.
- The middleware captures `c.error` and thrown errors as issues with the
  mechanism `hono.onError`. It skips 4xx errors such as
  `new HTTPException(404)` unless you set `captureClientErrors: true`.
- To use `app.onError`, add `logbrewHonoErrorHandler({ fallback })`. With both
  active, LogBrew captures each error 1 time.
- Set `captureRequestMetrics: true` to send the `http.server.duration`
  histogram. Pass `createLogBrewHonoLogger({ forward: console.log })` to
  `logger()` from `hono/logger` to connect the request logger.
- `LOGBREW_SERVICE_NAME` sets the service. Without it, the service is the
  `name` in `package.json`.

## Next.js (App Router)

```ts
// instrumentation.ts
import { createLogBrewNextRequestErrorHandler } from "@logbrew/next/instrumentation";

export const onRequestError = createLogBrewNextRequestErrorHandler({
  serverApiKey: process.env.LOGBREW_SERVER_API_KEY,
  onCaptureError(error) {
    console.error("LogBrew request-error capture failed", error);
  }
});
```

Issues get the release and environment from `LOGBREW_RELEASE` and
`LOGBREW_ENVIRONMENT`, or from `VERCEL_GIT_COMMIT_SHA` and `VERCEL_ENV`.
`LOGBREW_SERVICE_NAME` sets the service.

## Nuxt

Use a key of kind `browser` in `clientKey`.

```ts
// nuxt.config.ts
export default defineNuxtConfig({
  modules: ["@logbrew/nuxt"],
  logbrew: {
    clientKey: "LOGBREW_CLIENT_KEY",
    release: "web@1.2.3",
    environment: "production",
    serviceName: "checkout-web"
  }
});
```

- The browser side sends page views, Vue component errors as issues, and a
  span for each `fetch` and XHR request. Nuxt keeps its own error pages.
- To capture the Nitro server, set `NUXT_LOGBREW_SERVER_API_KEY` to a server
  ingest key outside source control. State that the module keeps the server key
  in the private runtime config and out of every client bundle. The server then
  sends a span for each page and API request and an issue for each error that a
  server route or server render throws. A 4xx response stays a span. The server
  side needs a Node.js compatible Nitro preset.
- `NUXT_PUBLIC_LOGBREW_CLIENT_KEY` sets the browser key at runtime.
- In a server route, call `event.context.logbrew?.setUser("user_123")` with
  an ID from your app. Set `captureRequestMetrics: true` to send the
  `http.server.duration` histogram.
- The auto-imported `useLogBrew()` returns the browser client. Call it only in
  browser code, such as `onMounted`.

## Astro

Use a key of kind `browser` in `clientKey`.

```js
import { defineConfig } from "astro/config";
import logbrew from "@logbrew/astro";

export default defineConfig({
  integrations: [logbrew({ clientKey: "LOGBREW_BROWSER_KEY" })]
});
```

- Each page sends page views, the visit source, a session, and an issue for
  each unhandled error and unhandled Promise rejection. That is the full setup
  for a static site.
- Every option ships in the page script, so every value is public. The build
  stops when it finds `apiKey` or `serverApiKey` in `astro.config`.
- For pages that Astro renders on demand on a Node.js server, install
  `@logbrew/node`, pass `server: true`, and set `LOGBREW_SERVER_API_KEY` in
  the server environment. Each request then sends a span named with the route
  pattern, such as `GET /checkout/[cartId]`, an `http.server.duration` metric,
  and an issue when a page or endpoint throws. Prerendered pages send nothing
  from the server.
- On a serverless host, leave `server` off and add the middleware in
  `src/middleware.js` with `flushOnRequest: true`:

```js
import { logbrewMiddleware } from "@logbrew/astro/middleware";
import { sequence } from "astro:middleware";

export const onRequest = sequence(logbrewMiddleware({ flushOnRequest: true }), yourMiddleware);
```

- Set `fetchSpans: true` so the browser span and the server span of a
  same-site `fetch` share 1 trace.
- To verify, open a page (including an on-demand server-rendered page) and read
  the events back with `logbrew read logs` and `logbrew read issues` before you
  report success.

## React

Use a key of kind `browser` in `clientKey`.

```js
import React from "react";
import {
  LogBrewErrorBoundary,
  LogBrewProvider,
  createLogBrewReactClient
} from "@logbrew/react";

const client = createLogBrewReactClient({
  clientKey: "LOGBREW_CLIENT_KEY"
});

export function App() {
  return React.createElement(
    LogBrewProvider,
    { client },
    React.createElement(
      LogBrewErrorBoundary,
      {
        fallback: ({ error, resetError }) => React.createElement(
          "button",
          { onClick: resetError },
          `Retry after ${error instanceof Error ? error.message : "React error"}`
        ),
        metadata: { section: "checkout" },
        onError: (_error, _info, event) => {
          console.info("captured LogBrew issue", event.id);
        }
      },
      React.createElement(CheckoutButton)
    )
  );
}
```

## FastAPI

```python
import logging

from fastapi import FastAPI
from logbrew_fastapi import init_logbrew

app = FastAPI()
logbrew = init_logbrew(
    app,
    service_name="checkout-api",
)
client = logbrew.client
logger = logging.getLogger("checkout-api")
logger.addHandler(logbrew.logging_handler)
```

`init_logbrew` reads the key from `LOGBREW_SERVER_API_KEY`.
`environment` defaults to `LOGBREW_ENVIRONMENT`, then `production`. The
release comes from `LOGBREW_RELEASE` when it is set.

## Django

```python
# settings.py
MIDDLEWARE = [
    "logbrew_django.LogBrewDjangoMiddleware",
    *MIDDLEWARE,
]
```

```python
# app startup code, for example at the end of settings.py
import logging
import os

from logbrew_django import configure_logbrew, get_active_logbrew_trace
from logbrew_sdk import HttpTransport, LogBrewClient, LogBrewLoggingHandler

client = LogBrewClient.create(
    api_key=os.environ["LOGBREW_SERVER_API_KEY"],
)
logger = logging.getLogger("checkout-api")
logger.addHandler(LogBrewLoggingHandler(client, metadata={"service": "checkout-api"}))
configure_logbrew(client=client, transport=HttpTransport(), service_name="checkout-api")
```

Set `LOGBREW_ENVIRONMENT` and `LOGBREW_RELEASE` in the app's environment.

## Flask

```python
from flask import Flask
from logbrew_flask import init_logbrew

app = Flask(__name__)
logbrew = init_logbrew(app)
client = logbrew.client
```

The initializer reads `LOGBREW_SERVER_API_KEY`, `LOGBREW_SERVICE_NAME`,
`LOGBREW_ENVIRONMENT`, and `LOGBREW_RELEASE`.

## Python AI frameworks

Both packages require Python 3.10 or newer, load `LOGBREW_SERVER_API_KEY`
through `LogBrewClient.create(transport=HttpTransport())`, and require
`client.shutdown()` before short scripts or jobs exit. Neither package sends
prompts, model output, documents, or tool arguments.

### LangChain (`langchain-logbrew` 0.1.1+)

```bash
python3 -m pip install langchain-logbrew
```

```python
from langchain.agents import create_agent
from logbrew_sdk import HttpTransport, LogBrewClient
from langchain_logbrew import LogBrewMiddleware

client = LogBrewClient.create(transport=HttpTransport())
agent = create_agent(
    "anthropic:claude-sonnet-4-5",
    tools=[lookup_order],
    middleware=[
        LogBrewMiddleware(client, agent_name="support", capture_metrics=True),
        *existing_middleware,  # retry and fallback middleware follow LogBrewMiddleware
    ],
)
```

Place `LogBrewMiddleware` first in `middleware`, ahead of any retry and fallback
middleware, so it wraps them as the outermost layer. Options: `agent_name`
(default `None`), `capture_errors` (default `True`), and `capture_metrics`
(default `False`). It emits `invoke_agent`, `chat`, and `execute_tool` spans,
plus issues for model or tool exceptions.

### LlamaIndex (`llama-index-observability-logbrew` 0.1.1+)

```bash
python3 -m pip install llama-index-observability-logbrew
```

```python
import logging
from logbrew_sdk import HttpTransport, LogBrewClient, LogBrewLoggingHandler
from llama_index.observability.logbrew import instrument_llama_index

client = LogBrewClient.create(transport=HttpTransport())
instrument_llama_index(client, capture_metrics=True)

logger = logging.getLogger("support-agent")
logger.addHandler(LogBrewLoggingHandler(client))
```

Call `instrument_llama_index` once before the first query or agent run. It uses
the LlamaIndex instrumentation module rather than the legacy callback manager.
Options: `capture_errors` (default `True`) and `capture_metrics` (default
`False`). The handler keeps the active trace open during runs so
`LogBrewLoggingHandler` records carry trace and span IDs and issues include
trace breadcrumbs (`llama-index-core` 0.14.22+ propagates the trace into sync
tool worker threads; write tools as `async def` on older releases).

### Opt-in GenAI metrics (`capture_metrics=True`)

`capture_metrics` defaults to `False` in both packages. When set to `True`,
both packages send OpenTelemetry GenAI metrics linked to each span's trace and
span IDs, operation, provider, model, agent name, tool name, and error type
(with no tool call ID and no content):

| Metric | Sent for | Unit |
| --- | --- | --- |
| `gen_ai.invoke_agent.duration` | each agent run | `s` |
| `gen_ai.client.inference.duration` | each model call | `s` |
| `gen_ai.execute_tool.duration` | each tool call | `s` |
| `gen_ai.client.inference.usage.input_tokens` | each model call reporting tokens | `{token}` |
| `gen_ai.client.inference.usage.output_tokens` | each model call reporting tokens | `{token}` |

Verify delivery with:

```bash
logbrew traces --project "$PROJECT_ID" --service "$SERVICE" --since 1h --json
logbrew read metrics --project "$PROJECT_ID" --service "$SERVICE" --since 1h --json
logbrew read issues --project "$PROJECT_ID" --service "$SERVICE" --since 1h --json
```

## Gin

Catch `SIGTERM` so that queued events are sent when the host stops the
service. Go does not run deferred calls when a signal ends the process.

```go
package main

import (
  "context"
  "errors"
  "net/http"
  "os"
  "os/signal"
  "syscall"
  "time"

  "github.com/LogBrewCo/sdk/go/logbrew"
  logbrewgin "github.com/LogBrewCo/sdk/go/logbrew/gin"
  "github.com/gin-gonic/gin"
)

func main() {
  ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
  defer stop()

  transport, err := logbrew.NewHTTPTransport(logbrew.HTTPTransportConfig{})
  must(err)
  client, err := logbrew.NewAutomaticClient(logbrew.Config{
    APIKey: os.Getenv("LOGBREW_SERVER_API_KEY"),
  }, logbrew.AutomaticDeliveryConfig{
    Transport: transport,
  })
  must(err)

  middleware, err := logbrewgin.NewMiddleware(logbrewgin.Config{
    Client:                   client,
    CaptureRequestMetrics:   true,
    CaptureServerErrorIssues: true,
    Metadata: map[string]any{
      "service":     "checkout-api",
      "environment": "production",
    },
  })
  must(err)

  router := gin.New()
  router.Use(gin.Recovery(), middleware)

  server := &http.Server{Addr: ":8080", Handler: router}
  go func() {
    if err := server.ListenAndServe(); !errors.Is(err, http.ErrServerClosed) {
      panic(err)
    }
  }()

  <-ctx.Done()
  stop()
  shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
  defer cancel()
  serverErr := server.Shutdown(shutdownCtx)
  _, err = client.Shutdown(nil)
  must(errors.Join(serverErr, err))
}

func must(err error) {
  if err != nil {
    panic(err)
  }
}
```

## Rails

```ruby
# Gemfile
gem "logbrew-sdk", "~> 0.1.18"
```

```bash
export LOGBREW_SERVER_API_KEY="your project-scoped server ingest key"
bin/rails server
```

No initializer is needed. Without `LOGBREW_SERVER_API_KEY`, the integration
stays off. `LOGBREW_SERVICE_NAME`, `LOGBREW_ENVIRONMENT`, and
`LOGBREW_RELEASE` set the service, environment, and release.

## ASP.NET Core

Set `LOGBREW_SERVER_API_KEY`, `LOGBREW_SERVICE_NAME`,
`LOGBREW_ENVIRONMENT`, and `LOGBREW_RELEASE` outside source control. Place
the middleware after routing:

```csharp
using LogBrew;

var builder = WebApplication.CreateBuilder(args);
builder.AddLogBrew();

var app = builder.Build();
app.UseRouting();
app.UseLogBrew();
app.MapGet("/", () => "ok");
app.Run();
```

## Rust

**Ask first** before adding crates, creating keys, or editing files. Show the
exact commands and code changes, ask a direct question, and wait for a yes.

Add the `logbrew` crate with `http`. Enable the opt-in `persistence` feature
when buffered events must survive client drops, crashes, network outages, or
process restarts:

```bash
cargo add logbrew --features http,persistence
```

```rust
use logbrew::{DiskQueueConfig, LogBrewClient, LogEvent};

let api_key = std::env::var("LOGBREW_SERVER_API_KEY")?;
let mut client = LogBrewClient::builder("checkout-service", "1.2.3")
    .api_key(api_key)
    .disk_queue(
        DiskQueueConfig::new("/var/lib/checkout/logbrew-queue")
            .with_max_events(500)
            .with_max_bytes(2 * 1024 * 1024),
    )
    .build()?;
client.log(
    "evt_log_001",
    "2026-06-02T10:00:00Z",
    LogEvent::new("worker started", "info"),
)?;
```

When configuring `DiskQueueConfig` (which backs the bounded delivery queue with
disk storage and zero new dependencies), note these 3 operational behaviors:

- Keys and disk permissions: load the API key from `LOGBREW_SERVER_API_KEY`,
  never from source code. The queue uses owner-only permissions (`0700`
  directory and `0600` event files on Unix) and never writes API keys to disk.
  Before capture returns, the client redacts, serializes, and checksums each
  event atomically.
- Single-owner directory lock: one client owns each queue directory at a time
  (a second live owner fails with `persistence_in_use`), while a restarted
  process reclaims a crashed owner's lock and replays valid events in FIFO
  order.
- Corruption recovery and background flush: on startup, recovery deletes
  corrupt, truncated, tampered, and leftover temporary files and counts every
  dropped corrupt file in `delivery_health().dropped_events` (document this
  counter so operators can monitor corruption drops). Pair `disk_queue` with
  `build_with_owned_transport` so the background worker flushes recovered
  events on open.

## OpenTelemetry (OTLP)

LogBrew ingests OpenTelemetry logs, traces, and metrics natively over
OTLP/HTTP with no LogBrew SDK. LogBrew stores OTLP data in the same way as SDK
data, so you read it in the dashboard, the CLI, and the MCP server in the same
way. See the [OpenTelemetry guide](https://docs.logbrew.co/guides/opentelemetry).

**Ask first** before creating an ingest key or editing deployment environment
variables or OpenTelemetry Collector configuration. Show the exact command
and configuration changes, ask a direct question, and wait for a yes.

| Signal | Endpoint |
| --- | --- |
| Logs | `POST https://api.logbrew.co/v1/logs` |
| Traces | `POST https://api.logbrew.co/v1/traces` |
| Metrics | `POST https://api.logbrew.co/v1/metrics` |

Send `application/x-protobuf` or `application/json`, with optional
`Content-Encoding: gzip`, and pass a project `server` ingest key in
`x-logbrew-key` or `Authorization: Bearer`.

OpenTelemetry SDK environment variables (set the base endpoint and the SDK adds
`/v1/logs`, `/v1/traces`, and `/v1/metrics`):

```bash
export OTEL_EXPORTER_OTLP_ENDPOINT="https://api.logbrew.co"
export OTEL_EXPORTER_OTLP_PROTOCOL="http/protobuf"
export OTEL_EXPORTER_OTLP_COMPRESSION="gzip"
export OTEL_EXPORTER_OTLP_HEADERS="x-logbrew-key=${LOGBREW_INGEST_KEY}"
export OTEL_SERVICE_NAME="checkout-api"
export OTEL_RESOURCE_ATTRIBUTES="service.version=checkout@1.4.2,deployment.environment.name=production"
export OTEL_BSP_SCHEDULE_DELAY="1000"
export OTEL_BLRP_SCHEDULE_DELAY="1000"
```

OpenTelemetry Collector `otlp_http` exporter (use `otlphttp` on Collector
versions before 0.144.0):

```yaml
exporters:
  otlp_http/logbrew:
    endpoint: https://api.logbrew.co
    compression: gzip
    headers:
      x-logbrew-key: ${env:LOGBREW_INGEST_KEY}

service:
  pipelines:
    logs:
      receivers: [otlp]
      exporters: [otlp_http/logbrew]
    traces:
      receivers: [otlp]
      exporters: [otlp_http/logbrew]
    metrics:
      receivers: [otlp]
      exporters: [otlp_http/logbrew]
```

LogBrew maps `service.name` to service, `service.version` to release, and
`deployment.environment.name` (or `deployment.environment`) to environment.
Keep `LOGBREW_INGEST_KEY` in your secret store, never in source control.

### Claude Code OpenTelemetry monitoring

Claude Code emits OpenTelemetry metrics and logs over OTLP/HTTP to
`https://api.logbrew.co` with no LogBrew SDK. Ask first before creating an
ingest key, editing `~/.claude/settings.json`, or creating a headers helper
script. Create a `cli` ingest key (a `server` ingest key also works) and export
these variables before you start `claude`:

```bash
export CLAUDE_CODE_ENABLE_TELEMETRY=1
export OTEL_METRICS_EXPORTER=otlp
export OTEL_LOGS_EXPORTER=otlp
export OTEL_EXPORTER_OTLP_PROTOCOL="http/protobuf"
export OTEL_EXPORTER_OTLP_ENDPOINT="https://api.logbrew.co"
export OTEL_EXPORTER_OTLP_HEADERS="x-logbrew-key=${LOGBREW_INGEST_KEY}"
export OTEL_EXPORTER_OTLP_COMPRESSION="gzip"
export OTEL_RESOURCE_ATTRIBUTES="deployment.environment.name=development"
export OTEL_METRIC_EXPORT_INTERVAL="10000"
export OTEL_LOGS_EXPORT_INTERVAL="5000"
```

LogBrew accepts OTLP over HTTP only (`http/protobuf` or `http/json`), never
`grpc`. Set `OTEL_EXPORTER_OTLP_ENDPOINT` to `https://api.logbrew.co` without
a trailing `/v1/logs` or `/v1/metrics`; Claude Code appends the signal path.
Raise or remove `OTEL_METRIC_EXPORT_INTERVAL` after testing to restore the
60-second default.

To keep telemetry active in every session without storing a static key in
`~/.claude/settings.json`, add the non-secret variables under `"env"` and set
`"otelHeadersHelper"` to an executable script that prints
`{"x-logbrew-key":"<value>"}` from `LOGBREW_INGEST_KEY`:

```json
{
  "env": {
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_METRICS_EXPORTER": "otlp",
    "OTEL_LOGS_EXPORTER": "otlp",
    "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "https://api.logbrew.co",
    "OTEL_EXPORTER_OTLP_COMPRESSION": "gzip",
    "OTEL_RESOURCE_ATTRIBUTES": "deployment.environment.name=development"
  },
  "otelHeadersHelper": "/path/to/logbrew-otel-headers.sh"
}
```

Claude Code omits prompt text and tool parameters by default. Enable
`OTEL_LOG_USER_PROMPTS=1` or `OTEL_LOG_TOOL_DETAILS=1` only when your security
policy allows them.

Claude Code sets `service.name` to `claude-code` in the terminal
(`claude-code-desktop` in the Claude Desktop Code tab). It exports metrics
(`claude_code.session.count`, `claude_code.token.usage`,
`claude_code.cost.usage`, `claude_code.active_time.total`,
`claude_code.lines_of_code.count`, `claude_code.code_edit_tool.decision`) and
log events (`claude_code.user_prompt`, `claude_code.api_request`,
`claude_code.api_error`, `claude_code.tool_result`,
`claude_code.tool_decision`).

To verify delivery, run a test prompt (`claude -p "List the files in this directory."`),
wait up to 10 seconds, and read back logs and metrics:

```bash
logbrew read logs --project "$PROJECT_ID" --service claude-code --since 1h --json
logbrew read metrics --project "$PROJECT_ID" --service claude-code --since 1h --json
```

Confirm that `claude_code.api_request` logs and `claude_code.session.count` or
`claude_code.token.usage` metrics appear under service `claude-code`. See the
[Claude Code OpenTelemetry guide](https://docs.logbrew.co/guides/claude-code-telemetry).

## Kotlin Android crash and ANR reporting

Add `co.logbrew:logbrew-kotlin:0.2.4` or later. Call
`LogBrewAndroid.installCrashReporting(...)` 1 time from
`Application.onCreate`. Use only a key of kind `browser` (`--kind browser`) in
`apiKey`, never a `server`, `read`, or other key kind. Android apps never read
`LOGBREW_SERVER_API_KEY`.

```kotlin
class ShopApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        val client = LogBrewAndroid.createClient(apiKey = "LOGBREW_API_KEY", appName = "shop-android")
        LogBrewAndroid.installCrashReporting(context = this, client = client)
    }
}
```

- An uncaught exception becomes an issue with the mechanism
  `android.uncaught`, `handled: false`, and the level `critical`. The SDK
  saves the crash and the queued events to app storage, then calls the
  handler that was installed before, so other crash tools still work.
- On Android 11 or later, the next launch reads `ApplicationExitInfo` and
  sends 1 issue for each ANR (`android.anr`, with the main thread frames) and
  each native crash (`android.native_crash`, with no frames).
- Delivery, first launch, and privacy: state all 3 behaviors when setting up
  Android crash reporting. Stored reports go out on a background thread on the
  next launch (default transport `HttpTransport()`; pass `transport = ...` for
  custom endpoint, headers, or timeouts). The first launch with crash
  reporting installed reports no earlier ANRs or native crashes. The SDK sends
  no exception message and no ANR description.
- The store keeps the 16 newest reports and deletes a report only after the
  API accepts it or rejects it as invalid. A `429` with `Retry-After` or
  `code: "rate_limited"` waits and sends again.
- If the app has its own crash handler, report from it with
  `LogBrewAndroid.captureThrowable(..., handled = false)`.

To verify, trigger a test crash in a debug build, open the app again, and read
issues back with `logbrew read issues`.

## Campaign visit source attribution

**Ask first** before installing packages or editing client files. Show the
exact install commands and attribution code changes, ask a direct question, and
wait for a yes.

Browser SDKs read `utm_source`, `utm_medium`, `utm_campaign`, and
`referrer_domain` automatically. Mobile and game SDKs record nothing until the
app calls their opt-in visit source API with the link that opened the app:

- React Native (`@logbrew/react-native` 0.1.55+): call
  `createReactNativeVisitSourceListener(client, Linking)` once after creating
  the client to read `Linking.getInitialURL()` and later `url` events, or call
  `setReactNativeVisitSource(client, url, { referrer })` when the app receives
  the link and optional referring web URL separately.
- Kotlin and Android (`logbrew-kotlin`): call
  `LogBrewClient.setVisitSource(link, referrer)` (or `client.setVisitSource(link)`)
  from `Activity.onCreate` and `Activity.onNewIntent` using `intent?.dataString`
  and `referrer?.toString()`. An `android-app://` referrer is not a web site and
  sets no `referrer_domain`.
- Unity (`logbrew-unity`): call `LogBrewClient.SetVisitSource(Application.absoluteURL)`
  at startup when non-empty and subscribe `Application.deepLinkActivated` to
  `client.SetVisitSource(link)` (pass a second `referrer` argument if the game
  obtains the referring web page separately).

```js
import { Linking } from "react-native";
import { createReactNativeVisitSourceListener, setReactNativeVisitSource } from "@logbrew/react-native";

const stopVisitSource = createReactNativeVisitSourceListener(client, Linking);
setReactNativeVisitSource(client, url, { referrer: "https://news.example.org/story" });
```

```kotlin
val link = intent?.dataString ?: return
client.setVisitSource(link, referrer?.toString())
```

```csharp
if (!string.IsNullOrEmpty(Application.absoluteURL))
{
    client.SetVisitSource(Application.absoluteURL);
}
Application.deepLinkActivated += link => client.SetVisitSource(link);
```

Shared attribution bounds across all 3 SDKs:

- Reads only `utm_source`, `utm_medium`, `utm_campaign`, and the host name of an
  outside web referrer (`referrer_domain`). Reads no other query parameters, no
  link path, no referrer path, and no value longer than 100 characters.
- Each call replaces the previous link source, so a link without campaign values
  clears it. A launch without a link (home screen or launcher) changes nothing.
- Explicit tags set on client or event context win over visit source tags.
- 32-tag limit: in `logbrew-kotlin` and `logbrew-unity`, events whose own tags
  plus source tags exceed 32 keep only their own tags; in `@logbrew/react-native`,
  events keep only client tags when client plus source tags exceed 32, and the
  client rejects an event whose event, client, and source tags together exceed 32.

Verify delivery by reading a unique marker event back with
`logbrew read logs --project "$PROJECT_ID" --search "$MARKER" --since 1h --json`
as the primary read-back check before reporting success.

## Apple Swift iOS diagnostics

**Ask first** before adding the SwiftPM package or editing project files. Show
the package addition and code changes, ask a direct question, and wait for a
yes.

On iOS, keep the single-owner `NativeCrashCapture` installed and alive for the
lifetime of the app. It tracks active, background, and normal exit transitions.
On the next launch, an unfinished foreground run produces a fatal
`foreground_termination` issue timestamped at detection. LogBrew skips this
inference after a clean exit, reboot, app or OS update, or a fatal report for
the same run. When KSCrash recorded critical memory pressure or a memory limit,
the issue reports `"Possible memory termination"` (the marker alone cannot
confirm the cause).

Await MetricKit diagnostics before reading or replaying pending reports so
MetricKit can identify the cause and supply native frames:

```swift
try await crashCapture.waitForPendingDiagnostics()
let replay = try crashCapture.replayPendingReports(in: client, transport: transport)
```

- `waitForPendingDiagnostics()` ends when a matching MetricKit report arrives
  or 30 seconds after installation, and returns immediately when no pending
  inference exists.
- Reading or replaying reports ends the wait and fixes their contents for
  retries. A late MetricKit diagnosis for the same run does not create a second
  crash (one fatal issue per run across KSCrash, foreground markers, and
  delayed MetricKit reports).
- Fatal MetricKit issues use `watchdog` and `memory_termination` (apps built
  with the iOS 27 SDK can also receive dedicated memory exception reports on
  iOS 27 and later).
- Nonfatal MetricKit diagnostics: also tell the person that MetricKit reports
  nonfatal CPU, disk write, and hang diagnostics, which can include durations
  in milliseconds or bytes written.
- Storage and privacy: note all of these bounds when documenting setup: the
  SDK retains up to `maxStoredReports` diagnostics in the owner-only private
  crash directory, matches reports locally by process ID, and uploads none of
  the 4 restricted fields (no raw MetricKit payload, no termination text, no
  binary name, and no process ID).
- Symbolication and optional integrations: configure `NativeArtifactIdentity`
  with exact project, release, environment, and service values for hosted dSYM
  symbolication. The same Apple diagnostics ship in `@logbrew/react-native`,
  and the optional in-app hang watchdog (`NativeHangWatchdogConfiguration`)
  runs independently of MetricKit on the same `NativeCrashCapture` owner.
- Verify delivery with `logbrew read issues` before reporting success.

## Signed-out CLI setup

When the `logbrew` CLI is not signed in, `logbrew setup --yes --json` (or
`logbrew setup --yes --project "$PROJECT_ID" --json`) runs without browser
sign-in when `LOGBREW_SERVER_API_KEY` and a project UUID (`--project`,
`LOGBREW_PROJECT_ID`, or `LOGBREW_PROJECT`) already exist.

- Resolution order: explicit `--project` wins for the project ID; otherwise
  the CLI checks the process environment first, then `.env.local`, then `.env`,
  walking upward to the Git repository root (or the current directory outside a
  Git repository). Dotenv parsing supports quoted values, `export` prefixes,
  and inline comments.
- Setup behavior: skips browser sign-in, installs the SDK, writes init code,
  keeps existing env values without writing a placeholder key, and verifies the
  key directly through SDK ingest (accepting HTTP `200` or `202` confirmation).
- Fail-closed guards: rejects invalid ingest keys, invalid or conflicting
  project UUIDs, and symlinked env files before completing setup.
- Approval and read-back: ask first before running `logbrew setup --yes --json`
  because `--yes` installs packages and modifies files. Then verify event
  read-back in step 6 (or give the person the read-back command when no CLI read
  access is configured).

## Other runtimes

Open the package README from the table. It shows the install and setup
code, and most READMEs have a "Read Events Back" section. Use the HTTP
transport of the released package; a recording or preview transport sends
nothing.
