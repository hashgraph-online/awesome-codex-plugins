---
name: sirv-ecommerce
description: End-to-end product imagery workflows for e-commerce with Sirv AI Studio - Shopify image push and product sync, marketplace compliance (Amazon, eBay, Walmart), supplier portal review and autofix, saved workflow pipelines, and PIM/DAM product-asset management. Use when pushing images to Shopify, syncing Shopify products, preparing marketplace-compliant product images, automating supplier image intake, running multi-step product image pipelines, or wiring AI processing into a store catalog.
---

# Sirv E-commerce Workflows

Product imagery operations from processing to publishing: AI Studio processes images, Sirv stores and delivers them, and the MCP tools below push results into Shopify, run saved pipelines, and enforce marketplace/supplier standards.

Prerequisite: the sirv-ai MCP server (setup in `../sirv-ai-studio/SKILL.md`). Processing tools themselves (remove background, upscale, lifestyle, alt text) are documented there; this skill covers the store-facing layer.

## Default Workflow

1. Check the connection state before promising anything: `sirv_get_shopify_status` returns `connected`, `valid`, and `needsReconnect` - if not connected/valid, stop and have the user connect the store in Sirv AI Studio.
2. Get products into the PIM when working catalog-wide: `sirv_sync_shopify_products` imports products and images **from Shopify into Sirv AI Studio** (inbound only; max 500 per call, default 100).
3. Process images per `../sirv-ai-studio/SKILL.md` (single tools). For a repeatable multi-step job, run a saved workflow in Studio.
4. Validate against marketplace rules before publishing: image review presets (Amazon, eBay, Shopify, Walmart) and `sirv_run_supplier_autofix` for automated correction.
5. Push results to the store with `sirv_push_image_to_shopify` - (it only adds images; see below).
6. Verify in the store: image visible on the product, correct position/featured state, alt text present.

## Shopify Tools

All accept optional `orgId` (UUID) - omitted means the default organization.

| Tool | Purpose | Key Parameters |
|------|---------|----------------|
| `sirv_get_shopify_status` | Validate store connection/token | none |
| `sirv_sync_shopify_products` | Import products + images Shopify → PIM | `importImages` (default true) |
| `sirv_push_image_to_shopify` | Publish a library asset to a product | `productId` (Studio id), `assetId`, `alt_text`, `set_as_featured`, `idempotencyKey` |

### Push semantics - read before pushing

- `productId` and `assetId` are Studio ids. Import the result first with `sirv_import_asset_from_url` when you only have a URL.
- The tool only **adds** an image. Replacing store images is done in Studio.
- `set_as_featured: true` makes the new image the featured image.
- Acceptance does not confirm publication. Check the returned `planId` in Studio or with `sirv_get_shopify_status`.
- On a retry, send the same `idempotencyKey`.

## Saved Workflows

`sirv_list_workflows` and `sirv_get_workflow` read saved workflows. Run them in Studio: MCP cannot execute them.


## Red Flags

- Promising to replace store images through MCP - the publish tool only adds.
- Expecting `sirv_sync_shopify_products` to upload images to Shopify (it imports, never exports).
- Pushing before checking `sirv_get_shopify_status` - a stale token fails with a confusing error; `needsReconnect: true` means the user must re-auth in the web app.
- Expecting variant-level image assignment from the push tool.
- Calling supplier tools for accounts without Supplier Portal Pro - they will fail on tier access.

## Verification

- After push: fetch the product (store admin or `sirv_list_products` with `includeAssets`) and confirm the image, its position, and alt text. PIM/DAM tool parameters live in `../sirv-ai-studio/references/asset-product-tools.md` — note product deletes are permanent there, unlike soft asset deletes.
- After sync: report `products.created/updated` and `images.imported/skipped` from the result, not assumptions.
- After a workflow run: check per-image statuses; surface `partial`/`error` items with their step errors instead of declaring success on the batch.
- After autofix: re-run the review/requirements check to confirm the image now passes.
