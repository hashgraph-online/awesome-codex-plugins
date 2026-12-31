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

The Node.js, Python, Ruby, Go, PHP, Java, Kotlin JVM (`0.2.7`), .NET, Rust,
server-side Swift on macOS and Linux (`0.1.29`), C (`0.2.3`), and C++ (`0.2.4`)
clients read `LOGBREW_SERVER_API_KEY` when the code passes no key. A key passed
in code wins. Browser and mobile clients (including Android, iOS, tvOS, and
watchOS) never read it.

## Packages

| Runtime or framework | Packages | Guide | Package README |
| --- | --- | --- | --- |
| Node.js | `@logbrew/sdk`, `@logbrew/node` from npm | [Node.js](https://docs.logbrew.co/guides/node-logging) | [`@logbrew/node`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-node) |
| Express | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/express` from npm, with `express` | [Express](https://docs.logbrew.co/guides/express-logging) | [`@logbrew/express`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-express) |
| Fastify | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/fastify` from npm, with `fastify` | [Fastify](https://docs.logbrew.co/guides/fastify) | [`@logbrew/fastify`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-fastify) |
| Hono | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/hono` from npm, with `hono` 5 or later | [Hono](https://docs.logbrew.co/guides/hono) | [`@logbrew/hono`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-hono) |
| NestJS | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/nestjs` from npm, with `@nestjs/common`, `@nestjs/core`, `@nestjs/platform-express`, `reflect-metadata`, `rxjs` | [NestJS](https://docs.logbrew.co/guides/nestjs) | [`@logbrew/nestjs`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-nestjs) |
| Next.js | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/next` from npm, with `next`, `react`, `react-dom` | [Next.js](https://docs.logbrew.co/guides/nextjs) | [`@logbrew/next`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-next) |
| React | `@logbrew/sdk`, `@logbrew/browser`, `@logbrew/react` from npm, with `react` | [React](https://docs.logbrew.co/guides/react) | [`@logbrew/react`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-react) |
| Browser | `@logbrew/sdk`, `@logbrew/browser` from npm | [Browser](https://docs.logbrew.co/guides/browser) | [`@logbrew/browser`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-browser) |
| Vue | `@logbrew/sdk`, `@logbrew/browser`, `@logbrew/vue` from npm, with `vue` | [Vue](https://docs.logbrew.co/guides/vue) | [`@logbrew/vue`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-vue) |
| Nuxt | `@logbrew/nuxt`, `@logbrew/vue`, `@logbrew/browser`, `@logbrew/node`, `@logbrew/sdk` from npm, with Nuxt 4 or later | [Nuxt](https://docs.logbrew.co/guides/nuxt) | [`@logbrew/nuxt`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-nuxt) |
| Angular | `@logbrew/sdk`, `@logbrew/browser`, `@logbrew/angular` from npm, with `@angular/core` | [Angular](https://docs.logbrew.co/guides/angular) | [`@logbrew/angular`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-angular) |
| Svelte and SvelteKit | `@logbrew/sdk`, `@logbrew/browser`, `@logbrew/svelte` from npm | [Svelte](https://docs.logbrew.co/guides/svelte) | [`@logbrew/svelte`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-svelte) |
| Astro | `@logbrew/astro`, `@logbrew/browser`, `@logbrew/sdk` from npm, with Astro 5 or later. Add `@logbrew/node` for server requests | [Astro](https://docs.logbrew.co/guides/astro) | [`@logbrew/astro`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-astro) |
| React Native | `@logbrew/sdk`, `@logbrew/react-native` from npm | [React Native](https://docs.logbrew.co/guides/react-native) | [`@logbrew/react-native`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-react-native) |
| Cloudflare Workers | `@logbrew/sdk` from npm (edge-safe, no `@logbrew/node`) | [Cloudflare Workers](https://docs.logbrew.co/guides/cloudflare-workers) | [`@logbrew/sdk`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-js) |
| AWS Lambda | `@logbrew/sdk`, `@logbrew/node` (Node.js) or `logbrew-sdk` (Python) | [AWS Lambda](https://docs.logbrew.co/guides/aws-lambda) | [`@logbrew/node`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-node), [`logbrew-sdk`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_py) |
| RabbitMQ | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/amqplib` from npm, with `amqplib` | [RabbitMQ](https://docs.logbrew.co/guides/rabbitmq) | [`@logbrew/amqplib`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-amqplib) |
| AWS SQS | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/aws-sqs` from npm, with `@aws-sdk/client-sqs` | [AWS SQS](https://docs.logbrew.co/guides/aws-sqs) | [`@logbrew/aws-sqs`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-aws-sqs) |
| BullMQ | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/bullmq` from npm, with `bullmq` | [BullMQ](https://docs.logbrew.co/guides/bullmq) | [`@logbrew/bullmq`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-bullmq) |
| KafkaJS | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/kafkajs` from npm, with `kafkajs` | [KafkaJS](https://docs.logbrew.co/guides/kafka) | [`@logbrew/kafkajs`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-kafkajs) |
| Prisma | `@logbrew/sdk`, `@logbrew/node`, `@logbrew/prisma` from npm, with `@prisma/client` 7 or later (`@logbrew/prisma@0.1.4` for Prisma 5 or 6) | [Prisma](https://docs.logbrew.co/guides/prisma) | [`@logbrew/prisma`](https://github.com/LogBrewCo/sdk/tree/main/js/logbrew-prisma) |
| Python | `logbrew-sdk` from PyPI | [Python](https://docs.logbrew.co/guides/python-logging) | [`logbrew-sdk`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_py) |
| FastAPI | `logbrew-fastapi` from PyPI | [FastAPI](https://docs.logbrew.co/guides/fastapi) | [`logbrew-fastapi`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_fastapi) |
| Django | `logbrew-sdk`, `logbrew-django` from PyPI | [Django](https://docs.logbrew.co/guides/django) | [`logbrew-django`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_django) |
| Flask | `logbrew-sdk`, `logbrew-flask` from PyPI | [Flask](https://docs.logbrew.co/guides/flask) | [`logbrew-flask`](https://github.com/LogBrewCo/sdk/tree/main/python/logbrew_flask) |
| LangChain (Python) | `logbrew-sdk`, `langchain-logbrew` (0.1.1+) from PyPI, with `langchain` 1.0+ | [LangChain](https://docs.logbrew.co/guides/langchain) | [`langchain-logbrew`](https://github.com/LogBrewCo/sdk/tree/main/python/langchain_logbrew) |
| LlamaIndex (Python) | `logbrew-sdk`, `llama-index-observability-logbrew` (0.1.1+) from PyPI, with `llama-index-core` 0.14+ and `llama-index-workflows` 2.16+ | [LlamaIndex](https://docs.logbrew.co/guides/llamaindex) | [`llama-index-observability-logbrew`](https://github.com/LogBrewCo/sdk/tree/main/python/llama_index_observability_logbrew) |
| OpenAI Agents SDK (Python) | `logbrew-sdk`, `openai-agents-logbrew` from PyPI, with `openai-agents` 0.2.0+ | [OpenAI Agents SDK](https://docs.logbrew.co/guides/openai-agents) | [`openai-agents-logbrew`](https://github.com/LogBrewCo/sdk/tree/main/python/openai_agents_logbrew) |
| Go | Go module `github.com/LogBrewCo/sdk/go/logbrew` | [Go](https://docs.logbrew.co/guides/go) | [`go/logbrew`](https://github.com/LogBrewCo/sdk/tree/main/go/logbrew) |
| Gin | Go module `github.com/LogBrewCo/sdk/go/logbrew/gin` | [Gin](https://docs.logbrew.co/guides/gin) | [`go/logbrew/gin`](https://github.com/LogBrewCo/sdk/tree/main/go/logbrew/gin) |
| Go OpenTelemetry bridge | Go module `github.com/LogBrewCo/sdk/go/logbrew/otel` (Go 1.26.0 or later) | [OpenTelemetry](https://docs.logbrew.co/guides/opentelemetry), [Go](https://docs.logbrew.co/guides/go) | [`go/logbrew/otel`](https://github.com/LogBrewCo/sdk/tree/main/go/logbrew/otel) |
| Go Asynq | Go module `github.com/LogBrewCo/sdk/go/logbrew/asynq` (Go 1.26.0 or later) | [Go](https://docs.logbrew.co/guides/go) | [`go/logbrew/asynq`](https://github.com/LogBrewCo/sdk/tree/main/go/logbrew/asynq) |
| Ruby and Rails | `logbrew-sdk` gem in the Gemfile | [Ruby](https://docs.logbrew.co/guides/ruby), [Rails](https://docs.logbrew.co/guides/rails) | [`logbrew-sdk`](https://github.com/LogBrewCo/sdk/tree/main/ruby/logbrew-ruby) |
| PHP, Laravel, Symfony | `logbrew/sdk` from Packagist | [PHP](https://docs.logbrew.co/guides/php), [Laravel](https://docs.logbrew.co/guides/laravel), [Symfony](https://docs.logbrew.co/guides/symfony) | [`logbrew/sdk`](https://github.com/LogBrewCo/sdk/tree/main/php/logbrew-php) |
| Rust | `logbrew` crate with the `http` feature (and opt-in `persistence` for durable disk queueing) | [Rust](https://docs.logbrew.co/guides/rust) | [`logbrew`](https://github.com/LogBrewCo/sdk/tree/main/rust/logbrew) |
| Java and Spring | `co.logbrew:logbrew-sdk` from Maven Central | [Java](https://docs.logbrew.co/guides/java) | [`logbrew-java`](https://github.com/LogBrewCo/sdk/tree/main/java/logbrew-java) |
| Kotlin and Android | `co.logbrew:logbrew-kotlin` from Maven Central (current 0.2.7; 0.2.4 or later for Android crash and ANR reporting) | [Kotlin](https://docs.logbrew.co/guides/kotlin), [Android](https://docs.logbrew.co/guides/android) | [`logbrew-kotlin`](https://github.com/LogBrewCo/sdk/tree/main/kotlin/logbrew-kotlin) |
| Kotlin OkHttp | `co.logbrew:logbrew-kotlin-okhttp` from Maven Central (current 0.2.7) | [Kotlin](https://docs.logbrew.co/guides/kotlin) | [`logbrew-kotlin-okhttp`](https://github.com/LogBrewCo/sdk/tree/main/kotlin/logbrew-kotlin-okhttp) |
| .NET | `LogBrew` from NuGet | [SDK guide](https://docs.logbrew.co/guides/sdk-ingestion) | [`LogBrew`](https://github.com/LogBrewCo/sdk/tree/main/dotnet/logbrew-dotnet) |
| ASP.NET Core | `LogBrew.AspNetCore` from NuGet | [ASP.NET Core](https://docs.logbrew.co/guides/aspnetcore) | [`LogBrew.AspNetCore`](https://github.com/LogBrewCo/sdk/tree/main/dotnet/logbrew-dotnet/src/LogBrew.AspNetCore) |
| Swift and Apple apps | Add `https://github.com/LogBrewCo/sdk.git` with SwiftPM and use the `LogBrew` product | [Swift](https://docs.logbrew.co/guides/swift) | [`logbrew-swift`](https://github.com/LogBrewCo/sdk/tree/main/swift/logbrew-swift) |
| Objective-C | Add `https://github.com/LogBrewCo/sdk.git` with SwiftPM and use the `LogBrewObjC` product, or copy the source files | [Objective-C](https://docs.logbrew.co/guides/objc) | [`logbrew-objc`](https://github.com/LogBrewCo/sdk/tree/main/objc/logbrew-objc) |
| Unity | `co.logbrew.unity` from OpenUPM | [Unity](https://docs.logbrew.co/guides/unity) | [`logbrew-unity`](https://github.com/LogBrewCo/sdk/tree/main/unity/logbrew-unity) |
| C | Source and header client (`0.2.3`, tag `c/logbrew-c/v0.2.3`; pass `NULL` or `""` to read `LOGBREW_SERVER_API_KEY`) | [C and C++](https://docs.logbrew.co/guides/c-cpp) | [`logbrew-c`](https://github.com/LogBrewCo/sdk/tree/main/c/logbrew-c) |
| C++ | CMake `FetchContent` (`0.2.4`, tag `cpp/logbrew-cpp/v0.2.4`; pass `""` to read `LOGBREW_SERVER_API_KEY`); `logbrew setup --json` prints the block | [C and C++](https://docs.logbrew.co/guides/c-cpp) | [`logbrew-cpp`](https://github.com/LogBrewCo/sdk/tree/main/cpp/logbrew-cpp) |
| Elixir, Phoenix, and Oban | OpenTelemetry OTLP/HTTP (no LogBrew SDK needed) | [Phoenix](https://docs.logbrew.co/guides/phoenix), [Oban](https://docs.logbrew.co/guides/oban) | OpenTelemetry OTLP/HTTP |
| Flutter and Dart | OpenTelemetry OTLP/HTTP (no LogBrew SDK needed) | [OpenTelemetry](https://docs.logbrew.co/guides/opentelemetry) | OpenTelemetry OTLP/HTTP |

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
- Error capture scope (state all 3 behaviors in the setup plan): thrown errors
  and `c.error` become issues with mechanism `hono.onError`; 4xx errors such as
  `new HTTPException(404)` are skipped unless you set `captureClientErrors: true`;
  and adding `logbrewHonoErrorHandler({ fallback })` to `app.onError` alongside
  the middleware still captures each error 1 time.
- Set `captureRequestMetrics: true` to send the `http.server.duration`
  histogram. Pass `createLogBrewHonoLogger({ forward: console.log })` to
  `logger()` from `hono/logger` to connect the request logger.
- `LOGBREW_SERVICE_NAME` sets the service. Without it, the service is the
  `name` in `package.json`.

## Next.js (App Router)

```ts
// instrumentation.ts
import {
  createLogBrewNextRegister,
  createLogBrewNextRequestErrorHandler
} from "@logbrew/next/instrumentation";

export const register = createLogBrewNextRegister();

export const onRequestError = createLogBrewNextRequestErrorHandler({
  onCaptureError(error) {
    console.error("LogBrew request-error capture failed", error);
  }
});
```

Both hooks read `LOGBREW_SERVER_API_KEY` from the environment. In the Node.js
runtime, `register` sends server `console.warn` and `console.error` calls as
logs and uncaught exceptions and unhandled rejections as issues. Without a key,
or in the Edge runtime, `register` does nothing so `next build` needs no key.
Issues and logs get the release and environment from `LOGBREW_RELEASE` and
`LOGBREW_ENVIRONMENT`, or from `VERCEL_GIT_COMMIT_SHA` and `VERCEL_ENV`.
`LOGBREW_SERVICE_NAME` sets the service.

## Nuxt

Set `clientKey` in `logbrew` in `nuxt.config.ts` to a key of kind `browser`
(never a server key), loaded from `process.env.NUXT_PUBLIC_LOGBREW_CLIENT_KEY`
rather than omitting `clientKey` or hardcoding a key.

```ts
// nuxt.config.ts
export default defineNuxtConfig({
  modules: ["@logbrew/nuxt"],
  logbrew: {
    clientKey: process.env.NUXT_PUBLIC_LOGBREW_CLIENT_KEY,
    release: process.env.LOGBREW_RELEASE,
    environment: process.env.LOGBREW_ENVIRONMENT || "production",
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
- The auto-imported `useLogBrew()` returns `LogBrewVueContext`, so send custom
  events with `useLogBrew().client.log(...)` and flush with
  `useLogBrew().flush()`. Call it only in browser code, such as `onMounted`.

## Astro

**Ask first** before creating keys, installing packages, or editing
`astro.config` or `src/middleware.js`. Show each install command and file
change with all values filled in, ask a direct question, and stop and wait for
a yes before applying each step.

Use a key of kind `browser` in `clientKey`, loaded from a public environment
variable such as `process.env.PUBLIC_LOGBREW_CLIENT_KEY` in `astro.config`
(never hardcode a key or pass a server key). Pass `service`, `environment`,
and a deployment `release` from the environment (never hardcode a fixed release
literal).

```js
import { defineConfig } from "astro/config";
import logbrew from "@logbrew/astro";

export default defineConfig({
  integrations: [
    logbrew({
      clientKey: process.env.PUBLIC_LOGBREW_CLIENT_KEY,
      service: "shop-web",
      environment: process.env.LOGBREW_ENVIRONMENT || "production",
      release: process.env.LOGBREW_RELEASE
    })
  ]
});
```

- Each page sends page views, the visit source, a session, and an issue for
  each unhandled error and unhandled Promise rejection. That is the full setup
  for a static site.
- Every option ships in the page script, so every value is public. The build
  stops when it finds `apiKey` or `serverApiKey` in `astro.config`.
- For pages that Astro renders on demand on a Node.js server, install
  `@logbrew/node`, pass `server: true`, and set `LOGBREW_SERVER_API_KEY`,
  `LOGBREW_SERVICE_NAME`, `LOGBREW_ENVIRONMENT`, and `LOGBREW_RELEASE` in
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
  the events back with `logbrew read actions`, `logbrew read traces`, and
  `logbrew read issues` before you report success. Default Astro capture emits
  page-view actions, traces, and issues rather than logs; pass `consoleLevels`
  (such as `["warn", "error"]`) to `logbrew(...)` if you also want to capture
  and verify browser console logs with `logbrew read logs`.

## React

Use a key of kind `browser` in `clientKey`, loaded from your bundler's public
environment variable (such as `import.meta.env.VITE_LOGBREW_CLIENT_KEY` in Vite
or `process.env.NEXT_PUBLIC_LOGBREW_CLIENT_KEY` in Next.js).

`createLogBrewReactClient(...)` creates a client without a transport, so call
`installLogBrewBrowser({ client })` from `@logbrew/browser` to enable browser
delivery (keepalive flushing on `pagehide` and `visibilitychange`, page views,
breadcrumbs, and global error capture). Set `service`, `environment`, and a
build-provided `release` in `context.resource` (never hardcode a fixed release
literal).

```js
import React from "react";
import { installLogBrewBrowser } from "@logbrew/browser";
import {
  LogBrewErrorBoundary,
  LogBrewProvider,
  createLogBrewReactClient
} from "@logbrew/react";

const release = import.meta.env.VITE_LOGBREW_RELEASE;
const client = createLogBrewReactClient({
  clientKey: import.meta.env.VITE_LOGBREW_CLIENT_KEY,
  context: {
    schemaVersion: 1,
    resource: {
      service: { name: "checkout-web" },
      deployment: {
        environment: import.meta.env.VITE_LOGBREW_ENVIRONMENT || "production",
        ...(release ? { release } : {})
      }
    }
  }
});
const browser = installLogBrewBrowser({ client });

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

Use `browser.flush()` or `browser.shutdown()` (or pass `browser.transport` to
`useLogBrewActions().flush(...)`) when flushing manually. Verify delivery with
`logbrew read actions`, `logbrew read traces`, or `logbrew read issues` before
reporting success.

## Prisma

**Ask first** before installing packages, creating keys, or editing database
client files. Show each install command and code change, ask a direct
question, and wait for a yes.

Install `@logbrew/sdk`, `@logbrew/node`, `@logbrew/prisma`, and `@prisma/client`:

```bash
npm install @logbrew/sdk @logbrew/node @logbrew/prisma @prisma/client
```

`@logbrew/prisma` supports Prisma ORM 7 and later, which connects through a
driver adapter such as `@prisma/adapter-better-sqlite3`. On Prisma 5 or 6,
install `@logbrew/prisma@0.1.4`. Load a project-scoped server ingest key from
`LOGBREW_SERVER_API_KEY`:

```ts
import { createLogBrewNodeClient } from "@logbrew/node";
import { instrumentLogBrewPrismaClient } from "@logbrew/prisma";
import { PrismaBetterSqlite3 } from "@prisma/adapter-better-sqlite3";
import { PrismaClient } from "./generated/prisma/client";

const logbrew = createLogBrewNodeClient({
  serverApiKey: process.env.LOGBREW_SERVER_API_KEY,
  context: {
    schemaVersion: 1,
    resource: {
      service: {
        name: "checkout-api",
        ...(process.env.LOGBREW_RELEASE ? { version: process.env.LOGBREW_RELEASE } : {})
      }
    }
  }
});

const prisma = new PrismaClient({
  adapter: new PrismaBetterSqlite3({ url: process.env.DATABASE_URL ?? "file:./dev.db" }),
  log: (["info", "warn", "error"] as const).map((level) => ({ emit: "event" as const, level }))
});
const prismaTracing = instrumentLogBrewPrismaClient(prisma, {
  client: logbrew,
  databaseName: "app",
  metadata: {
    ...(process.env.LOGBREW_RELEASE ? { release: process.env.LOGBREW_RELEASE } : {}),
    service: "checkout-api"
  }
});

await prismaTracing.client.order.findMany();
```

- Uses Prisma Client extensions (`isInstalled()` and `uninstall()`), so LogBrew
  does not patch Prisma globally or manage database connections. Use
  `createLogBrewPrismaExtension()` to attach the extension yourself or
  `prismaOperationWithLogBrewSpan()` to wrap one operation.
- Each operation emits 1 database span (`dbSystem: "prisma"`, `prismaAction`,
  `prismaModel`, duration, status, and row count when available), 1
  `db.client.operation.duration` histogram in milliseconds, and 1 breadcrumb.
  A failed operation creates 1 handled issue with the exception type and stack
  frames on the active trace.
- Privacy defaults: captures Prisma `info`, `warn`, and `error` log events on
  the active trace, and never captures Prisma `query` events, SQL text, Prisma
  `args`, result objects, connection details, exception messages, baggage, or
  tracestate.

Verify delivery with `logbrew traces --project "$PROJECT_ID" --service "$SERVICE" --since 1h --json`
and `logbrew read logs --project "$PROJECT_ID" --search "$MARKER" --since 1h --json`
before reporting success.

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
logger.setLevel(logging.INFO)
logger.addHandler(logbrew.logging_handler)
```

`init_logbrew` reads the key from `LOGBREW_SERVER_API_KEY`.
`environment` defaults to `LOGBREW_ENVIRONMENT`, then `production`. Read the
release from `LOGBREW_RELEASE` set by a deployment or build identifier
environment variable (such as a deploy tag or commit SHA). Never hardcode a
fixed literal like `1.0.0`, `latest`, or a branch name, even as a local
default. Set `logger.setLevel(logging.INFO)` so Python's default `WARNING`
level does not drop `logger.info(...)` logs.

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

from logbrew_django import configure_logbrew
from logbrew_sdk import HttpTransport, LogBrewClient, LogBrewLoggingHandler

client = LogBrewClient.create()
logger = logging.getLogger("checkout-api")
logger.setLevel(logging.INFO)
logger.addHandler(LogBrewLoggingHandler(client, metadata={"service": "checkout-api"}))
configure_logbrew(client=client, transport=HttpTransport(), service_name="checkout-api")
```

`LogBrewClient.create()` reads `LOGBREW_SERVER_API_KEY`, `LOGBREW_ENVIRONMENT`,
and `LOGBREW_RELEASE` from the app's environment. Set
`logger.setLevel(logging.INFO)` so Python's default `WARNING` level does not
drop `logger.info(...)` logs.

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

Both packages require Python 3.10 or newer. State all 3 key, lifecycle, and
privacy rules in the setup plan: load `LOGBREW_SERVER_API_KEY` from the
environment through `LogBrewClient.create(transport=HttpTransport())`, include
an active `client.shutdown()` call (not commented out) before short scripts or
jobs exit, and note that neither package sends prompts, model output,
documents, or tool arguments.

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

try:
    agent.invoke({"messages": [{"role": "user", "content": "Where is order 42?"}]})
finally:
    client.shutdown()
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
import asyncio
import logging
from logbrew_sdk import HttpTransport, LogBrewClient, LogBrewLoggingHandler
from llama_index.observability.logbrew import instrument_llama_index

client = LogBrewClient.create(transport=HttpTransport())
instrument_llama_index(client, capture_metrics=True)

logger = logging.getLogger("support-agent")
logger.setLevel(logging.INFO)
logger.addHandler(LogBrewLoggingHandler(client))

try:
    asyncio.run(run_agent())
finally:
    client.shutdown()
```

Call `instrument_llama_index` once before the first query or agent run. It uses
the LlamaIndex instrumentation module rather than the legacy callback manager.
Options: `capture_errors` (default `True`) and `capture_metrics` (default
`False`). Set `logger.setLevel(logging.INFO)` so Python's default `WARNING`
level does not drop `INFO` logs. Attach `LogBrewLoggingHandler(client)` to the
app logger and note both effects in the setup plan: `LogBrewLoggingHandler`
attaches active trace and span IDs to logs and includes trace breadcrumbs on
issues (`llama-index-core` 0.14.22+ propagates the trace into sync tool worker
threads; write tools as `async def` on older releases).

### Opt-in GenAI metrics (`capture_metrics=True`, default `False`)

State explicitly in the setup plan that `capture_metrics` defaults to `False`
in both packages. When `capture_metrics=True`, both packages send these 5
OpenTelemetry GenAI metrics linked to each span's trace and span IDs,
operation, provider, model, agent name, tool name, and error type (with no tool
call ID and no content):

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

## Go OpenTelemetry bridge

**Ask first** before adding Go modules, creating keys, or editing service
startup files. Show each command and code change, ask a direct question, and
wait for a yes.

Use `github.com/LogBrewCo/sdk/go/logbrew/otel` only when a Go 1.26.0 or newer
app already uses OpenTelemetry Go and you want ended OTel spans, recorded
errors, metrics, or active OTel contexts to flow into an app-owned LogBrew
client. Keep the base `github.com/LogBrewCo/sdk/go/logbrew` module installed:

```bash
go get github.com/LogBrewCo/sdk/go/logbrew/otel@latest
```

```go
client, err := logbrew.NewClient(logbrew.Config{
  APIKey: os.Getenv("LOGBREW_SERVER_API_KEY"),
})
if err != nil {
  return err
}

exporter, err := logbrewotel.NewSpanExporter(client, logbrewotel.SpanExporterConfig{
  EventIDPrefix: "checkout_otel",
  Metadata:      map[string]any{"service": "checkout-api"},
})
if err != nil {
  return err
}
provider := sdktrace.NewTracerProvider(sdktrace.WithSpanProcessor(sdktrace.NewSimpleSpanProcessor(exporter)))
defer provider.Shutdown(context.Background())

metricExporter, err := logbrewotel.NewMetricExporter(client, logbrewotel.MetricExporterConfig{
  EventIDPrefix: "checkout_otel",
})
if err != nil {
  return err
}
meterProvider := sdkmetric.NewMeterProvider(sdkmetric.WithReader(sdkmetric.NewPeriodicReader(metricExporter)))
defer meterProvider.Shutdown(context.Background())
```

- `NewSpanExporter` queues ended spans into the app-owned LogBrew client. When
  `span.RecordError(err, trace.WithStackTrace(true))` records an exception
  event, it creates 1 correlated issue with mechanism
  `opentelemetry.record_error` and turns earlier span events into breadcrumbs.
  Set `user.id` to an opaque app ID (never an email or name). Server spans with
  `url.query` or `http.request.header.referer` map `utm_source`, `utm_medium`,
  `utm_campaign`, and `referrer_domain`.
- `NewMetricExporter` maps gauges and non-monotonic sums to `gauge`, monotonic
  sums to `counter`, and histograms to `<name>.count` and `<name>.sum` using
  delta temporality (cumulative for up-down counters). Shut down the tracer and
  meter providers before `client.Shutdown`.
- Copy an active OTel trace context into LogBrew with
  `logbrewotel.TraceContextFromContext` and `logbrew.ContextWithLogBrewTrace`.
- Privacy defaults: drops full source paths, full URLs, non-campaign query
  parameters, non-referrer headers, cookies, payloads, SQL statements,
  exception messages, raw stack text, span event attributes, baggage, and
  tracestate.

Verify delivery with `logbrew traces --project "$PROJECT_ID" --service "$SERVICE" --since 1h --json`
and `logbrew read metrics --project "$PROJECT_ID" --service "$SERVICE" --since 1h --json`
before reporting success.

## Go Asynq

**Ask first** before adding Go modules, creating keys, or editing producer and
worker files. Show each command and code change, ask a direct question, and
wait for a yes.

Install `github.com/LogBrewCo/sdk/go/logbrew/asynq` (requires Go 1.26.0 or
newer) for producer-to-worker trace propagation, queue spans, attempt duration
metrics, and terminal failure issues:

```bash
go get github.com/LogBrewCo/sdk/go/logbrew/asynq@latest
```

Enqueue through `logbrewasynq.EnqueueContext` so tasks carry the producer
span's W3C `traceparent` header, and register `logbrewasynq.NewMiddleware`
before application middleware:

```go
info, err := logbrewasynq.EnqueueContext(ctx, asynqClient, "receipt:email", payload,
  logbrewasynq.EnqueueConfig{
    Client: logbrewClient,
    Queue:  "mailers",
  },
  asynq.MaxRetry(5),
)

instrumentation, err := logbrewasynq.NewMiddleware(logbrewasynq.Config{
  Client: logbrewClient,
})
if err != nil {
  return err
}
mux.Use(instrumentation)
```

- Retryable returned errors stay error spans without creating an issue on every
  attempt. The last returned error, `asynq.SkipRetry`, `asynq.RevokeTask`, and
  unhandled panics create 1 correlated issue (`DisableIssues` turns issues off).
- Each attempt emits 1 `messaging.process.duration` histogram in milliseconds
  with queue, task, attempt counts, and `status` (`DisableMetrics` turns
  metrics off).
- Call `logbrew.SetLogBrewUser` in the handler context for an opaque user ID;
  core slog logs written with the handler context become breadcrumbs on the
  attempt's issue.
- Privacy defaults: never copies task payloads, headers, or error messages into
  telemetry. The app keeps ownership of Redis, Asynq lifecycle, retries, and
  `client.Shutdown`.

Verify delivery with `logbrew traces --project "$PROJECT_ID" --service "$SERVICE" --since 1h --json`
and `logbrew read issues --project "$PROJECT_ID" --since 1h --json` before
reporting success.

## Rails

```ruby
# Gemfile
gem "logbrew-sdk", "~> 0.1.24"
```

```bash
export LOGBREW_SERVER_API_KEY="your project-scoped server ingest key"
export LOGBREW_CAPTURE_RAILS_LOGS="true"
bin/rails server
```

No initializer is needed. Without `LOGBREW_SERVER_API_KEY`, the integration
stays off. `LOGBREW_SERVICE_NAME`, `LOGBREW_ENVIRONMENT`, and
`LOGBREW_RELEASE` set the service, environment, and release.
`LOGBREW_CAPTURE_RAILS_LOGS` defaults to `false`; set it to `true` to ship
application-owned `Rails.logger` messages emitted under `Rails.root` inside an
active request or ActiveJob trace.

## PHP and Laravel

Install `logbrew/sdk` (`0.1.29`, requires PHP 8.2 or newer):

```bash
composer require logbrew/sdk
```

### Laravel

Add the config-cache-safe channel in `config/logging.php`:

```php
use LogBrew\LaravelLoggerFactory;

'channels' => [
    'logbrew' => LaravelLoggerFactory::configuration(
        apiKey: env('LOGBREW_SERVER_API_KEY'),
        service: env('LOGBREW_SERVICE_NAME', env('APP_NAME', 'laravel-app')),
        release: env('LOGBREW_RELEASE'),
        environment: env('LOGBREW_ENVIRONMENT', env('APP_ENV', 'production')),
    ),
],
```

Keep the existing log channel and opt in through environment variables:

```dotenv
LOG_CHANNEL=stack
LOG_STACK=single,logbrew
LOGBREW_SERVER_API_KEY=
LOGBREW_SERVICE_NAME=checkout-api
LOGBREW_ENVIRONMENT=production
LOGBREW_RELEASE=
```

Set `LOGBREW_RELEASE` to a non-empty deployment or build identifier (such as a
deploy tag or commit SHA) before loading `config/logging.php`. When `apiKey` is
empty in a cached config, the factory reads `LOGBREW_SERVER_API_KEY` from the
process environment at runtime.

`LaravelLoggerFactory` wraps `LogBrewMonologHandler` in
`LaravelBufferedHandler`, which buffers accepted records (`level: 'warning'`
and `bufferSize: 100` by default) and flushes them in 1 batch on application
termination (after the response under PHP-FPM and Octane), on
`Queue\Events\Looping`, on PHP shutdown, or when the buffer reaches
`bufferSize`. Pass `level: 'info'` when shipping `info` verification logs;
buffered delivery uses a 2-second timeout and 0 retries.

Register queue job spans and failure issues once in `AppServiceProvider::boot()`:

```php
use Illuminate\Support\Facades\Queue;
use LogBrew\LaravelLoggerFactory;

$config = config('logging.channels.logbrew');
if (is_array($config)) {
    (new LaravelLoggerFactory())->registerQueueTelemetry(
        Queue::getFacadeRoot(),
        $config,
    );
}
```

### PHP client and worker persistence

Pass `apiKey: null` so `LogBrewClient::create(...)` reads
`LOGBREW_SERVER_API_KEY`, `LOGBREW_SERVICE_NAME`, `LOGBREW_ENVIRONMENT`, and
`LOGBREW_RELEASE` from the environment. Generate a unique event ID per event
(never reuse a static ID in a request handler or worker loop), and read
`LOGBREW_PERSISTENCE_KEY` with `getenv('LOGBREW_PERSISTENCE_KEY')` rather than
`$_ENV` (which is empty under PHP's default `variables_order = "GPCS"`):

```php
<?php

declare(strict_types=1);

require __DIR__ . '/vendor/autoload.php';

use LogBrew\EncryptedFileEventStore;
use LogBrew\HttpTransport;
use LogBrew\LogBrewClient;
use LogBrew\LogBrewWorkerLifecycle;

$rawKey = getenv('LOGBREW_PERSISTENCE_KEY');
$key = is_string($rawKey) ? base64_decode($rawKey, true) : false;
if (!is_string($key) || strlen($key) !== 32) {
    throw new RuntimeException('LOGBREW_PERSISTENCE_KEY must decode to 32 raw bytes.');
}

$store = EncryptedFileEventStore::open('/var/lib/checkout-worker/logbrew/worker-0', $key);
$client = LogBrewClient::create(
    apiKey: null,
    sdkName: 'logbrew-php',
    sdkVersion: '0.1.29',
    eventStore: $store,
);
$lifecycle = LogBrewWorkerLifecycle::create($client, new HttpTransport());

$lifecycle->run(static function () use ($client): void {
    $client->log(
        'evt_log_' . bin2hex(random_bytes(8)),
        gmdate(DATE_ATOM),
        [
            'message' => 'job completed',
            'level' => 'info',
            'logger' => 'checkout-worker',
        ],
    );
});

$lifecycle->shutdown();
```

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
cargo add time --features formatting
cargo add uuid --features v4
```

```rust
use logbrew::{
    AutomaticDeliveryConfig, DiskQueueConfig, HttpTransport, HttpTransportConfig, LogBrewClient,
    LogEvent, TelemetryContext, TelemetryDeployment, TelemetryNamedVersion, TelemetryResource,
};
use time::{OffsetDateTime, format_description::well_known::Rfc3339};
use uuid::Uuid;

let environment =
    std::env::var("LOGBREW_ENVIRONMENT").unwrap_or_else(|_| "production".to_owned());
let release = std::env::var("LOGBREW_RELEASE")?;
let context = TelemetryContext::new().with_resource(
    TelemetryResource::new()
        .with_service(TelemetryNamedVersion::new("checkout-service"))
        .with_deployment(
            TelemetryDeployment::new()
                .with_environment(environment)
                .with_release(release),
        ),
);
let transport = HttpTransport::new(HttpTransportConfig::default())?;
let mut client = LogBrewClient::builder("logbrew-rust", "0.2.9")
    .context(context)
    .disk_queue(
        DiskQueueConfig::new("/var/lib/checkout/logbrew-queue")
            .with_max_events(500)
            .with_max_bytes(2 * 1024 * 1024),
    )
    .build_with_owned_transport(transport, AutomaticDeliveryConfig::default())?;
let event_id = format!("evt_log_{}", Uuid::new_v4().simple());
let timestamp = OffsetDateTime::now_utc().format(&Rfc3339)?;
client.log(event_id, timestamp, LogEvent::new("worker started", "info"))?;
client.shutdown_owned()?;
```

When configuring `DiskQueueConfig` (which backs the bounded delivery queue with
disk storage and zero new dependencies), note these 3 operational behaviors:

- Keys, context, and disk permissions: omit `.api_key(...)` so
  `LogBrewClient::builder(...)` reads `LOGBREW_SERVER_API_KEY` from the
  environment, never from source code. Pass the SDK identity
  (`"logbrew-rust"`, `"0.2.9"`) to `LogBrewClient::builder(...)` and set
  service, environment, and release via `.context(TelemetryContext::...)` (or
  through `LOGBREW_SERVICE_NAME`, `LOGBREW_ENVIRONMENT`, and
  `LOGBREW_RELEASE`). The queue uses owner-only permissions (`0700`
  directory and `0600` event files on Unix) and never writes API keys to disk.
  Before capture returns, the client redacts, serializes, and checksums each
  event atomically.
- Single-owner directory lock: one client owns each queue directory at a time
  (a second live owner fails with `persistence_in_use`), while a restarted
  process reclaims a crashed owner's lock and replays valid events in FIFO
  order.
- Corruption recovery and background flush: on startup, the SDK skips
  unreadable, truncated, or checksum-invalid records inside its own queue
  directory while replaying every valid event in FIFO order, and counts
  skipped corrupt entries in `delivery_health().dropped_events` (document
  this counter so operators can monitor corruption drops). Pair `disk_queue`
  with `build_with_owned_transport` so the background worker flushes recovered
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
Verify delivery with `logbrew read logs --project "$PROJECT_ID" --search "$MARKER" --since 1h --json`
(or with the MCP server, call `logs_list` with `project_id`, `search`, and
`since`).

### Infrastructure, platform, and CI guides

| Platform or shipper | Setup summary | Guide |
| --- | --- | --- |
| Fluent Bit | Fluent Bit 5.2+ `opentelemetry` output over OTLP/HTTP (`application/x-protobuf`, `compress: gzip`, no gRPC) with `opentelemetry_envelope` and `content_modifier` | [Fluent Bit](https://docs.logbrew.co/guides/fluent-bit) |
| Vector | Vector 0.63+ `opentelemetry` sink over OTLP/HTTP (`encoding.codec: otlp`, `compression: gzip`, `auth.strategy: bearer`) with VRL `remap` for `resourceLogs` | [Vector](https://docs.logbrew.co/guides/vector) |
| NGINX | JSON `log_format` with `escape=json` tailed by OpenTelemetry Collector Contrib `file_log`, W3C `traceparent` parsing, `file_storage` offsets, and OTLP/HTTP gzip | [NGINX](https://docs.logbrew.co/guides/nginx) |
| Caddy | Redacted Caddy v2 JSON access logs (`format filter` + `wrap json`) shipped over OTLP/HTTP gzip with OpenTelemetry Collector Contrib or Vector | [Caddy](https://docs.logbrew.co/guides/caddy) |
| HAProxy | HAProxy 2.8/3.0 JSON `log-format` with `json(utf8s)`, query-free path, timers, and W3C `traceparent` shipped over OTLP/HTTP gzip via OpenTelemetry Collector Contrib (`syslog` or `file_log`) or Vector | [HAProxy](https://docs.logbrew.co/guides/haproxy) |
| Apache HTTP Server | Apache 2.4 `mod_log_config` JSON access logs (`%U`, `%>s`, `%D`, `%B`, `traceparent`) and `ErrorLogFormat` shipped over OTLP/HTTP gzip via OpenTelemetry Collector Contrib or Vector | [Apache HTTP Server](https://docs.logbrew.co/guides/apache) |
| systemd (`journald`) | OpenTelemetry Collector Contrib (`file_storage`) or Fluent Bit 5.2+ (`db`) with `systemd-journal` group permissions, cursor persistence, and unit filtering over OTLP/HTTP gzip | [systemd](https://docs.logbrew.co/guides/systemd) |
| AWS ECS / Fargate | LogBrew SDKs, OpenTelemetry Collector sidecar, or FireLens over OTLP/HTTP with Secrets Manager and `SIGTERM` flush | [AWS ECS / Fargate](https://docs.logbrew.co/guides/aws-ecs) |
| Azure Container Apps | LogBrew SDKs or an OpenTelemetry Collector sidecar with `secretRef`, revision mapping, and `SIGTERM` flush | [Azure Container Apps](https://docs.logbrew.co/guides/azure-container-apps) |
| DigitalOcean | LogBrew SDKs on App Platform or Droplets, or Vector or OpenTelemetry Collector over OTLP/HTTP (App Platform `log_destinations` does not send OTLP/HTTP directly) | [DigitalOcean](https://docs.logbrew.co/guides/digitalocean) |
| Fly.io | `fly-log-shipper` (Vector over NATS to OTLP/HTTP) or a LogBrew SDK mapping `FLY_APP_NAME` and `FLY_IMAGE_REF`; store keys with `fly secrets set` | [Fly.io](https://docs.logbrew.co/guides/fly-io) |
| Railway | LogBrew SDK or OpenTelemetry OTLP/HTTP mapping `RAILWAY_SERVICE_NAME`, `RAILWAY_ENVIRONMENT_NAME`, and `RAILWAY_GIT_COMMIT_SHA`; store keys in Railway service variables | [Railway](https://docs.logbrew.co/guides/railway) |
| Render | LogBrew SDK, OTLP/HTTP, or syslog-to-OTLP bridge mapping `RENDER_SERVICE_NAME` and `RENDER_GIT_COMMIT`; store keys in Render environment variables | [Render](https://docs.logbrew.co/guides/render) |
| Heroku | LogBrew SDK, Fir Telemetry Drains over OTLP/HTTP, or Cedar Logplex bridge mapping `HEROKU_APP_NAME` and `HEROKU_BUILD_COMMIT` (or `HEROKU_SLUG_COMMIT`) via Dyno Metadata | [Heroku](https://docs.logbrew.co/guides/heroku) |
| GitLab CI | OTLP/HTTP job logs and traces in `after_script` plus CLI deployment tracking mapping `CI_COMMIT_SHA`; store keys as masked protected CI/CD variables | [GitLab CI](https://docs.logbrew.co/guides/gitlab-ci) |
| CircleCI | OTLP/HTTP job logs and traces in a `run` step with `when: always` plus CLI deployment tracking mapping `CIRCLE_SHA1`; store keys in CircleCI Contexts | [CircleCI](https://docs.logbrew.co/guides/circleci) |
| Buildkite | `post-command` plugin (`LogBrewCo/logbrew-buildkite-plugin#v1.0.1`) sending step logs and failure issues to `POST /v1/events` with `LOGBREW_SERVER_API_KEY` | [Buildkite plugin](https://github.com/LogBrewCo/logbrew-buildkite-plugin#v1.0.1) |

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

Add `co.logbrew:logbrew-kotlin:0.2.7` (0.2.4 or later is required for Android
crash and ANR reporting). Call
`LogBrewAndroid.installCrashReporting(...)` 1 time from
`Application.onCreate`. Use a project ingest key of kind `sdk` (`--kind sdk`;
`--kind browser` also works) injected through `BuildConfig` in `apiKey`, never
a `server` key, `read` key, or hardcoded literal. Android apps never read
`LOGBREW_SERVER_API_KEY`.

```kotlin
class ShopApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        val client = LogBrewAndroid.createClient(
            apiKey = BuildConfig.LOGBREW_INGEST_KEY,
            appName = "shop-android",
        )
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
- The store keeps the 16 newest reports and clears a report only after the
  API accepts it or rejects it as invalid. A `429` with `Retry-After` or
  `code: "rate_limited"` waits and sends again.
- If the app has its own crash handler, report from it with
  `LogBrewAndroid.captureThrowable(..., handled = false)`.

To verify, trigger a test crash in a debug build, open the app again, and read
issues back with `logbrew read issues`.

## Kotlin OkHttp

**Ask first** before adding Gradle or Maven dependencies, creating keys, or
editing `OkHttpClient` setup files. Show each dependency and code change, ask a
direct question, and wait for a yes.

Install `co.logbrew:logbrew-kotlin-okhttp:0.2.7` only when the app already owns
an `OkHttpClient` (it depends on `co.logbrew:logbrew-kotlin:0.2.7` and OkHttp
`5.5.1`). Use an `sdk` ingest key (never a `server` or `read` key) on Android
or `LOGBREW_SERVER_API_KEY` on a JVM server service:

```kotlin
dependencies {
    implementation("co.logbrew:logbrew-kotlin-okhttp:0.2.7")
}
```

```kotlin
import co.logbrew.sdk.LogBrewClient
import co.logbrew.sdk.LogBrewTrace
import co.logbrew.sdk.okhttp.LogBrewOkHttpCallFactory
import co.logbrew.sdk.okhttp.LogBrewOkHttpInterceptor
import co.logbrew.sdk.okhttp.LogBrewOkHttpPhaseTimings
import co.logbrew.sdk.okhttp.LogBrewOkHttpRouteTemplates
import okhttp3.OkHttpClient
import okhttp3.Request

val okHttp = OkHttpClient.Builder()
    .addInterceptor(LogBrewOkHttpInterceptor(client))
    .eventListenerFactory(LogBrewOkHttpPhaseTimings.eventListenerFactory())
    .build()

val request = LogBrewOkHttpRouteTemplates.tag(
    Request.Builder().url("https://api.example.com/api/checkout?cart=123").build(),
    "/api/checkout/{cart_id}",
)
okHttp.newCall(request).execute().close()
```

- `LogBrewOkHttpInterceptor` writes 1 normalized W3C `traceparent` header,
  records outbound request spans (plus bounded `okhttp.priorResponseCount`,
  `okhttp.redirectCount`, and `okhttp.retryCount`), adds an `http` breadcrumb,
  and sends an `http.client.duration` histogram in milliseconds. Non-cancelled
  exceptions create 1 linked issue with exception type and stack frames.
- Add `LogBrewOkHttpPhaseTimings.eventListenerFactory()` for bounded DNS,
  connect, and header phase durations (pass an existing `EventListener.Factory`
  as a delegate to preserve it). Set `finishSpanOnResponseBodyClose = true` to
  include response-body consumption time.
- For async `enqueue(...)` calls, wrap the client with
  `LogBrewOkHttpCallFactory(okHttp)` (or `LogBrewOkHttpCallbacks.wrap(callback)`)
  so the active trace survives dispatcher threads. Tag call sites with
  `LogBrewOkHttpRouteTemplates.tag` to keep span names low-cardinality.
- Privacy defaults: never captures request or response bodies, arbitrary
  headers, full URLs, query strings, fragments, cookies, exception messages,
  baggage, or tracestate.

Verify delivery with `logbrew traces --project "$PROJECT_ID" --service "$SERVICE" --since 1h --json`
and `logbrew read issues --project "$PROJECT_ID" --since 1h --json` before
reporting success.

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

Shared attribution bounds across all 3 SDKs (state all 5 in setup guides):

- Opt-in only: mobile and Unity SDKs record no visit source until the app calls
  their visit source API.
- Captures only `utm_source`, `utm_medium`, `utm_campaign`, and an outside web
  `referrer_domain` (host name only), each up to 100 characters; ignores other
  query parameters, link paths, and referrer paths.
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

Add `https://github.com/LogBrewCo/sdk.git` (from `0.1.29`) in `Package.swift`
with both the `LogBrew` and `LogBrewCrash` products:

```swift
// Package.swift
.package(url: "https://github.com/LogBrewCo/sdk.git", from: "0.1.29")
// Target dependencies: .product(name: "LogBrew", package: "sdk"), .product(name: "LogBrewCrash", package: "sdk")
```

Keep 1 single-owner `NativeCrashCapture` instance installed and strongly
retained for the app lifetime, configure `NativeArtifactIdentity` for hosted
dSYM symbolication, and await `waitForPendingDiagnostics()` before calling
`replayPendingReports`:

```swift
import Foundation
import LogBrew
import LogBrewCrash

let applicationSupport = try FileManager.default.url(
    for: .applicationSupportDirectory,
    in: .userDomainMask,
    appropriateFor: nil,
    create: true
)
let identity = try NativeArtifactIdentity(
    projectId: "550e8400-e29b-41d4-a716-446655440000",
    release: "com.example.app@1.2.3+45",
    environment: "production",
    service: "ios-app"
)
let crashCapture = NativeCrashCapture(
    configuration: try NativeCrashConfiguration(
        storageDirectory: applicationSupport.appendingPathComponent("LogBrewCrash", isDirectory: true),
        maxStoredReports: 5,
        artifactIdentity: identity,
        hangWatchdog: nil
    )
)
try crashCapture.install()

try await crashCapture.waitForPendingDiagnostics()
let replay = try crashCapture.replayPendingReports(in: client, transport: transport)
```

State all 5 diagnostic, deduplication, nonfatal, privacy, and symbolication
details in the setup plan:

- Foreground termination inference: an unfinished foreground run produces a
  fatal `foreground_termination` issue timestamped at detection on the next
  launch, skipped after a clean exit, reboot, app or OS update, or a fatal
  report for the same run; when KSCrash recorded critical memory pressure or a
  memory limit, the issue reports `"Possible memory termination"` (the marker
  alone cannot confirm the cause).
- MetricKit wait, deduplication, and fatal kinds:
  `waitForPendingDiagnostics()` ends when a matching MetricKit report arrives
  or 30 seconds after installation (returning immediately when no pending
  inference exists); reading or replaying reports ends the wait and fixes
  their contents for retries, keeping 1 fatal issue per run across KSCrash,
  foreground markers, and late MetricKit reports. Fatal MetricKit kinds are
  `watchdog` and `memory_termination` (plus dedicated memory exception reports
  on iOS 27 and later).
- Nonfatal MetricKit diagnostics: also explain in the setup plan that
  MetricKit reports nonfatal CPU, disk write, and hang diagnostics (which can
  include durations in milliseconds or bytes written).
- Storage and privacy exclusions: the SDK retains up to `maxStoredReports`
  diagnostics in the owner-only private crash directory (`0700`), matches
  reports locally by process ID, and uploads none of these 4 fields: no raw
  MetricKit payload, no termination text, no binary name, and no process ID.
- Symbolication and optional integrations: configure `NativeArtifactIdentity`
  with exact project, release, environment, and service values for hosted dSYM
  symbolication. The same Apple diagnostics ship in `@logbrew/react-native`,
  and the optional in-app hang watchdog (`NativeHangWatchdogConfiguration`)
  runs independently of MetricKit on the same `NativeCrashCapture` owner.

Verify delivery with `logbrew read issues --project "$PROJECT_ID" --since 1h --json`
before reporting success.

## Signed-out CLI setup

**Ask first** before running `logbrew setup --yes --json` because `--yes`
installs packages and modifies project files. Show the exact command, ask a
direct question for confirmation (such as "Shall I run `logbrew setup --yes --json`?"),
and wait for a yes.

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
- Fail-closed guards (state all 3 in setup plans): fails closed on rejected
  ingest keys, invalid or conflicting project UUIDs, and symlinked env files
  before completing setup.
- Read-back verification: after setup completes, verify event delivery in step
  6 with `logbrew read logs --search` (or give the person the read-back command
  and state that delivery is not proven when no CLI read access is configured).

## Workflow and editor integrations

Connect LogBrew to editors, workflow engines, and AI platforms without
installing an application SDK:

| Integration | Package or source | What it does |
| --- | --- | --- |
| [n8n](https://docs.logbrew.co/guides/n8n) | [`n8n-nodes-logbrew`](https://github.com/LogBrewCo/sdk/tree/main/apps/n8n) | Self-hosted community node for issue and alert triggers, log sending, issue resolution, and AI Agent tools. |
| [VS Code](https://docs.logbrew.co/guides/vscode) | [`logbrew.logbrew`](https://github.com/LogBrewCo/sdk/tree/main/apps/vscode) ([Marketplace](https://marketplace.visualstudio.com/items?itemName=logbrew.logbrew)) | Extension for VS Code, Grok Build (formerly Cursor), Windsurf, and Open VSX editors showing unresolved issues and recent errors. |
| Zapier | [`apps/zapier`](https://github.com/LogBrewCo/sdk/tree/main/apps/zapier) | Issue and alert triggers, plus actions to send logs and resolve issues. |
| Make | [`apps/make`](https://github.com/LogBrewCo/sdk/tree/main/apps/make) | Issue and alert triggers, plus modules to send logs, resolve issues, and call the API. |
| Dify | [`apps/dify`](https://github.com/LogBrewCo/sdk/tree/main/apps/dify) | Read project issues, logs, and traces in Dify agents and workflows with a project read key. |
| Raycast | [`apps/raycast`](https://github.com/LogBrewCo/sdk/tree/main/apps/raycast) | Search unresolved issues, inspect recent errors, and track new issues in the menu bar. |
| Hugging Face | [`apps/huggingface`](https://github.com/LogBrewCo/sdk/tree/main/apps/huggingface) | Gradio MCP Space that reads project issues, logs, and traces with a project read key. |
| Open WebUI | [`apps/open-webui`](https://github.com/LogBrewCo/sdk/tree/main/apps/open-webui) | Chat tool (`logbrew.py`) that reads project issues, logs, and traces with a project read key. |

## Other runtimes

Open the guide or package README from the table. It shows the install and setup
code, and most READMEs have a "Read Events Back" section. Use the HTTP
transport of the released package; a recording or preview transport sends
nothing.
