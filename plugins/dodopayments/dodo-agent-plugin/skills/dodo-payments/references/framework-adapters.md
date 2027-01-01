# Framework adapters

## Contents

- [What the adapters do](#what-the-adapters-do)
- [Packages and exports](#packages-and-exports)
- [Checkout options](#checkout-options)
- [Webhook event handlers](#webhook-event-handlers)
- [Environment variables](#environment-variables)
- [Next.js](#nextjs)
- [Express](#express)
- [Hono](#hono)
- [Fastify](#fastify)
- [Astro](#astro)
- [Remix](#remix)
- [SvelteKit](#sveltekit)
- [Nuxt](#nuxt)
- [TanStack Start](#tanstack-start)
- [React Router](#react-router)
- [Bun](#bun)
- [Convex](#convex)
- [Common mistakes](#common-mistakes)

## What the adapters do

`@dodopayments/<framework>` packages give you ready route handlers:

- **Checkout** answers `{ checkout_url }` as JSON. A POST creates a checkout session from the JSON body (the checkout session payload) unless `type` is `"dynamic"`. A GET builds a static checkout link from the query string. `type` defaults to `"static"`; set `type: "session"` for session checkout.
- **CustomerPortal** redirects to a customer portal session. **It does not authenticate**: it opens the portal for whatever `customer_id` the request carries. Always put it behind your auth and set the customer ID from the signed-in session, as below.
- **Webhooks** verifies the signature, validates the payload, then calls `onPayload` for every event and the matching per-event handler ([below](#webhook-event-handlers)). It answers 401 for a bad signature, 400 for an invalid body, 405 for a non-POST request and 200 once the handlers finish. Add your own deduplication inside the handlers ([webhooks.md](webhooks.md)); they do not see `webhook-id`, so key on a stable ID such as `payment_id`.

For Better Auth apps use [better-auth.md](better-auth.md) instead.

## Packages and exports

| Framework | Package | Checkout export | Notes |
|---|---|---|---|
| Next.js, Hono, Astro, Remix, TanStack Start, Bun | `@dodopayments/<name>` (`tanstack` for TanStack) | `Checkout` | Returns a request handler |
| Express | `@dodopayments/express` | `checkoutHandler` | Lowercase; returns `(req, res)` |
| Fastify | `@dodopayments/fastify` | `Checkout` | Returns `{ getHandler, postHandler }` |
| SvelteKit | `@dodopayments/sveltekit` | `Checkout` | Returns `{ GET, POST }` |
| Nuxt | `@dodopayments/nuxt` | `checkoutHandler` | Auto-imported in `server/`; no import statement |
| React Router 7 | `@dodopayments/react-router` | `Checkout` | Returns a loader or action, `({ request }) => Promise<Response>` |
| Convex | `@dodopayments/convex` | `checkout` from `dodo.api()` | Session checkout only |

Every adapter except Convex also exports `CustomerPortal` and `Webhooks` (Nuxt: `customerPortalHandler` and `Webhooks`, auto-imported).

## Checkout options

The `Checkout` config takes `bearerToken`, `environment`, `returnUrl` and `type` (`"session"`, `"static"` or `"dynamic"`).

With `type: "session"`, POST the same fields as `client.checkoutSessions.create` ([checkout.md](checkout.md#checkout-session-options)): `product_cart` (required), `customer`, `billing_address`, `billing_currency`, `allowed_payment_method_types`, `cancel_url`, `confirm`, `custom_fields`, `customer_business_name`, `customization`, `discount_codes`, `feature_flags`, `force_3ds`, `mandate_min_amount_inr_paise`, `metadata`, `minimal_address`, `payment_method_id`, `product_collection_id`, `return_url`, `short_link`, `show_saved_payment_methods`, `subscription_data` and `tax_id`. `return_url` falls back to the config's `returnUrl`. Use `discount_codes` (up to 20) or the legacy `discount_code`, never both.

Static checkout (GET) reads these query parameters: `productId` (required), `quantity`, `fullName`, `firstName`, `lastName`, `email`, `country`, `addressLine`, `city`, `state`, `zipCode`, `disableFullName`, `disableFirstName`, `disableLastName`, `disableEmail`, `disableCountry`, `disableAddressLine`, `disableCity`, `disableState`, `disableZipCode`, `paymentCurrency`, `showCurrencySelector`, `paymentAmount`, `showDiscounts`, and `metadata_<key>`.

## Webhook event handlers

`Webhooks` takes `webhookKey`, an optional `onPayload` for every event, and one optional handler per event type. Each handler receives the typed payload for its event. The Better Auth `webhooks` plugin takes the same config. Convex's `createDodoWebhookHandler` takes the same handlers without `webhookKey`, and each one gets the Convex action `ctx` as its first argument.

| Family | Handlers |
|---|---|
| Payment | `onPaymentSucceeded`, `onPaymentFailed`, `onPaymentProcessing`, `onPaymentCancelled` |
| Refund | `onRefundSucceeded`, `onRefundFailed` |
| Dispute | `onDisputeOpened`, `onDisputeExpired`, `onDisputeAccepted`, `onDisputeCancelled`, `onDisputeChallenged`, `onDisputeWon`, `onDisputeLost` |
| Subscription | `onSubscriptionActive`, `onSubscriptionOnHold`, `onSubscriptionRenewed`, `onSubscriptionPlanChanged`, `onSubscriptionCancelled`, `onSubscriptionFailed`, `onSubscriptionExpired`, `onSubscriptionUpdated`, `onSubscriptionPaused`, `onSubscriptionUnpaused`, `onSubscriptionUpdatePaymentMethod`, `onSubscriptionPastDue`, `onSubscriptionPaymentMethodInactive` |
| Invoice | `onInvoiceFinalized`, `onInvoiceSent`, `onInvoicePaid`, `onInvoicePaymentFailed`, `onInvoicePastDue`, `onInvoiceReopened`, `onInvoiceVoided`, `onInvoiceMarkedUncollectable` |
| License key | `onLicenseKeyCreated` |
| Recovery | `onAbandonedCheckoutDetected`, `onAbandonedCheckoutRecovered`, `onDunningStarted`, `onDunningRecovered` |
| Credit | `onCreditAdded`, `onCreditDeducted`, `onCreditExpired`, `onCreditRolledOver`, `onCreditRolloverForfeited`, `onCreditOverageCharged`, `onCreditOverageReset`, `onCreditManualAdjustment`, `onCreditBalanceLow`, `onCreditAutoTopUpSucceeded`, `onCreditAutoTopUpFailed` |
| Checkout session | `onCheckoutSessionBlocked` |
| Entitlement grant | `onEntitlementGrantCreated`, `onEntitlementGrantDelivered`, `onEntitlementGrantFailed`, `onEntitlementGrantRevoked` |
| Payout | `onPayoutCreated`, `onPayoutOnHold`, `onPayoutInProgress`, `onPayoutFailed`, `onPayoutSuccess` |

The handler name is `on` plus the event type in PascalCase: `subscription.plan_changed` → `onSubscriptionPlanChanged`, `credit.auto_top_up.succeeded` → `onCreditAutoTopUpSucceeded`.

## Environment variables

```env
DODO_PAYMENTS_API_KEY=dodo_test_...
DODO_PAYMENTS_WEBHOOK_KEY=...
DODO_PAYMENTS_ENVIRONMENT=test_mode
DODO_PAYMENTS_RETURN_URL=https://example.com/checkout/success
```

Nuxt uses `NUXT_PRIVATE_BEARER_TOKEN`, `NUXT_PRIVATE_WEBHOOK_KEY`, `NUXT_PRIVATE_ENVIRONMENT` and `NUXT_PRIVATE_RETURN_URL`. Convex reads variables set in the Convex dashboard.

`environment` is typed `"test_mode" | "live_mode"`, so narrow the env var once and default to test mode:

```typescript
// lib/dodo-env.ts
export const dodoEnvironment =
  process.env.DODO_PAYMENTS_ENVIRONMENT === "live_mode" ? "live_mode" : "test_mode";
```

## Next.js

```typescript
// app/api/checkout/route.ts
import { Checkout } from "@dodopayments/nextjs";
import { dodoEnvironment } from "@/lib/dodo-env";

export const POST = Checkout({
  bearerToken: process.env.DODO_PAYMENTS_API_KEY,
  returnUrl: process.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
});
```

```typescript
// app/api/customer-portal/route.ts
import { NextRequest } from "next/server";
import { CustomerPortal } from "@dodopayments/nextjs";
import { dodoEnvironment } from "@/lib/dodo-env";
import { getSessionUser } from "@/lib/auth";

const portal = CustomerPortal({ bearerToken: process.env.DODO_PAYMENTS_API_KEY, environment: dodoEnvironment });

export async function GET(req: NextRequest) {
  const user = await getSessionUser(req);
  if (!user?.dodoCustomerId) return new Response("Unauthorized", { status: 401 });
  const url = new URL(req.url);
  url.searchParams.set("customer_id", user.dodoCustomerId); // overwrite anything the client sent
  return portal(new NextRequest(url, req));
}
```

```typescript
// app/api/webhook/route.ts
import { Webhooks } from "@dodopayments/nextjs";

export const POST = Webhooks({
  webhookKey: process.env.DODO_PAYMENTS_WEBHOOK_KEY,
  onPayload: async (payload) => {
    if (payload.type === "payment.succeeded") {
      await db.$transaction(async (tx) => {
        const claim = await tx.webhookLog.createMany({
          data: [{ webhookId: payload.data.payment_id, eventType: payload.type }],
          skipDuplicates: true,
        });
        if (claim.count > 0) await handlePaymentSucceeded(payload.data, tx);
      });
    }
  },
});
```

## Express

The Express `Webhooks` handler verifies against the parsed `req.body`, so it needs `express.json()`, not `express.raw()`. The adapter's portal reads `req.query`, so call the SDK directly behind your auth instead.

```typescript
import express from "express";
import DodoPayments from "dodopayments";
import { checkoutHandler, Webhooks } from "@dodopayments/express";
import { dodoEnvironment } from "./lib/dodo-env";

const app = express();
app.use(express.json());

app.post("/api/checkout", checkoutHandler({
  bearerToken: process.env.DODO_PAYMENTS_API_KEY,
  returnUrl: process.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
}));

app.post("/api/webhook", Webhooks({
  webhookKey: process.env.DODO_PAYMENTS_WEBHOOK_KEY,
  onPayload: async (payload) => console.log(payload.type),
}));

const client = new DodoPayments({ bearerToken: process.env.DODO_PAYMENTS_API_KEY, environment: dodoEnvironment });
app.get("/api/customer-portal", requireAuth, async (req, res) => {
  const customerId = req.user?.dodoCustomerId; // from the session
  if (!customerId) return res.status(401).send("Unauthorized");
  const session = await client.customers.customerPortal.create(customerId);
  res.redirect(session.link);
});
```

## Hono

```typescript
import { Hono } from "hono";
import DodoPayments from "dodopayments";
import { Checkout, Webhooks } from "@dodopayments/hono";
import { dodoEnvironment } from "./lib/dodo-env";

// Your auth middleware sets "user" on the context.
const app = new Hono<{ Variables: { user?: { dodoCustomerId?: string } } }>();

app.post("/api/checkout", Checkout({
  bearerToken: process.env.DODO_PAYMENTS_API_KEY,
  returnUrl: process.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
}));

app.post("/api/webhook", Webhooks({
  webhookKey: process.env.DODO_PAYMENTS_WEBHOOK_KEY,
  onPayload: async (payload) => console.log(payload.type),
}));

// Portal: call the SDK with the signed-in user's customer ID.
const client = new DodoPayments({ bearerToken: process.env.DODO_PAYMENTS_API_KEY, environment: dodoEnvironment });
app.get("/api/customer-portal", async (c) => {
  const customerId = c.get("user")?.dodoCustomerId;
  if (!customerId) return c.text("Unauthorized", 401);
  const session = await client.customers.customerPortal.create(customerId);
  return c.redirect(session.link);
});
```

## Fastify

Fastify needs a string body parser so the webhook can be verified.

```typescript
import Fastify from "fastify";
import { Checkout, Webhooks } from "@dodopayments/fastify";
import { dodoEnvironment } from "./lib/dodo-env";

const fastify = Fastify();
fastify.addContentTypeParser("application/json", { parseAs: "string" }, (req, body, done) => done(null, body));

const checkout = Checkout({
  bearerToken: process.env.DODO_PAYMENTS_API_KEY,
  returnUrl: process.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
});
fastify.post("/api/checkout", checkout.postHandler);

fastify.post("/api/webhook", Webhooks({
  webhookKey: process.env.DODO_PAYMENTS_WEBHOOK_KEY,
  onPayload: async (payload) => console.log(payload.type),
}));
```

## Astro

Disable prerendering on these routes. Astro env comes from `import.meta.env`.

```typescript
// src/pages/api/checkout.ts
import { Checkout } from "@dodopayments/astro";

export const prerender = false;
const dodoEnvironment = import.meta.env.DODO_PAYMENTS_ENVIRONMENT === "live_mode" ? "live_mode" : "test_mode";

export const POST = Checkout({
  bearerToken: import.meta.env.DODO_PAYMENTS_API_KEY,
  returnUrl: import.meta.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
});
```

The webhook route is `export const POST = Webhooks({ webhookKey: import.meta.env.DODO_PAYMENTS_WEBHOOK_KEY, onPayload })` from `@dodopayments/astro`, also with `prerender = false`.

## Remix

```typescript
// app/routes/api.checkout.tsx
import { Checkout } from "@dodopayments/remix";
import type { ActionFunctionArgs } from "@remix-run/node";
import { dodoEnvironment } from "~/lib/dodo-env";

const checkoutHandler = Checkout({
  bearerToken: process.env.DODO_PAYMENTS_API_KEY,
  returnUrl: process.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
});
export const action = ({ request }: ActionFunctionArgs) => checkoutHandler(request);
```

`CustomerPortal` and `Webhooks` from `@dodopayments/remix` take a `Request` the same way; wrap the portal like the Next.js example.

## SvelteKit

```typescript
// src/routes/api/checkout/+server.ts
import { Checkout } from "@dodopayments/sveltekit";
import { DODO_PAYMENTS_API_KEY, DODO_PAYMENTS_RETURN_URL, DODO_PAYMENTS_ENVIRONMENT } from "$env/static/private";

const sessionCheckout = Checkout({
  bearerToken: DODO_PAYMENTS_API_KEY,
  returnUrl: DODO_PAYMENTS_RETURN_URL,
  environment: DODO_PAYMENTS_ENVIRONMENT === "live_mode" ? "live_mode" : "test_mode",
  type: "session",
});
export const POST = sessionCheckout.POST;
```

```typescript
// src/routes/api/webhook/+server.ts
import { Webhooks } from "@dodopayments/sveltekit";
import { DODO_PAYMENTS_WEBHOOK_KEY } from "$env/static/private";

export const POST = Webhooks({
  webhookKey: DODO_PAYMENTS_WEBHOOK_KEY,
  onPayload: async (payload) => console.log(payload.type),
});
```

## Nuxt

Add `modules: ["@dodopayments/nuxt"]` and a `runtimeConfig.private` block (`bearerToken`, `webhookKey`, `environment`, `returnUrl`) to `nuxt.config.ts`. The handlers are auto-imported inside `server/`; importing them from `@dodopayments/nuxt` does not resolve.

```typescript
// server/routes/api/checkout.ts
const config = useRuntimeConfig();

export default checkoutHandler({
  bearerToken: config.private.bearerToken,
  returnUrl: config.private.returnUrl,
  environment: config.private.environment,
  type: "session",
});
```

The webhook route is `export default Webhooks({ webhookKey: config.private.webhookKey, onPayload })`.

## TanStack Start

`Checkout(config)` from `@dodopayments/tanstack` returns `(request: Request) => Promise<Response>`. Export it as the route's `POST` handler inside whatever server-route helper your TanStack Start version provides.

```typescript
import { Checkout } from "@dodopayments/tanstack";
import { dodoEnvironment } from "../../lib/dodo-env";

export const POST = Checkout({
  bearerToken: process.env.DODO_PAYMENTS_API_KEY,
  returnUrl: process.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
});
```

## React Router

`@dodopayments/react-router` targets React Router 7 (framework mode). `Checkout`, `CustomerPortal` and `Webhooks` each return a loader or action that takes the route's `{ request }` and returns a `Response`. Export `Checkout` as `action` for session checkout (POST) or as `loader` with `type: "static"` for GET links.

```typescript
// app/routes/api.checkout.ts
import { Checkout } from "@dodopayments/react-router";
import { dodoEnvironment } from "~/lib/dodo-env";

export const action = Checkout({
  bearerToken: process.env.DODO_PAYMENTS_API_KEY,
  returnUrl: process.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
});
```

```typescript
// app/routes/api.customer-portal.ts
import type { LoaderFunctionArgs } from "react-router";
import { CustomerPortal } from "@dodopayments/react-router";
import { dodoEnvironment } from "~/lib/dodo-env";
import { getSessionUser } from "~/lib/auth";

const portal = CustomerPortal({ bearerToken: process.env.DODO_PAYMENTS_API_KEY, environment: dodoEnvironment });

export async function loader({ request }: LoaderFunctionArgs) {
  const user = await getSessionUser(request);
  if (!user?.dodoCustomerId) return new Response("Unauthorized", { status: 401 });
  const url = new URL(request.url);
  url.searchParams.set("customer_id", user.dodoCustomerId); // overwrite anything the client sent
  return portal({ request: new Request(url, request) });
}
```

```typescript
// app/routes/api.webhook.ts
import { Webhooks } from "@dodopayments/react-router";

export const action = Webhooks({
  webhookKey: process.env.DODO_PAYMENTS_WEBHOOK_KEY,
  onSubscriptionActive: async (payload) => {
    await grantAccess(payload.data.customer.customer_id, payload.data.subscription_id);
  },
  onSubscriptionExpired: async (payload) => {
    await revokeAccess(payload.data.customer.customer_id, payload.data.subscription_id);
  },
});
```

Register each file in `app/routes.ts`. The webhook action reads the raw body with `request.text()` itself.

## Bun

```typescript
import { Checkout, CustomerPortal } from "@dodopayments/bun";
import { dodoEnvironment } from "./lib/dodo-env";
import { getSessionUser } from "./lib/auth";

const checkout = Checkout({
  bearerToken: process.env.DODO_PAYMENTS_API_KEY,
  returnUrl: process.env.DODO_PAYMENTS_RETURN_URL,
  environment: dodoEnvironment,
  type: "session",
});
const portal = CustomerPortal({ bearerToken: process.env.DODO_PAYMENTS_API_KEY, environment: dodoEnvironment });

Bun.serve({
  port: 3000,
  async fetch(request) {
    const url = new URL(request.url);
    if (url.pathname === "/api/checkout") return checkout(request);
    if (url.pathname === "/api/customer-portal") {
      const user = await getSessionUser(request);
      if (!user?.dodoCustomerId) return new Response("Unauthorized", { status: 401 });
      url.searchParams.set("customer_id", user.dodoCustomerId);
      return portal(new Request(url, request));
    }
    return new Response("Not Found", { status: 404 });
  },
});
```

## Convex

Register the component in `convex/convex.config.ts` (`app.use(dodopayments)` with `import dodopayments from "@dodopayments/convex/convex.config"`), run `npx convex dev`, then create the client. `identify` maps the signed-in user to their Dodo customer for the portal.

```typescript
// convex/dodo.ts
import { DodoPayments } from "@dodopayments/convex";
import { components, internal } from "./_generated/api";

const apiKey = process.env.DODO_PAYMENTS_API_KEY;
if (!apiKey) throw new Error("DODO_PAYMENTS_API_KEY is not set");

export const dodo = new DodoPayments(components.dodopayments, {
  identify: async (ctx) => {
    const identity = await ctx.auth.getUserIdentity();
    if (!identity) return null;
    const customer = await ctx.runQuery(internal.customers.getByAuthId, { authId: identity.subject });
    return customer ? { dodoCustomerId: customer.dodoCustomerId } : null;
  },
  apiKey,
  environment: process.env.DODO_PAYMENTS_ENVIRONMENT === "live_mode" ? "live_mode" : "test_mode",
});

export const { checkout, customerPortal } = dodo.api();
```

Call `checkout(ctx, { payload: { product_cart, return_url } })` from a Convex **action** (mutations cannot make network calls), mapping a plan slug to a product ID on the server.

## Common mistakes

- Mounting `CustomerPortal` without auth, or taking `customer_id` from the client.
- `express.raw()` in front of the Express `Webhooks` handler; every verification fails.
- No string body parser on Fastify; verification fails.
- Passing `process.env.DODO_PAYMENTS_ENVIRONMENT` straight into `environment`; it does not type-check. Narrow it.
- `type: "dynamic"` for new code; it uses deprecated endpoints. Use `type: "session"`.
- Importing `@dodopayments/core` directly. Use the adapter for your framework.
