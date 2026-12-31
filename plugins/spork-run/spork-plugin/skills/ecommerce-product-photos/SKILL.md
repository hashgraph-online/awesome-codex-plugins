---
name: ecommerce-product-photos
description: "Automate e-commerce product photo pipelines: BiRefNet background removal, tight subject crop, solid/scene composites, WebP/AVIF resizing for Core Web Vitals, AI 2x upscaling, and FLUX.2 studio generation."
maintainer: Spork
---

# E-Commerce Product Photo Pipeline (Cutouts, AVIF/WebP & FLUX.2)

Use this workflow when preparing product catalogs, marketplace listings, or hero imagery for storefronts — cutting out messy backgrounds, standardizing canvas framing, compressing to WebP/AVIF for fast LCP, or generating studio scenes with FLUX.2.

## Catalog Image Hygiene Checklist

1. **Cut out + crop in a single step.** Trim transparent dead space around the subject (`crop: true`) with uniform breathing room (`crop_margin`) so grid cards align cleanly across SKUs.
2. **Standardize background fills for marketplaces.** Use transparent PNG/WebP for compositing, or pass a clean hex fill (`bg_color: "#FFFFFF"` or warm `#FAF9F6`) directly during cutout for Amazon/Shopify product grids.
3. **Deliver modern formats at display dimensions.** Export AVIF or WebP at `2x` display width (e.g. `1200px` for hero, `600px` for grid cards) to cut payload bytes by 70–90% without visible banding.
4. **Upscale low-res supplier photos before resizing.** Run AI 2x upscaling (`upscale: true`) on small vendor thumbnails before generating Retina PDP assets.
5. **Chain FLUX.2 generation straight into cutouts.** Generate studio variations with up to 4 reference images, then pipe the signed output URL directly into background removal or resize without downloading locally.

## Running This Pipeline With Spork

All three stages share one balance (1 credit = $0.005 for cutouts and transforms; FLUX.2 from 2 credits = $0.01; failed calls cost $0) over REST, 7 zero-dependency SDKs, CLI, and OAuth 2.1 MCP (`https://mcp.spork.run/mcp`).

### Over MCP (AI Agents)
1. Call `remove_background` with `{ "image_url": "https://...", "crop": true, "crop_margin": "8%", "bg_color": "#FFFFFF", "format": "image/webp" }`.
2. Call `image_transform` with `{ "image_url": "<signed_url>", "width": 1200, "format": "avif", "quality": 80 }`.
3. For new studio visuals, call `generate_image` (FLUX.2) and pass the returned `url` directly into `remove_background`.

### Over Python SDK (`spork-run`)
```python
from spork_run import SporkClient

with SporkClient() as spork:
    cutout = spork.remove_background(
        image_url="https://example.com/product.jpg",
        crop=True,
        bg_color="#FFFFFF",
        format="image/webp",
    )
    thumb = spork.image_transform(
        image_url=cutout.url,
        width=800,
        format="avif",
        quality=82,
    )
```

### Over CLI (`@spork-run/cli`)
```bash
npx @spork-run/cli bg-remove ./raw-shoe.jpg --crop --bg-color "#FFFFFF" -o shoe-clean.webp
npx @spork-run/cli image ./shoe-clean.webp --width 1200 --format avif -o shoe-1200.avif
```

## References
- E-commerce product photo playbook: https://spork.run/guides/ecommerce-product-photo-pipeline
- Background removal API docs: https://spork.run/tools/background-removal-api
- Image transform API docs: https://spork.run/tools/image-transform-api
- FLUX.2 generation API docs: https://spork.run/tools/image-generation-api
